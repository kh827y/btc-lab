"""Time-bounded offline processing of the 700 acquired early OKX file days."""
import json
import sys
import time
from datetime import date,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_okx_verify import okx,pair_days,sha
APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
FIRST=date(2022,1,31)
LAST=date(2023,12,31)
COUNT=700
OFFSET=0
STEM="autonomy_okx_bulk_pre2024"
DIGEST="79c61a301e340d8a30a2c81b75cd90386cce71e3744c1a0c68e0274af5306883"

def scope():
    plan=APP/(STEM+"_plan.json")
    receipts=APP/(STEM+"_receipts.json")
    raw=read(plan,1048576)
    p=json.loads(raw)
    r=json.loads(read(receipts,1048576))
    if sha(raw)!=DIGEST or r["manifest_sha256"]!=DIGEST:
        raise ValueError("original manifest digest")
    labels=[(LAST-timedelta(days=i)).isoformat() for i in range(COUNT)]
    ids=[prefix+d for d in labels for prefix in ("okx-trades-","okx-candles-")]
    if [x["id"] for x in p["items"]]!=ids or [x["id"] for x in r["items"]]!=ids:
        raise ValueError("original manifest scope")
    actual=pair_days(p["items"],r["items"],max_items=1400,first_day=FIRST)
    if actual!=sorted(labels) or actual[0]!=FIRST.isoformat():
        raise ValueError("day scope")
    return plan,receipts,actual

def self_test():
    assert (LAST-FIRST).days+1==COUNT and 0<=OFFSET<COUNT
    ids=[{"id":"okx-trades-2022-01-31"},{"id":"okx-candles-2022-01-31"}]
    assert pair_days(ids,ids,first_day=FIRST)==[FIRST.isoformat()]
    try:
        pair_days(ids,ids)
    except ValueError:
        pass
    else:
        raise AssertionError("default recent-only guard weakened")

def run():
    self_test()
    plan,receipts,labels=scope()
    remaining=labels[OFFSET:]
    q,days=okx(CACHE,WORK,plan,receipts,max_items=1400,selected_labels=remaining,
               deadline=time.monotonic()+24*60,row_limit=5_000_000,first_day=FIRST)
    if not days or [x["day"] for x in days]!=remaining[:len(days)]:
        raise ValueError("processed scope")
    q["okx_expected_days"]=len(days)
    end=OFFSET+len(days)
    unresolved=[x for x in days if x["status"]!="matched"]
    q.update(self_test_pass=True,prior_offset=OFFSET,next_offset=end,attempted_days=len(days),
             total_attempted=end,total_retained_days=COUNT,remaining_days=COUNT-end,
             first_day=int(days[0]["day"].replace("-","")),last_day=int(days[-1]["day"].replace("-","")),
             unmatched_days=len(unresolved),unresolved_flags_truncated=len(unresolved)>100)
    for row in unresolved[:100]:
        q["unresolved_d"+row["day"].replace("-","")]=True
    with (WORK/"okx_pre2024_batch_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(metrics=q,days=days,research_eligible=False,sign_verified=False,pit_verified=False),
                  f,indent=2,allow_nan=False)
    return q

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),
                                             research_eligible=False),allow_nan=False),flush=True)
