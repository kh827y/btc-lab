"""Bounded owner-local acquisition of recent Binance USD-M BTCUSDT archives.

Preview by default; explicit --download. Reuse existing checksum parsers and
immutable paths. No outcome evaluation, runner changes, or automatic retries.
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
from collect_recent_derivatives import ROOT,FIRST,FAMILIES,identity,market,metrics,fetch
from binance_minute import next_month,ms,digest
from spot_hourly_archive import write_once,json_bytes,utc

MAX_REQUESTS=128
MAX_BYTES=128*1024*1024
MIN_FREE=512*1024*1024

def plan(start,end,include_oi=False):
    if type(start) is not date or type(end) is not date or not FIRST<=start<end:
        raise ValueError("Invalid recent acquisition interval")
    if include_oi:
        if (end-start).days>31:
            raise ValueError("Maximum 31 OI dates per invocation")
    elif start.day!=1 or end.day!=1:
        raise ValueError("Market-only mode requires month-start bounds")
    months=[]
    m=start.replace(day=1)
    while m<end:
        identity("klines",m) # completed calendar month only
        b=next_month(m)
        days=[]
        if include_oi:
            d=max(m,start)
            while d<min(b,end):
                identity("metrics",d)
                days.append(d)
                d+=timedelta(days=1)
        months.append((m,days))
        if len(months)>12:
            raise ValueError("Maximum twelve completed months")
        m=b
    return months

class Budget:
    def __init__(self,root,getter=fetch,wait=time.sleep,free=shutil.disk_usage):
        self.root=Path(root)
        self.getter=getter
        self.wait=wait
        self.free=free
        self.requests=0
        self.charged_bytes=0

    def space(self):
        if self.free(self.root).free<MIN_FREE:
            raise ValueError("Insufficient free disk space")

    def __call__(self,url,limit):
        self.space()
        if self.requests>=MAX_REQUESTS or self.charged_bytes+limit>MAX_BYTES:
            raise ValueError("Request or byte budget exhausted")
        if self.requests:
            self.wait(1)
        self.requests+=1
        self.charged_bytes+=limit # reserve full cap; failures retain reservation
        raw=self.getter(url,limit)
        if not isinstance(raw,bytes) or len(raw)>limit:
            raise ValueError("Unexpected source size or type")
        self.charged_bytes-=limit-len(raw)
        return raw

def run(root,start,end,include_oi=False,*,getter=fetch,wait=time.sleep,free=shutil.disk_usage):
    months=plan(start,end,include_oi)
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    budget=Budget(root,getter,wait,free)
    result={"schema":"recent-binance-derivative-batch-v1","start":start.isoformat(),
            "end_exclusive":end.isoformat(),"include_oi":include_oi,"started_utc":utc(),
            "research_eligible":False,"months":[],
            "limits":{"requests":MAX_REQUESTS,"charged_bytes":MAX_BYTES,"min_free_bytes":MIN_FREE},
            "limitations":["Local acquisition only; no historic publication or PIT proof.",
                           "Byte budget covers response bodies, not transport overhead.",
                           "Disk guard is not a hard quota. Existing cache is revalidated.",
                           "Premium is not economic basis; OI time and unit conventions remain source-specific.",
                           "Incomplete observations are not filled."]}
    stopped=False
    for month,days in months:
        label=month.isoformat()[:7]
        if stopped:
            result["months"].append({"month":label,"status":"not_attempted","requested_metric_days":[d.isoformat() for d in days]})
            continue
        entries=[]
        error=None
        common=None
        try:
            budget.space()
            fut,f=market(root,"klines",month,budget)
            entries.append(f)
            premium,p=market(root,"premiumIndexKlines",month,budget)
            entries.append(p)
            common=len(fut.keys()&premium.keys())
            for day in days:
                budget.space()
                entries.append({"date":day.isoformat(),**metrics(root,day,fut,budget)})
        except (OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError,zipfile.BadZipFile,csv.Error) as exc:
            error={"type":type(exc).__name__}
            if isinstance(exc,HTTPError):
                error["http_status"]=exc.code
            stopped=True
        # Same coverage report interface as the earlier pilot, no raw values.
        report={"schema":"recent-binance-derivative-pilot-v1","month":label,
                "requested_metric_days":[d.isoformat() for d in days],"entries":entries,
                "joint_futures_premium_hours":common,"error":error,"research_eligible":False,
                "limitations":["No imputation or historic publication proof.",
                               "OI limited to explicitly requested dates; premium not basis."]}
        raw=json_bytes(report)
        h=digest(raw)
        write_once(root/("report-"+h+".json"),raw)
        complete=(error is None and common==(ms(next_month(month))-ms(month))//3600000
                  and all(e["exact_five_minute_slots"]==288 and not any(e[k] for k in
                         ("conflicts","rejected","unit_or_hour_mismatch"))
                          for e in entries if e["family"]=="metrics"))
        row={"month":label,"status":"failed" if error else "complete_grid" if complete else "partial_grid",
             "report_sha256":h,"requested_metric_days":report["requested_metric_days"],
             "joint_hours":common,"error":error,"metric_days_acquired":sum(e["family"]=="metrics" for e in entries)}
        result["months"].append(row)
        print(label,row["status"],flush=True)
    result.update(finished_utc=utc(),requests=budget.requests,charged_bytes=budget.charged_bytes)
    payload=json_bytes(result)
    path=root/("batch-"+digest(payload)+".json")
    write_once(path,payload)
    print("Batch metadata:",path,flush=True)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=date.fromisoformat,required=True)
    p.add_argument("--end",type=date.fromisoformat,required=True,help="Exclusive")
    p.add_argument("--include-oi",action="store_true")
    p.add_argument("--download",action="store_true")
    a=p.parse_args()
    months=plan(a.start,a.end,a.include_oi)
    if not a.download:
        print(json.dumps([{"month":m.isoformat()[:7],"oi_days":len(ds)} for m,ds in months],indent=2))
        return 0
    report=run(ROOT,a.start,a.end,a.include_oi)
    return int(any(m["status"]!="complete_grid" for m in report["months"]))

if __name__=="__main__":
    raise SystemExit(main())
