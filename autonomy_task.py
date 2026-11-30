"""Offline Explore21 network source and method metadata audit."""
import json
import sys
from datetime import date,timedelta
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from collect_explore21 import unique_object

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
END=date(2026,11,28)
SPLIT=date(2024,1,1)
CHART="https://charts.explore21.com/"
SPEC={
    "hashrate":("2009-01-14",("hashrate_7d_avg_hashes_per_second","btc_close_usd"),"daily"),
    "mining-difficulty":("2009-01-03",("epoch","difficulty","btc_close_usd"),"epoch"),
    "block-interval":("2009-01-27",("avg_block_interval_seconds",),"epoch"),
    "block-size":("2009-01-03",("avg_block_size_bytes","avg_block_weight_wu"),"daily"),
    "transactions-per-day":("2009-01-03",("transactions",),"daily"),
    "mvrv-z-score":("2011-09-16",("mvrv_z_score","btc_close_usd"),"daily"),
}

def load(raw):
    return json.loads(raw,parse_float=Decimal,object_pairs_hook=unique_object)

def metadata(doc,metric):
    if not isinstance(doc,dict) or doc.get("license")!="CC BY 4.0" or doc.get("chart_url")!=CHART+metric:
        raise ValueError("source identity")
    credit=doc.get("attribution")
    if not isinstance(credit,str) or "Explore21" not in credit or len(credit)>512:
        raise ValueError("source attribution")

def dated(v):
    if not isinstance(v,str):
        raise ValueError("date type")
    d=date.fromisoformat(v)
    if d.isoformat()!=v:
        raise ValueError("date format")
    return d

def changelog(raw,metric,version):
    doc=load(raw)
    metadata(doc,metric)
    if doc.get("id")!=metric or type(doc.get("method_version")) is not int or doc["method_version"]!=version:
        raise ValueError("method mismatch")
    changes=doc["changes"]
    if not isinstance(changes,list) or not 1<=len(changes)<=100:
        raise ValueError("method change count")
    vs=[]
    ds=[]
    for x in changes:
        v=x["version"]
        if type(v) is not int or not 1<=v<=version or not isinstance(x["summary"],str) or not 0<len(x["summary"])<=10000:
            raise ValueError("change schema")
        vs.append(v)
        ds.append(dated(x["date"]))
    if vs!=list(range(version,0,-1)) or ds!=sorted(ds,reverse=True):
        raise ValueError("method history order or gap")
    return doc

def parse(raw,key):
    start,cols,cadence=SPEC[key]
    start=date.fromisoformat(start)
    metric="bitcoin-"+key
    doc=load(raw)
    metadata(doc,metric)
    info=doc["metric"]
    if info.get("id")!=metric or info.get("chart_url")!=CHART+metric or info.get("columns")!=["date",*cols]:
        raise ValueError("metric columns")
    version,block=info.get("method_version"),doc.get("as_of_block")
    if type(version) is not int or not 1<=version<=100 or type(block) is not int or block<=0:
        raise ValueError("source metadata")
    source=doc["data"]
    if not isinstance(source,list) or not 1<=len(source)<=(END-start).days+1:
        raise ValueError("row count")
    rows={}
    for row in source:
        if not isinstance(row,dict) or set(row)-{"date",*cols}:
            raise ValueError("row columns")
        d=dated(row["date"])
        if not start<=d<=END or (rows and d<=next(reversed(rows))):
            raise ValueError("date order/scope")
        vals={}
        for k in cols:
            v=row.get(k)
            if v is None:
                vals[k]=None
                continue
            if type(v) not in (int,Decimal) or len(str(v))>128:
                raise ValueError("numeric type")
            n=Decimal(v)
            if not n.is_finite() or (n<0 and k!="mvrv_z_score"):
                raise ValueError("numeric domain")
            if k in ("epoch","transactions") and n!=n.to_integral_value():
                raise ValueError("integer count")
            if k in ("difficulty","avg_block_interval_seconds","btc_close_usd") and n<=0:
                raise ValueError("positive value required")
            if k=="avg_block_weight_wu" and n>4000000:
                raise ValueError("block weight")
            vals[k]=str(v)
        rows[d]=vals
    return rows,dict(method_version=version,as_of_block=block,attribution=doc["attribution"],chart_url=doc["chart_url"],license=doc["license"])

