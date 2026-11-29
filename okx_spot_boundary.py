"""Bounded OKX archive continuity and API-side cross-check, acquisition only."""
import argparse
import csv
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal,localcontext
import io
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError
import shutil

from acquisition_dates import last_completed_utc_date
from spot_hourly_archive import (RECENT_ROOT,ROOT,HOUR,run as acquire,cached,unpack,
    candle_download,write_once,json_bytes,sha,utc,MAX_DOWNLOAD)

def trade_rows(data):
    r=csv.DictReader(io.TextIOWrapper(io.BytesIO(data),encoding="utf-8-sig",newline=""))
    fields={x.split("/")[0].strip().lower():x for x in r.fieldnames}
    keys=("trade_id","created_time","price","size","side")
    for row in r:
        ident,stamp,price,size,side=(row[fields[k]] for k in keys)
        yield int(ident),(int(stamp),Decimal(price),Decimal(size),side.lower())

def boundary(left,right):
    delta=right["min_id"]-left["max_id"]-1
    return {"status":"adjacent" if delta==0 else ("gap" if delta>0 else "overlap_or_reset"),
            "id_delta":delta}

def summarize(data):
    low=high=None
    n=0
    for ident,_ in trade_rows(data):
        low=ident if low is None else min(low,ident)
        high=ident if high is None else max(high,ident)
        n+=1
    if not n or high-low+1!=n:
        raise ValueError("Archive ID range inconsistent")
    return {"min_id":low,"max_id":high,"trades":n}

def compare_sample(data,anchor,raw):
    doc=json.loads(raw)
    if doc.get("code")!="0" or not isinstance(doc.get("data"),list) or len(doc["data"])!=100:
        raise ValueError("Expected 100 public history trades")
    reference={}
    for r in doc["data"]:
        ident=int(r["tradeId"])
        if (r["instId"]!="BTC-USDT" or ident in reference or
            not anchor-100<=ident<anchor or r["side"] not in ("buy","sell")):
            raise ValueError("Unexpected API trade identity")
        reference[ident]=(int(r["ts"]),Decimal(r["px"]),Decimal(r["sz"]),r["side"])
    matched=side_mismatch=other_mismatch=0
    sides=set()
    seen=set()
    for ident,row in trade_rows(data):
        if ident not in reference:
            continue
        if ident in seen:
            raise ValueError("Duplicate sampled archive ID")
        seen.add(ident)
        ref=reference[ident]
        if row[:3]!=ref[:3]:
            other_mismatch+=1
        elif row[3]!=ref[3]:
            side_mismatch+=1
        else:
            matched+=1
            sides.add(ref[3])
    return {"status":"matched_both_sides" if matched==100 and len(sides)==2 else "not_verified",
        "requested":100,"matched":matched,"side_mismatch":side_mismatch,
        "other_mismatch":other_mismatch,"missing":100-len(seen),
        "both_sides_observed":len(sides)==2}

def utc_day(day,left,right):
    """Use file day D and D+1 (UTC+8); reject missing/overlapping hours."""
    start=int(datetime.combine(day,datetime.min.time(),timezone.utc).timestamp())*1000
    rows=[r for p in (left,right) for r in p["rows"] if start<=r["hour_ms"]<start+24*HOUR]
    rows.sort(key=lambda r:r["hour_ms"])
    if [r["hour_ms"] for r in rows]!=[start+i*HOUR for i in range(24)]:
        raise ValueError("Incomplete or duplicate UTC-day hours")
    with localcontext() as ctx:
        ctx.prec=40
        keys=("buy_btc","sell_btc","buy_usdt","sell_usdt","net_usdt")
        totals={k:str(sum((Decimal(r[k]) for r in rows),Decimal(0))) for k in keys}
    return {"utc_day":day.isoformat(),"hours":24,"trades":sum(r["trades"] for r in rows),
            **totals,"research_eligible":False}

