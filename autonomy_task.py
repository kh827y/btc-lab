"""Materialize verified hourly reference series with missing-only recovery and extend source catalog."""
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


PRIOR=Path("/prior")
CAT="autonomy-mark-index-gap-catalog-002"
AUDIT="autonomy-binance-mark-index-verify-001"
RECOVERY="autonomy-binance-reference-gap-verify-001"
CURRENT="autonomy-binance-reference-consolidate-001"
CAP=16*1024*1024

def doc(job,name):
    raw=read(PRIOR/job/name,CAP)
    obj=json.loads(raw,object_pairs_hook=unique_object)
    if obj.get("research_eligible") is not False:
        raise ValueError("source admission")
    return obj,sha(raw),len(raw)

def merge(old,new,expected_missing):
    if set(old)&set(new) or not set(new)<=set(expected_missing):
        raise ValueError("overlay conflict")
    return {**old,**new}

def self_test():
    assert merge({1:"a"},{2:"b"},{2})=={1:"a",2:"b"}
    for candidate in ({1:"b"},{3:"c"}):
        try:merge({1:"a"},candidate,{2})
        except ValueError:pass
        else:raise AssertionError("unsafe overlay")

def run():
    self_test()
    cat,ch,_=doc(CAT,"unified_source_catalog.json")
    if cat["schema"]!="btc-lab-source-catalog-v1" or len(cat["entries"])!=24 or cat["failures"]:
        raise ValueError("catalog scope")
    entries=list(cat["entries"])
    ids=set()
    for e in entries:
        if e["id"] in ids or e["research_eligible"] is not False or e["availability_time_verified"] is not False:
            raise ValueError("entry identity")
        ids.add(e["id"])
        for field in ("job","file"):
            if not isinstance(e[field],str) or Path(e[field]).name!=e[field] or e[field] in (".",".."):
                raise ValueError("entry path")
        raw=read(PRIOR/e["job"]/e["file"],CAP)
        if sha(raw)!=e["sha256"] or len(raw)!=e["bytes"]:
            raise ValueError("catalog digest changed")
    audit,ah,_=doc(AUDIT,"mark_index_audit.json")
    gaps,_,_=doc(CAT,"mark_index_gap_audit.json")
    rec,rh,rn=doc(RECOVERY,"binance_reference_gap_recovery_audit.json")
    overlay,oh,on=doc(RECOVERY,"binance_reference_gap_overlay.json")
    if audit["failed_periods"] or rec["metrics"]["recovered_hours"]!=72 or rec["metrics"]["overlap_conflicts"]!=0 or rec["metrics"]["failed_families"]!=0 or overlay["schema"]!="binance-reference-gap-overlay-v1":
        raise ValueError("prior recovery identity")
    def append(key,job,name,h,n,kind,coverage,checkpoint):
        if key in ids:raise ValueError("duplicate catalog entry")
        ids.add(key)
        entries.append(dict(id=key,job=job,file=name,sha256=h,bytes=n,kind=kind,coverage=coverage,checkpoint=checkpoint,
                            research_eligible=False,availability_time_verified=False,
                            limitation="Archive snapshot with explicit missing slots; no historical availability proof."))
    append("binance_reference_gap_overlay",RECOVERY,"binance_reference_gap_overlay.json",oh,on,"product",{"series_hour_rows":72},"DATA-86")
    append("binance_reference_gap_recovery_audit",RECOVERY,"binance_reference_gap_recovery_audit.json",rh,rn,"audit",rec["metrics"],"DATA-86")
    nov=pinned("autonomy_nov_hourly",112)
    grid=set(range(ms(FIRST),ms(END),HOUR))
    allsets={}
    metrics=dict(self_test_pass=True,previous_catalog_entries_verified=24,reference_pairs_rechecked=0,overlay_rows=0)
    summary={}
    for family in (*FAMILIES,*REFS):
        cov=audit["coverage"][family]
        oldmissing=set(cov["missing_hour_ms"])
        if oldmissing!=set(gaps["gaps"][family]):raise ValueError("gap mismatch")
        if family in FAMILIES:
            obj,h,_=doc(AUDIT,family+".json")
            if obj["quality"]!=cov or obj["family"]!=family or obj["schema"]!="binance-mark-index-hourly-v1":
                raise ValueError("prior product")
            bars={row["hour_ms"]:row for row in obj["rows"]}
            if len(bars)!=len(obj["rows"]):raise ValueError("duplicate source row")
        else:
            bars={}
            expected={x["period"]:x for x in cov["source_periods"]}
            for kind,label,lo,hi in periods():
                if kind=="daily":
                    raw,name,h=pair(nov,family,kind,label)
                else:
                    url,name=identity(family,kind,label)
                    raw,h=read_cached_archive(ROOT/family/label,url,name)
                p=parse(raw,name,family,lo,hi)
                if expected[label]["source_sha256"]!=h or expected[label]["hours"]!=len(p) or bars.keys()&p.keys():
                    raise ValueError("reference provenance")
                if family=="klines":
                    rr=rows(raw,name)
                    if rr and rr[0][0] in ("open_time","openTime"):rr=rr[1:]
                    for r in rr:
                        t=int(r[0])
                        if t in p:
                            count=int(r[8])
                            if count<0:raise ValueError("negative trade count")
                            p[t].update(base_volume=r[5],quote_volume=r[7],trade_count=count,taker_buy_base=r[9],taker_buy_quote=r[10])
                bars.update(p)
                metrics["reference_pairs_rechecked"]+=1
        if set(bars)!=grid-oldmissing:raise ValueError("base grid")
        supplement=overlay["families"][family]
        new={r["hour_ms"]:r for r in supplement["rows"]}
        expected_count=0 if family=="klines" else 24
        if len(new)!=len(supplement["rows"]) or len(new)!=expected_count or supplement["source_sha256"]!=rec["details"][family]["daily_sha256"]:
            raise ValueError("overlay identity")
        merged=merge(bars,new,oldmissing)
        missing=sorted(grid-set(merged))
        if len(missing)!=(1 if family=="klines" else 0):raise ValueError("final coverage")
        metrics["overlay_rows"]+=len(new)
        metrics[family+"_hours"]=len(merged)
        metrics[family+"_missing_hours"]=len(missing)
        allsets[family]=set(merged)
        name=family+"_consolidated.json"
        quality=dict(expected_hours=len(grid),hours=len(merged),missing_hour_ms=missing,
                     original_source_periods=cov["source_periods"],overlay_sha256=oh,
                     overlay_source_sha256=supplement["source_sha256"],overlay_hours=len(new))
        payload=json.dumps(dict(schema="binance-hourly-reference-consolidated-v1",family=family,contract="USD-M BTCUSDT",
                                rows=[merged[t] for t in sorted(merged)],quality=quality,
                                research_eligible=False,availability_time_verified=False),
                           separators=(",",":"),allow_nan=False).encode()
        with (WORK/name).open("xb") as out:out.write(payload)
        append("binance_"+family+"_consolidated",CURRENT,name,sha(payload),len(payload),"product",
               dict(rows=len(merged),expected_hours=len(grid),missing_hours=len(missing),overlay_hours=len(new)),"DATA-87")
        summary[family]=quality
    metrics["all_four_common_hours"]=len(set.intersection(*allsets.values()))
    metrics["indexed_entries"]=len(entries)
    metrics["indexed_products"]=sum(e["kind"]=="product" for e in entries)
    metrics["indexed_audits"]=sum(e["kind"]=="audit" for e in entries)
    metrics["research_eligible_entries"]=0
    with (WORK/"unified_source_catalog.json").open("x",encoding="utf-8") as out:
        json.dump(dict(cat,entries=entries,parent_catalog_sha256=ch,metrics=metrics,
                       limitations=cat["limitations"]+["Consolidated four Binance reference series using missing-only recovery; original products retained."]),out,indent=2,allow_nan=False)
    with (WORK/"binance_reference_consolidation_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(metrics=metrics,coverage=summary,research_eligible=False,availability_time_verified=False),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
