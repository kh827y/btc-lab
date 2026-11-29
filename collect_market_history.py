"""Explicit owner-run staged market history acquisition and coverage inventory."""
import argparse
from datetime import date,datetime,timezone
import json
from pathlib import Path
from time import sleep
from batch_binance_spot_hourly import plan as spot_plan,run as spot_run,LIMIT as SPOT_LIMIT
from batch_recent_derivatives import plan as deriv_plan,run as deriv_run
from collect_recent_derivatives import LIMIT as DERIV_LIMIT
from binance_minute_hourly import run as minute_run
from binance_minute import next_month
from audit_local_acquisition import scan
from spot_hourly_archive import write_once,json_bytes

DATA=Path(__file__).resolve().parent/"data"
END=date(2026,11,29)
SPLIT=date(2024,1,1)

def plan(compare=False):
    rows=[]
    def add(kind,a,b):
        if kind=="spot":
            files=len(spot_plan(a,b));cap=SPOT_LIMIT
        elif kind in ("derivatives","oi"):
            months=deriv_plan(a,b,kind=="oi")
            files=sum(2+len(ds) for _,ds in months);cap=DERIV_LIMIT
        else:
            files=0;cap=0
        rows.append({"kind":kind,"start":a.isoformat(),"end_exclusive":b.isoformat(),
                     "max_requests":2*files,"max_response_bytes":files*(cap+4096)})
    add("spot",date(2026,1,1),END)
    for y in (2026,2025,2024):
        add("derivatives",date(y,1,1),date(2026,11,1) if y==2026 else date(y+1,1,1))
    add("oi",date(2026,10,1),date(2026,11,1))
    for y in range(2025,2016,-1):
        add("spot",date(2017,8,17) if y==2017 else date(y,1,1),date(y+1,1,1))
    if compare:
        add("minute_compare",date(2018,6,1),date(2018,7,1))
        add("minute_compare",date(2025,1,1),date(2025,2,1))
    return rows

def oi_plan(start,months=6):
    """Explicit recent OI backfill; October pilot already acquired."""
    if type(start) is not date or start.day!=1 or start<SPLIT:
        raise ValueError("OI start must be a month start from 2024")
    if type(months) is not int or not 1<=months<=6:
        raise ValueError("Use one to six months per owner invocation")
    rows=[]
    a=start
    for _ in range(months):
        b=next_month(a)
        if b>date(2026,10,1):
            raise ValueError("Backfill ends before existing October 2026 pilot")
        files=sum(2+len(ds) for _,ds in deriv_plan(a,b,True))
        rows.append({"kind":"oi","start":a.isoformat(),"end_exclusive":b.isoformat(),
                     "max_requests":2*files,"max_response_bytes":files*(DERIV_LIMIT+4096)})
        a=b
    return rows

def stages_for(compare=False,oi_start=None,oi_months=6):
    if oi_start is None:
        if oi_months!=6:
            raise ValueError("OI month count requires --oi-start")
        return plan(compare)
    if compare:
        raise ValueError("OI-only backfill does not run minute comparisons")
    return oi_plan(oi_start,oi_months)

