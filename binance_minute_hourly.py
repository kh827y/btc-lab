"""Offline BTCUSDT spot taker-volume derivation from verified local minute ZIPs.

Do not modify existing archives or use research outcomes. Separate pre/post-2023
products. A valid hourly row requires all 60 distinct aligned minutes.
"""
import argparse
import csv
from datetime import date,timedelta
from decimal import Decimal,localcontext
import json
from pathlib import Path
import zipfile

from acquisition_dates import last_completed_utc_date
from binance_minute import (ROOT as MINUTE_ROOT,FIRST,MINUTE,MAX_BYTES,ms,next_month,
    iter_klines,filename,source,digest)
from binance_spot_hourly import ROOT as COMPACT_ROOT,RECENT_ROOT as COMPACT_RECENT, HOUR,TERMS,obtain
from spot_hourly_archive import write_once,json_bytes

ROOT=MINUTE_ROOT.parent/"binance_minute_hourly_v1"
RECENT_ROOT=ROOT.parent/"acquisition_post2023"/"binance_minute_hourly_v1"
SPLIT=date(2024,1,1)

def load_minute(root,kind,label,start,end):
    path=root/kind/filename(label)
    meta=json.loads(path.with_suffix(".json").read_bytes())
    if (meta.get("schema") not in (1,2) or meta.get("url")!=source(kind,label)
            or meta.get("start")!=start.isoformat() or meta.get("stop")!=end.isoformat()):
        raise ValueError("Minute receipt identity mismatch")
    if path.stat().st_size>MAX_BYTES:
        raise ValueError("Minute ZIP exceeds existing size cap")
    raw=path.read_bytes()
    if digest(raw)!=meta.get("sha256"):
        raise ValueError("Minute ZIP SHA-256 mismatch")
    return raw,meta

def aggregate(raw,label,start,end):
    buckets={}
    rejected=[]
    lo,hi=ms(start),ms(end)
    with localcontext() as ctx:
        ctx.prec=40
        for row in iter_klines(raw,label,start,end,rejected):
            t=int(row[0])
            h=t//HOUR*HOUR
            r=buckets.setdefault(h,[set(),0,Decimal(0),Decimal(0),Decimal(0),Decimal(0)])
            minute=(t-h)//MINUTE
            if minute in r[0]:
                raise ValueError("Duplicate normalized minute")
            r[0].add(minute)
            v,q,b,bq=(Decimal(row[i]) for i in (5,7,9,10))
            count=int(row[8])
            if count==0 and (v!=0 or q!=0):
                raise ValueError("Nonzero volume with zero trades")
            r[1]+=count
            for i,value in enumerate((b,v-b,bq,q-bq),2):
                r[i]+=value
        rows=[]
        incomplete=[]
        for h in range(lo,hi,HOUR):
            r=buckets.get(h)
            if r is None or len(r[0])!=60:
                incomplete.append({"hour_ms":h,"accepted_minutes":len(r[0]) if r else 0})
                continue
            rows.append({"hour_ms":h,"trades":r[1],"buy_btc":str(r[2]),"sell_btc":str(r[3]),
                         "buy_usdt":str(r[4]),"sell_usdt":str(r[5]),"net_usdt":str(r[4]-r[5])})
    return rows,{"expected_hours":(hi-lo)//HOUR,"complete_hours":len(rows),
        "accepted_minutes":sum(len(r[0]) for r in buckets.values()),
        "incomplete_hours":incomplete,"rejected_rows":len(rejected)}

def compare(rows,reference):
    lhs={r["hour_ms"]:r for r in rows}
    rhs={r["hour_ms"]:r for r in reference}
    common=lhs.keys()&rhs.keys()
    mismatched=[]
    keys=("buy_btc","sell_btc","buy_usdt","sell_usdt")
    count_mismatch={k:0 for k in (*keys,"trades")}
    max_scaled={k:Decimal(0) for k in keys}
    max_trade_count_difference=0
    with localcontext() as ctx:
        ctx.prec=40
        for h in sorted(common):
            a,b=lhs[h],rhs[h]
            different=False
            for k in keys:
                av,bv=Decimal(a[k]),Decimal(b[k])
                if av!=bv:
                    count_mismatch[k]+=1
                    different=True
                max_scaled[k]=max(max_scaled[k],abs(av-bv)/max(abs(av),abs(bv),Decimal(1)))
            diff=abs(a["trades"]-b["trades"])
            if diff:
                count_mismatch["trades"]+=1
                different=True
                max_trade_count_difference=max(max_trade_count_difference,diff)
            if different:
                mismatched.append(h)
    return {"common_hours":len(common),"exact_matches":len(common)-len(mismatched),
            "mismatch_hour_ms":mismatched,"field_mismatch_counts":count_mismatch,
            "max_scaled_volume_difference":{k:str(v) for k,v in max_scaled.items()},
            "max_trade_count_difference":max_trade_count_difference,
            "minute_only":len(lhs.keys()-rhs.keys()),"compact_only":len(rhs.keys()-lhs.keys()),
            "compact_only_hour_ms":sorted(rhs.keys()-lhs.keys())}

