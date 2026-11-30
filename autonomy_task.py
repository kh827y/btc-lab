"""Offline candidate reconstruction from actual timestamps and adjacent pinned archives."""
import csv
import io
import json
import sys
import time
from collections import Counter
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from spot_hourly_archive import aggregate,reconcile,candle_url,url_for,unpack
from autonomy_okx_verify import ERRORS
from collect_explore21 import unique_object

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
PRIOR=Path("/prior/autonomy-okx-pre2024-verify-001")
DIAG=Path("/prior/autonomy-okx-pre2024-diagnose-001")
WORK=Path("/work")
STEM="autonomy_okx_bulk_pre2024"
DIGEST="79c61a301e340d8a30a2c81b75cd90386cce71e3744c1a0c68e0274af5306883"
FIRST=date(2022,1,31)
LAST=date(2023,12,31)
OFFSET=0
LIMIT=2_000_000
HEADER=("trade_id","created_time","price","size","side","instrument_name")
class Reject(ValueError):
    pass

def load(path,cap=2097152):
    return json.loads(read(path,cap),object_pairs_hook=unique_object)

def start(d):
    return int(datetime.combine(d,datetime.min.time(),tzinfo=timezone(timedelta(hours=8))).timestamp())*1000

def collect(data,lo,hi,selected,outside):
    reader=csv.reader(io.TextIOWrapper(io.BytesIO(data),encoding="utf-8-sig",newline=""))
    fields=[s.split("/")[0].strip().lower() for s in next(reader)]
    required=HEADER[:-1]
    if len(set(fields))!=len(fields) or not set(required)<=set(fields):
        raise Reject("schema")
    idx=[fields.index(x) for x in required]
    ii=fields.index("instrument_name") if "instrument_name" in fields else None
    dups=0
    for n,row in enumerate(reader,1):
        if n>5_000_000 or len(row)!=len(fields) or (ii is not None and row[ii]!="BTC-USDT"):
            raise Reject("invalid_source")
        ident,ts,price,size,side=(row[i] for i in idx)
        ident,ts=int(ident),int(ts)
        if ident<0:raise Reject("invalid_source")
        if lo<=ts<hi:
            side=side.lower()
            p,q=Decimal(price),Decimal(size)
            if side not in ("buy","sell") or not p.is_finite() or not q.is_finite() or min(p,q)<=0:
                raise Reject("invalid_source")
            # Conservative equality: no averaging, no conflicting revisions.
            value=(ts,price,size,side)
            if ident in selected:
                if selected[ident]!=value:raise Reject("conflicting_id")
                dups+=1
            else:
                selected[ident]=value
                if len(selected)>LIMIT:raise Reject("capacity")
        else:
            outside.add(ident)
            if len(outside)>3*LIMIT:raise Reject("capacity")
    return dups

def canonical(selected,outside):
    if not selected:raise Reject("empty")
    if selected.keys() & outside:raise Reject("cross_day_id_conflict")
    if max(selected)-min(selected)+1!=len(selected):raise Reject("id_gap")
    f=io.StringIO(newline="")
    writer=csv.writer(f)
    writer.writerow(HEADER)
    for ident,(ts,price,size,side) in sorted(selected.items(),key=lambda x:(x[1][0],x[0])):
        writer.writerow((ident,ts,price,size,side,"BTC-USDT"))
    return f.getvalue().encode("utf-8")

def self_test():
    h="trade_id,created_time,price,size,side,instrument_name\n"
    a={}
    b=set()
    assert collect((h+"1,10,2,3,buy,BTC-USDT\n2,20,2,3,sell,BTC-USDT\n").encode(),0,20,a,b)==0
    assert collect((h+"1,10,2,3,buy,BTC-USDT\n").encode(),0,20,a,b)==1
    assert b=={2} and len(a)==1 and b"1,10,2,3,buy" in canonical(a,b)
    try:collect((h+"1,10,2,4,buy,BTC-USDT\n").encode(),0,20,a,b)
    except Reject as e:assert str(e)=="conflicting_id"
    else:raise AssertionError("conflict accepted")
    try:canonical({1:(10,"2","3","buy"),3:(11,"2","3","sell")},set())
    except Reject as e:assert str(e)=="id_gap"
    else:raise AssertionError("gap accepted")
    try:canonical(a,{1})
    except Reject as e:assert str(e)=="cross_day_id_conflict"
    else:raise AssertionError("cross-day conflict accepted")

