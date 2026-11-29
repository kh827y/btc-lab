"""Recent daily Deribit BTC DVOL acquisition only, separate from frozen studies."""
import argparse
from datetime import date,timedelta
import json
from pathlib import Path
import time
from urllib.error import HTTPError
from binance_minute import digest
from acquisition_dates import last_completed_utc_date
from research_daily_usd import fetch,windows,LIMIT
from research_dvol import ms,url,parse_page,PAGE_DAYS
from spot_hourly_archive import write_once,json_bytes,utc

ROOT=Path(__file__).resolve().parent/"data"/"acquisition_post2023"/"dvol_v1"
FIRST=date(2024,1,1)
TERMS="https://support.deribit.com/hc/en-us/articles/25944532191645-Deribit-Exchange-Membership-Terms-Deribit-FZE"

def page(root,a,b,end_ms,getter=fetch):
    address=url(a,end_ms)
    folder=root/"pages"/a.isoformat()/str(end_ms)
    receipt=folder/"source.json"
    reused=receipt.exists()
    if reused:
        meta=json.loads(receipt.read_bytes())
        h=meta["sha256"]
        if meta["url"]!=address or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("Cached source identity mismatch")
        p=folder/(h+".json")
        if p.stat().st_size>LIMIT:
            raise ValueError("Cached response cap")
        raw=p.read_bytes()
        if len(raw)!=meta["bytes"] or digest(raw)!=h:
            raise ValueError("Cached DVOL response mismatch")
    else:
        raw=getter(address,LIMIT)
        if len(raw)>LIMIT:
            raise ValueError("Response cap")
        meta={"url":address,"sha256":digest(raw),"bytes":len(raw),
              "retrieved_utc":utc(),"terms":TERMS}
    rows,cursor=parse_page(raw,a,b,end_ms)
    if not reused:
        write_once(folder/(meta["sha256"]+".json"),raw)
        write_once(receipt,json_bytes(meta))
    return rows,cursor,{**meta,"reused":reused,"rows":len(rows)}

def run(root,start,end,*,getter=fetch,pause=time.sleep):
    root=Path(root)
    if not FIRST<=start<end<=last_completed_utc_date()+timedelta(days=1) or (end-start).days>1100:
        raise ValueError("Use completed post-2023 dates, maximum 1100 days")
    plan=list(windows(start,end,PAGE_DAYS))
    out={}
    entries=[]
    stopped=False
    for a,b in plan:
        item={"start":a.isoformat(),"end_exclusive":b.isoformat(),"expected":(b-a).days}
        if stopped:
            entries.append({**item,"status":"not_attempted"})
            continue
        end_ms=ms(b)-1
        segment={}
        pages=[]
        try:
            for _ in range(4):
                rows,cursor,info=page(root,a,b,end_ms,getter)
                pages.append(info)
                for d,r in rows.items():
                    if d in segment and segment[d]!=r:
                        raise ValueError("Conflicting overlapping candles")
                    segment[d]=r
                if cursor is None:
                    break
                end_ms=cursor
                pause(.5)
            else:
                raise ValueError("Continuation cap reached")
            if set(out)&set(segment):
                raise ValueError("Overlapping windows")
            out.update(segment)
            item.update(status="acquired",valid=len(segment),pages=pages)
        except (OSError,ValueError,KeyError,TypeError,OverflowError) as exc:
            item.update(status="unavailable",error=type(exc).__name__,detail=str(exc)[:160],pages=pages)
            if isinstance(exc,HTTPError):
                item["http_status"]=exc.code
            stopped=True
        entries.append(item)
        if not stopped and b<end:
            pause(.5)
    expected=[start+timedelta(days=i) for i in range((end-start).days)]
    missing=[d.isoformat() for d in expected if d not in out]
    doc={"schema":"recent-dvol-source-v1","source":"Deribit BTC DVOL",
         "unit":"annualized implied volatility percent","start":start.isoformat(),
         "end_exclusive":end.isoformat(),"rows":{d.isoformat():list(out[d]) for d in sorted(out)},
         "source_pages":[p["sha256"] for e in entries for p in e.get("pages",[])],
         "research_eligible":False,"availability_time_verified":False}
    payload=json_bytes(doc)
    h=digest(payload)
    write_once(root/("snapshot-"+h+".json"),payload)
    report={"schema":"recent-dvol-report-v1","start":start.isoformat(),
            "end_exclusive":end.isoformat(),"expected":len(expected),"valid":len(out),
            "missing_dates":missing,"entries":entries,"snapshot_sha256":h,
            "research_eligible":False,
            "limitations":["Personal use only; no source or derived data redistribution.",
                "Index only, not skew or term structure, not physical probability.",
                "Historical first publication and revisions not established; no filling."]}
    raw=json_bytes(report)
    write_once(root/("report-"+digest(raw)+".json"),raw)
    print(json.dumps(report),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start",type=date.fromisoformat,default=FIRST)
    p.add_argument("--end",type=date.fromisoformat,default=last_completed_utc_date()+timedelta(days=1))
    p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    r=run(a.root,a.start,a.end)
    raise SystemExit(int(r["expected"]!=r["valid"] or any(e["status"]!="acquired" for e in r["entries"])))
