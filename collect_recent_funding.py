"""Acquisition only: official Binance USD-M BTCUSDT monthly funding archives.

Do not modify the frozen 2020–2023 study or run its outcome code.
The archive's declared interval is retained, not assumed to apply to the
preceding settlement. An eight-hour grid is a coverage diagnostic only.
"""
import argparse
import csv
from datetime import date,datetime,timezone
from decimal import Decimal
import io
import json
from pathlib import Path
import zipfile
from urllib.error import HTTPError

from binance_minute import ms,next_month,digest,expected_hash,fetch
from acquisition_dates import last_completed_utc_date
from spot_hourly_archive import write_once,json_bytes

ROOT=Path(__file__).resolve().parent/"data"/"acquisition_post2023"/"binance_funding_v1"
FIRST=date(2024,1,1)
BASE="https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/"
LIMIT=1024*1024
STEP=8*3600000
TERMS="https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md"

def identity(month):
    if type(month) is not date or month.day!=1 or not FIRST<=month<last_completed_utc_date().replace(day=1):
        raise ValueError("Only completed post-2023 calendar months")
    name="BTCUSDT-fundingRate-"+month.isoformat()[:7]+".zip"
    return name,BASE+name

def parse(raw,month):
    name,_=identity(month)
    if len(raw)>LIMIT:
        raise ValueError("ZIP cap")
    lo,hi=ms(month),ms(next_month(month))
    rows=[]
    previous=-1
    slots=set()
    off_grid=0
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        if len(entries)!=1 or entries[0].filename!=name[:-4]+".csv" or entries[0].file_size>LIMIT:
            raise ValueError("Unexpected funding ZIP member")
        with z.open(entries[0]) as f,io.TextIOWrapper(f,encoding="utf-8-sig",newline="") as stream:
            reader=csv.reader(stream)
            if next(reader,None)!=["calc_time","funding_interval_hours","last_funding_rate"]:
                raise ValueError("Unexpected funding schema")
            for row in reader:
                if len(row)!=3:
                    raise ValueError("Invalid funding row")
                t=int(row[0])
                interval,rate=Decimal(row[1]),Decimal(row[2])
                if not lo<=t<hi or t<=previous or not interval.is_finite() or not rate.is_finite() or not 0<interval<=24:
                    raise ValueError("Invalid funding timestamp/order/interval/rate")
                previous=t
                rows.append({"calc_time_ms":t,"declared_interval_hours":str(interval),
                             "last_funding_rate_fraction":str(rate)})
                slot=t-t%STEP
                if interval==8 and t-slot<=60000 and slot not in slots:
                    slots.add(slot)
                else:
                    off_grid+=1
    if not rows:
        raise ValueError("Empty funding month")
    expected=(hi-lo)//STEP
    return rows,{"records":len(rows),"eight_hour_grid_expected":expected,
                 "eight_hour_grid_covered":len(slots),"off_grid_or_other_interval":off_grid,
                 "missing_eight_hour_slots_ms":[t for t in range(lo,hi,STEP) if t not in slots],
                 "declared_intervals":sorted({r["declared_interval_hours"] for r in rows}),
                 "grid_is_diagnostic_only":True}

def obtain(root,month,getter=fetch):
    name,url=identity(month)
    folder=root/month.isoformat()[:7]
    receipt=folder/"source.json"
    reused=receipt.exists()
    if reused:
        meta=json.loads(receipt.read_bytes())
        h=meta["sha256"]
        if meta["url"]!=url or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("Cache source identity mismatch")
        p=folder/(h+".zip")
        if p.stat().st_size>LIMIT:
            raise ValueError("Cached ZIP cap")
        raw=p.read_bytes()
        checksum=(folder/(h+".CHECKSUM")).read_bytes()
        if len(raw)!=meta["bytes"] or digest(raw)!=h or expected_hash(checksum,name)!=h:
            raise ValueError("Cached funding checksum mismatch")
    else:
        checksum=getter(url+".CHECKSUM",4096)
        h=expected_hash(checksum,name)
        raw=getter(url,LIMIT)
        if digest(raw)!=h:
            raise ValueError("Upstream checksum mismatch")
        meta={"url":url,"sha256":h,"bytes":len(raw),"retrieved_utc":datetime.now(timezone.utc).isoformat(),
              "dataset_terms":TERMS}
    rows,q=parse(raw,month)
    if not reused:
        write_once(folder/(h+".zip"),raw)
        write_once(folder/(h+".CHECKSUM"),checksum)
        write_once(receipt,json_bytes(meta))
    product={"schema":"binance-funding-acquisition-v1","venue":"binance","contract":"BTCUSDT USD-M perpetual",
             "source":meta,"rows":rows,"quality":q,"research_eligible":False,
             "availability_time_verified":False,"interval_applies_to_previous_period_verified":False}
    payload=json_bytes(product)
    write_once(folder/"funding.json",payload)
    return {"month":month.isoformat()[:7],"status":"acquired","source_sha256":h,
            "source_bytes":len(raw),"product_sha256":digest(payload),"reused":reused,**q}

def run(root,start,end,*,getter=fetch):
    plan=[]
    a=start
    if start>=end or end.day!=1:
        raise ValueError("Month-start bounds; end exclusive")
    while a<end:
        identity(a)
        plan.append(a)
        if len(plan)>12:
            raise ValueError("Maximum twelve months per run")
        a=next_month(a)
    entries=[]
    stopped=False
    for month in plan:
        if stopped:
            entries.append({"month":month.isoformat()[:7],"status":"not_attempted"})
            continue
        try:
            item=obtain(root,month,getter)
        except (OSError,ValueError,KeyError,TypeError,ArithmeticError,zipfile.BadZipFile,csv.Error) as exc:
            item={"month":month.isoformat()[:7],"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:160]}
            if isinstance(exc,HTTPError):
                item["http_status"]=exc.code
            stopped=True
        entries.append(item)
        print(json.dumps(item),flush=True)
    report={"schema":"binance-funding-acquisition-report-v1","entries":entries,
            "research_eligible":False,"limitations":["No inferred settlements or rate filling.",
                "Actual availability and interval association not independently verified.",
                "Personal non-production historical research only; no live execution or redistribution."]}
    raw=json_bytes(report)
    write_once(root/("report-"+digest(raw)+".json"),raw)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=date.fromisoformat,required=True)
    p.add_argument("--end",type=date.fromisoformat,required=True)
    p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    r=run(a.root,a.start,a.end)
    raise SystemExit(int(any(x["status"]!="acquired" for x in r["entries"])))
