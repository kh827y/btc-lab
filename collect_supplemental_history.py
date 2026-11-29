"""Explicit owner-local supplemental archives. Preview by default.

Reuse reviewed collectors, no research, no retries, no runner changes.
"""
import argparse
from datetime import date,datetime,timedelta,timezone
import json
from pathlib import Path
from time import sleep

from collect_market_history import DATA,oi_plan,SPLIT
from batch_recent_derivatives import run as oi_run
from collect_okx_funding import batch as funding_run,batch_plan,LIMIT as FUND_LIMIT
from okx_local_batch import run as spot_run
from audit_local_acquisition import scan
from spot_hourly_archive import write_once,json_bytes

SPOT_START=date(2026,11,20)
SPOT_END=date(2026,11,27)
SPOT_BUDGET=256

def plan():
    stages=[{**s,"provider":"binance"} for s in oi_plan(date(2026,4,1))]
    for a,b in ((date(2026,1,1),date(2026,11,1)),
                (date(2025,1,1),date(2026,1,1)),
                (date(2024,1,1),date(2025,1,1)),
                (date(2023,1,1),date(2024,1,1)),
                (date(2022,3,1),date(2023,1,1))):
        n=len(batch_plan(a,b))
        stages.append({"kind":"okx_funding","provider":"okx","start":a.isoformat(),
                       "end_exclusive":b.isoformat(),"max_requests":2*n,
                       "max_response_bytes":2*n*FUND_LIMIT})
    stages.append({"kind":"okx_spot","provider":"okx","start":SPOT_START.isoformat(),
                   "end_exclusive":SPOT_END.isoformat(),"max_requests":14,
                   "max_response_bytes":(SPOT_BUDGET+7)*1024*1024,
                   "conditional":"Only if all seven file days are not already verified in inventory"})
    return stages

def spot_already_verified(inventory):
    group=inventory.get("groups",{})
    verified=set()
    for key in ("spot_trades/post2023/batch","spot_trades/post2023/legacy"):
        for report in group.get(key,{}).get("reports",[]):
            for e in report.get("entries",[]):
                if (e.get("venue")=="okx" and e.get("status")=="aggregated"
                    and e.get("hours")==24 and e.get("candle_matched")==24
                    and all(e.get(k) is True for k in ("source_verified","product_verified","candle_source_verified"))):
                    verified.add(e.get("file_day"))
    return all((SPOT_START+timedelta(days=i)).isoformat() in verified
               for i in range((SPOT_END-SPOT_START).days))

def run(*,root=DATA,oi=oi_run,funding=funding_run,spot=spot_run,inventory=scan,wait=sleep):
    root=Path(root)
    stages=plan()
    folder=root/"supplemental_history_batch"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True,exist_ok=False)
    report={"schema":"supplemental-history-local-v1","research_eligible":False,
            "stages":[],"max_requests":sum(s["max_requests"] for s in stages),
            "max_response_bytes":sum(s["max_response_bytes"] for s in stages),
            "limitations":["Source-specific data only; no PIT proof or research eligibility.",
                           "Stop subsequent stages of failed provider, not independent providers.",
                           "OI April–September 2026; OKX funding March 2022–October 2026.",
                           "OKX spot seven file days only; skip if already verified in report inventory.",
                           "Response-body limits exclude transport overhead; no hard disk quota."]}
    def checkpoint():
        write_once(folder/("checkpoint-%03d.json"%len(report["stages"])),json_bytes(report))
    checkpoint()
    stopped=set()
    started=False
    for s in stages:
        row=dict(s)
        provider,kind=s["provider"],s["kind"]
        a,b=map(date.fromisoformat,(s["start"],s["end_exclusive"]))
        if provider in stopped:
            row["status"]="not_attempted_after_provider_failure"
        else:
            try:
                if kind=="okx_spot" and spot_already_verified(inventory(root)):
                    row["status"]="already_verified"
                else:
                    if started: wait(2)
                    started=True
                    if kind=="oi":
                        q=oi(root/"acquisition_post2023"/"binance_derivatives_v1",a,b,True)
                        items=q["months"]
                        row.update(oi_days_acquired=sum(e.get("metric_days_acquired",0) for e in items),
                                   joint_hours=sum(e.get("joint_hours") or 0 for e in items),
                                   requests=q["requests"],charged_bytes=q["charged_bytes"])
                        failed=any(e["status"] not in ("complete_grid","partial_grid") for e in items)
                        row["status"]="source_failed" if failed or not items else (
                            "complete_grid" if all(e["status"]=="complete_grid" for e in items) else "partial_grid")
                    elif kind=="okx_funding":
                        base=root if a<SPLIT else root/"acquisition_post2023"
                        q=funding(base/"okx_funding_v1",a,b)
                        items=q["entries"]
                        row.update(months_validated=sum(e["status"]=="source_rates_validated" for e in items),
                                   records=sum(e.get("rows",0) for e in items if e["status"]=="source_rates_validated"),
                                   requests=q["requests"],charged_bytes=q["charged_bytes"])
                        row["status"]="source_rates_validated" if len(items)==len(batch_plan(a,b)) and all(
                            e["status"]=="source_rates_validated" for e in items) else "source_failed"
                    else:
                        q=spot(a,b,budget_mib=SPOT_BUDGET,root=root/"acquisition_post2023"/"spot_hourly_v1")
                        items=q["entries"]
                        row.update(file_days_matched=sum(e.get("candle_reconciliation",{}).get("status")=="matched"
                                                        for e in items),
                                   archive_requests=q["new_archive_requests"],
                                   archive_bytes_charged=q["archive_bytes_charged"])
                        row["status"]="file_days_matched" if q["stop_reason"] is None and row["file_days_matched"]==7 else "source_failed"
                    if row["status"]=="source_failed":
                        stopped.add(provider)
            except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
                row.update(status="stage_failed",error=type(exc).__name__)
                stopped.add(provider)
        report["stages"].append(row)
        checkpoint()
        print(kind,s["start"],row["status"],flush=True)
    try:
        report["coverage"]=inventory(root)
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
        report["coverage_error"]=type(exc).__name__
    report["finished_utc"]=datetime.now(timezone.utc).isoformat()
    write_once(folder/"summary.json",json_bytes(report))
    print("Summary:",folder/"summary.json",flush=True)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--download",action="store_true")
    a=p.parse_args()
    if not a.download:
        s=plan()
        print(json.dumps({"stages":s,"max_requests":sum(x["max_requests"] for x in s),
                          "max_response_bytes":sum(x["max_response_bytes"] for x in s)},indent=2))
        return 0
    q=run()
    return int("coverage_error" in q or any(s["status"] not in
        ("complete_grid","partial_grid","source_rates_validated","file_days_matched","already_verified") for s in q["stages"]))

if __name__=="__main__":
    raise SystemExit(main())
