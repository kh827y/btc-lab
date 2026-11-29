"""Acquire post-2023 Treasury/EFFR separately; never run research or outcomes."""
import argparse
from datetime import date,datetime,timezone
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from acquisition_dates import last_completed_utc_date,DEVELOPMENT_END
import collect_treasury as treasury
import collect_nyfed_effr as effr
from spot_hourly_archive import write_once,json_bytes

ROOT=Path(__file__).resolve().parent/"data"/"acquisition_post2023"

def run(root,through,treasury_getter=treasury.fetch,effr_getter=effr.fetch):
    if not DEVELOPMENT_END<through<=last_completed_utc_date():
        raise ValueError("Explicit post-2023 completed date required")
    report={"schema":"btc-lab/recent-macro-acquisition-v1","through":through.isoformat(),
            "research_eligible":False,"series":{},
            "limitations":["Separate acquisition storage, not physical access control or approved reserve.",
                           "Latest source histories; no exact vintage or market outcomes."]}
    for year in range(2024,through.year+1):
        for name,fn in [(k,lambda k=k:treasury.acquire(root/"treasury",k,year,treasury_getter,through=through)) for k in treasury.KINDS]+[
                ("effr",lambda:effr.acquire(root/"effr",year,effr_getter,through=through))]:
            try:
                entry=fn()
            except (OSError,ValueError,TypeError,KeyError,ArithmeticError,ET.ParseError) as exc:
                entry={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:180]}
            report["series"][f"{name}/{year}"]=entry
            print(name,year,json.dumps(entry),flush=True)
    write_once(root/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json"),json_bytes(report))
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--through",type=date.fromisoformat,default=last_completed_utc_date())
    a=p.parse_args()
    return int(any(r["status"]!="read" for r in run(a.root,a.through)["series"].values()))

if __name__=="__main__":
    raise SystemExit(main())