def run(compare=False,*,root=DATA,spot=spot_run,deriv=deriv_run,minute=minute_run,
        inventory=scan,wait=sleep,oi_start=None,oi_months=6):
    root=Path(root)
    stages=stages_for(compare,oi_start,oi_months)
    folder=root/"market_history_batch"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True,exist_ok=False)
    result={"schema":"market-history-local-v1","research_eligible":False,
            "cutoff":"2026-11-28","mode":"oi_backfill" if oi_start is not None else "market_history","stages":[],
            "max_requests":sum(s["max_requests"] for s in stages),
            "max_response_bytes":sum(s["max_response_bytes"] for s in stages),
            "limitations":["One provider; stop network stages after first source failure, not mere grid gaps.",
                           ("OI-only backfill of selected completed months; no spot download." if oi_start is not None else
                            "OI only October 2026; derivatives through October 2026."),
                           "No minute downloads, optional two offline comparison months only.",
                           "No market values in summary, no PIT proof or research eligibility."]}
    def checkpoint():
        write_once(folder/("checkpoint-%03d.json"%len(result["stages"])),json_bytes(result))
    checkpoint()
    stopped=False
    network_started=False
    for s in stages:
        row=dict(s);kind=s["kind"]
        a,b=map(date.fromisoformat,(s["start"],s["end_exclusive"]))
        if stopped and kind!="minute_compare":
            row["status"]="not_attempted_after_provider_failure"
        else:
            try:
                if kind=="minute_compare":
                    base=root if a<SPLIT else root/"acquisition_post2023"
                    report=minute(a,b,minute_root=root/"binance_1m",
                                  root=base/"binance_minute_hourly_v1",compact_root=base/"binance_spot_hourly_v1")
                    row.update(status="offline_measured",complete_hours=report["complete_hours"],
                               expected_hours=report["expected_hours"],
                               mismatch_hours=sum(len(e.get("comparison",{}).get("mismatch_hour_ms",[])) for e in report["entries"]),
                               compared_hours=sum(e.get("comparison",{}).get("common_hours",0) for e in report["entries"]))
                else:
                    if network_started: wait(1)
                    network_started=True
                    if kind=="spot":
                        base=root if a<SPLIT else root/"acquisition_post2023"
                        report=spot(base/"binance_spot_hourly_v1",a,b)
                        items=report["entries"]
                        row.update(expected_hours=report["expected"],valid_hours=report["valid"])
                    else:
                        report=deriv(root/"acquisition_post2023"/"binance_derivatives_v1",a,b,kind=="oi")
                        items=report["months"]
                        row.update(joint_hours=sum(m.get("joint_hours") or 0 for m in items),
                                   oi_days_acquired=sum(m.get("metric_days_acquired",0) for m in items))
                    row.update(requests=report["requests"],charged_bytes=report["charged_bytes"])
                    failed=next((e for e in items if e["status"]=="failed"),None)
                    if failed is not None:
                        stopped=True
                        row["status"]="source_failed"
                        err=failed.get("error")
                        code=err.get("http_status") if isinstance(err,dict) else failed.get("http_status")
                        if type(code) is int: row["http_status"]=code
                    else:
                        row["status"]="complete_grid" if items and all(e["status"]=="complete_grid" for e in items) else "partial_grid"
            except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
                row.update(status="stage_failed",error=type(exc).__name__)
                if kind!="minute_compare": stopped=True
        result["stages"].append(row)
        checkpoint()
        print(kind,s["start"],row["status"],flush=True)
    try:
        result["coverage"]=inventory(root)
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
        result["coverage_error"]=type(exc).__name__
    result["finished_utc"]=datetime.now(timezone.utc).isoformat()
    write_once(folder/"summary.json",json_bytes(result))
    print("Summary:",folder/"summary.json",flush=True)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--download",action="store_true")
    p.add_argument("--oi-start",type=date.fromisoformat,help="OI-only backfill start (month start, before October 2026)")
    p.add_argument("--oi-months",type=int,default=6,help="One to six months; requires --oi-start")
    p.add_argument("--compare-minutes",action="store_true",help="Also compare two months from existing minute archives, offline")
    a=p.parse_args()
    if not a.download:
        stages=stages_for(a.compare_minutes,a.oi_start,a.oi_months)
        print(json.dumps({"stages":stages,"max_requests":sum(s["max_requests"] for s in stages),
                          "max_response_bytes":sum(s["max_response_bytes"] for s in stages)},indent=2))
        return 0
    r=run(a.compare_minutes,oi_start=a.oi_start,oi_months=a.oi_months)
    return int("coverage_error" in r or any(s["status"] not in ("complete_grid","offline_measured") for s in r["stages"]))
if __name__=="__main__":
    raise SystemExit(main())
