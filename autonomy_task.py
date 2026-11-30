"""Audit recent archive/API alignment and index verified positioning partitions."""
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
CAT="autonomy-binance-reference-consolidate-001"
SOURCE="autonomy-binance-positioning-extract-001"
CURRENT="autonomy-binance-positioning-api-verify-001"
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

def self_test():
    assert match(Decimal("1.00"),Decimal("1"))==(True,True,True)
    assert match(Decimal("1"),Decimal("2"))==(False,False,False)
    arc={i*STEP:{"x":str(i+1)} for i in range(5)}
    q=compare({STEP:Decimal(1),2*STEP:Decimal(2),3*STEP:Decimal(3)},arc,"x",0,5*STEP)
    assert q["common"]==3 and q["minus_exact"]==3 and q["zero_exact"]==0

def run():
    self_test()
    cat,ch,_=read_doc(CAT,"unified_source_catalog.json")
    if len(cat["entries"])!=30 or cat["failures"]:raise ValueError("catalog scope")
    entries=list(cat["entries"])
    ids=set()
    for e in entries:
        if e["id"] in ids or e["research_eligible"] is not False or e["availability_time_verified"] is not False:
            raise ValueError("catalog identity")
        ids.add(e["id"])
        for k in ("job","file"):
            if Path(e[k]).name!=e[k] or e[k] in (".",".."):raise ValueError("catalog path")
        raw=read(PRIOR/e["job"]/e["file"],CAP)
        if sha(raw)!=e["sha256"] or len(raw)!=e["bytes"]:raise ValueError("catalog hash")
    audit,ah,an=read_doc(SOURCE,"positioning_source_audit.json")
    if audit["metrics"]["occupied_slots"]!=306014 or len(audit["months"])!=35 or len(audit["days"])!=1063:
        raise ValueError("source scope")
    days={x["date"]:x for x in audit["days"]}
    counts=Counter()
    total_rows=0
    november={}
    partitions=[]
    month=FIRST
    for p in audit["months"]:
        period=month.isoformat()[:7]
        stop=min(next_month(month),END)
        if p["period"]!=period or p["file"]!=period+"_positioning.json":
            raise ValueError("partition identity")
        obj,h,n=read_doc(SOURCE,p["file"])
        if h!=p["sha256"] or n!=p["bytes"] or obj["schema"]!="binance-positioning-source-v1" or obj["period"]!=period or obj["fields"]!=list(FIELDS) or obj["availability_time_verified"] is not False:
            raise ValueError("partition hash/schema")
        source_days=[dict(date=(month+timedelta(days=i)).isoformat()) for i in range((stop-month).days)]
        for sd in source_days:sd["source_sha256"]=days[sd["date"]]["source_sha256"]
        if source_days!=obj["source_days"] or len(source_days)!=p["source_days"]:
            raise ValueError("partition source links")
        times=[]
        daily=Counter()
        for row in obj["rows"]:
            t=row["interpreted_utc_ms"]
            if type(t) is not int or not ms(month)<=t<ms(stop) or t%STEP:raise ValueError("partition grid")
            times.append(t)
            daily[(t-ms(month))//86400000]+=1
            if (row[OI[0]] is None)!=(row[OI[1]] is None):raise ValueError("OI pair")
            for k in FIELDS:
                if row[k] is not None:
                    decimal(row[k],positive=k in OI)
                    counts[k]+=1
            if period=="2026-11":november[t]=row
        if times!=sorted(set(times)) or len(times)!=p["rows"]:raise ValueError("partition count")
        for i,sd in enumerate(source_days):
            if daily[i]!=days[sd["date"]]["counts"]["occupied_slots"]:raise ValueError("daily coverage")
        total_rows+=len(times)
        partitions.append(dict(p,job=SOURCE))
        month=next_month(month)
    if month!=date(2026,12,1) or total_rows!=306014 or tuple(counts[k] for k in FIELDS)!=EXPECTED:
        raise ValueError("positioning coverage")
    rawplan=read(APP/"autonomy_positioning_api_plan.json",262144)
    plan=json.loads(rawplan,object_pairs_hook=unique_object)
    receipt=json.loads(read(APP/"autonomy_positioning_api_receipts.json",262144),object_pairs_hook=unique_object)
    pp={x["id"]:x for x in plan["items"]}
    rr={x["id"]:x for x in receipt["items"]}
    if sha(rawplan)!=receipt["manifest_sha256"] or len(pp)!=6 or len(rr)!=6 or pp.keys()!=rr.keys():
        raise ValueError("API manifest")
    metrics=dict(self_test_pass=True,previous_catalog_entries_verified=30,monthly_products_verified=35,
                 positioning_rows=total_rows,api_resources_verified=0,api_valid_responses=0)
    diagnostics=[]
    api_products=[]
    for day in (date(2026,11,27),date(2026,11,28)):
        label=day.isoformat()
        lo,hi=ms(day),ms(day+timedelta(days=1))
        for ep,mapping in ENDPOINTS.items():
            key="binance-positioning-api-"+ep+"-"+label
            url="https://fapi.binance.com/futures/data/"+ep+"?symbol=BTCUSDT&period=5m&limit=500&startTime="+str(lo)+"&endTime="+str(hi-1)
            if pp[key]["url"]!=url:raise ValueError("endpoint scope")
            raw=resource(CACHE,pp[key],rr[key])
            metrics["api_resources_verified"]+=1
            prefix=ep+"_"+label.replace("-","")
            try:
                data=json.loads(raw,object_pairs_hook=unique_object)
                if not isinstance(data,list) or not 1<=len(data)<=500:raise ValueError("API shape")
                fields={archive:{} for api,archive in mapping}
                last=-1
                volumes_valid=volume_matches=account_sum_valid=account_sum_matches=0
                output=[]
                for row in data:
                    t=row["timestamp"]
                    if type(t) is not int or not lo<=t<hi or t%STEP or t<=last:raise ValueError("API grid")
                    last=t
                    if ep!="takerlongshortRatio" and row.get("symbol")!="BTCUSDT":raise ValueError("API symbol")
                    for api,archive in mapping:
                        fields[archive][t]=decimal(row[api])
                    if ep=="takerlongshortRatio":
                        buy,sell=decimal(row["buyVol"],False),decimal(row["sellVol"],False)
                        if sell>0:
                            with localcontext() as ctx:
                                ctx.prec=40
                                volumes_valid+=1
                                volume_matches+=match(buy/sell,fields[RATIOS[3]][t])[1]
                    if ep=="globalLongShortAccountRatio":
                        a,b=decimal(row["longAccount"],False),decimal(row["shortAccount"],False)
                        if a<=1 and b<=1:
                            account_sum_valid+=1
                            account_sum_matches+=abs(a+b-1)<=Decimal(".001")
                    output.append(row)
                result=dict(endpoint=ep,date=label,source_sha256=sha(raw),valid_rows=len(output),
                            missing_slots=288-len(output),comparisons={})
                metrics[prefix+"_rows"]=len(output)
                if ep=="takerlongshortRatio":
                    result.update(volume_ratio_valid=volumes_valid,volume_ratio_within_01pct=volume_matches)
                    metrics[prefix+"_volume_ratio_valid"]=volumes_valid
                    metrics[prefix+"_volume_ratio_within_01pct"]=volume_matches
                if ep=="globalLongShortAccountRatio":
                    result.update(account_sum_valid=account_sum_valid,account_sum_within_01pct=account_sum_matches)
                for field,values in fields.items():
                    q=compare(values,november,field,lo,hi)
                    result["comparisons"][field]=q
                    for k,v in q.items():metrics[prefix+"_"+field+"_"+k]=v
                diagnostics.append(result)
                api_products.append(dict(endpoint=ep,date=label,source_sha256=sha(raw),rows=output))
                metrics["api_valid_responses"]+=1
            except (ValueError,TypeError,KeyError,ArithmeticError) as exc:
                diagnostics.append(dict(endpoint=ep,date=label,source_sha256=sha(raw),error_type=type(exc).__name__))
                metrics[prefix+"_invalid_response"]=True
    def write(name,obj):
        payload=json.dumps(obj,allow_nan=False,separators=(",",":")).encode()
        with (WORK/name).open("xb") as out:out.write(payload)
        return sha(payload),len(payload)
    def add(key,job,name,h,n,kind,coverage,point):
        if key in ids:raise ValueError("duplicate entry")
        ids.add(key)
        entries.append(dict(id=key,job=job,file=name,sha256=h,bytes=n,kind=kind,coverage=coverage,checkpoint=point,
                           research_eligible=False,availability_time_verified=False,
                           limitation="Current source snapshot; historical label mapping and publication timing unverified."))
    name="binance_positioning_partition_index.json"
    h,n=write(name,dict(schema="binance-positioning-partition-index-v1",partitions=partitions,fields=list(FIELDS),
                      rows=total_rows,valid_by_field=dict(counts),research_eligible=False,availability_time_verified=False))
    add("binance_positioning_partitions",CURRENT,name,h,n,"product",dict(partitions=35,rows=total_rows),"DATA-90")
    add("binance_positioning_archive_audit",SOURCE,"positioning_source_audit.json",ah,an,"audit",audit["metrics"],"DATA-88")
    name="binance_positioning_api_sample.json"
    h,n=write(name,dict(schema="binance-positioning-api-sample-v1",responses=api_products,research_eligible=False,availability_time_verified=False))
    add("binance_positioning_api_sample",CURRENT,name,h,n,"product",dict(responses=len(api_products)),"DATA-90")
    metrics.update(indexed_entries=len(entries)+1,research_eligible_entries=0)
    name="binance_positioning_api_audit.json"
    h,n=write(name,dict(metrics=metrics,diagnostics=diagnostics,research_eligible=False,availability_time_verified=False,
                     limitations=["Offset is archive label minus API label; compare same support within each day.",
                     "No global shift selected or applied. Two days do not prove historical semantics or PIT.",
                     "Top trader ratios not cross-interface tested. Source ratios are not capital flows."]))
    add("binance_positioning_api_audit",CURRENT,name,h,n,"audit",metrics,"DATA-90")
    write("unified_source_catalog.json",dict(cat,entries=entries,parent_catalog_sha256=ch,metrics=metrics,
          limitations=cat["limitations"]+["Partition index references all 35 verified monthly files; API sample is not historical timing proof."]))
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
