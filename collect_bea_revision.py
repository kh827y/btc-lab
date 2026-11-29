"""One source-confirmed PCE revision, retained separately from normal releases.

The release page gives a date but no verified embargo clock. Preserve the
original page and workbook; validate workbook structure, not numeric cells.
"""
from datetime import datetime,timezone,date
from html.parser import HTMLParser
from io import BytesIO
import hashlib
import json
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
             "first_release_date":"2025-12-05","source":source,"workbook":workbook,
             "sheets":sheets,"numeric_values_validated":False,"research_eligible":False}
    encoded=json_bytes(product)
    write_once(folder/("revision-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
    return product
