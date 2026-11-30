"""Targeted daily recovery overlay; preserve monthly archives and all discrepancies."""
import json
import csv
import sys
import zipfile
from datetime import date,timedelta
from decimal import Decimal,localcontext
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read,read_cached_archive,inspect_day
from autonomy_oi_november import resource,rows,sha
from binance_minute import ms,next_month,expected_hash
from collect_explore21 import unique_object

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
ROOT=Path("/market/acquisition_post2023/binance_derivatives_v1")
NOV_OI=Path("/prior/autonomy-oi-nov-verify-001/november_metrics")
WORK=Path("/work")
FIRST=date(2024,1,1)
NOV=date(2026,11,1)
END=date(2026,11,29)
HOUR=3600000
BASE="https://data.binance.vision/data/futures/um"
FAMILIES=("markPriceKlines","indexPriceKlines")
REFS=("klines","premiumIndexKlines")
ERR=(OSError,ValueError,KeyError,IndexError,TypeError,ArithmeticError,zipfile.BadZipFile,csv.Error,RuntimeError,NotImplementedError)

def load(path,cap=262144):
    return json.loads(read(path,cap),object_pairs_hook=unique_object)

def pinned(stem,count):
    raw=read(APP/(stem+"_plan.json"),262144)
    plan=json.loads(raw,object_pairs_hook=unique_object)
    receipt=load(APP/(stem+"_receipts.json"))
    a={x["id"]:x for x in plan["items"]}
    b={x["id"]:x for x in receipt["items"]}
    if sha(raw)!=receipt["manifest_sha256"] or len(a)!=count or len(b)!=count or len(plan["items"])!=count or len(receipt["items"])!=count or a.keys()!=b.keys():
        raise ValueError("pinned manifest identity")
    return {k:(a[k],b[k]) for k in a}

def periods():
    d=FIRST
    while d<NOV:
        nxt=next_month(d)
        yield "monthly",d.isoformat()[:7],d,nxt
        d=nxt
    while d<END:
        nxt=d+timedelta(days=1)
        yield "daily",d.isoformat(),d,nxt
        d=nxt

def identity(family,kind,label):
    name="BTCUSDT-1h-"+label+".zip"
    return BASE+"/"+kind+"/"+family+"/BTCUSDT/1h/"+name,name

def pair(pins,family,kind,label):
    url,name=identity(family,kind,label)
    z,p=pins[family+"-"+label+"-zip"]
    c,q=pins[family+"-"+label+"-checksum"]
    if z["url"]!=url or c["url"]!=url+".CHECKSUM":
        raise ValueError("source URL")
    raw=resource(CACHE,z,p)
    chk=resource(CACHE,c,q)
    if expected_hash(chk,name)!=sha(raw):
        raise ValueError("publisher checksum")
    return raw,name,sha(raw)

def parse_rows(rr,family,a,b):
    if rr and rr[0][0] in ("open_time","openTime"):
        rr=rr[1:]
    out={}
    prev=-1
    for row in rr:
        if len(row)!=12 or any(len(x)>128 for x in row):
            raise ValueError("candle columns")
        t,close=int(row[0]),int(row[6])
        if not ms(a)<=t<ms(b) or t%HOUR or close!=t+HOUR-1 or t<=prev:
            raise ValueError("candle grid")
        prev=t
        o,h,l,c=map(Decimal,row[1:5])
        if not all(x.is_finite() for x in (o,h,l,c)) or not l<=min(o,c)<=max(o,c)<=h:
            raise ValueError("candle OHLC")
        if family!="premiumIndexKlines" and l<=0:
            raise ValueError("nonpositive price")
        if family=="klines":
            v,q,bv,bq=map(Decimal,(row[5],row[7],row[9],row[10]))
            if not all(x.is_finite() for x in (v,q,bv,bq)) or not 0<=bv<=v or not 0<=bq<=q:
                raise ValueError("trade volume")
            if q==0:
                continue
        out[t]=dict(hour_ms=t,close_time_ms=close,open=row[1],high=row[2],low=row[3],close=row[4])
    if not out:
        raise ValueError("empty candles")
    return out

