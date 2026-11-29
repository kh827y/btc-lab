"""One source-confirmed PCE revision, retained separately from normal releases.

The release page gives a date but no verified embargo clock. Preserve the
original page and workbook; parse only explicitly labeled monthly revisions.
"""
from datetime import datetime,timezone,date
from html.parser import HTMLParser
from io import BytesIO
import hashlib
import json
import posixpath
from decimal import Decimal, ROUND_HALF_UP
import re
from urllib.parse import urljoin
import zipfile
import xml.etree.ElementTree as ET

from collect_treasury import fetch,MAX_BYTES
from spot_hourly_archive import write_once,json_bytes

URL="https://www.bea.gov/news/2025/personal-income-and-outlays-data-update-september-2025"
WORKBOOK="https://www.bea.gov/sites/default/files/2025-12/pi0925-updated.xlsx"
DAY="2025-12-23"
TITLE="Personal Income and Outlays, Data Update, September 2025"

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.words=[]
        self.links=set()
    def handle_data(self,data):
        self.words.append(data)
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            href=dict(attrs).get("href")
            if href:
                self.links.add(urljoin(URL,href))

def is_revision(kind,record):
    return (kind=="pce" and record.get("url")==URL and
            record.get("release_date")==DAY and record.get("title")==TITLE)

def inspect_page(raw):
    p=Page()
    p.feed(raw.decode("utf-8-sig"))
    p.close()
    text=" ".join(" ".join(p.words).split())
    if (TITLE not in text or "December 23, 2025" not in text or
        "July, August, and September 2025" not in text or
        "first issued on December 5" not in text or WORKBOOK not in p.links):
        raise ValueError("Revision page identity or workbook link mismatch")