def plan(root,start,end):
    """Monthly receipt preferred when present (even for a clipped request).
    Daily files are used only if neither monthly ZIP nor receipt exists.
    A corrupt/incomplete monthly pair is not silently replaced.
    """
    cursor=start
    while cursor<end:
        month=cursor.replace(day=1)
        a=max(month,FIRST)
        b=next_month(month)
        label=month.isoformat()[:7]
        path=root/"monthly"/filename(label)
        if b<=last_completed_utc_date()+timedelta(days=1) and (path.exists() or path.with_suffix(".json").exists()):
            stop=min(b,end)
            yield "monthly",label,a,b,cursor,stop
            cursor=stop
        else:
            stop=cursor+timedelta(days=1)
            yield "daily",cursor.isoformat(),cursor,stop,cursor,stop
            cursor=stop

def no_network(*args):
    raise ValueError("Offline mode: compact reference unavailable")

def run(start,end,*,minute_root=MINUTE_ROOT,root=None,compact_root=None):
    if not FIRST<=start<end<=last_completed_utc_date()+timedelta(days=1) or start<SPLIT<end:
        raise ValueError("Invalid completed date range; split at 2024")
    minute_root=Path(minute_root)
    root=Path(root) if root is not None else (ROOT if start<SPLIT else RECENT_ROOT)
    compact_root=Path(compact_root) if compact_root is not None else (COMPACT_ROOT if start<SPLIT else COMPACT_RECENT)
    if root.resolve() in (minute_root.resolve(),compact_root.resolve(),(RECENT_ROOT if start<SPLIT else ROOT).resolve()):
        raise ValueError("Separate output storage required")
    entries=[]
    for kind,label,a,b,clip_a,clip_b in plan(minute_root,start,end):
        item={"kind":kind,"label":label,"start":clip_a.isoformat(),"end_exclusive":clip_b.isoformat(),
              "expected_hours":(ms(clip_b)-ms(clip_a))//HOUR}
        try:
            raw,meta=load_minute(minute_root,kind,label,a,b)
            rows,q=aggregate(raw,label,a,b)
            if q["accepted_minutes"]!=meta.get("rows") or q["rejected_rows"]!=meta.get("rejected_rows",0):
                raise ValueError("Reparsed minute counts disagree with receipt")
            lo,hi=ms(clip_a),ms(clip_b)
            rows=[r for r in rows if lo<=r["hour_ms"]<hi]
            missing=[r for r in q["incomplete_hours"] if lo<=r["hour_ms"]<hi]
            if len(rows)+len(missing)!=item["expected_hours"]:
                raise ValueError("Hourly accounting mismatch")
            product={"schema":"binance-minute-hourly-v1","venue":"binance","symbol":"BTCUSDT",
                "market":"spot","start":item["start"],"end_exclusive":item["end_exclusive"],
                "source_receipt":meta,"source_kind":kind,"source_label":label,
                "rows":rows,"incomplete_hours":missing,"research_eligible":False,
                "dataset_terms":TERMS}
            payload=json_bytes(product)
            h=digest(payload)
            write_once(root/kind/label/(h+".json"),payload)
            item.update(status="derived",source_sha256=meta["sha256"],product_sha256=h,
                        complete_hours=len(rows),incomplete_hours=len(missing),
                        rejected_rows_in_source=q["rejected_rows"])
            if (compact_root/kind/label/"source.json").exists():
                try:
                    # Existing verified cache only, no requests or fallback.
                    ref,_=obtain(compact_root,kind,label,a,b,no_network)
                    item["comparison"]=compare(rows,[r for r in ref["rows"] if lo<=r["hour_ms"]<hi])
                except (OSError,ValueError,KeyError,TypeError,ArithmeticError,zipfile.BadZipFile,csv.Error) as exc:
                    item["comparison"]={"error":type(exc).__name__,"detail":str(exc)[:160]}
        except (OSError,ValueError,KeyError,TypeError,ArithmeticError,zipfile.BadZipFile,csv.Error) as exc:
            item.update(status="unavailable",error=type(exc).__name__,detail=str(exc)[:160],
                        complete_hours=0,incomplete_hours=item["expected_hours"])
        entries.append(item)
        print(label,item["status"],item["complete_hours"],"/",item["expected_hours"],flush=True)
    expected=(ms(end)-ms(start))//HOUR
    complete=sum(i["complete_hours"] for i in entries)
    report={"schema":"binance-minute-hourly-report-v1","start":start.isoformat(),
        "end_exclusive":end.isoformat(),"expected_hours":expected,"complete_hours":complete,
        "incomplete_or_unavailable_hours":expected-complete,"entries":entries,
        "research_eligible":False,"network_requests":0,
        "limitations":["Monthly ZIP preferred if present; daily duplicates not combined.",
            "No missing-minute filling; no silent fallback from corrupt monthly pair.",
            "Comparison only against existing same-exchange compact 1h receipt, not independent venue.",
            "Source receipt verification is local; upstream checksum is not re-fetched."]}
    payload=json_bytes(report)
    path=root/("report-"+digest(payload)+".json")
    write_once(path,payload)
    print("Report:",path,flush=True)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=date.fromisoformat,default=FIRST)
    p.add_argument("--end",type=date.fromisoformat,default=last_completed_utc_date()+timedelta(days=1))
    a=p.parse_args()
    # A single owner invocation processes both scopes separately.
    if a.start<SPLIT<a.end:
        reports=[run(a.start,SPLIT),run(SPLIT,a.end)]
    else:
        reports=[run(a.start,a.end)]
    return int(any(r["incomplete_or_unavailable_hours"] or any(
        i.get("comparison",{}).get("mismatch_hour_ms") or i.get("comparison",{}).get("error")
        for i in r["entries"]) for r in reports))

if __name__=="__main__":
    raise SystemExit(main())
