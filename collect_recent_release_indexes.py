"""Collect recent BEA metadata and optionally import owner-saved BLS indexes."""
import argparse
from datetime import date,datetime,timezone
import json
from pathlib import Path

from acquisition_dates import DEVELOPMENT_END,last_completed_utc_date
from collect_recent_macro import ROOT
import collect_bea_release_index as bea
import collect_bls_release_index as bls
from spot_hourly_archive import write_once,json_bytes

def run(root,through,index_dir=None):
    if not DEVELOPMENT_END<through<=last_completed_utc_date():
        raise ValueError("Explicit recent completed cutoff required")
    report={"schema":"btc-lab/recent-release-indexes-v1","through":through.isoformat(),
            "research_eligible":False,"families":{},
            "limitations":["Archive indexes only, not numerical economic releases.",
                           "Separate storage is not physical access control."]}
    for kind in ("pce","gdp"):
        try:
            entry=bea.run(root/"bea",kind,through=through)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            entry={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:200]}
        report["families"][kind]=entry
        print(kind,json.dumps(entry),flush=True)
    if index_dir is None:
        report["bls"]={"status":"deferred","reason":"Direct source returned HTTP 403; no retry. Owner-saved indexes not supplied."}
    else:
        report["bls"]=bls.run(root/"bls",offline_dir=index_dir,through=through)
    print("bls",json.dumps(report["bls"]),flush=True)
    write_once(root/("release-index-report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json"),json_bytes(report))
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--through",type=date.fromisoformat,default=last_completed_utc_date())
    p.add_argument("--index-dir",type=Path,help="Optional directory with manually saved cpi.htm and empsit.htm")
    a=p.parse_args()
    r=run(a.root,a.through,a.index_dir)
    return int(any(v["status"]!="read" for v in r["families"].values()) or
               (a.index_dir is not None and any(v["status"]!="read" for v in r["bls"]["families"].values())))

if __name__=="__main__":
    raise SystemExit(main())
