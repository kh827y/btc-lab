"""Owner-local, bounded OKX spot acquisition. Personal-use source data only.

Explicit date range, sequential daily files, compressed archive transfer cap,
free-space reserve and immutable daily checkpoints. No research authorization.
"""
import argparse
import csv
from datetime import date,timedelta
import shutil
import time
from pathlib import Path
from urllib.error import HTTPError
from zipfile import BadZipFile

from acquisition_dates import last_completed_utc_date
from spot_hourly_archive import (ROOT,RECENT_ROOT,END,MAX_DOWNLOAD,url_for,
    process,download,candle_download,write_once,json_bytes,sha,utc)

MIB=1024*1024
RESERVE=512*MIB
MAX_BATCH=31
MIN_PAUSE=2.0

def run(start,end,*,budget_mib=256,root=None,getter=download,candles=candle_download,
        processor=process,disk_usage=shutil.disk_usage,pause=time.sleep):
    n=(end-start).days
    if not 1<=n<=MAX_BATCH or type(budget_mib) is not int or not 64<=budget_mib<=1024:
        raise ValueError("Use 1–31 file days and a 64–1024 MiB archive budget")
    through=last_completed_utc_date() if start>=END else None
    if through is None and end>END:
        raise ValueError("Split batches at 2024-01-01")
    for i in range(n):
        url_for("okx",(start+timedelta(days=i)).isoformat(),through=through)
    selected=RECENT_ROOT if through is not None else ROOT
    root=Path(root) if root is not None else selected
    if through is not None and root.resolve()==ROOT.resolve():
        raise ValueError("Recent acquisition cannot use legacy storage")
    if through is None and root.resolve()==RECENT_ROOT.resolve():
        raise ValueError("Legacy acquisition cannot use recent storage")
    root.mkdir(parents=True,exist_ok=True)
    cap=budget_mib*MIB
    transferred=0
    requests=0
    entries=[]
    stopped=None

    def guarded_download(url):
        nonlocal transferred,requests
        # Reserve the full bound even if the server omits Content-Length.
        if cap-transferred<MAX_DOWNLOAD:
            raise ValueError("Remaining archive budget below maximum file size")
        if disk_usage(root).free<RESERVE+MAX_DOWNLOAD:
            raise ValueError("Insufficient free disk space")
        requests+=1
        try:
            raw=getter(url)
        except Exception:
            # Failed transfers can have consumed bytes: charge the full bound.
            transferred+=MAX_DOWNLOAD
            raise
        if len(raw)>MAX_DOWNLOAD:
            transferred+=MAX_DOWNLOAD
            raise ValueError("Compressed archive exceeds bound")
        transferred+=len(raw)
        return raw

    for i in range(n):
        day=(start+timedelta(days=i)).isoformat()
        if stopped:
            entries.append({"day":day,"status":"not_attempted","reason":stopped})
            continue
        folder=root/"okx"/day
        if disk_usage(root).free<RESERVE+MAX_DOWNLOAD:
            stopped="disk_reserve"
            entries.append({"day":day,"status":"not_attempted","reason":stopped})
            continue
        # Existing raw receipts are revalidated by process(), never trusted
        # just because a checkpoint says complete. Candle cache also reused.
        if not (folder/"source.json").is_file() and cap-transferred<MAX_DOWNLOAD:
            stopped="archive_budget"
            entries.append({"day":day,"status":"not_attempted","reason":stopped})
            continue
        try:
            item=processor(root,"okx",day,guarded_download,candles,through=through)
        except (OSError,ValueError,KeyError,TypeError,IndexError,EOFError,
                UnicodeError,BadZipFile,csv.Error,StopIteration,ArithmeticError) as exc:
            item={"day":day,"status":"unavailable","error":type(exc).__name__,
                  "detail":str(exc)[:160]}
            if isinstance(exc,HTTPError):
                item["http_status"]=exc.code
        check=item.get("candle_reconciliation",{})
        code=item.get("http_status") or check.get("http_status")
        if code in (401,403,429):
            stopped="source_restriction_"+str(code)
        elif item["status"]!="aggregated" or check.get("status")!="matched":
            # Stop on any unresolved data issue; no silent gap skipping.
            stopped="unresolved_file_or_reconciliation"
        checkpoint={"schema":"okx-local-file-checkpoint-v1","research_eligible":False,
                    "result":item,"checked_utc":utc()}
        raw=json_bytes(checkpoint)
        write_once(root/"checkpoints"/day/(sha(raw)+".json"),raw)
        entries.append(item)
        print(day,item["status"],check.get("status",""),flush=True)
        if not stopped and i+1<n:
            pause(MIN_PAUSE)
    report={"schema":"okx-local-batch-v1","start":start.isoformat(),"end_exclusive":end.isoformat(),
            "archive_budget_bytes":cap,"archive_bytes_charged":transferred,
            "new_archive_requests":requests,"free_space_reserve_bytes":RESERVE,
            "stop_reason":stopped,"entries":entries,"research_eligible":False,
            "finished_utc":utc(),"limitations":[
            "Budget covers compressed archive downloads (failed requests charged conservatively), not candle HTTP overhead.",
            "Re-running the same range rechecks cached files; no skip based on unverified checkpoint.",
            "File dates UTC+8, not UTC days. No claim of cross-file continuity or full historical sign validation.",
            "Personal use only; do not redistribute raw or derived source data."]}
    raw=json_bytes(report)
    target=root/("batch-report-"+sha(raw)+".json")
    write_once(target,raw)
    print("Report:",target,flush=True)
    return report

def main():
    end=last_completed_utc_date()+timedelta(days=1)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=date.fromisoformat,default=end-timedelta(days=7))
    p.add_argument("--end",type=date.fromisoformat,default=end)
    p.add_argument("--budget-mib",type=int,default=256)
    a=p.parse_args()
    r=run(a.start,a.end,budget_mib=a.budget_mib)
    return int(r["stop_reason"] is not None)

if __name__=="__main__":
    raise SystemExit(main())
