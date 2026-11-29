"""Acquire dated Board releases after 2023 into separate non-research storage."""
import argparse
from datetime import date,datetime,timezone
from pathlib import Path
import json
from acquisition_dates import DEVELOPMENT_END,last_completed_utc_date
from collect_recent_macro import ROOT
import collect_h41_calendar as h41
import collect_h10_calendar as h10
from spot_hourly_archive import write_once,json_bytes

def run(root,through):
    if not DEVELOPMENT_END<through<=last_completed_utc_date():
        raise ValueError("Explicit post-2023 completed cutoff required")
    report={"schema":"btc-lab/recent-board-v1","through":through.isoformat(),
            "research_eligible":False,"series":{},
            "limitations":["Separate storage is not physical isolation.",
                           "Dated archives may be corrected; exact original vintage and clock unverified."]}
    for year in range(2024,through.year+1):
        for name,fn in [
            ("h41",lambda:h41.run(root/"h41",[year],through=through)),
            ("h10",lambda:h10.run(root/"h10",year,through=through))]:
            try:
                result=fn()
                if name=="h41":
                    result=result["years"][str(year)]
                entry={"status":"partial" if result["errors"] else "read",**result}
            except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
                entry={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:200]}
            report["series"][f"{name}/{year}"]=entry
            print(name,year,json.dumps(entry),flush=True)
    write_once(root/("board-report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json"),json_bytes(report))
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--through",type=date.fromisoformat,default=last_completed_utc_date())
    a=p.parse_args()
    return int(any(v["status"]!="read" for v in run(a.root,a.through)["series"].values()))

if __name__=="__main__":
    raise SystemExit(main())
