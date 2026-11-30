"""Diagnose two previously rejected taker API bodies; no new download or timestamp shift."""
import json
import sys
from datetime import date,timedelta
from decimal import Decimal,localcontext
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from collect_explore21 import unique_object
from binance_minute import ms,next_month

APP=Path(__file__).resolve().parent
PRIOR=Path("/prior")
WORK=Path("/work")
CACHE=Path("/market/autonomous_sources")
CAT="autonomy-binance-positioning-api-verify-001"
SOURCE="autonomy-binance-positioning-extract-001"
CURRENT="autonomy-binance-taker-diagnose-001"
CAP=16*1024*1024
FIRST=date(2024,1,1)
END=date(2026,11,29)
STEP=300000
OI=("sum_open_interest","sum_open_interest_value")
RATIOS=("count_toptrader_long_short_ratio","sum_toptrader_long_short_ratio","count_long_short_ratio","sum_taker_long_short_vol_ratio")
FIELDS=OI+RATIOS
EXPECTED=(305670,305670,305953,305979,305988,306014)
ENDPOINTS={
 "openInterestHist":(("sumOpenInterest",OI[0]),("sumOpenInterestValue",OI[1])),
 "globalLongShortAccountRatio":(("longShortRatio",RATIOS[2]),),
 "takerlongshortRatio":(("buySellRatio",RATIOS[3]),),
}

def read_doc(job,name):
    raw=read(PRIOR/job/name,CAP)
    obj=json.loads(raw,object_pairs_hook=unique_object)
    if obj.get("research_eligible") is not False:raise ValueError("source admission")
    return obj,sha(raw),len(raw)

def decimal(s,positive=True):
    if not isinstance(s,str) or len(s)>128:raise ValueError("source decimal")
    d=Decimal(s)
    if not d.is_finite() or d<0 or (positive and d==0):raise ValueError("decimal range")
    return d

def match(a,b):
    # Symmetric relative discrepancy, no directional denominator choice.
    scale=max(abs(a),abs(b))
    e=abs(a-b)/scale if scale else Decimal(0)
    return (a==b,e<=Decimal(".001"),e<=Decimal(".01"))

def compare(api,archive,field,lo,hi):
    shifts=(-1,0,1)
    common=[t for t in sorted(api) if all(lo<=t+s*STEP<hi and
            archive.get(t+s*STEP,{}).get(field) is not None for s in shifts)]
    result={"common":len(common)}
    with localcontext() as ctx:
        ctx.prec=40
        for s,label in zip(shifts,("minus","zero","plus")):
            sums=[0,0,0]
            for t in common:
                a=api[t]
                b=decimal(archive[t+s*STEP][field])
                for i,v in enumerate(match(a,b)):sums[i]+=v
            for k,v in zip(("exact","within_01pct","within_1pct"),sums):
                result[label+"_"+k]=v
    return result


def flexible_decimal(x,positive):
    # JSON numeric tokens are read as Decimal, not binary floats.
    if isinstance(x,str):
        return decimal(x,positive)
    if type(x) not in (int,Decimal):raise ValueError("numeric type")
    return decimal(str(x),positive)

