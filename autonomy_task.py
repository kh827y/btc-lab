"""Offline source integrity: mark/index candles, concurrent reference checks, OI plausibility."""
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

def check_oi(mark,trade,expected_hashes):
    result=dict(inspected_days=0,failed_days=0,valid_slots=0,mark_plausible=0,mark_outside=0,
                mark_missing=0,trade_plausible=0,trade_outside=0,trade_missing=0,
                common_reference_slots=0,mark_only_reference_slots=0,
                common_mark_outside_trade_plausible=0,common_trade_outside_mark_plausible=0)
    days=[]
    with localcontext() as ctx:
        ctx.prec=40
        d=FIRST
        while d<END:
            try:
                q,samples=inspect_day(NOV_OI if d>=NOV else ROOT/"metrics",d,include_samples=True)
                if q["source_sha256"]!=expected_hashes[d.isoformat()]:
                    raise ValueError("OI prior identity")
                n=dict(valid_slots=len(samples),mark_plausible=0,mark_outside=0,mark_missing=0,trade_plausible=0,trade_outside=0,trade_missing=0,common_reference_slots=0,mark_only_reference_slots=0,
                       common_mark_outside_trade_plausible=0,common_trade_outside_mark_plausible=0)
                for slot,(quantity,value) in samples.items():
                    t=ms(d)+(slot//12)*HOUR
                    ratio=value/quantity
                    states={}
                    for label,series in (("mark",mark),("trade",trade)):
                        bar=series.get(t)
                        state="missing" if bar is None else ("plausible" if Decimal(".9")*Decimal(bar["low"])<=ratio<=Decimal("1.1")*Decimal(bar["high"]) else "outside")
                        n[label+"_"+state]+=1
                        states[label]=state
                    if states["mark"]!="missing" and states["trade"]!="missing":
                        n["common_reference_slots"]+=1
                        n["common_mark_outside_trade_plausible"]+=states["mark"]=="outside" and states["trade"]=="plausible"
                        n["common_trade_outside_mark_plausible"]+=states["trade"]=="outside" and states["mark"]=="plausible"
                    n["mark_only_reference_slots"]+=states["mark"]!="missing" and states["trade"]=="missing"
                for label in ("mark","trade"):
                    if sum(n[label+"_"+s] for s in ("plausible","outside","missing"))!=n["valid_slots"]:
                        raise ValueError("OI partition")
                for k,v in n.items():result[k]+=v
                result["inspected_days"]+=1
                days.append(dict(date=d.isoformat(),source_sha256=q["source_sha256"],counts=n))
            except ERR as exc:
                result["failed_days"]+=1
                days.append(dict(date=d.isoformat(),error_type=type(exc).__name__))
            d+=timedelta(days=1)
    return result,days

def self_test():
    a=FIRST
    t=ms(a)
    row=[str(t),"100","102","98","101","0",str(t+HOUR-1),"0","0","0","0","0"]
    assert len(parse_rows([row],FAMILIES[0],a,a+timedelta(days=1)))==1
    for bad in ([row,row],[[*row[:6],str(t+HOUR),*row[7:]]],[[row[0],"0","0","0","0",*row[5:]]]):
        try:parse_rows(bad,FAMILIES[0],a,a+timedelta(days=1))
        except ValueError:pass
        else:raise AssertionError("invalid candle accepted")

def run():
    self_test()
    a=pinned("autonomy_mark_index_monthly",120)
    b=pinned("autonomy_mark_index_tail",128)
    if a.keys()&b.keys():raise ValueError("duplicate resource identity")
    pins={**a,**b}
    refs=pinned("autonomy_nov_hourly",112)
    specs=list(periods())
    expected={family+"-"+label+"-"+suffix for kind,label,lo,hi in specs for family in FAMILIES for suffix in ("zip","checksum")}
    if set(pins)!=expected:raise ValueError("resource scope")
    all_bars={family:{} for family in (*FAMILIES,*REFS)}
    provenance={family:[] for family in (*FAMILIES,*REFS)}
    failures=[]
    verified=ref_verified=0
    for kind,label,lo,hi in specs:
        for family in (*FAMILIES,*REFS):
            try:
                if family in FAMILIES:
                    raw,name,h=pair(pins,family,kind,label)
                    verified+=1
                elif kind=="daily":
                    raw,name,h=pair(refs,family,kind,label)
                    ref_verified+=1
                else:
                    url,name=identity(family,kind,label)
                    raw,h=read_cached_archive(ROOT/family/label,url,name)
                    ref_verified+=1
                bars=parse(raw,name,family,lo,hi)
                if all_bars[family].keys()&bars.keys():
                    raise ValueError("overlapping periods")
                all_bars[family].update(bars)
                provenance[family].append(dict(period=label,source_sha256=h,hours=len(bars),expected_hours=(ms(hi)-ms(lo))//HOUR))
            except ERR as exc:
                failures.append(dict(family=family,period=label,error_type=type(exc).__name__))
    grid=set(range(ms(FIRST),ms(END),HOUR))
    metrics=dict(self_test_pass=True,expected_pairs=124,checksum_pairs_verified=verified,
                 reference_pairs_verified=ref_verified,failed_periods=len(failures),expected_hours=len(grid))
    coverage={}
    for family,series in all_bars.items():
        if not set(series)<=grid:raise ValueError("scope")
        metrics[family+"_hours"]=len(series)
        metrics[family+"_missing_hours"]=len(grid-set(series))
        coverage[family]=dict(missing_hour_ms=sorted(grid-set(series)),source_periods=provenance[family])
    mark,index,trade,premium=(all_bars[f] for f in (*FAMILIES,*REFS))
    common=mark.keys()&index.keys()
    joint=common&trade.keys()&premium.keys()
    metrics["mark_index_common_hours"]=len(common)
    metrics["all_four_common_hours"]=len(joint)
    # Source diagnostics on same-labelled hourly closes; not synchronous execution
    # or an annualized dated-futures basis. Premium formula differs.
    with localcontext() as ctx:
        ctx.prec=40
        for label,left,right in (("mark_index",mark,index),("trade_index",trade,index),("trade_mark",trade,mark)):
            keys=left.keys()&right.keys()
            gaps=[abs(Decimal(left[t]["close"])/Decimal(right[t]["close"])-1) for t in keys]
            metrics[label+"_common_hours"]=len(keys)
            for bp in (50,100,500):
                metrics[label+"_abs_gap_over_"+str(bp)+"bp"]=sum(g>Decimal(bp)/10000 for g in gaps)
    # Prior OI audit's exact source identities and November pinned receipts.
    old=load(Path("/prior/autonomy-oi-audit-001/oi_source_audit.json"),16*1024*1024)
    if old.get("research_eligible") is not False:raise ValueError("prior flags")
    hashes={d["grid"]["date"]:d["grid"]["source_sha256"] for d in old["days"] if "grid" in d and d["grid"].get("status")=="inspected" and d["grid"]["source_sha256"]==d["units"]["source_sha256"]}
    if len(hashes)!=(NOV-FIRST).days or old["totals"]["valid_slots"]!=297606:
        raise ValueError("prior OI audit scope")
    np=pinned("autonomy_oi_november",72)
    for n in range(1,29):
        label=date(2026,11,n).isoformat()
        hashes[label]=np["oi-"+label+"-zip"][1]["sha256"]
    oi,days=check_oi(mark,trade,hashes)
    metrics.update({"oi_"+k:v for k,v in oi.items()})
    for family in FAMILIES:
        with (WORK/(family+".json")).open("x",encoding="utf-8") as out:
            json.dump(dict(schema="binance-mark-index-hourly-v1",family=family,contract="USD-M BTCUSDT",
                           rows=[all_bars[family][t] for t in sorted(all_bars[family])],
                           quality=coverage[family],research_eligible=False,availability_time_verified=False),
                      out,allow_nan=False)
    with (WORK/"mark_index_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(metrics=metrics,coverage=coverage,failed_periods=failures,oi_days=days,
                       research_eligible=False,availability_time_verified=False,units_verified=False,
                       limitations=["No return outcomes. Hourly close comparisons are source diagnostics, not synchronous execution.",
                                    "OI broad 10% hourly range screen is not proof of units or label/availability timing.",
                                    "Premium is dimensionless, not exact spread. No dated-futures annualized basis."],
                       source="Binance public data, CC BY-NC-SA 4.0, personal historical research"),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
