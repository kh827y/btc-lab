"""Reprocess only two verified large OKX archives with bounded per-call capacity."""
import json
import sys
from datetime import date,timedelta,datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_okx_verify import pair_days,sha,resource,url_for,candle_url,CUTOFF,ERRORS
from spot_archive_probe import inspect_csv,unpack
from spot_hourly_archive import aggregate,reconcile

APP=Path(__file__).resolve().parent
PRIOR=Path("/prior/autonomy-okx-winter-verify-001")
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
EXPECTED=[(date(2026,1,1)+timedelta(days=i)).isoformat() for i in range(70)]
PINS=("winter","janfeb","janfinal")
LARGE_DAYS=["2026-01-14","2026-02-06"]
ROW_LIMIT=5_000_000
COUNTS=("invalid_rows","duplicate_ids","outside_expected_day","hours_with_trades","id_range_missing","backwards_timestamp_rows","rows")
ERROR_CODES={"Row cap exceeded":1,"Declared uncompressed cap exceeded":2,"Uncompressed cap exceeded":2,"Expected one CSV member":3,"Duplicate column":4,"Wrong candle response":5,"Duplicate candle":6,"Unconfirmed candle":7,"Invalid candle volume":8,"Aggregation accounting mismatch":9}

def select(doc):
    if any(doc.get(k) is not False for k in ("research_eligible","sign_verified","pit_verified")):
        raise ValueError("prior flags")
    days=doc["days"]
    if len(days)!=70 or sorted(row["day"] for row in days)!=EXPECTED:
        raise ValueError("prior scope")
    failed=[row for row in days if row["status"]=="unavailable"]
    if len(failed)!=2 or sum(row["status"]=="matched" for row in days)!=68:
        raise ValueError("prior status counts")
    for key,value in {"okx_expected_days":70,"okx_receipt_pairs_verified":70,"okx_aggregated_days":68,"okx_matched_days":68,"okx_hours":1632,"okx_matched_hours":1632,"okx_failed_days":2}.items():
        if doc["totals"][key]!=value:
            raise ValueError("prior totals")
    labels=sorted(row["day"] for row in failed)
    if labels!=LARGE_DAYS:
        raise ValueError("unexpected failure dates")
    return labels

def diagnose(label,entries,pins):
    result=dict(day=label,stage=1,error_code=0,strict_pass=False,volume_matched=False)
    try:
        t,c="okx-trades-"+label,"okx-candles-"+label
        if entries[t]["url"]!=url_for("okx",label,through=CUTOFF):
            raise ValueError("archive source")
        raw=resource(CACHE,entries[t],pins[t])
        candles=resource(CACHE,entries[c],pins[c])
        result["stage"]=2
        data=unpack("okx",raw)
        result["stage"]=3
        audit=inspect_csv("okx",label,data,row_limit=ROW_LIMIT)
        result.update({k:audit.get(k) for k in COUNTS})
        if audit["status"]!="format_pass" or audit["id_range_missing"]!=0 or audit["backwards_timestamp_rows"]!=0:
            result["error_code"]=10 if audit["status"]=="unrecognized_schema" else 11
            return result
        result["stage"]=4
        a,rows=aggregate("okx",label,data,row_limit=ROW_LIMIT)
        result["strict_pass"]=True
        result["stage"]=5
        if entries[c]["url"]!=candle_url("okx",rows):
            raise ValueError("candle source")
        check=reconcile("okx",rows,candles)
        result["matched_hours"]=check["matched"]
        result["volume_matched"]=check["status"]=="matched"
        if result["volume_matched"]:
            product=dict(day=label,venue="okx",market="spot",symbol="BTC-USDT",archive_sha256=pins[t]["sha256"],candle_sha256=pins[c]["sha256"],audit=a,reconciliation=check,rows=rows,research_eligible=False,sign_verified=False,pit_verified=False)
            with (WORK/("okx-"+label+"-hourly.json")).open("x",encoding="utf-8") as out:
                json.dump(product,out,allow_nan=False)
            result["stage"]=6
    except ERRORS as exc:
        result["error_code"]=ERROR_CODES.get(str(exc),99)
        result["error_type"]=type(exc).__name__
    return result

