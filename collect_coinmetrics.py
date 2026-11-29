"""Pinned Coin Metrics BTC community archive: acquisition and coverage only."""
import argparse
import csv
from datetime import date,timedelta
from decimal import Decimal,InvalidOperation
import hashlib
import io
import json
from pathlib import Path
from acquisition_dates import last_completed_utc_date
from spot_hourly_archive import write_once,json_bytes,utc,sha
from research_daily_usd import fetch

COMMIT="f1a36afb962731c387bb03982758ab0103063da5"
BLOB="5e50f336d268e1f3a38e9885b5aaef36de529700"
SIZE=2482497
URL="https://raw.githubusercontent.com/coinmetrics/data/"+COMMIT+"/csv/btc.csv"
LICENSE="https://creativecommons.org/licenses/by-nc/4.0/"
DATA=Path(__file__).resolve().parent/"data"
FIRST=date(2013,1,1)
SPLIT=date(2024,1,1)
CAP=8*1024*1024
FIELDS={"CapMVRVCur":"ratio","CapMrktCurUSD":"USD","SplyCur":"BTC",
        "FlowInExNtv":"BTC","FlowOutExNtv":"BTC","SplyExNtv":"BTC",
        "AdrActCnt":"addresses","TxCnt":"transactions","FeeTotNtv":"BTC",
        "HashRate":"source unit; verify before use","IssTotNtv":"BTC",
        "BlkCnt":"blocks","PriceUSD":"USD/BTC"}

def blob_hash(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()

def verify(raw):
    if len(raw)!=SIZE or blob_hash(raw)!=BLOB:
        raise ValueError("Pinned Git blob mismatch")

def parse(raw,through):
    if type(through) is not date or through<FIRST or through>last_completed_utc_date():
        raise ValueError("Completed UTC cutoff required")
    if len(raw)>CAP:
        raise ValueError("CSV cap")
    reader=csv.reader(io.StringIO(raw.decode("utf-8"),newline=""),strict=True)
    head=next(reader)
    if not head or head[0]!="time" or len(set(head))!=len(head):
        raise ValueError("Unexpected archive header")
    indexes={k:head.index(k) for k in FIELDS if k in head}
    rows={}
    last=None
    first=None
    count=0
    for row in reader:
        if len(row)!=len(head):
            raise ValueError("Unexpected row width")
        d=date.fromisoformat(row[0])
        if d.isoformat()!=row[0] or (last is not None and d<=last):
            raise ValueError("Noncanonical, duplicate or unordered dates")
        first=first or d
        last=d
        count+=1
        if not FIRST<=d<=through:
            continue
        vals={}
        for k,i in indexes.items():
            v=row[i]
            if v=="":
                continue
            try:
                n=Decimal(v)
            except InvalidOperation as e:
                raise ValueError("Nonnumeric "+k) from e
            if not n.is_finite() or n<0 or len(v)>128:
                raise ValueError("Invalid metric "+k)
            vals[k]=v
        rows[d]=vals
    if not count:
        raise ValueError("Empty archive")
    return rows,{"columns":head,"source_rows":count,"source_first":first.isoformat(),
                 "source_last":last.isoformat(),"absent_metrics":sorted(set(FIELDS)-set(indexes))}

def product(rows,a,b):
    dates=[a+timedelta(days=i) for i in range((b-a).days)]
    cols={}
    coverage={}
    for k,unit in FIELDS.items():
        values={d.isoformat():rows[d][k] for d in dates if d in rows and k in rows[d]}
        cols[k]=values
        coverage[k]={"unit":unit,"expected":len(dates),"valid":len(values),
                     "first":min(values,default=None),"last":max(values,default=None),
                     "missing_dates":[d.isoformat() for d in dates if d.isoformat() not in values]}
    return cols,coverage

def run(data,through,getter=fetch):
    data=Path(data)
    # Raw publisher archive necessarily spans both eras; no research access granted.
    root=data/"acquisition_sources"/"coinmetrics_btc_v1"/COMMIT
    path=root/"btc.csv"
    receipt=root/"source.json"
    if path.exists()!=receipt.exists():
        raise ValueError("Incomplete pinned cache pair")
    reused=path.exists()
    if reused:
        if path.stat().st_size!=SIZE:
            raise ValueError("Pinned cache size")
        raw=path.read_bytes()
        meta=json.loads(receipt.read_bytes())
        if meta["url"]!=URL or meta["sha256"]!=sha(raw) or meta["git_blob"]!=BLOB:
            raise ValueError("Cache provenance mismatch")
    else:
        raw=getter(URL,CAP)
        meta={"url":URL,"sha256":sha(raw),"git_blob":BLOB,"commit":COMMIT,
              "bytes":len(raw),"retrieved_utc":utc(),"license":LICENSE,
              "attribution":"Coin Metrics, Inc."}
    verify(raw)
    rows,info=parse(raw,through)
    if not reused:
        write_once(path,raw)
        write_once(receipt,json_bytes(meta))
    parts=[]
    for zone,a,b in (("pre2024",FIRST,min(SPLIT,through+timedelta(days=1))),
                     ("post2023",SPLIT,through+timedelta(days=1))):
        if a>=b:
            continue
        cols,cov=product(rows,a,b)
        doc={"schema":"coinmetrics-community-btc-v1","source":meta,"start":a.isoformat(),
             "end_exclusive":b.isoformat(),"research_eligible":False,
             "availability_time_verified":False,"series":cols}
        raw_product=json_bytes(doc)
        h=sha(raw_product)
        target=data/("acquisition_post2023" if zone=="post2023" else "acquisition_pre2024")/"coinmetrics_btc_v1"
        write_once(target/("snapshot-"+h+".json"),raw_product)
        audit={"zone":zone,"start":a.isoformat(),"end_exclusive":b.isoformat(),
               "snapshot_sha256":h,"coverage":cov,"research_eligible":False}
        q=json_bytes(audit)
        write_once(target/("audit-"+sha(q)+".json"),q)
        parts.append({**audit,"coverage":{k:{kk:vv for kk,vv in v.items() if kk!="missing_dates"}
                                             for k,v in cov.items()}})
    report={"schema":"coinmetrics-source-audit-v1","source":meta,"reused":reused,
            **info,"parts":parts,"limitations":["Original publication and revisions unverified.",
               "Raw CSV spans both eras; separate output folders are not physical isolation.",
               "MVRV is source-defined; no direct realized cap column in pinned schema.",
               "Exchange address attribution may change; not a complete exchange census.",
               "No raw or derived distribution by this collector."]}
    print(json.dumps(report),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--through",type=date.fromisoformat,default=last_completed_utc_date())
    p.add_argument("--data",type=Path,default=DATA)
    a=p.parse_args()
    run(a.data,a.through)