def parse(raw,name,family,a,b):
    return parse_rows(rows(raw,name),family,a,b)


SPECS=(("markPriceKlines",date(2026,6,29)),("indexPriceKlines",date(2026,6,29)),
       ("premiumIndexKlines",date(2026,6,29)),("klines",date(2024,10,28)))
PRIOR=Path("/prior")
AUDIT=PRIOR/"autonomy-binance-mark-index-verify-001"
GAPS=PRIOR/"autonomy-mark-index-gap-catalog-002"
def raw_map(raw,name):
    rr=rows(raw,name)
    if rr and rr[0][0] in ("open_time","openTime"):rr=rr[1:]
    out={}
    for row in rr:
        if len(row)!=12:raise ValueError("raw row shape")
        t=int(row[0])
        if t in out:raise ValueError("duplicate raw time")
        out[t]=row
    return out

def equal_raw(a,b):
    # Compare all 12 source fields, including volume/count/ignore fields.
    return all(Decimal(x)==Decimal(y) for x,y in zip(a,b))

def missing_only(old,new,missing):
    if set(new)-set(old)-set(missing):raise ValueError("unlisted missing hour")
    conflicts=[t for t in sorted(set(new)&set(old)) if not equal_raw(old[t],new[t])]
    return sorted(set(new)&set(missing)),conflicts

def self_test():
    a=["1"]*12
    b=["1.0"]*12
    assert equal_raw(a,b)
    assert missing_only({0:a},{0:b,1:a},{1})==([1],[])
    b[7]="2"
    assert missing_only({0:a},{0:b,1:a},{1})==([1],[0])
    try:missing_only({}, {1:a}, {2})
    except ValueError:pass
    else:raise AssertionError("unlisted recovery accepted")

