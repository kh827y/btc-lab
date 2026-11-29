"""Bounded official OKX monthly BTC-USDT-SWAP funding archive acquisition.
Raw-only until archive schema and realized-rate semantics are validated."""
import argparse
import csv
import io
import json
import re
import shutil
import time
import zipfile
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode,urlsplit
from urllib.request import Request,urlopen,build_opener,HTTPRedirectHandler
from acquisition_dates import last_completed_utc_date
from binance_minute import next_month
from spot_hourly_archive import sha,write_once,json_bytes,utc

ROOT=Path(__file__).resolve().parent/"data"/"okx_funding_v1"
RECENT_ROOT=ROOT.parent/"acquisition_post2023"/"okx_funding_v1"
ZONE=timezone(timedelta(hours=8))
FIRST=date(2022,3,1)
SPLIT=date(2024,1,1)
LIMIT=1024*1024
API="https://www.okx.com/api/v5/public/market-data-history"
TERMS="https://www.okx.com/help/historicaldata-terms-and-conditions"

def stamp(d):
    return int(datetime.combine(d,datetime.min.time(),ZONE).timestamp())*1000

def query(month):
    if type(month) is not date or month.day!=1 or not FIRST<=month<last_completed_utc_date().replace(day=1):
        raise ValueError("Completed archive month required")
    return API+"?"+urlencode(dict(module=3,instType="SWAP",instFamilyList="BTC-USDT",
        dateAggrType="monthly",begin=stamp(month),end=stamp(next_month(month))-1))

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Unexpected source redirect")

def fetch(url):
    with build_opener(NoRedirect()).open(Request(url,headers={"User-Agent":"btc-lab-funding-acquisition/1"}),timeout=30) as r:
        raw=r.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("Source exceeds cap")
    return raw

def select(raw,month):
    doc=json.loads(raw)
    if doc.get("code")!="0" or len(doc["data"])!=1:
        raise ValueError("Unexpected archive listing response")
    group=doc["data"][0]
    if group["dateAggrType"]!="monthly":
        raise ValueError("Unexpected archive aggregation")
    matches=[]
    for d in group["details"]:
        if d.get("instType")!="SWAP" or d.get("instFamily")!="BTC-USDT" or d.get("instId") not in ("","BTC-USDT-SWAP",None):
            raise ValueError("Unexpected instrument group")
        for f in d["groupDetails"]:
            name=f["filename"]
            if not re.fullmatch(r"BTC-USDT-SWAP-[A-Za-z0-9_-]+-"+month.isoformat()[:7]+r"\.zip",name):
                raise ValueError("Unexpected archive filename")
            url=f["url"]
            p=urlsplit(url)
            expected="/cdn/okex/traderecords/swaprates/monthly/"+month.strftime("%Y%m")+"/"+name
            if (p.scheme!="https" or p.netloc!="static.okx.com" or p.path!=expected
                    or p.fragment or len(p.query)>4096):
                raise ValueError("Unexpected archive destination")
            # Preserve the exact official returned URL including its query.
            # Do not remove parameters, invent URLs or expose query values in logs.
            if not 0<=Decimal(f["sizeMB"])<=1:
                raise ValueError("Archive exceeds declared cap")
            matches.append((name,url))
    if len(matches)!=1:
        raise ValueError("Expected exactly one selected funding archive")
    return matches[0]

def inspect(raw,name):
    if len(raw)>LIMIT:
        raise ValueError("Archive cap")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        m=z.infolist()
        if len(m)!=1 or m[0].filename!=name[:-4]+".csv" or m[0].file_size>LIMIT:
            raise ValueError("Unexpected CSV member")
        with z.open(m[0]) as f,io.TextIOWrapper(f,encoding="utf-8-sig",newline="") as s:
            r=csv.reader(s)
            header=next(r)
            if len(set(header))!=len(header) or not 2<=len(header)<=20:
                raise ValueError("Unexpected column count")
            n=0
            for row in r:
                if len(row)!=len(header):
                    raise ValueError("Unexpected row width")
                n+=1
                if n>10000:
                    raise ValueError("Row cap")
    if not n:
        raise ValueError("Empty archive")
    return {"header":header,"rows":n,"status":"raw_only_schema_review",
            "realized_rate_verified":False}


