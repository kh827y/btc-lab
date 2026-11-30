"""Bounded, resumable offline processing of the acquired 730 OKX file days."""
import json
import sys
import time
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_okx_verify import okx,pair_days,validate_missing,sha

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
# Counts of already attempted days, as verified by the previous immutable report.
OFFSETS=(31,9,493)
SPECS=(
    ("autonomy_okx_2025_q4",date(2025,12,31),64,31),
    ("autonomy_okx_2025_q4_second",date(2025,11,30),64,9),
    ("autonomy_okx_bulk_2024_2025",date(2025,11,20),690,690),
)
METRICS=("okx_expected_days","okx_receipt_pairs_verified","okx_aggregated_days",
         "okx_matched_days","okx_hours","okx_matched_hours","okx_trades","okx_failed_days")
BULK_DIGEST="94d3f19296101f0cf198c01a26272a7162d9dfd79ba8a3f2de90bb0226ba915d"

def ids(end,count):
    return [p+(end-timedelta(days=i)).isoformat()
            for i in range(count) for p in ("okx-trades-","okx-candles-")]

def scope(stem,end,planned,stored):
    plan=APP/(stem+"_plan.json")
    receipt=APP/(stem+"_receipts.json")
    raw=read(plan,1024*1024)
    p=json.loads(raw)
    r=json.loads(read(receipt,1024*1024))
    if sha(raw)!=r["manifest_sha256"]:
        raise ValueError("manifest hash")
    if planned==690 and sha(raw)!=BULK_DIGEST:
        raise ValueError("bulk digest")
    full=ids(end,planned)
    retained=ids(end,stored)
    if [x["id"] for x in p["items"]]!=full or [x["id"] for x in r["items"]]!=retained:
        raise ValueError("original scope")
    labels=pair_days(p["items"],r["items"],max_items=2*planned)
    missing=full[len(retained):]
    validate_missing(full,retained,missing)
    if len(labels)!=stored:
        raise ValueError("pair count")
    return plan,receipt,missing,labels

def self_test():
    assert len(ids(date(2025,11,20),690))==1380
    assert ids(date(2025,11,20),690)[-1]=="okx-candles-2024-01-01"
    assert ids(date(2025,12,31),31)[-1]=="okx-candles-2025-12-01"
    assert ids(date(2025,11,30),9)[-1]=="okx-candles-2025-11-22"
    assert len(OFFSETS)==3
    assert all(type(o) is int and 0<=o<=s[3] for o,s in zip(OFFSETS,SPECS))

def run():
    self_test()
    scopes=[scope(*s) for s in SPECS]
    labels=[day for _,_,_,group in scopes for day in group]
    expected=[(date(2024,1,1)+timedelta(days=i)).isoformat() for i in range(731)]
    expected.remove("2025-11-21")
    if sorted(labels)!=expected:
        raise ValueError("combined date coverage")
    deadline=time.monotonic()+24*60
    totals=Counter(dict.fromkeys(METRICS,0))
    days=[]
    offsets=list(OFFSETS)
    for i,(plan,receipt,missing,group) in enumerate(scopes):
        remaining=group[offsets[i]:]
        if not remaining or time.monotonic()>=deadline:
            continue
        q,rows=okx(CACHE,WORK,plan,receipt,expected_missing=missing,
                   max_items=2*SPECS[i][2],selected_labels=remaining,
                   deadline=deadline,row_limit=5_000_000)
        if [x["day"] for x in rows]!=remaining[:len(rows)]:
            raise ValueError("processed scope")
        q["okx_expected_days"]=len(rows)
        totals.update(q)
        offsets[i]+=len(rows)
        days.extend(rows)
    if not days:
        raise ValueError("no days processed")
    report=dict(totals)
    report.update(self_test_pass=True,attempted_days=len(days),total_attempted=sum(offsets),
                  total_retained_days=730,remaining_days=730-sum(offsets),
                  first_day=int(min(x["day"] for x in days).replace("-","")),
                  last_day=int(max(x["day"] for x in days).replace("-","")),
                  next_offset_dec=offsets[0],next_offset_nov=offsets[1],next_offset_bulk=offsets[2],
                  unmatched_days=len(days)-totals["okx_matched_days"])
    unresolved=[x for x in days if x["status"]!="matched"]
    for row in unresolved[:100]:
        report["unresolved_d"+row["day"].replace("-","")]=True
    report["unresolved_flags_truncated"]=len(unresolved)>100
    with (WORK/"okx_bulk_batch_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(metrics=report,prior_offsets=OFFSETS,next_offsets=offsets,days=days,
                       research_eligible=False,sign_verified=False,pit_verified=False),f,indent=2,allow_nan=False)
    return report

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),
                                             research_eligible=False),allow_nan=False),flush=True)
