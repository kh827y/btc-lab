"""Owner-local ALFRED revision archive (measurement only, no outcome access).

The key is entered locally and never stored in output or logs. Keep source
real-time dates, including clipped boundaries; do not infer intraday releases.
"""
import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from getpass import getpass
import json
import os
from pathlib import Path
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from data_catalog import capture_blob, decode, hash_bytes

ROOT = Path(__file__).resolve().parent / "data" / "alfred_v1"
BASE = "https://api.stlouisfed.org/fred/series/observations"
FIRST = "2013-01-01"
LAST = "2023-12-31"
SERIES = (
    "DFF", "DFEDTARL", "DFEDTARU", "DGS2", "DGS10", "DFII10",
    "DTWEXBGS", "WALCL", "WTREGEN", "RRPONTSYD",
    "CPIAUCSL", "CPILFESL", "PCEPI", "PCEPILFE", "PAYEMS", "UNRATE", "ICSA", "GDPC1",
)
LIMIT, MAX_PAGES, MAX_BYTES = 10000, 30, 8 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def now():
    return datetime.now(timezone.utc).isoformat()


def params(series, offset):
    if series not in SERIES or type(offset) is not int or offset < 0:
        raise ValueError("Invalid series/offset")
    return {"series_id": series, "file_type": "json", "units": "lin",
            "observation_start": FIRST, "observation_end": LAST,
            "realtime_start": FIRST, "realtime_end": LAST, "output_type": 1,
            "order_by": "observation_date", "sort_order": "asc",
            "limit": LIMIT, "offset": offset}


def fetch(query, key):
    # Never print or save the credential-bearing URL.
    url = BASE + "?" + urlencode({**query, "api_key": key})
    try:
        req = Request(url, headers={"User-Agent": "btc-lab-alfred/1"})
        with build_opener(NoRedirect()).open(req, timeout=45) as res:
            raw = res.read(MAX_BYTES + 1)
    except HTTPError as e:
        raise ValueError("FRED HTTP " + str(e.code)) from None
    except OSError:
        raise ValueError("FRED network error") from None
    if len(raw) > MAX_BYTES or key.encode() in raw:
        raise ValueError("Response too large or contains credential")
    return raw


def exact_date(s):
    if not isinstance(s,str) or date.fromisoformat(s).isoformat() != s:
        raise ValueError("Noncanonical date")
    return s


def parse_page(raw, query):
    if len(raw) > MAX_BYTES:
        raise ValueError("Response exceeds cap")
    d = decode(raw)
    for k in ("observation_start", "observation_end", "realtime_start",
              "realtime_end", "units", "output_type", "offset", "limit"):
        if d.get(k) != query[k]:
            raise ValueError("Response metadata mismatch: " + k)
    count, rows = d.get("count"), d.get("observations")
    if type(count) is not int or count < 0 or not isinstance(rows,list):
        raise ValueError("Invalid page count")
    if len(rows) != min(LIMIT, max(0,count-query["offset"])):
        raise ValueError("Unexpected page length")
    out=[]
    for r in rows:
        obs, a, b = (exact_date(r[k]) for k in ("date","realtime_start","realtime_end"))
        if not FIRST <= obs <= LAST or not FIRST <= a <= b <= LAST:
            raise ValueError("Outside requested observation/vintage range")
        value = r["value"]
        if not isinstance(value,str):
            raise ValueError("Non-string observation value")
        if value != ".":
            try:
                if not Decimal(value).is_finite():
                    raise ValueError("Invalid numeric value")
            except InvalidOperation:
                raise ValueError("Invalid numeric value") from None
        out.append((obs,a,b,value))
    return count,out


def collect_series(root, series, key, getter=fetch):
    pages, versions = [], defaultdict(list)
    count0=None
    for i in range(MAX_PAGES):
        query=params(series, i*LIMIT)
        raw=getter(query,key)
        if key.encode() in raw:
            raise ValueError("Credential present in response")
        count,rows=parse_page(raw,query)
        if count0 is None:
            count0=count
        elif count != count0:
            raise ValueError("Count changed during pagination")
        h=capture_blob(raw,root)
        pages.append({"endpoint":BASE,"params":query,"sha256":h,
                      "bytes":len(raw),"retrieved_utc":now()})
        for obs,a,b,value in rows:
            versions[obs].append((a,b,value))
        if query["offset"]+len(rows)>=count:
            break
    else:
        raise ValueError("Pagination cap exceeded")
    revised=missing=valid=0
    for obs,rows in versions.items():
        rows.sort()
        prev=None
        for a,b,v in rows:
            if prev is not None and a<=prev:
                raise ValueError("Duplicate or overlapping real-time intervals")
            prev=b
        values={Decimal(v) for _,_,v in rows if v!="."}
        revised += len(values)>1
        valid += bool(values)
        missing += not values
    return {"status":"read" if valid else "no_numeric_observations","pages":pages,"version_rows":count0,
            "observation_dates":len(versions),"numeric_dates":valid,
            "missing_only_dates":missing,"dates_with_changed_numeric_value":revised,
            "first":min(versions) if versions else None,
            "last":max(versions) if versions else None}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--series",choices=SERIES,nargs="+",default=list(SERIES))
    args=p.parse_args()
    if len(set(args.series))!=len(args.series):
        raise SystemExit("Duplicate series")
    key=os.environ.get("FRED_API_KEY") or getpass("FRED API key (local only): ").strip()
    if not re.fullmatch(r"[a-z0-9]{32}",key):
        raise SystemExit("Expected a 32-character lowercase alphanumeric FRED key")
    report={"schema":"btc-lab/alfred-v1","range":[FIRST,LAST],"series":{},
            "limitations":["Real-time intervals are ALFRED dates, not exact release timestamps.",
                           "Intervals can be clipped to query boundaries; gaps are not filled.",
                           "Revised and missing values are preserved. No outcome calculation.",
                           "Not a guarantee of full publication-time accuracy or coverage."]}
    for series in args.series:
        try:
            entry=collect_series(ROOT,series,key)
        except (OSError,ValueError,KeyError,TypeError,OverflowError) as exc:
            # Do not emit exception text: third-party errors can include URLs.
            entry={"status":"unavailable","error":type(exc).__name__}
            if str(exc).startswith("FRED HTTP ") and str(exc)[10:].isdigit():
                entry["http_status"]=str(exc)[10:]
        report["series"][series]=entry
        print(series,entry["status"],entry.get("numeric_dates"),entry.get("http_status",""),flush=True)
    ROOT.mkdir(parents=True,exist_ok=True)
    path=ROOT/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    with path.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
        f.write("\n")
    print("Report:",path)
    return int(any(r["status"]!="read" for r in report["series"].values()))


if __name__=="__main__":
    raise SystemExit(main())
