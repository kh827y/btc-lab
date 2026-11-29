"""Philadelphia Fed RUC: acquisition-only quarterly vintage snapshots.

Source documentation: monthly unemployment observations, seasonal adjustment,
quarterly snapshots around the 15th of the middle month. These are not first
monthly release values or exact dissemination timestamps.
"""
import argparse
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from zipfile import ZipFile

from acquisition_dates import last_completed_utc_date
from spot_hourly_archive import write_once,json_bytes

URL="https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/real-time-data/data-files/xlsx/rucQvMd.xlsx?hash=A96BC0C2253B04EAEB8C4DC42D4F5CBA&sc_lang=en"
ROOT=Path(__file__).resolve().parent/"data"/"rtdsm_ruc_v1"
MAX_BYTES=8*1024*1024

def download(url):
    if url!=URL:
        raise ValueError("Unsupported source")
    with urlopen(Request(url,headers={"User-Agent":"btc-lab-rtdsm-research/1"}),timeout=30) as r:
        if urlsplit(r.geturl()).hostname!="www.philadelphiafed.org":
            raise ValueError("Unexpected host")
        raw=r.read(MAX_BYTES+1)
    if not raw or len(raw)>MAX_BYTES:
        raise ValueError("Invalid workbook size")
    return raw

def worksheet(raw):
    if not raw or len(raw)>MAX_BYTES:
        raise ValueError("Invalid workbook size")
    with ZipFile(BytesIO(raw)) as z:
        items=z.infolist()
        if (len(items)>1000 or len({x.filename for x in items})!=len(items) or
            sum(x.file_size for x in items)>64*1024*1024 or
            any(x.flag_bits&1 or x.filename.startswith("/") or ".." in x.filename.split("/") for x in items)):
            raise ValueError("Unsafe XLSX structure")
    import openpyxl
    book=openpyxl.load_workbook(BytesIO(raw),read_only=True,data_only=True,keep_links=False)
    try:
        if len(book.worksheets)!=1:
            raise ValueError("Unexpected worksheets: "+str(book.sheetnames))
        sheet=book.worksheets[0]
        if sheet.max_row and sheet.max_row>2000 or sheet.max_column and sheet.max_column>300:
            raise ValueError("Unexpected worksheet dimensions")
        for i,row in enumerate(sheet.iter_rows(values_only=True)):
            if i>=2000 or len(row)>300:
                raise ValueError("Worksheet bounds exceeded")
            yield row
    finally:
        book.close()

def vintage(label):
    m=re.fullmatch(r"RUC(\d{2})Q([1-4])",str(label).strip(),re.I)
    if not m:
        raise ValueError("Unknown vintage header: "+str(label)[:40])
    yy,q=map(int,m.groups())
    y=1900+yy if yy>=65 else 2000+yy
    cutoff=date(y,3*q-1,15)
    return y,q,cutoff

def reference(value):
    if isinstance(value,(date,datetime)):
        return value.year,value.month
    m=re.fullmatch(r"(\d{4})[:\-]M?(0?[1-9]|1[0-2])",str(value).strip(),re.I)
    if not m:
        raise ValueError("Unknown observation period: "+str(value)[:40])
    return tuple(map(int,m.groups()))

