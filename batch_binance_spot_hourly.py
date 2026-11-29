"""Bounded compact Binance spot archive acquisition, with optional offline comparison.
No minute downloads, market outcomes, live signals, or automatic retries.
"""
import argparse
import csv
from datetime import date,timedelta
import json
from pathlib import Path
import shutil
import time
import zipfile
from urllib.error import HTTPError
from acquisition_dates import last_completed_utc_date
from binance_spot_hourly import ROOT,RECENT_ROOT,FIRST,SPLIT,HOUR,LIMIT,identity,obtain,periods,fetch
from binance_minute import digest
from spot_hourly_archive import write_once,json_bytes,utc

MAX_FILES=48
MAX_REQUESTS=2*MAX_FILES
MAX_BYTES=MAX_FILES*(LIMIT+4096)
MIN_FREE=512*1024*1024

def plan(start,end):
    if type(start) is not date or type(end) is not date or not FIRST<=start<end<=last_completed_utc_date()+timedelta(days=1):
        raise ValueError("Completed UTC dates required")
    if (end-start).days>366 or start<SPLIT<end:
        raise ValueError("At most one year and one date scope per batch")
    items=[]
    for kind,label,a,b in periods(start,end):
        identity(kind,label,a,b)
        items.append((kind,label,a,b))
        if len(items)>MAX_FILES:
            raise ValueError("Archive count exceeds batch limit")
    return items

def run(root,start,end,*,getter=fetch,wait=time.sleep,free=shutil.disk_usage):
    items=plan(start,end)
    root=Path(root)
    if root.resolve()==(RECENT_ROOT if start<SPLIT else ROOT).resolve():
        raise ValueError("Separate pre/post-2023 storage required")
    root.mkdir(parents=True,exist_ok=True)
    requests=charged=0
    def space():
        if free(root).free<MIN_FREE:
            raise ValueError("Insufficient free disk space")
    def bounded(url,limit):
        nonlocal requests,charged
        space()
        if requests>=MAX_REQUESTS or charged+limit>MAX_BYTES:
            raise ValueError("Request/byte budget exhausted")
        if requests: wait(1)
        requests+=1
        charged+=limit
        raw=getter(url,limit)
        if not isinstance(raw,bytes) or len(raw)>limit:
            raise ValueError("Unexpected source size or type")
        charged-=limit-len(raw)
        return raw
    entries=[]
    stopped=False
    for kind,label,a,b in items:
        row={"kind":kind,"label":label,"start":a.isoformat(),"end_exclusive":b.isoformat(),
             "expected":(b-a).days*24}
        if stopped:
            row["status"]="not_attempted"
        else:
            try:
                space()
                _,q=obtain(root,kind,label,a,b,bounded)
                row.update(q,status="complete_grid" if not q["missing_hour_ms"] else "partial_grid")
            except (OSError,ValueError,KeyError,TypeError,ArithmeticError,zipfile.BadZipFile,csv.Error) as exc:
                row.update(status="failed",error=type(exc).__name__)
                if isinstance(exc,HTTPError):
                    row["http_status"]=exc.code
                stopped=True
        entries.append(row)
        print(label,row["status"],flush=True)
    expected=(end-start).days*24
    valid=sum(e.get("rows",0) for e in entries)
    report={"schema":"binance-spot-hourly-batch-v1","start":start.isoformat(),
            "end_exclusive":end.isoformat(),"expected":expected,"valid":valid,
            "missing_or_unverified":expected-valid,"entries":entries,
            "requests":requests,"charged_bytes":charged,"research_eligible":False,
            "limits":{"files":MAX_FILES,"requests":MAX_REQUESTS,"charged_bytes":MAX_BYTES,"min_free_bytes":MIN_FREE},
            "finished_utc":utc(),"limitations":["No minute data downloaded or substituted.",
                "Separate same-exchange hourly source; not complete trade-ID history or multi-venue CVD.",
                "Complete grid does not establish historic first availability.",
                "Byte cap covers response bodies; free disk guard is not a hard quota."]}
    payload=json_bytes(report)
    target=root/("batch-"+digest(payload)+".json")
    write_once(target,payload)
    print("Batch metadata:",target,flush=True)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=date.fromisoformat,required=True)
    p.add_argument("--end",type=date.fromisoformat,required=True)
    p.add_argument("--download",action="store_true")
    a=p.parse_args()
    items=plan(a.start,a.end)
    if not a.download:
        print(json.dumps([{"kind":k,"label":label,"start":s.isoformat(),"end_exclusive":e.isoformat()}
                          for k,label,s,e in items],indent=2))
        return 0
    root=ROOT if a.start<SPLIT else RECENT_ROOT
    r=run(root,a.start,a.end)
    return int(any(x["status"]!="complete_grid" for x in r["entries"]))

if __name__=="__main__":
    raise SystemExit(main())