def validate_rates(raw,name,month):
    """Preserve source rates without assigning predicted/realized semantics."""
    lo,hi=stamp(month),stamp(next_month(month))
    rows={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        with z.open(name[:-4]+".csv") as f,io.TextIOWrapper(f,encoding="utf-8-sig",newline="") as stream:
            reader=csv.DictReader(stream)
            if reader.fieldnames!=["instrument_name","funding_rate","funding_time"]:
                raise ValueError("Unknown rate schema")
            for r in reader:
                t=int(r["funding_time"])
                v=Decimal(r["funding_rate"])
                if r["instrument_name"]!="BTC-USDT-SWAP" or not lo<=t<hi or t in rows or not v.is_finite():
                    raise ValueError("Invalid funding timestamp, instrument or rate")
                rows[t]=v
    if not rows:
        raise ValueError("Empty funding series")
    return rows

def compare_rates(rows,raw):
    doc=json.loads(raw)
    if doc.get("code")!="0" or not isinstance(doc.get("data"),list) or len(doc["data"])>400:
        raise ValueError("Unexpected funding history response")
    reference={}
    for r in doc["data"]:
        t=int(r["fundingTime"])
        if r["instId"]!="BTC-USDT-SWAP" or r["instType"]!="SWAP" or t in reference:
            raise ValueError("Unexpected reference instrument or duplicate")
        realized,predicted=Decimal(r["realizedRate"]),Decimal(r["fundingRate"])
        if not realized.is_finite() or not predicted.is_finite():
            raise ValueError("Invalid reference rate")
        reference[t]=(realized,predicted)
    common=rows.keys()&reference.keys()
    actual=sum(rows[t]==reference[t][0] for t in common)
    predicted=sum(rows[t]==reference[t][1] for t in common)
    different=sum(reference[t][0]!=reference[t][1] for t in common)
    verified=len(common)==len(rows) and actual==len(rows) and different>0
    return {"archive_records":len(rows),"common_records":len(common),
            "realized_exact":actual,"predicted_exact":predicted,
            "reference_realized_predicted_different":different,
            "realized_rate_verified_for_sample":verified}

def obtain(root,month,getter=fetch,*,crosscheck=False):
    url=query(month)
    if root.resolve()==(RECENT_ROOT if month<SPLIT else ROOT).resolve():
        raise ValueError("Separate date scopes required")
    folder=root/month.isoformat()[:7]
    receipt=folder/"source.json"
    reused=receipt.exists()
    if reused:
        meta=json.loads(receipt.read_bytes())
        if meta["listing_url"]!=url:
            raise ValueError("Listing identity mismatch")
        blobs=[]
        for k,suffix in (("listing_sha256",".listing.json"),("archive_sha256",".zip")):
            h=meta[k]
            if not re.fullmatch(r"[0-9a-f]{64}",h):
                raise ValueError("Invalid digest")
            p=folder/(h+suffix)
            if p.stat().st_size>LIMIT:
                raise ValueError("Cached source cap")
            raw=p.read_bytes()
            if sha(raw)!=h:
                raise ValueError("Cached hash mismatch")
            blobs.append(raw)
        listing,raw=blobs
        name,archive_url=select(listing,month)
        if meta["archive_url"]!=archive_url or meta["filename"]!=name:
            raise ValueError("Archive identity mismatch")
    else:
        listing=getter(url)
        name,archive_url=select(listing,month)
        raw=getter(archive_url)
        meta={"listing_url":url,"archive_url":archive_url,"filename":name,
              "listing_sha256":sha(listing),"archive_sha256":sha(raw),
              "retrieved_utc":utc(),"terms":TERMS}
    q=inspect(raw,name)
    if not reused:
        write_once(folder/(meta["listing_sha256"]+".listing.json"),listing)
        write_once(folder/(meta["archive_sha256"]+".zip"),raw)
        write_once(receipt,json_bytes(meta))
    result={"month":month.isoformat()[:7],"source":{**meta,"archive_url":archive_url.split("?",1)[0]},"bytes":len(raw),
            "reused":reused,**q,"research_eligible":False}
    if q["header"]==["instrument_name","funding_rate","funding_time"]:
        rows=validate_rates(raw,name,month)
        ts=sorted(rows)
        result.update(status="source_rates_validated",
                      utc_hour_intervals=sorted({str(Decimal(b-a)/Decimal(3600000)) for a,b in zip(ts,ts[1:])}),
                      first_time_ms=ts[0],last_time_ms=ts[-1])
        if crosscheck:
            if (last_completed_utc_date()-month).days>80:
                raise ValueError("Reference API limited to recent months")
            refurl="https://www.okx.com/api/v5/public/funding-rate-history?"+urlencode(
                {"instId":"BTC-USDT-SWAP","after":stamp(next_month(month)),"limit":400})
            ref=getter(refurl)
            check=compare_rates(rows,ref)
            h=sha(ref)
            write_once(folder/(h+".reference.json"),ref)
            check.update(reference_sha256=h,reference_url=refurl,retrieved_utc=utc())
            result["comparison"]=check
            result["realized_rate_verified"]=check["realized_rate_verified_for_sample"]
        # Keep source rate name and exact timestamp, even when reference is inconclusive.
        product={"schema":"okx-funding-source-v1","instrument":"BTC-USDT-SWAP",
                 "archive_sha256":meta["archive_sha256"],"research_eligible":False,
                 "rate_semantics":"source funding_rate; see sample comparison",
                 "rows":[{"funding_time_ms":t,"source_funding_rate":str(rows[t])} for t in ts]}
        payload=json_bytes(product)
        write_once(folder/(sha(payload)+".rates.json"),payload)
    report=json_bytes(result)
    write_once(folder/(sha(report)+".report.json"),report)
    print(json.dumps(result),flush=True)
    return result

MAX_MONTHS=12
MAX_REQUESTS=2*MAX_MONTHS
MAX_RESPONSE_BYTES=MAX_REQUESTS*LIMIT
MIN_FREE=512*1024*1024

def batch_plan(start,end):
    if (type(start) is not date or type(end) is not date or start.day!=1
            or end.day!=1 or not FIRST<=start<end or start<SPLIT<end):
        raise ValueError("Use completed month-start bounds in one date scope")
    months=[]
    m=start
    while m<end:
        query(m)
        months.append(m)
        if len(months)>MAX_MONTHS:
            raise ValueError("Maximum twelve months per batch")
        m=next_month(m)
    return months

def batch(root,start,end,*,getter=fetch,wait=time.sleep,free=shutil.disk_usage):
    months=batch_plan(start,end)
    root=Path(root)
    if root.resolve()==(RECENT_ROOT if start<SPLIT else ROOT).resolve():
        raise ValueError("Separate date scopes required")
    root.mkdir(parents=True,exist_ok=True)
    requests=charged=0
    def space():
        if free(root).free<MIN_FREE:
            raise ValueError("Insufficient free disk space")
    def bounded(url):
        nonlocal requests,charged
        space()
        if requests>=MAX_REQUESTS or charged+LIMIT>MAX_RESPONSE_BYTES:
            raise ValueError("Request or byte budget exhausted")
        if requests:
            wait(1)
        requests+=1
        charged+=LIMIT
        raw=getter(url)
        if not isinstance(raw,bytes) or len(raw)>LIMIT:
            raise ValueError("Unexpected response size or type")
        charged-=LIMIT-len(raw)
        return raw
    entries=[]
    stopped=False
    for m in months:
        row={"month":m.isoformat()[:7]}
        if stopped:
            row["status"]="not_attempted"
        else:
            try:
                space()
                q=obtain(root,m,bounded)
                row.update(status=q["status"],rows=q["rows"],reused=q["reused"],
                           archive_sha256=q["source"]["archive_sha256"],
                           realized_rate_verified=q["realized_rate_verified"])
                if q["status"]=="source_rates_validated":
                    row.update(first_time_ms=q["first_time_ms"],last_time_ms=q["last_time_ms"],
                               utc_hour_intervals=q["utc_hour_intervals"])
                else:
                    stopped=True # preserve the raw archive; schema review needed
            except (OSError,ValueError,KeyError,TypeError,IndexError,StopIteration,
                    ArithmeticError,zipfile.BadZipFile,csv.Error) as exc:
                row.update(status="failed",error=type(exc).__name__)
                if isinstance(exc,HTTPError):
                    row["http_status"]=exc.code
                stopped=True
        entries.append(row)
        print(row["month"],row["status"],flush=True)
    report={"schema":"okx-funding-batch-v1","start":start.isoformat(),"end_exclusive":end.isoformat(),
            "entries":entries,"requests":requests,"charged_bytes":charged,
            "limits":{"requests":MAX_REQUESTS,"response_bytes":MAX_RESPONSE_BYTES,"min_free_bytes":MIN_FREE},
            "finished_utc":utc(),"research_eligible":False,
            "limitations":["File months use UTC+8; not a strict UTC research-zone boundary.",
                           "Source-rate semantics not established by archive validation alone.",
                           "No assumption of constant funding intervals or filled missing rates.",
                           "No reference API calls, automatic retries or historic availability proof.",
                           "Response-body budget; disk guard is not a hard quota."]}
    payload=json_bytes(report)
    path=root/("batch-"+sha(payload)+".json")
    write_once(path,payload)
    print("Batch metadata:",path,flush=True)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--month",type=date.fromisoformat)
    p.add_argument("--start",type=date.fromisoformat)
    p.add_argument("--end",type=date.fromisoformat,help="Exclusive month start")
    p.add_argument("--download",action="store_true",help="Explicitly run a batch; otherwise preview")
    p.add_argument("--root",type=Path)
    p.add_argument("--crosscheck",action="store_true")
    a=p.parse_args()
    if a.month is not None:
        if a.start is not None or a.end is not None or a.download:
            p.error("Use either --month or batch --start/--end")
        obtain(a.root or (ROOT if a.month<SPLIT else RECENT_ROOT),a.month,crosscheck=a.crosscheck)
        return 0
    if a.start is None or a.end is None or a.crosscheck:
        p.error("Batch requires --start and --end; reference crosscheck is single-month only")
    months=batch_plan(a.start,a.end)
    if not a.download:
        print(json.dumps({"months":[m.isoformat()[:7] for m in months],
                          "max_requests":2*len(months),"max_response_bytes":2*len(months)*LIMIT},indent=2))
        return 0
    report=batch(a.root or (ROOT if a.start<SPLIT else RECENT_ROOT),a.start,a.end)
    return int(any(e["status"]!="source_rates_validated" for e in report["entries"]))

if __name__=="__main__":
    raise SystemExit(main())
