"""Bounded structural inspection of the single archived PCE revision workbook."""
from io import BytesIO
import posixpath
import zipfile
import xml.etree.ElementTree as ET
from collect_bea_revision import WORKBOOK,inspect_workbook
from collect_treasury import fetch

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

if __name__=="__main__":
    for name,rows in cells(fetch(WORKBOOK)):
        print("SHEET",name)
        for i,row in rows.items():
            labels=" ".join(row.values()).lower()
            if i<=12 or any(x in labels for x in ("price index","excluding food and energy","preceding month","year ago","table 5","table 7")):
                print(i,str(row)[:1400])
