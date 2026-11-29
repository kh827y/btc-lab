"""Explicit owner-run batch of already reviewed, bounded acquisition collectors.

No runner, credentials, research outcomes, or automatic invocation. Reports
record execution and local receipts, not evidence of complete source coverage.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"
CUTOFF="2026-11-28"
# Exact reviewed source ranges, not arbitrary commands. Heavy archives and
# macro work retain their existing separate launchers.
GROUPS={
    "coinmetrics": (
        ("collect_coinmetrics.py","--through",CUTOFF),
        ("collect_coinmetrics.py","--community-gap"),
    ),
    "explore21": (
        ("collect_explore21.py","--through",CUTOFF),
    ),
    "dvol": (
        ("collect_recent_dvol.py","--start","2024-01-01","--end","2026-11-29"),
    ),
    "binance_funding": (
        ("collect_recent_funding.py","--start","2024-01-01","--end","2025-01-01"),
        ("collect_recent_funding.py","--start","2025-01-01","--end","2026-01-01"),
        ("collect_recent_funding.py","--start","2026-01-01","--end","2026-11-01"),
    ),
    # These remain explicitly limited pilots; not a full OI or OKX history.
    "binance_derivatives": (
        ("collect_recent_derivatives.py","--month","2024-01-01","--day","2024-01-01"),
        ("collect_recent_derivatives.py","--month","2026-10-01","--day","2026-10-01","--day","2026-10-02"),
    ),
    "okx_funding": (
        ("collect_okx_funding.py","--month","2026-10-01"),
    ),
}
PROVIDER={g:("binance" if g.startswith("binance_") else g) for g in GROUPS}
MAX_SECONDS=900
MIN_FREE=512*1024*1024

def now():
    return datetime.now(timezone.utc).isoformat()

def plan(groups):
    if not groups or len(set(groups))!=len(groups) or any(g not in GROUPS for g in groups):
        raise ValueError("Invalid acquisition groups")
    return [{"group":g,"args":list(args)} for g in groups for args in GROUPS[g]]

def run(groups,*,runner=subprocess.run,free=shutil.disk_usage,root=DATA):
    if root!=DATA and runner is subprocess.run:
        raise ValueError("Production acquisition uses existing fixed data paths")
    entries=plan(groups)
    folder=root/"local_acquisition_batch"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True,exist_ok=False)
    report={"schema":"local-acquisition-batch-v1","started_utc":now(),
            "cutoff":CUTOFF,"research_eligible":False,"entries":[],
            "limitations":["Exit code is not series completeness or proof of publication vintage.",
                "See each source's own coverage reports and immutable receipts locally.",
                "Derivatives and OKX funding are sample periods only.",
                "Raw data and logs must not be uploaded; this summary has no market values.",
                "Macro, minute archives, OKX spot archives and other heavy work are separate."]}
    def checkpoint():
        # Immutable progress records: interruption cannot erase earlier entries.
        path=folder/("checkpoint-%03d.json"%len(report["entries"]))
        with path.open("x",encoding="utf-8") as f:
            json.dump(report,f,indent=2)
            f.write("\n")
    checkpoint()
    stopped=set()
    for i,item in enumerate(entries,1):
        group=item["group"]
        row={**item,"exit_code":None}
        if PROVIDER[group] in stopped:
            row["status"]="not_attempted_after_provider_failure"
        elif free(root).free<MIN_FREE:
            row["status"]="not_attempted_low_disk"
        else:
            log=folder/("%03d-%s.log"%(i,group))
            print("Running",group,item["args"],flush=True)
            try:
                with log.open("xb") as f:
                    proc=runner([sys.executable,"-B",str(ROOT/item["args"][0]),*item["args"][1:]],
                                cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,timeout=MAX_SECONDS,check=False)
                row.update(exit_code=proc.returncode,status="command_finished" if proc.returncode==0 else "command_failed")
            except (OSError,subprocess.TimeoutExpired) as exc:
                row.update(status="command_failed",error=type(exc).__name__)
            if row["status"]!="command_finished":
                stopped.add(PROVIDER[group])
            row["local_log"]=log.name
        report["entries"].append(row)
        checkpoint()
        print(group,row["status"],flush=True)
    report["finished_utc"]=now()
    with (folder/"summary.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print("Summary:",folder/"summary.json",flush=True)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--groups",nargs="+",choices=list(GROUPS),default=list(GROUPS))
    p.add_argument("--download",action="store_true",help="Explicitly start the fixed owner-local acquisition batch")
    a=p.parse_args()
    if not a.download:
        print(json.dumps(plan(a.groups),indent=2))
        return 0
    report=run(a.groups)
    return int(any(e["status"]!="command_finished" for e in report["entries"]))

if __name__=="__main__":
    raise SystemExit(main())