def diagnose(data,lo,hi):
    q=Counter()
    seen={}
    invalid=set()
    last=None
    if not isinstance(data,list) or not 1<=len(data)<=500:
        return {},[],{"invalid_body_shape":1}
    q["source_rows"]=len(data)
    for row in data:
        if not isinstance(row,dict):
            q["non_object_rows"]+=1
            continue
        if not set(("timestamp","buySellRatio","buyVol","sellVol"))<=set(row):
            q["missing_field_rows"]+=1
            continue
        t=row["timestamp"]
        if type(t) is not int:
            q["timestamp_wrong_type"]+=1
            continue
        if not lo<=t<hi:
            q["outside_day_rows"]+=1
            continue
        if t%STEP:
            q["offgrid_rows"]+=1
            continue
        if last is not None and t<last:q["backward_rows"]+=1
        last=t
        if t in seen or t in invalid:q["duplicate_timestamp_rows"]+=1
        if "symbol" in row and row["symbol"]!="BTCUSDT":
            q["wrong_symbol_rows"]+=1
            invalid.add(t)
            continue
        try:
            if any(not isinstance(row[k],str) for k in ("buySellRatio","buyVol","sellVol")):q["numeric_not_string_rows"]+=1
            ratio=flexible_decimal(row["buySellRatio"],True)
            buy=flexible_decimal(row["buyVol"],False)
            sell=flexible_decimal(row["sellVol"],False)
        except (ValueError,ArithmeticError,TypeError):
            q["invalid_numeric_rows"]+=1
            invalid.add(t)
            continue
        val=(ratio,buy,sell)
        if t in seen and seen[t]!=val:
            q["conflicting_timestamp_rows"]+=1
            invalid.add(t)
        else:seen[t]=val
    q["quarantined_slots"]=len(invalid)
    accepted={t:v for t,v in seen.items() if t not in invalid}
    q["accepted_slots"]=len(accepted)
    q["missing_slots"]=288-len(accepted)
    out=[]
    with localcontext() as ctx:
        ctx.prec=40
        for t,(ratio,buy,sell) in sorted(accepted.items()):
            if sell>0:
                q["volume_ratio_comparable"]+=1
                q["volume_ratio_within_01pct"]+=int(match(buy/sell,ratio)[1])
            else:q["zero_sell_slots"]+=1
            out.append(dict(timestamp=t,buySellRatio=str(ratio),buyVol=str(buy),sellVol=str(sell)))
    return {t:v[0] for t,v in accepted.items()},out,dict(q)

def strict_failure(data,lo,hi):
    # Reproduce the prior verifier's first rejection without exposing source values.
    if not isinstance(data,list) or not 1<=len(data)<=500:return 1
    last=-1
    for row in data:
        if not isinstance(row,dict) or "timestamp" not in row:return 2
        t=row["timestamp"]
        if type(t) is not int:return 3
        if not lo<=t<hi:return 4
        if t%STEP:return 5
        if t==last:return 6
        if t<last:return 7
        last=t
        if not set(("buySellRatio","buyVol","sellVol"))<=set(row):return 8
        if any(not isinstance(row[k],str) for k in ("buySellRatio","buyVol","sellVol")):return 9
        try:
            ratio=decimal(row["buySellRatio"])
            buy,sell=decimal(row["buyVol"],False),decimal(row["sellVol"],False)
        except (ValueError,ArithmeticError,TypeError):return 10
    return 0

def self_test():
    t=ms(date(2026,11,27))
    a=dict(timestamp=t,buySellRatio="2",buyVol="4",sellVol="2")
    b=dict(a,timestamp=t+STEP)
    assert strict_failure([a,a],t,t+86400000)==6
    assert strict_failure([b,a],t,t+86400000)==7
    vals,out,q=diagnose([a,b,a],t,t+86400000)
    assert len(vals)==2 and q["backward_rows"]==1 and q["duplicate_timestamp_rows"]==1
    vals,out,q=diagnose([a,dict(a,buySellRatio="3"),b],t,t+86400000)
    assert len(vals)==1 and q["conflicting_timestamp_rows"]==1 and t not in vals
    assert diagnose([dict(a,buySellRatio=Decimal("2"))],t,t+86400000)[0][t]==Decimal(2)

