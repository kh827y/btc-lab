"""Recent Binance USD-M perpetual source acquisition, no outcomes.
Reuse the existing measurement parsers; never write into frozen study paths.
"""
import argparse
import csv
from datetime import date,datetime,timezone,timedelta
from pathlib import Path
import json
import zipfile
from urllib.error import HTTPError

from acquisition_dates import last_completed_utc_date
from binance_minute import ms,next_month,digest,expected_hash,fetch
from research_derivative_sources import source,parse_hours,parse_metrics,csv_rows,HOUR,LIMIT,FAMILIES
from spot_hourly_archive import write_once,json_bytes,utc

ROOT=Path(__file__).resolve().parent/"data"/"acquisition_post2023"/"binance_derivatives_v1"
FIRST=date(2024,1,1)
TERMS="https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md"

def identity(family,d):
    if type(d) is not date or not FIRST<=d<=last_completed_utc_date():
        raise ValueError("Completed post-2023 date required")
    if family!="metrics" and (d.day!=1 or next_month(d)>last_completed_utc_date()+timedelta(days=1)):
        raise ValueError("Completed calendar month required")
    return source(family,d)

def acquire(root,family,d,getter=fetch):
    url,name=identity(family,d)
    folder=root/family/(d.isoformat() if family=="metrics" else d.isoformat()[:7])
    receipt=folder/"source.json"
    reused=receipt.exists()
    if reused:
        meta=json.loads(receipt.read_bytes())
        h=meta["sha256"]
        if meta["url"]!=url or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("Cached source mismatch")
        p=folder/(h+".zip")
        if p.stat().st_size>LIMIT:
            raise ValueError("Cached ZIP exceeds cap")
        raw=p.read_bytes()
        checksum=(folder/(h+".CHECKSUM")).read_bytes()
        if digest(raw)!=h or expected_hash(checksum,name)!=h or len(raw)!=meta["bytes"]:
            raise ValueError("Cached checksum mismatch")
    else:
        checksum=getter(url+".CHECKSUM",4096)
        h=expected_hash(checksum,name)
        raw=getter(url,LIMIT)
        if len(raw)>LIMIT or digest(raw)!=h:
            raise ValueError("Archive size/checksum mismatch")
        # Preserve original verified bytes even when a later schema check fails.
        meta={"url":url,"sha256":h,"bytes":len(raw),"retrieved_utc":utc(),"terms":TERMS}
        write_once(folder/(h+".zip"),raw)
        write_once(folder/(h+".CHECKSUM"),checksum)
        write_once(receipt,json_bytes(meta))
    return raw,meta,folder,reused

def market(root,family,month,getter=fetch):
    if family not in FAMILIES:
        raise ValueError("Unknown monthly market family")
    raw,meta,folder,reused=acquire(root,family,month,getter)
    bars=parse_hours(raw,family,month)
    # Retain exact original decimal strings as source fields, alongside existing
    # validation; parser floats are used only for the existing OI range screen.
    _,name=identity(family,month)
    rows=csv_rows(raw,name)
    if rows and rows[0][0] in ("open_time","openTime"):
        rows=rows[1:]
    out=[{"hour_ms":int(r[0]),"close_time_ms":int(r[6]),
          "open":r[1],"high":r[2],"low":r[3],"close":r[4],
          **({"base_volume":r[5],"quote_volume":r[7],"trade_count":r[8],
              "taker_buy_base":r[9],"taker_buy_quote":r[10]} if family=="klines" else {})}
         for r in rows if int(r[0]) in bars]
    missing=[t for t in range(ms(month),ms(next_month(month)),HOUR) if t not in bars]
    q={"hours":len(bars),"expected_hours":len(bars)+len(missing),"missing_hour_ms":missing}
    doc={"schema":"recent-binance-market-v1","contract":"USD-M BTCUSDT perpetual",
         "family":family,"source":meta,"quality":q,"rows":out,"research_eligible":False,
         "units":"USDT traded prices/quote volume; base volume in source units" if family=="klines" else
                 "dimensionless signed premium index, not exact basis or funding"}
    payload=json_bytes(doc)
    write_once(folder/(digest(payload)+".market.json"),payload)
    return bars,{"family":family,"source_sha256":meta["sha256"],"bytes":meta["bytes"],
                 "reused":reused,**q}

