"""Group two bounded partial acquisitions for offline verification."""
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
    ("mayjun",56,["okx-trades-2026-05-05","okx-candles-2026-05-05","okx-trades-2026-05-04","okx-candles-2026-05-04","okx-trades-2026-05-03","okx-candles-2026-05-03","okx-trades-2026-05-02","okx-candles-2026-05-02","okx-trades-2026-05-01","okx-candles-2026-05-01"]),
    ("spring",55,["okx-trades-2026-03-11","okx-candles-2026-03-11","okx-trades-2026-03-10","okx-candles-2026-03-10","okx-trades-2026-03-09","okx-candles-2026-03-09","okx-trades-2026-03-08","okx-candles-2026-03-08","okx-trades-2026-03-07","okx-candles-2026-03-07","okx-trades-2026-03-06","okx-candles-2026-03-06","okx-trades-2026-03-05","okx-candles-2026-03-05","okx-trades-2026-03-04","okx-candles-2026-03-04","okx-trades-2026-03-03","okx-candles-2026-03-03"]),
)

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
    expected=[(date(2026,3,12)+timedelta(days=i)).isoformat() for i in range(111)]
    if sorted(all_labels)!=expected:
        raise ValueError("combined file-day scope")
    combined={}
    days=[]
    batches=[]
    for name,plan,receipt,missing in prepared:
        totals,rows=okx(CACHE,WORK,plan,receipt,expected_missing=missing)
        for k,v in totals.items():
            combined[k]=combined.get(k,0)+v
        days.extend(rows)
        batches.append(dict(name=name,totals=totals,missing_from_original_manifest=missing))
    with (WORK/"okx_batch_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(totals=combined,days=days,batches=batches,
                       research_eligible=False,sign_verified=False,pit_verified=False),
                  f,indent=2,allow_nan=False)
    combined["original_manifest_missing_items"]=sum(len(x[2]) for x in SPECS)
    combined["batches_verified"]=len(batches)
    return dict(version="lab-work-v1",status="ok",metrics=combined,research_eligible=False)

if __name__=="__main__":
    import io
    import unittest
    suite=unittest.TestLoader().discover(str(APP/"tests"),pattern="test_autonomy_okx_verify*.py")
    t=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    if t.wasSuccessful():
        report=run()
        report["metrics"].update(tests_run=t.testsRun,test_failures=0,test_errors=0)
    else:
        report=dict(version="lab-work-v1",status="error",
                    metrics=dict(tests_run=t.testsRun,test_failures=len(t.failures),test_errors=len(t.errors)),
                    research_eligible=False)
    print("BTC_LAB_REPORT "+json.dumps(report,allow_nan=False),flush=True)
