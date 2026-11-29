"""Direct US Treasury annual yield curve data; measurement only, through 2023."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

from spot_hourly_archive import write_once, json_bytes
from acquisition_dates import year_end, check_daily_coverage

ROOT = Path(__file__).resolve().parent / "data" / "treasury_direct_v1"
BASE = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
KINDS = {"nominal": ("daily_treasury_yield_curve", ("BC_2YEAR", "BC_5YEAR", "BC_10YEAR", "BC_30YEAR")),
         "real": ("daily_treasury_real_yield_curve", ("TC_5YEAR", "TC_7YEAR", "TC_10YEAR", "TC_20YEAR", "TC_30YEAR"))}
NS = {"a":"http://www.w3.org/2005/Atom",
      "m":"http://schemas.microsoft.com/ado/2007/08/dataservices/metadata",
      "d":"http://schemas.microsoft.com/ado/2007/08/dataservices"}
MAX_BYTES = 4*1024*1024


def address(kind, year, through=None):
    year_end(year, through)
    if kind not in KINDS:
        raise ValueError("Outside approved source/date range")
    return BASE+"?"+urlencode({"data":KINDS[kind][0],"field_tdr_date_value":year})


def fetch(url):
    with urlopen(Request(url,headers={"User-Agent":"btc-lab-treasury-data/1"}),timeout=30) as r:
        raw=r.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("Response too large")
    return raw


def parse(raw, kind, year, through=None):
    address(kind,year,through)
    end=year_end(year,through)
    if len(raw)>MAX_BYTES or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ValueError("Unsafe or oversized XML")
    doc=ET.fromstring(raw)
    if doc.tag != "{"+NS["a"]+"}feed":
        raise ValueError("Expected Atom feed")
    fields=KINDS[kind][1]
    rows={}
    for e in doc.findall("a:entry",NS):
        p=e.find("a:content/m:properties",NS)
        if p is None:
            raise ValueError("Missing properties")
        t=p.find("d:NEW_DATE",NS)
        if t is None or t.text is None or not t.text.endswith("T00:00:00"):
            raise ValueError("Unexpected observation date")
        d=date.fromisoformat(t.text[:10])
        if d.year!=year or d>end or d.isoformat()!=t.text[:10] or d.isoformat() in rows or d.weekday()>4:
            raise ValueError("Out-of-year, duplicate or weekend observation")
        row={}
        for f in fields:
            found=p.findall("d:"+f,NS)
            if len(found)!=1:
                raise ValueError("Missing or duplicate expected field: "+f)
            v=found[0].text
            if v is None or not v.strip():
                row[f]=None
                continue
            try:
                n=Decimal(v)
            except InvalidOperation:
                raise ValueError("Invalid yield")
            if not n.is_finite() or not -100<n<100:
                raise ValueError("Yield outside broad percent-scale bound")
            row[f]=str(n)
        rows[d.isoformat()]=row
    check_daily_coverage(rows,year,end)
    return dict(sorted(rows.items()))


def acquire(root, kind, year, getter=fetch, *, through=None):
    url=address(kind,year,through)
    end=year_end(year,through)
    folder=Path(root)/kind/(str(year) if through is None else end.isoformat())
    receipt=folder/"source.json"
    if receipt.exists():
        info=json.loads(receipt.read_bytes())
        h=info["sha256"]
        if info["url"]!=url or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("Source receipt mismatch")
        p=folder/(h+".xml")
        if p.stat().st_size>MAX_BYTES:
            raise ValueError("Oversized cached data")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=h or len(raw)!=info["bytes"]:
            raise ValueError("Cache integrity failure")
    else:
        raw=getter(url)
        parse(raw,kind,year,through)
        h=hashlib.sha256(raw).hexdigest()
        info={"url":url,"sha256":h,"bytes":len(raw),"retrieved_utc":datetime.now(timezone.utc).isoformat()}
        write_once(folder/(h+".xml"),raw)
        write_once(receipt,json_bytes(info))
    rows=parse(raw,kind,year,through)
    product={"source":info,"kind":kind,"year":year,"unit":"percent_per_year",
             "pit":"unverified; current source vintage", "rows":rows}
    write_once(folder/"daily.json",json_bytes(product))
    return {"status":"read","source":info,"dates":len(rows),"first":min(rows),"last":max(rows),
            "numeric_by_field":{f:sum(r[f] is not None for r in rows.values()) for f in KINDS[kind][1]}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    args=p.parse_args()
    report={"schema":"btc-lab/treasury-direct-v1","series":{},
            "limitations":["Direct current Treasury history, not original release vintages.",
                           "No holiday filling or assumed publication timestamps; no outcomes."]}
    for kind in KINDS:
        for year in range(2013,2024):
            try:
                r=acquire(args.root,kind,year)
            except (OSError,ValueError,ET.ParseError,KeyError,TypeError) as e:
                r={"status":"unavailable","error":type(e).__name__,"detail":str(e)[:150]}
            report["series"][f"{kind}/{year}"]=r
            print(kind,year,json.dumps(r),flush=True)
    out=args.root/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    write_once(out,json_bytes(report))
    return int(any(r["status"]!="read" for r in report["series"].values()))

if __name__=="__main__":
    raise SystemExit(main())