def run():
    self_test()
    pins=pinned("autonomy_reference_gap",8)
    monthly=pinned("autonomy_mark_index_monthly",120)
    old=load(AUDIT/"mark_index_audit.json",16*1024*1024)
    gap=load(GAPS/"mark_index_gap_audit.json")
    cat=load(GAPS/"unified_source_catalog.json",16*1024*1024)
    if old["research_eligible"] is not False or gap["research_eligible"] is not False or cat["research_eligible"] is not False or len(cat["entries"])!=24:
        raise ValueError("prior audit flags")
    if set(pins)!={family+"-"+d.isoformat()+"-"+suffix for family,d in SPECS for suffix in ("zip","checksum")}:
        raise ValueError("receipt scope")
    indexed={e["id"]:e for e in cat["entries"]}
    e=indexed["binance_mark_index_audit"]
    if sha(read(AUDIT/"mark_index_audit.json",16*1024*1024))!=e["sha256"]:
        raise ValueError("prior audit digest")
    metrics=dict(self_test_pass=True,checksum_pairs_verified=0,recovered_hours=0,overlap_hours=0,overlap_conflicts=0,
                 rejected_monthly_rows_at_missing_hours=0,failed_families=0,oi_newly_referenced=0,oi_new_reference_outside=0)
    report={}
    overlay={}
    for family,d in SPECS:
        label=d.isoformat()
        month=d.replace(day=1)
        mlabel=label[:7]
        missing=set(gap["gaps"][family])
        if missing!=set(old["coverage"][family]["missing_hour_ms"]) or len(missing)!=(1 if family=="klines" else 24) or not missing<=set(range(ms(d),ms(d+timedelta(days=1)),HOUR)):
            raise ValueError("prior missing grid")
        result=dict(date=label,missing_before=len(missing))
        try:
            raw,name,h=pair(pins,family,"daily",label)
            metrics["checksum_pairs_verified"]+=1
            daily=parse(raw,name,family,d,d+timedelta(days=1))
            if family in FAMILIES:
                mr,mn,mh=pair(monthly,family,"monthly",mlabel)
            else:
                url,mn=identity(family,"monthly",mlabel)
                mr,mh=read_cached_archive(ROOT/family/mlabel,url,mn)
            original=[x for x in old["coverage"][family]["source_periods"] if x["period"]==mlabel]
            if len(original)!=1 or original[0]["source_sha256"]!=mh:raise ValueError("monthly prior source")
            parsed=parse(mr,mn,family,month,next_month(month))
            prior={t:r for t,r in parsed.items() if ms(d)<=t<ms(d+timedelta(days=1))}
            if set(prior)!=set(range(ms(d),ms(d+timedelta(days=1)),HOUR))-missing:
                raise ValueError("monthly prior coverage")
            oldraw=raw_map(mr,mn)
            newraw=raw_map(raw,name)
            old_accepted={t:oldraw[t] for t in prior}
            new_accepted={t:newraw[t] for t in daily}
            candidates,conflicts=missing_only(old_accepted,new_accepted,missing)
            rejected=[t for t in candidates if t in oldraw]
            # A rejected monthly row is not a silently replaceable absent row.
            # Retain candidate separately and do not admit it automatically.
            approved=[] if conflicts else [t for t in candidates if t not in rejected]
            result.update(daily_sha256=h,monthly_sha256=mh,daily_valid_hours=len(daily),
                          overlapping_hours=len(set(prior)&set(daily)),overlap_conflict_hours=conflicts,
                          rejected_monthly_rows_at_missing_hours=rejected,candidate_hours=candidates,
                          recovered_hours=len(approved),missing_after=len(missing)-len(approved))
            metrics["overlap_hours"]+=result["overlapping_hours"]
            metrics["overlap_conflicts"]+=len(conflicts)
            metrics["rejected_monthly_rows_at_missing_hours"]+=len(rejected)
            # Recheck only affected OI slots, with exact previous source hash.
            if family in ("klines","markPriceKlines") and approved:
                prior_oi=[x for x in old["oi_days"] if x["date"]==label]
                q,samples=inspect_day(ROOT/"metrics",d,include_samples=True)
                if len(prior_oi)!=1 or q["source_sha256"]!=prior_oi[0]["source_sha256"]:
                    raise ValueError("OI source changed")
                seen=outside=0
                with localcontext() as ctx:
                    ctx.prec=40
                    for slot,(quantity,value) in samples.items():
                        t=ms(d)+(slot//12)*HOUR
                        if t in approved:
                            seen+=1
                            ratio=value/quantity
                            b=daily[t]
                            outside+=not (Decimal(".9")*Decimal(b["low"])<=ratio<=Decimal("1.1")*Decimal(b["high"]))
                result.update(oi_newly_referenced=seen,oi_new_reference_outside=outside)
                metrics["oi_newly_referenced"]+=seen
                metrics["oi_new_reference_outside"]+=outside
            overlay[family]=dict(source_sha256=h,monthly_source_sha256=mh,
                                 rows=[daily[t] for t in approved])
            metrics["recovered_hours"]+=len(approved)
            metrics[family+"_recovered_hours"]=len(approved)
        except ERR as exc:
            metrics["failed_families"]+=1
            result.update(error_type=type(exc).__name__,recovered_hours=0,missing_after=len(missing))
            metrics[family+"_recovered_hours"]=0
        report[family]=result
    metrics["remaining_missing_hours"]=73-metrics["recovered_hours"]
    metrics["all_four_common_hours_after_overlay"]=25512-len(set.union(*(set(gap["gaps"][f])-{r["hour_ms"] for r in overlay.get(f,{}).get("rows",[])} for f,d in SPECS)))
    with (WORK/"binance_reference_gap_overlay.json").open("x",encoding="utf-8") as out:
        json.dump(dict(schema="binance-reference-gap-overlay-v1",families=overlay,
                       research_eligible=False,availability_time_verified=False),out,indent=2,allow_nan=False)
    with (WORK/"binance_reference_gap_recovery_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(metrics=metrics,details=report,research_eligible=False,availability_time_verified=False,
                       limitations=["Daily archives are a later source snapshot, not historical PIT proof.",
                       "No monthly replacement. Overlap conflicts quarantine the family; rejected monthly rows not auto-filled.",
                       "OI diagnostic is broad range plausibility only."]),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