def audit(root,start,end,through,*,side_sample=False):
    if not 2<=(end-start).days<=7:
        raise ValueError("Use a 2–7 file-day pilot")
    root.mkdir(parents=True,exist_ok=True)
    # Reserve worst-case compressed archive size and additional workspace.
    if shutil.disk_usage(root).free < (end-start).days*MAX_DOWNLOAD+512*1024*1024:
        raise ValueError("Insufficient disk space for bounded pilot")
    report=acquire(root,("okx",),start,end,through=through)
    days={}
    products={}
    checks={}
    side={"status":"not_requested"}
    for item in report["entries"]:
        day=item["day"]
        if item["status"]!="aggregated" or item["candle_reconciliation"]["status"]!="matched":
            continue
        raw,meta,_=cached(root,"okx",day,through=through)
        if meta["sha256"]!=item["source"]["sha256"]:
            raise ValueError("Source changed during audit")
        data=unpack("okx",raw)
        days[day]=summarize(data)
        if days[day]["trades"]!=item["trades"]:
            raise ValueError("Trade count changed during audit")
        folder=root/"okx"/day
        product=(folder/"hourly.json").read_bytes()
        if sha(product)!=item["hourly_sha256"]:
            raise ValueError("Hourly product changed during audit")
        products[day]=json.loads(product)
        if side_sample and side["status"]=="not_requested" and not report["stopped_venues"]:
            # A single request anchored strictly inside a recent verified file.
            d=date.fromisoformat(day)
            if 0<=(last_completed_utc_date()-d).days<=60:
                anchor=(days[day]["min_id"]+days[day]["max_id"])//2
                url="https://www.okx.com/api/v5/market/history-trades?"+urlencode(
                    {"instId":"BTC-USDT","type":"1","after":str(anchor),"limit":"100"})
                try:
                    response=candle_download(url)
                    side=compare_sample(data,anchor,response)
                    h=sha(response)
                    write_once(folder/(h+".trade-reference.json"),response)
                    side.update(file_day=day,source_url=url,source_sha256=h,retrieved_utc=utc())
                except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
                    side={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:160]}
                    if isinstance(exc,HTTPError):
                        side["http_status"]=exc.code
        del data,raw
    for i in range((end-start).days-1):
        d=start+timedelta(days=i)
        left,right=d.isoformat(),(d+timedelta(days=1)).isoformat()
        key=left+"/"+right
        if left not in days or right not in days:
            checks[key]={"status":"missing_or_unreconciled_file"}
            continue
        check=boundary(days[left],days[right])
        checks[key]=check
        if check["status"]=="adjacent":
            daily=utc_day(d,products[left],products[right])
            # Separate versioned UTC product. Never overwrite prior hourly records.
            daily.update(schema="okx-utc-day-v1",
                hourly_sources=[sha(json_bytes(products[left])),sha(json_bytes(products[right]))],
                side_semantics="Archive direction provisional; see bounded reference sample")
            encoded=json_bytes(daily)
            write_once(root/"utc_days"/left/(sha(encoded)+".json"),encoded)
            check["utc_hours"]=daily["hours"]
    result={"schema":"okx-boundary-pilot-v1","research_eligible":False,
        "file_days":len(report["entries"]),"matched_files":len(days),
        "compressed_bytes":sum(x.get("source",{}).get("bytes",0) for x in report["entries"]),
        "trades":sum(x["trades"] for x in days.values()),"boundaries":checks,
        "side_sample":side,"stopped_venues":report["stopped_venues"],
        "limitations":["Bounded sample only, no general coverage or independent-exchange verification.",
            "UTC day requires two complete adjacent source files; no missing-day filling."]}
    encoded=json_bytes(result)
    write_once(root/("boundary-report-"+sha(encoded)+".json"),encoded)
    print(json.dumps(result),flush=True)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=date.fromisoformat,required=True)
    p.add_argument("--end",type=date.fromisoformat,required=True)
    p.add_argument("--through",type=date.fromisoformat)
    p.add_argument("--root",type=Path)
    p.add_argument("--side-sample",action="store_true")
    a=p.parse_args()
    root=a.root or (RECENT_ROOT if a.through else ROOT)
    r=audit(root,a.start,a.end,a.through,side_sample=a.side_sample)
    raise SystemExit(int(r["matched_files"]!=r["file_days"] or
        any(v.get("utc_hours")!=24 for v in r["boundaries"].values()) or
        (a.side_sample and r["side_sample"]["status"]!="matched_both_sides")))
