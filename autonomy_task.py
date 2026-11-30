"""Offline verification of the final 70 OKX file days, using three pinned original batches."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from autonomy_okx_verify import okx,pair_days,sha,validate_missing
from audit_oi_raw import read

APP=Path(__file__).resolve().parent
WORK=Path("/work")
CACHE=Path("/market/autonomous_sources")
SPECS=(
    ("winter",36,["okx-trades-2026-01-07","okx-candles-2026-01-07","okx-trades-2026-01-08","okx-candles-2026-01-08","okx-trades-2026-01-09","okx-candles-2026-01-09","okx-trades-2026-01-10","okx-candles-2026-01-10","okx-trades-2026-01-11","okx-candles-2026-01-11","okx-trades-2026-01-12","okx-candles-2026-01-12","okx-trades-2026-01-13","okx-candles-2026-01-13","okx-trades-2026-01-14","okx-candles-2026-01-14","okx-trades-2026-01-15","okx-candles-2026-01-15","okx-trades-2026-01-16","okx-candles-2026-01-16","okx-trades-2026-01-17","okx-candles-2026-01-17","okx-trades-2026-01-18","okx-candles-2026-01-18","okx-trades-2026-01-19","okx-candles-2026-01-19","okx-trades-2026-01-20","okx-candles-2026-01-20","okx-trades-2026-01-21","okx-candles-2026-01-21","okx-trades-2026-01-22","okx-candles-2026-01-22","okx-trades-2026-01-23","okx-candles-2026-01-23","okx-trades-2026-01-24","okx-candles-2026-01-24","okx-trades-2026-01-25","okx-candles-2026-01-25","okx-trades-2026-01-26","okx-candles-2026-01-26","okx-trades-2026-01-27","okx-candles-2026-01-27","okx-trades-2026-01-28","okx-candles-2026-01-28","okx-trades-2026-01-29","okx-candles-2026-01-29","okx-trades-2026-01-30","okx-candles-2026-01-30","okx-trades-2026-01-31","okx-candles-2026-01-31","okx-trades-2026-02-01","okx-candles-2026-02-01","okx-trades-2026-02-02","okx-candles-2026-02-02","okx-trades-2026-02-03","okx-candles-2026-02-03"]),
    ("janfeb",31,["okx-trades-2026-01-01","okx-candles-2026-01-01","okx-trades-2026-01-02","okx-candles-2026-01-02","okx-trades-2026-01-03","okx-candles-2026-01-03"]),
    ("janfinal",3,[]),
)

def summarize(batches,days):
    combined={}
    for batch in batches:
        for k,v in batch["totals"].items():
            combined[k]=combined.get(k,0)+v
    if len(days)!=70 or len({row["day"] for row in days})!=70 or combined["okx_expected_days"]!=70:
        raise ValueError("summary scope")
    combined["original_manifest_missing_items"]=sum(len(batch["missing_from_original_manifest"]) for batch in batches)
    combined["batches_verified"]=len(batches)
    if combined["original_manifest_missing_items"]!=62 or combined["batches_verified"]!=3:
        raise ValueError("summary manifest scope")
    return combined

def test_summary():
    from datetime import date,timedelta
    batches=[dict(totals=dict(okx_expected_days=count,okx_hours=count*24,okx_matched_hours=count*24,okx_failed_days=0),missing_from_original_manifest=missing) for _,count,missing in SPECS]
    days=[dict(day=(date(2026,1,1)+timedelta(days=i)).isoformat()) for i in range(70)]
    got=summarize(batches,days)
    expected=dict(okx_expected_days=70,okx_hours=1680,okx_matched_hours=1680,okx_failed_days=0,original_manifest_missing_items=62,batches_verified=3)
    if got!=expected:
        raise AssertionError("summary self-test")
    try:
        summarize(batches,days[:-1])
    except ValueError:
        pass
    else:
        raise AssertionError("summary must reject missing day")

def run():
    prepared=[]
    all_labels=[]
    for name,count,missing in SPECS:
        plan=APP/("autonomy_okx_"+name+"_plan.json")
        receipt=APP/("autonomy_okx_"+name+"_receipts.json")
        body=read(plan,262144)
        doc=json.loads(body)
        pin=json.loads(read(receipt,262144))
        if sha(body)!=pin["manifest_sha256"]:
            raise ValueError("manifest digest")
        labels=pair_days(doc["items"],pin["items"])
        validate_missing({i["id"] for i in doc["items"]},
                         {i["id"] for i in pin["items"]},missing)
        if len(labels)!=count:
            raise ValueError("unexpected pair count")
        all_labels.extend(labels)
        prepared.append((name,plan,receipt,missing))
    from datetime import date,timedelta
    expected=[(date(2026,1,1)+timedelta(days=i)).isoformat() for i in range(70)]
    if sorted(all_labels)!=expected:
        raise ValueError("combined file-day scope")
    days=[]
    batches=[]
    for name,plan,receipt,missing in prepared:
        totals,rows=okx(CACHE,WORK,plan,receipt,expected_missing=missing)
        days.extend(rows)
        batches.append(dict(name=name,totals=totals,missing_from_original_manifest=missing))
    combined=summarize(batches,days)
    with (WORK/"okx_batch_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(totals=combined,days=days,batches=batches,
                       research_eligible=False,sign_verified=False,pit_verified=False),
                  f,indent=2,allow_nan=False)
    return dict(version="lab-work-v1",status="ok",metrics=combined,research_eligible=False)

if __name__=="__main__":
    import io
    import unittest
    suite=unittest.TestLoader().discover(str(APP/"tests"),pattern="test_autonomy_okx_verify*.py")
    t=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    if t.wasSuccessful():
        test_summary()
        report=run()
        report["metrics"].update(tests_run=t.testsRun+1,test_failures=0,test_errors=0)
    else:
        report=dict(version="lab-work-v1",status="error",
                    metrics=dict(tests_run=t.testsRun,test_failures=len(t.failures),test_errors=len(t.errors)),
                    research_eligible=False)
    print("BTC_LAB_REPORT "+json.dumps(report,allow_nan=False),flush=True)