def run():
    self_test()
    cat,ch,_=read_doc(CAT,"unified_source_catalog.json")
    if len(cat["entries"])!=34 or cat["failures"]:raise ValueError("catalog scope")
    ids={e["id"]:e for e in cat["entries"]}
    if len(ids)!=34:raise ValueError("duplicate catalog")
    for key in ("binance_positioning_partitions","binance_positioning_api_audit","binance_positioning_api_sample"):
        e=ids[key]
        raw=read(PRIOR/e["job"]/e["file"],CAP)
        if sha(raw)!=e["sha256"] or len(raw)!=e["bytes"] or e["research_eligible"] is not False:
            raise ValueError("catalog linkage")
    old,_,_=read_doc(CAT,"binance_positioning_api_audit.json")
    if old["metrics"]["api_valid_responses"]!=4:raise ValueError("prior audit")
    index,_,_=read_doc(CAT,"binance_positioning_partition_index.json")
    p=[p for p in index["partitions"] if p["period"]=="2026-11"]
    if len(p)!=1 or p[0]["file"]!="2026-11_positioning.json" or p[0]["job"]!=SOURCE:
        raise ValueError("partition identity")
    obj,h,n=read_doc(SOURCE,p[0]["file"])
    if h!=p[0]["sha256"] or n!=p[0]["bytes"]:raise ValueError("November digest")
    arc={r["interpreted_utc_ms"]:r for r in obj["rows"]}
    rawplan=read(APP/"autonomy_positioning_api_plan.json",262144)
    plan=json.loads(rawplan,object_pairs_hook=unique_object)
    receipt=json.loads(read(APP/"autonomy_positioning_api_receipts.json",262144),object_pairs_hook=unique_object)
    pp={x["id"]:x for x in plan["items"]}
    rr={x["id"]:x for x in receipt["items"]}
    if sha(rawplan)!=receipt["manifest_sha256"] or len(pp)!=6 or len(rr)!=6 or pp.keys()!=rr.keys():raise ValueError("manifest")
    metrics=dict(self_test_pass=True,resources_verified=0,prior_catalog_links_verified=3)
    products=[]
    diagnostics=[]
    for d in (date(2026,11,27),date(2026,11,28)):
        label=d.isoformat()
        lo,hi=ms(d),ms(d+timedelta(days=1))
        key="binance-positioning-api-takerlongshortRatio-"+label
        url="https://fapi.binance.com/futures/data/takerlongshortRatio?symbol=BTCUSDT&period=5m&limit=500&startTime="+str(lo)+"&endTime="+str(hi-1)
        if pp[key]["url"]!=url:raise ValueError("source URL")
        raw=resource(CACHE,pp[key],rr[key])
        metrics["resources_verified"]+=1
        data=json.loads(raw,object_pairs_hook=unique_object,parse_float=Decimal)
        api,out,q=diagnose(data,lo,hi)
        q["prior_first_rejection_code"]=strict_failure(data,lo,hi)
        comp=compare(api,arc,RATIOS[3],lo,hi)
        pre="d"+label.replace("-","")+"_"
        for k,v in {**q,**comp}.items():metrics[pre+k]=v
        diagnostics.append(dict(date=label,source_sha256=sha(raw),counts=q,comparison=comp))
        products.append(dict(date=label,source_sha256=sha(raw),rows=out))
    def write(name,obj):
        raw=json.dumps(obj,allow_nan=False,separators=(",",":")).encode()
        with (WORK/name).open("xb") as out:out.write(raw)
        return sha(raw),len(raw)
    entries=list(cat["entries"])
    def add(key,name,obj,kind,coverage):
        if key in ids:raise ValueError("entry identity")
        h,n=write(name,obj)
        entries.append(dict(id=key,job=CURRENT,file=name,sha256=h,bytes=n,kind=kind,coverage=coverage,
                            checkpoint="DATA-91",research_eligible=False,availability_time_verified=False,
                            limitation="Two recent API snapshots, conflicting/invalid rows quarantined, no historical clock proof."))
    metrics["accepted_slots"]=sum(len(x["rows"]) for x in products)
    metrics["indexed_entries"]=36
    metrics["research_eligible_entries"]=0
    add("binance_taker_api_diagnosed_sample","binance_taker_api_diagnosed_sample.json",
        dict(schema="binance-taker-api-diagnosed-v1",responses=products,research_eligible=False,availability_time_verified=False),
        "product",dict(rows=metrics["accepted_slots"]))
    add("binance_taker_api_diagnosis","binance_taker_api_diagnosis.json",
        dict(metrics=metrics,diagnostics=diagnostics,research_eligible=False,availability_time_verified=False,
             rejection_codes={"0":"strict parser passes","1":"body shape","2":"timestamp absent","3":"timestamp type","4":"outside date",
                              "5":"off-grid","6":"duplicate adjacent timestamp","7":"backward order","8":"missing value field",
                              "9":"numeric field not string","10":"invalid numeric range or syntax"},
             limitations=["Source row order diagnostic only. Exact duplicates may be deduplicated; conflicting slots quarantined.",
                          "Compare on equal within-day support, no shift applied. No historical or research eligibility proof."]),
        "audit",metrics)
    write("unified_source_catalog.json",dict(cat,entries=entries,parent_catalog_sha256=ch,metrics=metrics,
          limitations=cat["limitations"]+["Added bounded taker response diagnosis, rechecked relevant three catalog links only; earlier catalog preserved."]))
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
