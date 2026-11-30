"""Extract futures positioning source fields from previously verified OI archives.
No network, outcomes, fitted statistics, timestamp shifts or inferred missing values.
"""
import json
import re
import sys
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal,InvalidOperation
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read,read_cached_archive
from autonomy_oi_november import rows,sha
from collect_explore21 import unique_object
from binance_minute import ms

PRIOR=Path("/prior")
WORK=Path("/work")
ROOT=Path("/market/acquisition_post2023/binance_derivatives_v1/metrics")
NOV_ROOT=PRIOR/"autonomy-oi-nov-verify-001/november_metrics"
APP=Path(__file__).resolve().parent
FIRST=date(2024,1,1)
NOV=date(2026,11,1)
END=date(2026,11,29)
STEP=300000
BASE="https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/"
OI=("sum_open_interest","sum_open_interest_value")
RATIOS=("count_toptrader_long_short_ratio","sum_toptrader_long_short_ratio",
        "count_long_short_ratio","sum_taker_long_short_vol_ratio")
FIELDS=OI+RATIOS
STAMP=re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?")

def load(path,cap=16*1024*1024):
    raw=read(path,cap)
    return json.loads(raw,object_pairs_hook=unique_object)

def value(s,positive):
    try:
        d=Decimal(s)
        if not d.is_finite() or d<0 or (positive and d==0):
            return None
        return d
    except (InvalidOperation,ValueError):
        return None

