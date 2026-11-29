"""Explore21 independent on-chain acquisition. No outcome evaluation or PIT claims."""
import argparse
from datetime import date,timedelta
from decimal import Decimal
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlencode
from acquisition_dates import last_completed_utc_date
from research_daily_usd import fetch
from spot_hourly_archive import write_once,json_bytes,utc,sha

BASE="https://data.explore21.com/v1/metrics/"
CHART="https://charts.explore21.com/"
LICENSE="https://creativecommons.org/licenses/by/4.0/"
DATA=Path(__file__).resolve().parent/"data"
FIRST=date(2011,8,18)
SPLIT=date(2024,1,1)
CAP=8*1024*1024
# Explicit source-defined columns; price overlays retained in raw bytes only.
HODL=("age_lt_1d_pct","age_1d_1w_pct","age_1w_1m_pct","age_1m_3m_pct",
      "age_3m_6m_pct","age_6m_12m_pct","age_1y_2y_pct","age_2y_3y_pct",
      "age_3y_5y_pct","age_5y_7y_pct","age_7y_10y_pct","age_gt_10y_pct")
METRICS={
    "bitcoin-realized-cap":("realized_cap_usd","market_cap_usd"),
    "bitcoin-realized-price":("realized_price_usd","sth_realized_price_usd"),
    "bitcoin-percent-supply-in-profit":("percent_supply_in_profit",),
    "bitcoin-realized-profit-loss":("realized_profit_usd","realized_loss_usd"),
    "bitcoin-hodl-waves":HODL,
    "bitcoin-puell-multiple":("puell_multiple","issuance_btc","issuance_usd","issuance_usd_365d_avg"),
}
STARTS={"bitcoin-hodl-waves":date(2009,1,3),"bitcoin-puell-multiple":date(2012,8,16)}
OVERLAY={"bitcoin-realized-price","bitcoin-percent-supply-in-profit","bitcoin-puell-multiple"}

def unique_object(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("Duplicate JSON key")
        out[k]=v
    return out

def bounds(metric,through):
    if metric not in METRICS or type(through) is not date:
        raise ValueError("Unknown metric or cutoff")
    start=STARTS.get(metric,FIRST)
    if not start<=through<=last_completed_utc_date():
        raise ValueError("Completed UTC cutoff required")
    return start

def parse(raw,metric,through):
    start=bounds(metric,through)
    if len(raw)>CAP:
        raise ValueError("Response cap")
    doc=json.loads(raw,parse_float=Decimal,parse_int=int,object_pairs_hook=unique_object)
    if not isinstance(doc,dict) or doc.get("license")!="CC BY 4.0":
        raise ValueError("Unexpected licence or response")
    info=doc.get("metric")
    expected=["date",*METRICS[metric]]+(["btc_close_usd"] if metric in OVERLAY else [])
    if not isinstance(info,dict) or info.get("id")!=metric or info.get("columns")!=expected:
        raise ValueError("Unexpected metric schema")
    if info.get("chart_url")!=CHART+metric or doc.get("chart_url")!=CHART+metric:
        raise ValueError("Unexpected attribution URL")
    version=info.get("method_version")
    block=doc.get("as_of_block")
    if type(version) is not int or version<1 or type(block) is not int or block<1:
        raise ValueError("Method or chain height unavailable")
    credit=doc.get("attribution")
    if not isinstance(credit,str) or "Explore21" not in credit or len(credit)>512:
        raise ValueError("Missing attribution")
    source=doc.get("data")
    if not isinstance(source,list) or not source or len(source)>(through-start).days+1:
        raise ValueError("Unexpected row count")
    rows={}
    for row in source:
        if not isinstance(row,dict) or set(row)-set(expected) or not isinstance(row.get("date"),str):
            raise ValueError("Unexpected row")
        d=date.fromisoformat(row["date"])
        if d.isoformat()!=row["date"] or not start<=d<=through or (rows and d<=next(reversed(rows))):
            raise ValueError("Duplicate, unordered or out-of-window date")
        vals={}
        for k in METRICS[metric]:
            v=row.get(k)
            if v is None:
                continue
            if type(v) not in (int,Decimal):
                raise ValueError("Unexpected numeric type")
            n=Decimal(v)
            # Loss may be signed by publisher; never normalize silently.
            if not n.is_finite() or len(str(v))>128 or (n<0 and k!="realized_loss_usd"):
                raise ValueError("Invalid value")
            if k.endswith("_pct") and n>100:
                raise ValueError("Invalid percentage")
            vals[k]=str(v)
        rows[d]=vals
    return rows,{"method_version":version,"as_of_block":block,"attribution":credit,
                 "chart_url":CHART+metric,"license":LICENSE}

def run(data,through,metrics=tuple(METRICS),getter=fetch,wait=sleep):
    data=Path(data)
    if not metrics or len(set(metrics))!=len(metrics) or len(metrics)>len(METRICS):
        raise ValueError("Invalid metric selection")
    for metric in metrics:
        bounds(metric,through)
    reports=[]
    for i,metric in enumerate(metrics):
        start=bounds(metric,through)
        url=BASE+metric+"?"+urlencode({"from":start.isoformat(),"to":through.isoformat()})
        if i:
            wait(3)
        raw=getter(url,CAP)
        rows,info=parse(raw,metric,through)
        h=sha(raw)
        source={**info,"url":url,"sha256":h,"bytes":len(raw),"retrieved_utc":utc()}
        root=data/"acquisition_sources"/"explore21_v1"/metric
        write_once(root/("source-"+h+".json"),raw)
        receipt=json_bytes(source)
        write_once(root/("receipt-"+sha(receipt)+".json"),receipt)
        for zone,a,b in (("pre2024",start,min(SPLIT,through+timedelta(days=1))),
                         ("post2023",max(SPLIT,start),through+timedelta(days=1))):
            if a>=b:
                continue
            dates=[a+timedelta(days=j) for j in range((b-a).days)]
            cols={}
            coverage={}
            for k in METRICS[metric]:
                vals={d.isoformat():rows[d][k] for d in dates if k in rows.get(d,{})}
                cols[k]=vals
                coverage[k]={"expected":len(dates),"valid":len(vals),
                             "first":min(vals,default=None),"last":max(vals,default=None),
                             "missing_dates":[d.isoformat() for d in dates if d.isoformat() not in vals]}
            target=data/("acquisition_pre2024" if zone=="pre2024" else "acquisition_post2023")/"explore21_v1"/metric
            payload=json_bytes({"schema":"explore21-source-v1","metric":metric,"source":source,
                                "start":a.isoformat(),"end_exclusive":b.isoformat(),"series":cols,
                                "research_eligible":False,"availability_time_verified":False})
            write_once(target/("snapshot-"+sha(payload)+".json"),payload)
            report={"metric":metric,"zone":zone,"snapshot_sha256":sha(payload),"source":source,
                    "coverage":coverage,"research_eligible":False,"availability_time_verified":False}
            audit=json_bytes(report)
            write_once(target/("audit-"+sha(audit)+".json"),audit)
            summary={**report,"coverage":{k:{kk:vv for kk,vv in v.items() if kk!="missing_dates"} for k,v in coverage.items()}}
            print(json.dumps(summary),flush=True)
            reports.append(summary)
    return reports

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--through",type=date.fromisoformat,default=last_completed_utc_date())
    p.add_argument("--data",type=Path,default=DATA)
    p.add_argument("--metric",action="append",choices=METRICS)
    a=p.parse_args()
    run(a.data,a.through,tuple(a.metric or METRICS))
