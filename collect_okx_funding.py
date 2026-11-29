"""Bounded official OKX monthly BTC-USDT-SWAP funding archive acquisition.
Raw-only until archive schema and realized-rate semantics are validated."""
import argparse
import csv
import io
import json
import re
import zipfile
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal
from pathlib import Path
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

def obtain(root,month,getter=fetch):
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
    print(json.dumps(result),flush=True)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--month",type=date.fromisoformat,required=True)
    p.add_argument("--root",type=Path)
    a=p.parse_args()
    obtain(a.root or (ROOT if a.month<SPLIT else RECENT_ROOT),a.month)
