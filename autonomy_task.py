"""Diagnose only the 182 unresolved early OKX days; retain strict quality gates."""
import json
import sys
import time
from collections import Counter
from datetime import date,timedelta
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from spot_hourly_archive import reconcile,candle_url,url_for,unpack
from spot_archive_probe import inspect_csv
from autonomy_okx_verify import ERRORS
from collect_explore21 import unique_object

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
PRIOR=Path("/prior/autonomy-okx-bulk-pre2024-verify-001")
WORK=Path("/work")
STEM="autonomy_okx_bulk_pre2024"
DIGEST="79c61a301e340d8a30a2c81b75cd90386cce71e3744c1a0c68e0274af5306883"
OFFSET=0
FIRST=date(2022,1,31)
REASONS=("schema","invalid_rows","duplicate_ids","outside_day","hour_coverage","id_gaps","backwards_time","empty")

def load(path,cap=1048576):
    return json.loads(read(path,cap),object_pairs_hook=unique_object)

def reasons(a):
    if a["status"]=="unrecognized_schema":
        return ["schema"]
    r=[]
    for name,key in (("invalid_rows","invalid_rows"),("duplicate_ids","duplicate_ids"),
                     ("outside_day","outside_expected_day"),("id_gaps","id_range_missing"),
                     ("backwards_time","backwards_timestamp_rows")):
        if a[key]:r.append(name)
    if a["hours_with_trades"]!=24:r.append("hour_coverage")
    if not a["rows"]:r.append("empty")
    return r

def self_test():
    a=dict(status="format_pass",invalid_rows=0,duplicate_ids=0,outside_expected_day=0,
           id_range_missing=0,backwards_timestamp_rows=1,hours_with_trades=24,rows=24)
    assert reasons(a)==["backwards_time"]
    a["id_range_missing"]=1
    assert reasons(a)==["id_gaps","backwards_time"]
    assert reasons(dict(status="unrecognized_schema"))==["schema"]

def run():
    self_test()
    raw=read(APP/(STEM+"_plan.json"),1048576)
    p=json.loads(raw,object_pairs_hook=unique_object)
    pin=load(APP/(STEM+"_receipts.json"))
    if sha(raw)!=DIGEST or pin["manifest_sha256"]!=DIGEST:
        raise ValueError("pinned manifest")
    entries={x["id"]:x for x in p["items"]}
    pins={x["id"]:x for x in pin["items"]}
    if len(entries)!=1400 or len(pins)!=1400 or entries.keys()!=pins.keys():
        raise ValueError("receipt scope")
    audit=load(PRIOR/"okx_pre2024_batch_audit.json",2097152)
    if audit.get("research_eligible") is not False or audit["metrics"]["okx_matched_days"]!=518:
        raise ValueError("prior audit")
    days=audit["days"]
    expected=[(FIRST+timedelta(days=i)).isoformat() for i in range(700)]
    if [x["day"] for x in days]!=expected:
        raise ValueError("prior scope")
    counts=Counter(x["status"] for x in days)
    if counts!=Counter(matched=518,mismatch=20,unavailable=162):
        raise ValueError("prior result counts")
    todo=[x for x in days if x["status"]!="matched"]
    if not 0<=OFFSET<len(todo):
        raise ValueError("offset")
    metrics=Counter(dict.fromkeys(["strict_failed_diagnosed","candle_mismatch_diagnosed","diagnostic_errors",
        "order_only","id_gap_only","order_and_id_gap_only","other_integrity","strict_screen_now_passes",
        "candle_missing_hours","candle_bad_volume_hours","candle_full_coverage_days",
        "candle_mismatch_days_reproduced"]+["reason_"+x for x in REASONS],0))
    details=[]
    deadline=time.monotonic()+24*60
    for old in todo[OFFSET:]:
        if time.monotonic()>=deadline:break
        d=old["day"]
        row=dict(day=d,prior_status=old["status"])
        try:
            t,c="okx-trades-"+d,"okx-candles-"+d
            if entries[t]["url"]!=url_for("okx",d):
                raise ValueError("source URL")
            if old["status"]=="unavailable":
                body=resource(CACHE,entries[t],pins[t])
                a=inspect_csv("okx",d,unpack("okx",body),row_limit=5_000_000)
                rs=reasons(a)
                row.update(reasons=rs,trade_audit=a,prior_error_type=old.get("error_type"))
                metrics["strict_failed_diagnosed"]+=1
                for k in rs:metrics["reason_"+k]+=1
                key={frozenset(("backwards_time",)):"order_only",
                     frozenset(("id_gaps",)):"id_gap_only",
                     frozenset(("backwards_time","id_gaps")):"order_and_id_gap_only",
                     frozenset():"strict_screen_now_passes"}.get(frozenset(rs),"other_integrity")
                metrics[key]+=1
            else:
                prod=load(PRIOR/("okx-"+d+"-hourly.json"))
                if prod.get("research_eligible") is not False or prod["archive_sha256"]!=pins[t]["sha256"] or prod["candle_sha256"]!=pins[c]["sha256"]:
                    raise ValueError("prior product")
                rows=prod["rows"]
                if entries[c]["url"]!=candle_url("okx",rows):
                    raise ValueError("candle URL")
                q=reconcile("okx",rows,resource(CACHE,entries[c],pins[c]))
                if q!=prod["reconciliation"] or q["status"]!="mismatch" or q["matched"]!=old["matched"]:
                    raise ValueError("prior reconciliation")
                metrics["candle_mismatch_diagnosed"]+=1
                metrics["candle_mismatch_days_reproduced"]+=1
                metrics["candle_missing_hours"]+=24-q["covered"]
                metrics["candle_bad_volume_hours"]+=q["covered"]-q["matched"]
                metrics["candle_full_coverage_days"]+=int(q["covered"]==24)
                row["reconciliation"]=q
        except ERRORS as exc:
            row["diagnostic_error_type"]=type(exc).__name__
            metrics["diagnostic_errors"]+=1
        details.append(row)
    if not details:raise ValueError("no diagnostic progress")
    n=OFFSET+len(details)
    metrics.update(self_test_pass=True,prior_offset=OFFSET,next_offset=n,attempted_days=len(details),
                   remaining_days=182-n,original_unresolved_days=182)
    if metrics["strict_failed_diagnosed"]+metrics["candle_mismatch_diagnosed"]+metrics["diagnostic_errors"]!=len(details):
        raise ValueError("accounting")
    with (WORK/"okx_pre2024_diagnosis.json").open("x",encoding="utf-8") as f:
        json.dump(dict(metrics=dict(metrics),days=details,research_eligible=False,
                       limitations=["Reasons may overlap; no data repair, no trade sign or PIT proof."]),f,indent=2,allow_nan=False)
    return dict(metrics)

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),
                                             research_eligible=False),allow_nan=False),flush=True)