def inspect_workbook(raw):
    if len(raw)>MAX_BYTES:
        raise ValueError("Oversized workbook")
    try:
        with zipfile.ZipFile(BytesIO(raw)) as z:
            members=z.infolist()
            names=[m.filename for m in members]
            if (len(members)>2000 or len(set(names))!=len(names) or
                sum(m.file_size for m in members)>64*1024*1024 or
                any(m.flag_bits&1 or m.filename.startswith("/") or
                    ".." in m.filename.split("/") for m in members)):
                raise ValueError("Unsafe workbook ZIP structure")
            if not {"[Content_Types].xml","xl/workbook.xml"}<=set(names):
                raise ValueError("Missing XLSX metadata")
            if z.getinfo("xl/workbook.xml").file_size>1024*1024:
                raise ValueError("Oversized workbook metadata")
            xml=z.read("xl/workbook.xml")
            if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
                raise ValueError("Unsafe workbook XML")
            doc=ET.fromstring(xml)
            ns={"x":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
            sheets=[s.attrib["name"] for s in doc.findall("x:sheets/x:sheet",ns)]
            if not sheets or len(set(sheets))!=len(sheets):
                raise ValueError("Missing or duplicate workbook sheets")
            if not any(n.startswith("xl/worksheets/sheet") and n.endswith(".xml") for n in names):
                raise ValueError("No worksheet parts")
            return sheets
    except (zipfile.BadZipFile,ET.ParseError,KeyError,RuntimeError) as exc:
        raise ValueError("Invalid XLSX workbook") from exc

NS={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

def read_xml(z,name):
    if z.getinfo(name).file_size>4*1024*1024:
        raise ValueError("Oversized workbook XML")
    raw=z.read(name)
    if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("Unsafe workbook XML")
    return ET.fromstring(raw)

def cells(raw):
    inspect_workbook(raw)
    with zipfile.ZipFile(BytesIO(raw)) as z:
        book=read_xml(z,"xl/workbook.xml")
        rels=read_xml(z,"xl/_rels/workbook.xml.rels")
        targets={r.attrib["Id"]:r.attrib["Target"] for r in rels if r.attrib.get("TargetMode")!="External"}
        strings=[]
        if "xl/sharedStrings.xml" in z.namelist():
            strings=["".join(t.text or "" for t in si.findall(".//s:t",NS)) for si in read_xml(z,"xl/sharedStrings.xml")]
        for sheet in book.findall("s:sheets/s:sheet",NS):
            name=sheet.attrib["name"]
            target=targets[sheet.attrib[REL]]
            path=target.lstrip("/") if target.startswith("/") else posixpath.normpath("xl/"+target)
            if not path.startswith("xl/worksheets/") or not path.endswith(".xml"):
                raise ValueError("Unexpected worksheet target")
            rows={}
            for row in read_xml(z,path).findall("s:sheetData/s:row",NS):
                values={}
                for cell in row.findall("s:c",NS):
                    addr=cell.attrib["r"]
                    t=cell.attrib.get("t")
                    val=cell.findtext("s:v",None,NS)
                    if t=="s" and val is not None:
                        val=strings[int(val)]
                    elif t=="inlineStr":
                        val="".join(x.text or "" for x in cell.findall(".//s:t",NS))
                    if val is not None and val.strip():
                        values[addr]=val
                if values:
                    rows[int(row.attrib["r"])]=values
            yield name,rows

def monthly_revision(raw):
    tables=dict(cells(raw))
    contents=tables["Contents"]
    if contents[1].get("A1")!="Release date:" or contents[1].get("C1")!="December 23, 2025":
        raise ValueError("Revision workbook date mismatch")
    table=tables["Table 5"]
    if (table[2].get("A2")!="Table 5. Price Indexes for Personal Consumption Expenditures: Level and Percent Change from Preceding Period (Months)" or
        table[6].get("B6")!="Chain-type price indexes (2017=100), seasonally adjusted" or
        table[18].get("B18")!="Percent change from preceding period in price indexes, seasonally adjusted at monthly rates"):
        raise ValueError("Unexpected revision table or units")
    fields=(("pce_price_mom_percent",7,19,"1","11","Personal consumption expenditures (PCE)"),
            ("core_pce_price_mom_percent",13,25,"6","16","PCE excluding food and energy"))
    for _,level,rate,line1,line2,label in fields:
        if (table[level].get("A"+str(level))!=line1 or table[rate].get("A"+str(rate))!=line2 or
            table[level].get("B"+str(level))!=label or table[rate].get("B"+str(rate))!=label):
            raise ValueError("Unexpected revision series labels")
    if table[4].get("G4")!="2025" or table[5].get("G5")!="June":
        raise ValueError("Unexpected preceding-month column")
    rows={}
    for period,col,previous,label in (("2025-07","H","G","July r"),("2025-08","I","H","Aug. r"),("2025-09","J","I","Sept. r")):
        if table[4].get(col+"4")!="2025" or table[5].get(col+"5")!=label:
            raise ValueError("Unexpected revision month/year/flag")
        row={}
        for key,level,rate,*_ in fields:
            cell=col+str(rate)
            n=Decimal(table[rate][cell])
            old=Decimal(table[level][previous+str(level)])
            new=Decimal(table[level][col+str(level)])
            if not all(x.is_finite() for x in (n,old,new)) or not 0<old<1000 or not 0<new<1000 or abs(n)>=100:
                raise ValueError("Invalid revision numeric cell")
            rounded=n.quantize(Decimal("0.1"),rounding=ROUND_HALF_UP)
            if abs(n-rounded)>Decimal("0.000000001"):
                raise ValueError("Unexpected monthly percent precision")
            # Independent consistency check against the same release's
            # published index levels (rounded to three decimals).
            implied=(new/old-1)*100
            if abs(implied-rounded)>Decimal("0.051"):
                raise ValueError("Revision rate inconsistent with index levels")
            row[key]={"value":str(rounded),"source_sheet":"Table 5","source_cell":cell,
                      "precision":"published rounded monthly percentage"}
        rows[period]=row
    return rows

def capture(folder,url,suffix,getter):
    receipt=folder/"source.json"
    if receipt.exists():
        meta=json.loads(receipt.read_bytes())
        digest=meta["sha256"]
        if meta["url"]!=url or not re.fullmatch(r"[0-9a-f]{64}",digest):
            raise ValueError("Revision cache identity mismatch")
        path=folder/(digest+suffix)
        if path.stat().st_size>MAX_BYTES:
            raise ValueError("Oversized revision cache")
        raw=path.read_bytes()
        if len(raw)!=meta["bytes"] or hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError("Revision cache digest mismatch")
    else:
        raw=getter(url)
        if len(raw)>MAX_BYTES:
            raise ValueError("Oversized revision source")
        digest=hashlib.sha256(raw).hexdigest()
        meta={"url":url,"sha256":digest,"bytes":len(raw),
              "retrieved_utc":datetime.now(timezone.utc).isoformat()}
        write_once(folder/(digest+suffix),raw)
        write_once(receipt,json_bytes(meta))
    return raw,meta

def acquire_revision(root,record,through,getter=fetch):
    if not is_revision("pce",record) or date.fromisoformat(DAY)>through:
        raise ValueError("Unsupported revision or cutoff")
    folder=root/"acquisition_post2023"/"bea_revisions"/DAY
    page,source=capture(folder/"page",URL,".html",getter)
    inspect_page(page)
    book,workbook=capture(folder/"workbook",WORKBOOK,".xlsx",getter)
    sheets=inspect_workbook(book)
    product={"status":"raw_revision_captured","release_date":DAY,
             "source_stated_release_time":None,"periods":["2025-07","2025-08","2025-09"],
             "previous_release_date":"2025-12-05","source":source,"workbook":workbook,
             "sheets":sheets,"numeric_values_validated":False,"research_eligible":False}
    try:
        product["rows"]=monthly_revision(book)
    except (ValueError,KeyError,TypeError,ArithmeticError,IndexError,ET.ParseError,zipfile.BadZipFile) as exc:
        product["normalization_error"]=type(exc).__name__+": "+str(exc)[:160]
    else:
        product["status"]="numeric_revision_captured"
        product["numeric_values_validated"]=True
    encoded=json_bytes(product)
    write_once(folder/("revision-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
    return product
