"""Verify 40 already retained OKX file days together, using original partial manifests."""
import json
import sys
from datetime import date,timedelta
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_okx_verify import okx,pair_days,validate_missing,sha

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
SPECS=(("autonomy_okx_2025_q4",date(2025,12,31),31),
       ("autonomy_okx_2025_q4_second",date(2025,11,30),9))
FIELDS=("okx_expected_days","okx_receipt_pairs_verified","okx_aggregated_days","okx_matched_days",
        "okx_hours","okx_matched_hours","okx_trades","okx_failed_days")

def scope(start,count):
    if not 1<=count<=64:raise ValueError("scope")
    return [p+(start-timedelta(days=i)).isoformat()
            for i in range(count) for p in ("okx-trades-","okx-candles-")]

def verify_plan(stem,start,count):
    plan=APP/(stem+"_plan.json")
    receipt=APP/(stem+"_receipts.json")
    raw=read(plan,262144)
    p=json.loads(raw)
    r=json.loads(read(receipt,262144))
    if sha(raw)!=r["manifest_sha256"]:raise ValueError("manifest hash")
    full=scope(start,64)
    stored=scope(start,count)
    if [x["id"] for x in p["items"]]!=full or [x["id"] for x in r["items"]]!=stored:
        raise ValueError("exact original partial scope")
    labels=pair_days(p["items"],r["items"])
    missing=full[len(stored):]
    validate_missing(full,stored,missing)
    if len(labels)!=count:raise ValueError("pair count")
    return plan,receipt,missing,labels

def self_test():
    ids=scope(date(2025,12,31),31)
    assert len(ids)==62 and ids[-1]=="okx-candles-2025-12-01"
    ids=scope(date(2025,11,30),9)
    assert len(ids)==18 and ids[-1]=="okx-candles-2025-11-22"
    assert not set(ids)&set(scope(date(2025,12,31),31))
    assert len(scope(date(2025,11,30),64))==128

def run():
    self_test()
    totals=Counter(dict.fromkeys(FIELDS,0))
    days=[]
    manifests=[]
    seen=set()
    for stem,start,count in SPECS:
        plan,receipt,missing,labels=verify_plan(stem,start,count)
        if seen.intersection(labels):raise ValueError("overlapping acquired dates")
        seen.update(labels)
        q,rows=okx(CACHE,WORK,plan,receipt,expected_missing=missing)
        if q["okx_expected_days"]!=count or sorted(x["day"] for x in rows)!=labels:
            raise ValueError("verifier scope")
        totals.update(q)
        days.extend(rows)
        manifests.append(dict(stem=stem,stored_days=count,missing_items=missing,
                              manifest_sha256=sha(read(plan,262144))))
    expected=[(date(2025,11,22)+timedelta(days=i)).isoformat() for i in range(40)]
    if sorted(seen)!=expected or len(days)!=40 or totals["okx_expected_days"]!=40:
        raise ValueError("combined scope")
    metrics=dict(totals,self_test_pass=True,batches_verified=2,expected_hours=960,
                 original_manifest_missing_items=sum(len(x["missing_items"]) for x in manifests))
    for row in days:
        if row["status"]!="matched":
            metrics["unresolved_d"+row["day"].replace("-","")]=True
    with (WORK/"okx_batch_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(totals=metrics,days=sorted(days,key=lambda x:x["day"]),manifests=manifests,
                       research_eligible=False,sign_verified=False,pit_verified=False),f,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