def run():
    doc=json.loads(read(PRIOR/"okx_batch_audit.json",2*1024*1024))
    labels=select(doc)
    lookup={}
    for name in PINS:
        raw=read(APP/("autonomy_okx_"+name+"_plan.json"),262144)
        pin=json.loads(read(APP/("autonomy_okx_"+name+"_receipts.json"),262144))
        plan=json.loads(raw)
        if sha(raw)!=pin["manifest_sha256"]:
            raise ValueError("manifest hash")
        entries={x["id"]:x for x in plan["items"]}
        pins={x["id"]:x for x in pin["items"]}
        for label in pair_days(plan["items"],pin["items"]):
            if label in lookup:
                raise ValueError("duplicate day")
            lookup[label]=(entries,pins)
    if sorted(lookup)!=EXPECTED:
        raise ValueError("manifest scope")
    rows=[diagnose(label,*lookup[label]) for label in labels]
    with (WORK/"okx_large_day_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(days=rows,research_eligible=False,sign_verified=False,pit_verified=False),out,indent=2,allow_nan=False)
    metrics=dict(row_limit=ROW_LIMIT,failed_days_inspected=len(rows),recovered_days=sum(r["stage"]==6 and r["volume_matched"] for r in rows))
    for i,row in enumerate(rows,1):
        prefix="day"+str(i)+"_"
        metrics[prefix+"date"]=int(row["day"].replace("-",""))
        for key in ("stage","error_code","strict_pass","volume_matched","matched_hours",*COUNTS):
            metrics[prefix+key]=row.get(key)
    return metrics

def self_test():
    from unittest.mock import patch
    from spot_archive_probe import MAX_ROWS,MAX_EXPLICIT_ROWS
    if MAX_ROWS!=2_000_000 or MAX_EXPLICIT_ROWS!=ROW_LIMIT:
        raise AssertionError("capacity scope")
    label=LARGE_DAYS[0]
    start=int(datetime.fromisoformat(label+"T00:00:00+08:00").timestamp())*1000
    header="instrument_name,trade_id,side,price,size,created_time\n"
    lines=[f"BTC-USDT,{i+1},buy,100,2,{start+i*3600000}\n" for i in range(24)]
    body=(header+"".join(lines)).encode()
    with patch("spot_archive_probe.MAX_ROWS",23):
        try:
            aggregate("okx",label,body)
        except ValueError as exc:
            if str(exc)!="Row cap exceeded":
                raise
        else:
            raise AssertionError("default limit not enforced")
        a,rows=aggregate("okx",label,body,row_limit=24)
        if a["rows"]!=24 or len(rows)!=24:
            raise AssertionError("explicit capacity")
        for broken in ((header+"".join(lines[:-1]+[lines[-2]])).encode(),
                       (header+"".join(lines).replace("BTC-USDT,24,","BTC-USDT,25,")).encode()):
            try:
                aggregate("okx",label,broken,row_limit=24)
            except ValueError:
                pass
            else:
                raise AssertionError("strict duplicate/gap screen")
    for limit in (0,ROW_LIMIT+1,True):
        try:
            inspect_csv("okx",label,body,row_limit=limit)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid capacity")

if __name__=="__main__":
    import io,unittest
    suite=unittest.TestSuite()
    for pattern in ("test_spot_hourly_archive.py","test_spot_archive_probe.py","test_autonomy_okx_verify*.py"):
        suite.addTests(unittest.TestLoader().discover(str(APP/"tests"),pattern=pattern))
    t=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    if not t.wasSuccessful():
        print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="error",metrics=dict(tests_run=t.testsRun,test_failures=len(t.failures),test_errors=len(t.errors)),research_eligible=False)),flush=True)
        sys.exit(0)
    self_test()
    metrics=run()
    metrics.update(tests_run=t.testsRun+1,test_failures=0,test_errors=0)
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=metrics,research_eligible=False),allow_nan=False),flush=True)