def normalize(rows,through):
    header=None
    vintages=[]
    periods=[]
    for row in rows:
        row=tuple(row)
        while row and row[-1] is None:
            row=row[:-1]
        if not row:
            continue
        if header is None:
            if len(row)<2 or not str(row[1]).upper().startswith("RUC"):
                continue
            header=row
            for label in row[1:]:
                y,q,cutoff=vintage(label)
                if vintages and (y*4+q)!=(vintages[-1]["year"]*4+vintages[-1]["quarter"]+1):
                    raise ValueError("Missing or duplicate vintage")
                if cutoff>through:
                    raise ValueError("Vintage after acquisition cutoff")
                vintages.append({"source_header":label,"year":y,"quarter":q,
                    "documented_snapshot_cutoff":cutoff.isoformat(),
                    "conservative_available_date":(cutoff+timedelta(days=1)).isoformat(),
                    "rows":{}})
            continue
        if len(row)>len(header):
            raise ValueError("Extra data columns")
        y,m=reference(row[0])
        period=f"{y:04d}-{m:02d}"
        if periods:
            py,pm=map(int,periods[-1].split("-"))
            if y*12+m!=py*12+pm+1:
                raise ValueError("Duplicate or missing reference row")
        periods.append(period)
        for i,v in enumerate(vintages,1):
            value=row[i] if i<len(row) else None
            if value in (None,"","#N/A","NA"):
                continue
            d=Decimal(str(value))
            if not d.is_finite() or not 0<=d<=100:
                raise ValueError("Invalid unemployment rate")
            cutoff=date.fromisoformat(v["documented_snapshot_cutoff"])
            if (y,m)>=(cutoff.year,cutoff.month):
                raise ValueError("Observation not ended by vintage cutoff")
            v["rows"][period]=str(d)
    if not vintages or not periods or vintages[0]["source_header"].upper()!="RUC65Q4" or periods[0] not in ("1947-01","1948-01"):
        raise ValueError("Unexpected history endpoints: "+str((vintages[0]["source_header"] if vintages else None, periods[:1], periods[-1:], len(vintages), len(periods))))
    # The workbook includes 1947 reference labels before the documented
    # first observations. Validate actual numeric coverage, not blank labels.
    for i,v in enumerate(vintages):
        expected="1948-04" if i==0 else "1948-01"
        if min(v["rows"],default=None)!=expected:
            raise ValueError("Unexpected first numeric observation: "+str((v["source_header"],min(v["rows"],default=None))))
    periods=[p for p in periods if p>="1948-01"]
    return {"schema":"rtdsm-ruc-quarterly-vintages-v1","variable":"RUC",
        "units":"percentage points, seasonally adjusted",
        "snapshot_semantics":"Documented mid-quarter cutoff, conservatively usable next calendar day; not exact publication date or clock.",
        "reference_periods":periods,"vintages":vintages,
        "first_monthly_release_values":False,"release_dates_verified":False,
        "research_eligible":False}

def coverage(product):
    all_v=product["vintages"]
    recent=[v for v in all_v if v["year"]>=2013]
    expected=[p for p in product["reference_periods"] if p>="2012-12"]
    first_seen={p:next((v["source_header"] for v in recent if p in v["rows"]),None) for p in expected}
    return {"vintages":len(all_v),"first_vintage":all_v[0]["source_header"],
        "last_vintage":all_v[-1]["source_header"],"project_vintages":len(recent),
        "reference_months":len(product["reference_periods"]),
        "first_reference":product["reference_periods"][0],
        "last_reference":product["reference_periods"][-1],
        "project_reference_months":len(expected),
        "project_months_observed":sum(v is not None for v in first_seen.values()),
        "project_missing_months":[p for p,v in first_seen.items() if v is None],
        "latest_snapshot_date":all_v[-1]["documented_snapshot_cutoff"],
        "latest_snapshot_last_observation":max(all_v[-1]["rows"],default=None),
        "first_release_dates_verified":False}

def run(root,through,getter=download):
    if through>last_completed_utc_date():
        raise ValueError("Cutoff not completed")
    raw=getter(URL)
    if not raw or len(raw)>MAX_BYTES or raw[:4]!=b"PK\x03\x04":
        raise ValueError("Invalid source file")
    digest=hashlib.sha256(raw).hexdigest()
    folder=root/digest
    source={"url":URL,"sha256":digest,"bytes":len(raw)}
    write_once(folder/"source.xlsx",raw)
    write_once(folder/"source.json",json_bytes(source))
    product=normalize(worksheet(raw),through)
    product["source"]=source
    encoded=json_bytes(product)
    write_once(folder/("normalized-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
    report={"schema":"rtdsm-ruc-coverage-v1","source":source,"through":through.isoformat(),
        "retrieved_utc":datetime.now(timezone.utc).isoformat(),"coverage":coverage(product),
        "research_eligible":False}
    encoded=json_bytes(report)
    write_once(root/("report-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
    print(json.dumps(report),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    run(a.root,last_completed_utc_date())
