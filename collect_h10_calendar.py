"""Bounded H10 calendar acquisition; keep release vintages and regimes distinct."""
import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path

from acquisition_dates import year_end
from collect_h41_calendar import dates_from_index, checked_year
from collect_board_policy_dollar import ROOT, H10, POLICY, parse_policy, parse_h10, h10_url, acquire
from collect_treasury import fetch
from spot_hourly_archive import write_once, json_bytes

INDEX=H10+"releaseDates.json"


def run(root, year, getter=fetch, index_only=False, *, through=None):
    year_end(year,through)
    raw=getter(INDEX)
    dates=checked_year(dates_from_index(raw,through),year,through)
    digest=hashlib.sha256(raw).hexdigest()
    write_once(root/"indexes"/(digest+".json"),raw)
    report={"schema":"btc-lab/h10-calendar-v1","year":year,"listed":len(dates),
            "dates":[d.isoformat() for d in dates],"index_sha256":digest,"index_url":INDEX,
            "index_only":index_only,"read":0,"errors":{},"series":{},
            "unusual_gaps":[{"from":a.isoformat(),"to":b.isoformat(),"days":(b-a).days}
                            for a,b in zip(dates,dates[1:]) if not 4<=(b-a).days<=10]}
    seen=defaultdict(dict)
    revised=defaultdict(set)
    if not index_only:
        for d in dates:
            day=d.isoformat()
            try:
                product=acquire(root,"h10/"+day+".json",h10_url(day,through),
                                lambda raw:parse_h10(raw,day,through),getter)
                for series, rows in product["series"].items():
                    key=series+"/"+product["regime"]
                    for ts,value in rows.items():
                        if ts in seen[key] and seen[key][ts]!=value:
                            revised[key].add(ts)
                        seen[key][ts]=value
                report["read"]+=1
            except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
                report["errors"][day]={"type":type(exc).__name__,"detail":str(exc)[:200]}
    report["series"]={k:{"dates":len(v),"numeric":sum(x is not None for x in v.values()),
                         "first":min(v),"last":max(v),"revised_observation_dates":len(revised[k])}
                      for k,v in sorted(seen.items())}
    report["limitations"]=["Counts of latest observed values per regime; individual release vintages retained separately.",
                           "No interpolation or splicing; exact historical availability and corrections unverified.",
                           "Release year and observation year differ around New Year."]
    print(json.dumps(report),flush=True)
    path=root/("calendar-report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    write_once(path,json_bytes(report))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--year",type=int,default=2023)
    p.add_argument("--index-only",action="store_true")
    p.add_argument("--policy",action="store_true")
    args=p.parse_args()
    if args.policy:
        product=acquire(args.root,"policy.json",POLICY,parse_policy)
        print("Policy target bounds:",len(product["rows"]),"days")
    return int(bool(run(args.root,args.year,index_only=args.index_only)["errors"]))

if __name__=="__main__":
    raise SystemExit(main())
