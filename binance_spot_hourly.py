"""Binance Vision BTCUSDT spot taker-volume measurement, non-production research only.

Official 1h archives are compact; cross-check a sample against existing 1m
format, preserving missing hours. No live signals, orders, or outcomes.
Dataset terms: https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md
"""
import argparse
import csv
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal,localcontext
import io
import json
from pathlib import Path
import zipfile
from urllib.error import HTTPError

from acquisition_dates import last_completed_utc_date
from binance_minute import (BASE,FIRST,ms,next_month,periods,fetch,expected_hash,
    iter_klines,digest,source as minute_source,filename as minute_filename,MAX_BYTES)
from spot_hourly_archive import write_once,json_bytes

ROOT=Path(__file__).resolve().parent/"data"/"binance_spot_hourly_v1"
RECENT_ROOT=ROOT.parent/"acquisition_post2023"/"binance_spot_hourly_v1"
SPLIT=date(2024,1,1)
MICRO=date(2025,1,1)
HOUR=3600000
LIMIT=1024*1024
TERMS="https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md"

def identity(kind,label,start,end):
    if type(start) is not date or type(end) is not date or not FIRST<=start<end<=last_completed_utc_date()+timedelta(days=1):
        raise ValueError("Outside completed acquisition dates")
    if start<SPLIT<end:
        raise ValueError("Split acquisition at 2024-01-01")
    if kind=="daily":
        valid=label==start.isoformat() and end==start+timedelta(days=1)
    elif kind=="monthly":
        month=start.replace(day=1)
        valid=label==month.isoformat()[:7] and start==max(FIRST,month) and end==next_month(month)
    else:
        valid=False
    if not valid:
        raise ValueError("Unexpected archive identity")
    name="BTCUSDT-1h-"+label+".zip"
    return name,BASE+"/"+kind+"/klines/BTCUSDT/1h/"+name

def parse(raw,kind,label,start,end):
    name,_=identity(kind,label,start,end)
    if len(raw)>LIMIT:
        raise ValueError("Archive exceeds cap")
    lo,hi=ms(start),ms(end)
    factor=1000 if start>=MICRO else 1
    rows=[]
    seen=set()
    last=-1
    rejected=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        if len(members)!=1 or members[0].filename!=name[:-4]+".csv" or members[0].file_size>LIMIT:
            raise ValueError("Unexpected CSV member")
        with z.open(members[0]) as f, io.TextIOWrapper(f,encoding="ascii",newline="") as stream:
            for row in csv.reader(stream):
                if len(row)!=12:
                    raise ValueError("Expected 12 spot kline columns")
                t,c=int(row[0]),int(row[6])
                if not lo*factor<=t<hi*factor or t<=last:
                    raise ValueError("Outside range, unordered or duplicate open")
                last=t
                if t%(HOUR*factor) or c!=t+HOUR*factor-1:
                    rejected.append(t)
                    continue
                if len(rows)>=744:
                    raise ValueError("Row cap")
                with localcontext() as ctx:
                    ctx.prec=40
                    v,q,b,bq=(Decimal(row[i]) for i in (5,7,9,10))
                    trades=int(row[8])
                    if not all(x.is_finite() for x in (v,q,b,bq)) or not (0<=b<=v and 0<=bq<=q and trades>=0):
                        raise ValueError("Invalid taker or total volumes")
                    if trades==0 and (v!=0 or q!=0):
                        raise ValueError("Nonzero volume with zero trades")
                    h=t//factor
                    seen.add(h)
                    rows.append({"hour_ms":h,"buy_btc":str(b),"sell_btc":str(v-b),
                        "buy_usdt":str(bq),"sell_usdt":str(q-bq),"net_usdt":str(2*bq-q),"trades":trades})
    if not rows:
        raise ValueError("No valid hourly rows")
    missing=[h for h in range(lo,hi,HOUR) if h not in seen]
    return rows,{"rows":len(rows),"expected":(hi-lo)//HOUR,"missing_hour_ms":missing,
                 "rejected_open_raw":rejected,"timestamp_unit":"us" if factor==1000 else "ms"}

def obtain(root,kind,label,start,end,getter=fetch):
    name,url=identity(kind,label,start,end)
    folder=root/kind/label
    receipt=folder/"source.json"
    if receipt.exists():
        meta=json.loads(receipt.read_bytes())
        h=meta["sha256"]
        if meta["url"]!=url or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("Cache identity mismatch")
        p=folder/(h+".zip")
        if p.stat().st_size>LIMIT:
            raise ValueError("Cached archive exceeds cap")
        raw=p.read_bytes()
        checksum=(folder/(h+".CHECKSUM")).read_bytes()
        if digest(raw)!=h or expected_hash(checksum,name)!=h or len(raw)!=meta["bytes"]:
            raise ValueError("Cached source mismatch")
        reused=True
    else:
        checksum=getter(url+".CHECKSUM",4096)
        h=expected_hash(checksum,name)
        raw=getter(url,LIMIT)
        if digest(raw)!=h:
            raise ValueError("Upstream checksum mismatch")
        meta={"url":url,"sha256":h,"bytes":len(raw),"retrieved_utc":datetime.now(timezone.utc).isoformat(),
              "dataset_terms":TERMS}
        reused=False
    rows,quality=parse(raw,kind,label,start,end)
    if not reused:
        write_once(folder/(h+".zip"),raw)
        write_once(folder/(h+".CHECKSUM"),checksum)
        write_once(receipt,json_bytes(meta))
    product={"schema":"binance-spot-hourly-v1","venue":"binance","market":"spot","symbol":"BTCUSDT",
             "source":meta,"quality":quality,"rows":rows,"research_eligible":False,
             "use":"Non-production personal historical research; no live execution or third-party signals"}
    payload=json_bytes(product)
    write_once(folder/"hourly.json",payload)
    return product,{"label":label,"source_sha256":h,"source_bytes":len(raw),
                    "hourly_sha256":digest(payload),"reused":reused,**quality}