def audit(rows,key):
    start,cols,cadence=SPEC[key]
    start=date.fromisoformat(start)
    chosen=[k for k in cols if k!="btc_close_usd"]
    q=dict(rows=len(rows),first_date=int(min(rows).strftime("%Y%m%d")),last_date=int(max(rows).strftime("%Y%m%d")),
           method_columns=len(chosen),last_observation_lag_days=(END-max(rows)).days)
    detail={}
    if cadence=="daily":
        for label,a,b in (("all",start,END),("pre2024",start,SPLIT-timedelta(days=1)),("post2023",max(start,SPLIT),END)):
            expected={a+timedelta(days=i) for i in range((b-a).days+1)}
            q[label+"_expected_days"]=len(expected)
            q[label+"_row_days"]=len(expected&rows.keys())
            for k in chosen:
                missing=sorted(d.isoformat() for d in expected if d not in rows or rows[d][k] is None)
                detail[label+"_"+k+"_missing_dates"]=missing
                q[label+"_"+k+"_valid"]=len(expected)-len(missing)
    else:
        for k in chosen:
            q[k+"_non_null"]=sum(v[k] is not None for v in rows.values())
        ds=list(rows)
        q["max_epoch_spacing_days"]=max(((b-a).days for a,b in zip(ds,ds[1:])),default=0)
        if "epoch" in chosen:
            es=[int(Decimal(v["epoch"])) for v in rows.values() if v["epoch"] is not None]
            if len(es)!=len(rows) or es!=sorted(set(es)):
                raise ValueError("epoch identity")
            q["first_epoch"]=es[0]
            q["last_epoch"]=es[-1]
            q["missing_epoch_ids"]=es[-1]-es[0]+1-len(es)
            detail["missing_epoch_ids"]=sorted(set(range(es[0],es[-1]+1))-set(es))
    return q,detail

def self_test():
    k="mvrv-z-score"
    metric="bitcoin-"+k
    meta=dict(license="CC BY 4.0",attribution="Explore21",chart_url=CHART+metric)
    doc=dict(meta,metric=dict(id=metric,chart_url=CHART+metric,columns=["date","mvrv_z_score","btc_close_usd"],method_version=1),
             as_of_block=1,data=[dict(date="2026-11-27",mvrv_z_score=-0.5,btc_close_usd=10)])
    rows,info=parse(json.dumps(doc).encode(),k)
    assert len(rows)==1 and info["method_version"]==1
    c=dict(meta,id=metric,method_version=1,changes=[dict(version=1,date="2026-11-18",summary="initial")])
    assert changelog(json.dumps(c).encode(),metric,1)["method_version"]==1
    doc["data"]*=2
    try:parse(json.dumps(doc).encode(),k)
    except ValueError:pass
    else:raise AssertionError("duplicate accepted")
    q,_=audit({date(2009,1,3):{"epoch":"0","difficulty":"1","btc_close_usd":None},date(2009,2,1):{"epoch":"2","difficulty":"2","btc_close_usd":None}},"mining-difficulty")
    assert q["missing_epoch_ids"]==1

def run():
    self_test()
    body=read(APP/"autonomy_explore21_network_plan.json",262144)
    plan=json.loads(body)
    pin=json.loads(read(APP/"autonomy_explore21_network_receipts.json",262144))
    if sha(body)!=pin["manifest_sha256"]:
        raise ValueError("manifest digest")
    entries={x["id"]:x for x in plan["items"]}
    pins={x["id"]:x for x in pin["items"]}
    expected={"explore21-"+kind+"-bitcoin-"+k for k in SPEC for kind in ("full","method")}
    if set(entries)!=expected or set(pins)!=expected or len(plan["items"])!=12 or len(pin["items"])!=12:
        raise ValueError("scope")
    metrics=dict(self_test_pass=True,resources_verified=0,valid_series=0,method_links_verified=0)
    report={}
    epoch_dates={}
    for key,(start,cols,cadence) in SPEC.items():
        ids={kind:"explore21-"+kind+"-bitcoin-"+key for kind in ("full","method")}
        bodies={kind:resource(CACHE,entries[i],pins[i]) for kind,i in ids.items()}
        metrics["resources_verified"]+=2
        rows,info=parse(bodies["full"],key)
        q,detail=audit(rows,key)
        metrics["valid_series"]+=1
        c=changelog(bodies["method"],"bitcoin-"+key,info["method_version"])
        metrics["method_links_verified"]+=1
        q["method_version"]=info["method_version"]
        q["as_of_block"]=info["as_of_block"]
        q["method_changes"]=len(c["changes"])
        if cadence=="epoch":
            epoch_dates[key]=set(rows)
        prefix=key.replace("-","_")
        metrics.update({prefix+"_"+k:v for k,v in q.items()})
        product=dict(schema="explore21-network-source-v1",metric="bitcoin-"+key,cadence=cadence,source=info,
                     source_hashes={kind:pins[i]["sha256"] for kind,i in ids.items()},accessed="2026-11-30",
                     method_history=c,quality=q,missing=detail,
                     rows=[dict(date=d.isoformat(),**{k:v for k,v in row.items() if k!="btc_close_usd"}) for d,row in rows.items()],
                     research_eligible=False,availability_time_verified=False)
        with (WORK/(key+".json")).open("x",encoding="utf-8") as out:
            json.dump(product,out,allow_nan=False)
        report[key]=dict(quality=q,missing=detail)
    a,b=epoch_dates["mining-difficulty"],epoch_dates["block-interval"]
    metrics["epoch_date_common"]=len(a&b)
    metrics["difficulty_only_dates"]=len(a-b)
    metrics["interval_only_dates"]=len(b-a)
    with (WORK/"explore21_network_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(metrics=metrics,series=report,research_eligible=False,availability_time_verified=False),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
