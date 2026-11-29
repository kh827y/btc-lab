"""Direct NY Fed EFFR history; acquisition and coverage only, through 2023."""
import argparse
from datetime import date, datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode

from collect_treasury import fetch
from spot_hourly_archive import write_once, json_bytes
from acquisition_dates import year_end, check_daily_coverage

ROOT=Path(__file__).resolve().parent/"data"/"nyfed_effr_v1"
BASE="https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json"
TERMS="https://www.newyorkfed.org/privacy/termsofuse"
SOURCE="https://www.newyorkfed.org/markets/reference-rates/effr"
CHANGE=date(2016,3,1)
NOTICE=("The Effective Federal Funds Rate data is subject to the Terms of Use posted at newyorkfed.org. "
        "The New York Fed is not responsible for publication of the Effective Federal Funds Rate data by BTC-Lab, "
        "does not sanction or endorse any particular republication, and has no liability for your use.")
ATTRIBUTION="Federal Reserve Bank of New York; content subject to Terms of Use at newyorkfed.org."


def address(year, through=None):
    end=year_end(year,through)
    return BASE+"?"+urlencode({"startDate":f"{year}-01-01","endDate":end.isoformat()})


def number(value):
    if value is None:
        return None
    if isinstance(value,bool):
        raise ValueError("Boolean rate")
    n=Decimal(str(value))
    if not n.is_finite() or not -20<n<30:
        raise ValueError("Invalid percent rate")
    return str(n)


def parse(raw,year,through=None):
    address(year,through)
    end=year_end(year,through)
    data=json.loads(raw,parse_float=Decimal)
    records=data["refRates"]
    if not isinstance(records,list) or len(records)>366:
        raise ValueError("Unexpected records")
    rows={}
    for r in records:
        stamp=r["effectiveDate"]
        d=date.fromisoformat(stamp)
        if d.isoformat()!=stamp or d.year!=year or d>end or d.weekday()>4 or stamp in rows:
            raise ValueError("Duplicate or invalid effective date")
        if r["type"]!="EFFR":
            raise ValueError("Wrong rate type")
        rate=number(r["percentRate"])
        if rate is None:
            raise ValueError("Missing rate")
        row={"rate_percent":rate,"method":"broker_volume_weighted_mean" if d<CHANGE else "transaction_volume_weighted_median"}
        # Preserve provider flags, including revision and contingency indicators,
        # without interpreting undocumented codes or inventing release times.
        for k in ("revisionIndicator","footnoteId","footnote"):
            if k in r:
                if r[k] is not None and not isinstance(r[k],(str,int,bool)):
                    raise ValueError("Unexpected source flag")
                row[k]=r[k]
        rows[stamp]=row
    check_daily_coverage(rows,year,end)
    return dict(sorted(rows.items()))


def acquire(root,year,getter=fetch,*,through=None):
    url=address(year,through)
    end=year_end(year,through)
    folder=root/(str(year) if through is None else end.isoformat())
    receipt=folder/"source.json"
    if receipt.exists():
        meta=json.loads(receipt.read_bytes())
        h=meta["sha256"]
        if meta["url"]!=url or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("Source receipt mismatch")
        p=folder/(h+".json")
        if p.stat().st_size>4*1024*1024:
            raise ValueError("Oversized cached source")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=h or len(raw)!=meta["bytes"]:
            raise ValueError("Cache integrity failure")
    else:
        raw=getter(url)
        parse(raw,year,through)
        h=hashlib.sha256(raw).hexdigest()
        meta={"url":url,"sha256":h,"bytes":len(raw),"retrieved_utc":datetime.now(timezone.utc).isoformat(),
              "source":SOURCE,"terms":TERMS,"attribution":ATTRIBUTION,"notice":NOTICE}
        write_once(folder/"NOTICE.txt",(ATTRIBUTION+"\n"+NOTICE+"\n"+TERMS+"\n").encode())
        write_once(folder/(h+".json"),raw)
        write_once(receipt,json_bytes(meta))
    rows=parse(raw,year,through)
    product={"schema":"btc-lab/nyfed-effr-v1","source":meta,
             "modified_by":"BTC-Lab: selected fields and methodology labels; no altered rate values",
             "availability":"effective dates only; latest provider vintage, not proof of first publication",
             "rows":rows}
    write_once(folder/"daily.json",json_bytes(product))
    return {"status":"read","source":meta,"dates":len(rows),"first":min(rows),"last":max(rows),
            "pre_2016_method":sum(r["method"]=="broker_volume_weighted_mean" for r in rows.values()),
            "modern_method":sum(r["method"]=="transaction_volume_weighted_median" for r in rows.values()),
            "flagged_rows":sum(any(r.get(k) not in (None,"",0,False) for k in ("revisionIndicator","footnoteId","footnote")) for r in rows.values())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    report={"schema":"btc-lab/nyfed-effr-coverage-v1","terms":TERMS,"attribution":ATTRIBUTION,"notice":NOTICE,
            "years":{},"limitations":["Latest provider history, not publication vintages.","No missing-day filling or BTC outcomes."]}
    for y in range(2013,2024):
        try:
            r=acquire(a.root,y)
        except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
            r={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:150]}
        report["years"][str(y)]=r
        print(y,json.dumps(r),flush=True)
    path=a.root/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    write_once(path,json_bytes(report))
    return int(any(r["status"]!="read" for r in report["years"].values()))

if __name__=="__main__":
    raise SystemExit(main())