def run():
    self_test()
    raw=read(APP/(STEM+"_plan.json"),1048576)
    p=json.loads(raw,object_pairs_hook=unique_object)
    pin=load(APP/(STEM+"_receipts.json"))
    if sha(raw)!=DIGEST or pin["manifest_sha256"]!=DIGEST:raise ValueError("manifest")
    entries={x["id"]:x for x in p["items"]}
    pins={x["id"]:x for x in pin["items"]}
    if len(entries)!=1400 or entries.keys()!=pins.keys():raise ValueError("receipt scope")
    prior=load(PRIOR/"okx_pre2024_batch_audit.json")
    diag=load(DIAG/"okx_pre2024_diagnosis.json")
    if prior.get("research_eligible") is not False or diag.get("research_eligible") is not False:
        raise ValueError("prior flags")
    todo=[x for x in prior["days"] if x["status"]!="matched"]
    if len(todo)!=182 or [x["day"] for x in todo]!=[x["day"] for x in diag["days"]]:
        raise ValueError("prior scope")
    if not 0<=OFFSET<len(todo):raise ValueError("offset")
    reasons=("edge","schema","invalid_source","conflicting_id","cross_day_id_conflict","id_gap","empty","capacity","volume","other")
    metrics=Counter(dict.fromkeys(["candidate_matched_days","candidate_matched_hours","candidate_trades",
        "exact_duplicate_rows_removed","candidate_from_strict_failure","candidate_from_mismatch",
        "candidate_rejected_days"]+["reject_"+x for x in reasons],0))
    details=[]
    deadline=time.monotonic()+24*60
    for old in todo[OFFSET:]:
        if time.monotonic()>=deadline:break
        label=old["day"]
        day=date.fromisoformat(label)
        row=dict(day=label,prior_status=old["status"])
        try:
            if not FIRST<day<LAST:raise Reject("edge")
            lo,hi=start(day),start(day)+86400000
            selected={}
            outside=set()
            sources=[]
            dups=0
            for delta in (-1,0,1):
                d=(day+timedelta(days=delta)).isoformat()
                t="okx-trades-"+d
                if entries[t]["url"]!=url_for("okx",d):raise ValueError("source URL")
                body=resource(CACHE,entries[t],pins[t])
                dups+=collect(unpack("okx",body),lo,hi,selected,outside)
                sources.append(dict(file_day=d,archive_sha256=pins[t]["sha256"]))
            data=canonical(selected,outside)
            audit,rows=aggregate("okx",label,data,row_limit=LIMIT)
            c="okx-candles-"+label
            if entries[c]["url"]!=candle_url("okx",rows):raise ValueError("candle URL")
            q=reconcile("okx",rows,resource(CACHE,entries[c],pins[c]))
            row.update(reconciliation=q,unique_trades=len(selected),duplicates_removed=dups,
                       source_archives=sources)
            if q["status"]!="matched" or q["matched"]!=24:raise Reject("volume")
            product=dict(day=label,venue="okx",market="spot",symbol="BTC-USDT",rows=rows,audit=audit,
                         reconciliation=q,source_archives=sources,candidate_csv_sha256=sha(data),
                         candle_sha256=pins[c]["sha256"],duplicates_removed=dups,
                         reconstruction="actual UTC+8 timestamp window from three adjacent archives, exact duplicate ID tuples only",
                         research_eligible=False,sign_verified=False,pit_verified=False)
            with (WORK/("okx-"+label+"-candidate.json")).open("x",encoding="utf-8") as f:
                json.dump(product,f,allow_nan=False)
            row["status"]="candidate_matched"
            metrics["candidate_matched_days"]+=1
            metrics["candidate_matched_hours"]+=24
            metrics["candidate_trades"]+=len(selected)
            metrics["exact_duplicate_rows_removed"]+=dups
            metrics["candidate_from_strict_failure" if old["status"]=="unavailable" else "candidate_from_mismatch"]+=1
        except ERRORS as exc:
            reason=str(exc) if isinstance(exc,Reject) and str(exc) in reasons else "other"
            row.update(status="rejected",reason=reason,error_type=type(exc).__name__)
            metrics["candidate_rejected_days"]+=1
            metrics["reject_"+reason]+=1
        details.append(row)
    if not details:raise ValueError("no progress")
    n=OFFSET+len(details)
    metrics.update(self_test_pass=1,prior_offset=OFFSET,next_offset=n,attempted_days=len(details),
                   remaining_days=182-n,original_unresolved_days=182)
    if metrics["candidate_matched_days"]+metrics["candidate_rejected_days"]!=len(details):raise ValueError("accounting")
    with (WORK/"okx_pre2024_candidate_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(metrics=dict(metrics),days=details,research_eligible=False,
                       limitations=["Three-file union only; no timestamp shifts or imputation.",
                                    "Exact duplicates removed; conflicts and ID gaps rejected.",
                                    "Candidate only; no independent side or historical availability proof."]),f,indent=2,allow_nan=False)
    return dict(metrics)

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),
                                             research_eligible=False),allow_nan=False),flush=True)