def metrics(root,day,bars,getter=fetch):
    raw,meta,folder,reused=acquire(root,"metrics",day,getter)
    q,samples=parse_metrics(raw,day,bars,include_samples=True)
    _,name=identity("metrics",day)
    rows=csv_rows(raw,name)
    header=rows[0]
    indices=[header.index(k) for k in ("create_time","sum_open_interest","sum_open_interest_value")]
    out={}
    for r in rows[1:]:
        stamp,quantity,value=(r[i] for i in indices)
        if len(stamp)==10:
            continue
        t=datetime.fromisoformat(stamp.replace("Z","+00:00"))
        t=t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)
        if t not in samples:
            continue
        if tuple(map(float,(quantity,value)))!=samples[t]:
            raise ValueError("Accepted OI identity mismatch")
        # Preserve all exact representations of identical validated observations.
        key=(stamp,quantity,value)
        out[key]={"source_create_time":stamp,"interpreted_utc":t.isoformat(),
                  "sum_open_interest":quantity,"sum_open_interest_value":value}
    slots={int(t.timestamp())//300 for t in samples}
    exact_slots={int(t.timestamp())//300 for t in samples
                 if t.second==0 and t.microsecond==0 and t.minute%5==0}
    q.update(expected_five_minute_slots=288,exact_five_minute_slots=len(exact_slots),
             occupied_five_minute_slots=len(slots))
    doc={"schema":"recent-binance-oi-v1","contract":"USD-M BTCUSDT perpetual",
         "source":meta,"quality":q,"rows":[out[k] for k in sorted(out)],
         "timestamp_convention":"Naive timestamps interpreted as UTC, not independently established",
         "units":"Original quantity and notional source units; ratio compared with futures price range",
         "research_eligible":False}
    payload=json_bytes(doc)
    write_once(folder/(digest(payload)+".oi.json"),payload)
    return {"family":"metrics","source_sha256":meta["sha256"],"bytes":meta["bytes"],"reused":reused,**q}

def run(root,month,days,*,getter=fetch):
    root=Path(root)
    if not 1<=len(days)<=7 or len(set(days))!=len(days):
        raise ValueError("Use 1–7 distinct metric days")
    for family in FAMILIES:
        identity(family,month)
    for d in days:
        identity("metrics",d)
        if not month<=d<next_month(month):
            raise ValueError("Metric day outside selected month")
    entries=[]
    try:
        fut,f=market(root,"klines",month,getter)
        entries.append(f)
        premium,p=market(root,"premiumIndexKlines",month,getter)
        entries.append(p)
        for day in sorted(days):
            entries.append({"date":day.isoformat(),**metrics(root,day,fut,getter)})
        common=len(fut.keys()&premium.keys())
        error=None
    except (OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError,zipfile.BadZipFile,csv.Error) as exc:
        common=None
        error={"type":type(exc).__name__,"detail":str(exc)[:180]}
        if isinstance(exc,HTTPError):
            error["http_status"]=exc.code
    report={"schema":"recent-binance-derivative-pilot-v1","month":month.isoformat()[:7],
            "requested_metric_days":[d.isoformat() for d in sorted(days)],"entries":entries,
            "joint_futures_premium_hours":common,"error":error,"research_eligible":False,
            "limitations":["Metric days sampled, not full coverage.",
              "Naive UTC and original availability unverified; no filling.",
              "OI ratio sanity screen not proof of units; premium not exact economic basis."]}
    raw=json_bytes(report)
    write_once(root/("report-"+digest(raw)+".json"),raw)
    print(json.dumps(report),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--month",type=date.fromisoformat,required=True)
    p.add_argument("--day",type=date.fromisoformat,action="append")
    p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    r=run(a.root,a.month,a.day or [a.month])
    raise SystemExit(int(r["error"] is not None))