def minute_crosscheck(product,raw,label,day):
    # Existing minute loader quarantines invalid timestamps; only complete
    # 60-minute hours may be compared. Compare buy/sell independently.
    sums={}
    with localcontext() as ctx:
        ctx.prec=40
        for r in iter_klines(raw,label,day,day+timedelta(days=1)):
            t=int(r[0])//HOUR*HOUR
            x=sums.setdefault(t,[0,0,Decimal(0),Decimal(0),Decimal(0),Decimal(0)])
            v,q,b,bq=(Decimal(r[i]) for i in (5,7,9,10))
            x[0]+=1
            x[1]+=int(r[8])
            for i,a in enumerate((b,v-b,bq,q-bq),2):
                x[i]+=a
        covered=matched=0
        max_rel=Decimal(0)
        for r in product["rows"]:
            x=sums.get(r["hour_ms"])
            if not x or x[0]!=60:
                continue
            covered+=1
            diffs=[]
            for i,k in enumerate(("buy_btc","sell_btc","buy_usdt","sell_usdt"),2):
                a=Decimal(r[k])
                diffs.append(abs(x[i]-a)/max(abs(a),Decimal(1)))
            max_rel=max(max_rel,*diffs)
            matched+=x[1]==r["trades"] and max(diffs)<=Decimal("0.000001")
    return {"covered":covered,"matched":matched,"max_scaled_error":str(max_rel),
            "tolerance":"0.000001","same_exchange_cross_interval":True}

def pilot(root,day,getter=fetch):
    label=day.isoformat()
    product,meta=obtain(root,"daily",label,day,day+timedelta(days=1),getter)
    url=minute_source("daily",label)
    checksum=getter(url+".CHECKSUM",4096)
    raw=getter(url,MAX_BYTES)
    h=expected_hash(checksum,minute_filename(label))
    if digest(raw)!=h:
        raise ValueError("Minute reference checksum mismatch")
    check=minute_crosscheck(product,raw,label,day)
    meta.update(minute_sha256=h,minute_bytes=len(raw),crosscheck=check)
    print(json.dumps(meta),flush=True)
    return meta

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=date.fromisoformat,required=True)
    p.add_argument("--end",type=date.fromisoformat,required=True)
    p.add_argument("--pilot",action="store_true",help="One day: compare 1h and 1m")
    p.add_argument("--root",type=Path)
    a=p.parse_args()
    if not FIRST<=a.start<a.end<=last_completed_utc_date()+timedelta(days=1) or a.start<SPLIT<a.end:
        raise ValueError("Invalid date range; split at 2024")
    plan=list(periods(a.start,a.end))
    if not 1<=len(plan)<=12:
        raise ValueError("Use 1–12 archive files per run")
    root=a.root or (ROOT if a.start<SPLIT else RECENT_ROOT)
    if root.resolve()==(RECENT_ROOT if a.start<SPLIT else ROOT).resolve():
        raise ValueError("Separate pre/post-2023 storage required")
    if a.pilot:
        if a.end!=a.start+timedelta(days=1):
            raise ValueError("Pilot is one UTC day")
        m=pilot(root,a.start)
        return int(m["crosscheck"]["matched"]!=24 or m["rows"]!=24)
    entries=[]
    for kind,label,start,end in plan:
        try:
            _,m=obtain(root,kind,label,start,end)
            entries.append(m)
            print(json.dumps(m),flush=True)
        except (OSError,ValueError,KeyError,TypeError,ArithmeticError,zipfile.BadZipFile,csv.Error) as exc:
            item={"label":label,"error":type(exc).__name__,"detail":str(exc)[:180]}
            if isinstance(exc,HTTPError):
                item["http_status"]=exc.code
            entries.append(item)
            break
    report={"schema":"binance-spot-hourly-report-v1","expected_files":len(plan),
            "entries":entries,"research_eligible":False,"terms":TERMS}
    raw=json_bytes(report)
    write_once(root/("report-"+digest(raw)+".json"),raw)
    return int(len(entries)!=len(plan) or any("error" in e or e["missing_hour_ms"] for e in entries))

if __name__=="__main__":
    raise SystemExit(main())