def timestamp(s,d):
    if not STAMP.fullmatch(s):
        return None
    try:
        t=datetime.fromisoformat(s.replace("Z","+00:00"))
        naive=t.tzinfo is None
        t=t.replace(tzinfo=timezone.utc) if naive else t.astimezone(timezone.utc)
        if t.date()!=d or t.second or t.microsecond or t.minute%5:
            return None
        return (t.hour*12+t.minute//5,naive)
    except (ValueError,OverflowError):
        return None

def parse(rr,d):
    if not rr or len(rr[0])!=len(set(rr[0])) or not set(("create_time","symbol",*OI))<=set(rr[0]):
        raise ValueError("required archive header")
    header=rr[0]
    ix={k:header.index(k) for k in ("create_time","symbol",*FIELDS) if k in header}
    absent=[k for k in FIELDS if k not in ix]
    seen={}
    bad_time=bad_symbol=naive_rows=duplicates=0
    for r in rr[1:]:
        if len(r)!=len(header):raise ValueError("row width")
        if r[ix["symbol"]]!="BTCUSDT":
            bad_symbol+=1
            continue
        stamp=r[ix["create_time"]]
        t=timestamp(stamp,d)
        if t is None:
            bad_time+=1
            continue
        slot,naive=t
        naive_rows+=naive
        if slot in seen:
            duplicates+=1
        e=seen.setdefault(slot,{"labels":set(),"oi":set(),"ratios":{k:set() for k in RATIOS},
                                "raw":{k:{} for k in FIELDS}})
        e["labels"].add(stamp)
        vals={k:value(r[ix[k]],k in OI) if k in ix else None for k in FIELDS}
        pair=tuple(vals[k] for k in OI)
        e["oi"].add(pair if all(v is not None for v in pair) else None)
        for k in RATIOS:e["ratios"][k].add(vals[k])
        for k,v in vals.items():
            if v is not None:
                # Preserve a deterministic original decimal representation.
                e["raw"][k].setdefault(v,r[ix[k]])
    q=dict(source_rows=len(rr)-1,occupied_slots=len(seen),absent_slots=288-len(seen),
           invalid_time_rows=bad_time,wrong_symbol_rows=bad_symbol,naive_rows=naive_rows,duplicate_rows=duplicates,
           oi_valid_slots=0,oi_conflicting_slots=0,oi_invalid_slots=0)
    for k in RATIOS:
        for suffix in ("valid","zero","conflict","invalid"):
            q[k+"_"+suffix]=0
        q[k+"_column_missing"]=int(k in absent)
    output=[]
    for slot,e in sorted(seen.items()):
        vals={k:None for k in FIELDS}
        if len(e["oi"])>1:
            q["oi_conflicting_slots"]+=1
        else:
            pair=next(iter(e["oi"]))
            if pair is None:q["oi_invalid_slots"]+=1
            else:
                q["oi_valid_slots"]+=1
                for k,v in zip(OI,pair):vals[k]=e["raw"][k][v]
        for k in RATIOS:
            vset=e["ratios"][k]
            if len(vset)>1:q[k+"_conflict"]+=1
            else:
                v=next(iter(vset))
                if v is None:q[k+"_invalid"]+=1
                else:
                    q[k+"_valid"]+=1
                    q[k+"_zero"]+=int(v==0)
                    vals[k]=e["raw"][k][v]
        output.append(dict(interpreted_utc_ms=ms(d)+slot*STEP,source_create_time=sorted(e["labels"]),**vals))
    if q["oi_valid_slots"]+q["oi_invalid_slots"]+q["oi_conflicting_slots"]!=len(output):
        raise ValueError("OI partition")
    for k in RATIOS:
        if sum(q[k+"_"+x] for x in ("valid","invalid","conflict"))!=len(output):
            raise ValueError("ratio partition")
    return output,q,header

def self_test():
    h=["create_time","symbol",*FIELDS]
    a=["2024-01-01 00:00:00","BTCUSDT","1","100","1","2","3","0"]
    b=[*a[:5],"4",*a[6:]]
    c=["2024-01-01 00:05:00","BTCUSDT","0","100","1","2","3","1"]
    out,q,_=parse([h,a,b,c],FIRST)
    assert q["oi_valid_slots"]==1 and q["oi_invalid_slots"]==1 and q[RATIOS[1]+"_conflict"]==1
    assert q[RATIOS[-1]+"_zero"]==1 and out[0][RATIOS[1]] is None and out[1][OI[0]] is None
    assert q["absent_slots"]==286
    _,q,_=parse([h[:-1],a[:-1]],FIRST)
    assert q[RATIOS[-1]+"_column_missing"]==1 and q[RATIOS[-1]+"_invalid"]==1

def run():
    self_test()
    old=load(PRIOR/"autonomy-oi-audit-001/oi_source_audit.json")
    nov=load(APP/"autonomy_oi_november_receipts.json")
    if old["research_eligible"] is not False or old["totals"]["valid_slots"]!=297606:
        raise ValueError("prior OI audit identity")
    prior={x["grid"]["date"]:(x["grid"]["source_sha256"],x["grid"]["valid_slots"])
           for x in old["days"] if "grid" in x and x["grid"]["status"]=="inspected"}
    p={x["id"]:x for x in nov["items"]}
    for n in range(1,29):
        d=date(2026,11,n).isoformat()
        prior[d]=(p["oi-"+d+"-zip"]["sha256"],288)
    if len(prior)!=(END-FIRST).days or sum(v for h,v in prior.values())!=305670:
        raise ValueError("prior scope")
    totals=Counter()
    daily=[]
    months=[]
    headers={}
    d=FIRST
    current=None
    product=[]
    sources=[]
    def flush():
        if current is None:return
        name=current+"_positioning.json"
        raw=json.dumps(dict(schema="binance-positioning-source-v1",contract="USD-M BTCUSDT",
                            period=current,fields=list(FIELDS),rows=product,source_days=sources,
                            timestamp_convention="Naive source timestamps interpreted as UTC; label and publication timing unverified.",
                            research_eligible=False,availability_time_verified=False),
                       allow_nan=False,separators=(",",":")).encode()
        with (WORK/name).open("xb") as out:out.write(raw)
        months.append(dict(period=current,file=name,sha256=sha(raw),bytes=len(raw),rows=len(product),
                           source_days=len(sources)))
    while d<END:
        label=d.isoformat()
        month=label[:7]
        if month!=current:
            flush()
            current=month
            product=[]
            sources=[]
        name="BTCUSDT-metrics-"+label+".zip"
        raw,h=read_cached_archive((NOV_ROOT if d>=NOV else ROOT)/label,BASE+name,name)
        if h!=prior[label][0]:raise ValueError("prior source changed")
        parsed,q,header=parse(rows(raw,name),d)
        if q["oi_valid_slots"]!=prior[label][1]:raise ValueError("prior OI valid count changed")
        headers.setdefault(tuple(header),[]).append(label)
        totals.update(q)
        product.extend(parsed)
        sources.append(dict(date=label,source_sha256=h))
        daily.append(dict(date=label,source_sha256=h,counts=q))
        d+=timedelta(days=1)
    flush()
    if totals["oi_valid_slots"]!=305670 or totals["occupied_slots"]+totals["absent_slots"]!=306144 or len(months)!=35:
        raise ValueError("total coverage")
    metrics=dict(self_test_pass=True,source_days_verified=len(daily),monthly_products=len(months),
                 expected_slots=306144,distinct_headers=len(headers),**totals)
    with (WORK/"positioning_source_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(metrics=metrics,months=months,days=daily,
                       headers=[dict(columns=list(k),dates=v) for k,v in headers.items()],
                       research_eligible=False,availability_time_verified=False,
                       limitations=["Ratios preserve source column names; definitions, timing and unit semantics not independently certified.",
                       "Ratios are not position sizes or net capital. Zero numerators not inferred; recorded zeros separately counted.",
                       "Field-level duplicate conflicts become null; no gap filling, no timestamp shift.",
                       "The earlier taker-ratio candle alignment varied by date; no global shift is applied."]),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
