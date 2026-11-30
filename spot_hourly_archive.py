"""Resumable spot archive aggregation, measurement only.

Legacy pre-2024 paths remain unchanged; explicit recent OKX acquisition is
separate, non-research storage, subject to personal-use terms.

Archive side follows documented public trade conventions provisionally. Candle
reconciliation checks total BTC/USDT volume, not the sign of taker flow.
Raw and derived files stay local; the cloud pilot prints metadata only.
"""
import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, localcontext
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import zipfile
from urllib.error import HTTPError
from acquisition_dates import last_completed_utc_date

from spot_archive_probe import download, unpack, inspect_csv, MAX_DOWNLOAD

ROOT = Path(__file__).resolve().parent / "data" / "spot_hourly_v1"
RECENT_ROOT = ROOT.parent / "acquisition_post2023" / "spot_hourly_v1"
HOUR = 3600000
VENUES = ("bybit", "okx")
FIRST = {"bybit": date(2022, 11, 1), "okx": date(2021, 9, 1)}
END = date(2024, 1, 1)
SCHEMA = "spot-hourly-v1"
TOL = Decimal("0.0001")  # 0.01%; measurement screen, not a scientific threshold


def url_for(venue, day, *, through=None):
    d = date.fromisoformat(day)
    if d.isoformat()!=day or venue not in VENUES:
        raise ValueError("Invalid venue/date")
    if through is None:
        if not FIRST[venue] <= d < END:
            raise ValueError("Outside permitted pre-2024 source range")
    elif (type(through) is not date or through>last_completed_utc_date()
          or venue!="okx" or not END<=d<=through):
        raise ValueError("Explicit completed-date recent OKX acquisition only")
    if venue == "bybit":
        return "https://public.bybit.com/spot/BTCUSDT/BTCUSDT_" + day + ".csv.gz"
    return "https://static.okx.com/cdn/okex/traderecords/trades/daily/" + day.replace("-", "") + "/BTC-USDT-trades-" + day + ".zip"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def write_once(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(tmp, path)
        except FileExistsError:
            if path.read_bytes() != raw:
                raise ValueError("Refusing to replace existing file: " + path.name)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def json_bytes(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def cached(root, venue, day, getter=download, *, through=None):
    url = url_for(venue, day, through=through)
    folder = root / venue / day
    receipt = folder / "source.json"
    if receipt.exists():
        meta = json.loads(receipt.read_bytes())
        if meta.get("url") != url or meta.get("schema") != SCHEMA:
            raise ValueError("Cache provenance mismatch")
        h = meta.get("sha256", "")
        if len(h) != 64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("Invalid cached SHA")
        path = folder / (h + ".archive")
        if path.stat().st_size > MAX_DOWNLOAD:
            raise ValueError("Cached archive exceeds cap")
        raw = path.read_bytes()
        if len(raw) != meta["bytes"] or sha(raw) != h:
            raise ValueError("Cached bytes mismatch")
        return raw, meta, True
    raw = getter(url)
    if len(raw) > MAX_DOWNLOAD:
        raise ValueError("Archive exceeds cap")
    meta = {"schema": SCHEMA, "url": url, "sha256": sha(raw),
            "bytes": len(raw), "retrieved_utc": utc()}
    write_once(folder / (meta["sha256"] + ".archive"), raw)
    write_once(receipt, json_bytes(meta))
    return raw, meta, False


def aggregate(venue, day, data, *, row_limit=None):
    audit = inspect_csv(venue, day, data, row_limit=row_limit)
    if (audit["status"] != "format_pass" or audit["id_range_missing"] != 0
            or audit["backwards_timestamp_rows"] != 0):
        raise ValueError("Archive failed strict integrity screen: " + str(audit))
    reader = csv.reader(io.TextIOWrapper(io.BytesIO(data), encoding="utf-8-sig", newline=""))
    fields = [s.split("/")[0].strip().lower() for s in next(reader)]
    names = ("timestamp", "volume") if venue == "bybit" else ("created_time", "size")
    ti, vi, pi, si = [fields.index(n) for n in (*names, "price", "side")]
    rows = {}
    with localcontext() as ctx:
        ctx.prec = 40
        for row in reader:
            ts = int(row[ti]) // HOUR * HOUR
            item = rows.setdefault(ts, {"buy_btc": Decimal(0), "sell_btc": Decimal(0),
                                        "buy_usdt": Decimal(0), "sell_usdt": Decimal(0), "trades": 0})
            side = row[si].lower()
            size, price = Decimal(row[vi]), Decimal(row[pi])
            item[side + "_btc"] += size
            item[side + "_usdt"] += size * price
            item["trades"] += 1
        if len(rows) != 24 or sum(r["trades"] for r in rows.values()) != audit["rows"]:
            raise ValueError("Aggregation accounting mismatch")
        out = []
        for ts, row in sorted(rows.items()):
            row["net_usdt"] = row["buy_usdt"] - row["sell_usdt"]
            out.append({"hour_ms": ts, **{k: str(v) if isinstance(v, Decimal) else v for k,v in row.items()}})
    return audit, out


def candle_url(venue, rows):
    start, end = rows[0]["hour_ms"], rows[-1]["hour_ms"]
    if venue == "bybit":
        base = "https://api.bybit.com/v5/market/kline"
        args = {"category":"spot","symbol":"BTCUSDT","interval":"60",
                "start":start,"end":end+HOUR-1,"limit":24}
    else:
        base = "https://www.okx.com/api/v5/market/history-candles"
        args = {"instId":"BTC-USDT","bar":"1H","after":end+HOUR,"before":start-HOUR,"limit":24}
    return base + "?" + urlencode(args)


def candle_download(url):
    with urlopen(Request(url, headers={"User-Agent":"btc-lab-spot-hourly/1"}), timeout=30) as res:
        raw = res.read(1024*1024+1)
    if len(raw) > 1024*1024:
        raise ValueError("Candle response too large")
    return raw


def reconcile(venue, rows, raw):
    doc = json.loads(raw)
    if venue == "bybit":
        result = doc["result"]
        if doc["retCode"] != 0 or result["symbol"] != "BTCUSDT" or result["category"] != "spot":
            raise ValueError("Wrong candle response")
        candles = result["list"]
    else:
        if doc["code"] != "0":
            raise ValueError("Wrong candle response")
        candles = doc["data"]
    lookup = {}
    for c in candles:
        ts = int(c[0])
        if ts in lookup:
            raise ValueError("Duplicate candle")
        if venue == "okx" and c[8] != "1":
            raise ValueError("Unconfirmed candle")
        a,b = Decimal(c[5]), Decimal(c[6] if venue == "bybit" else c[7])
        if not a.is_finite() or not b.is_finite() or min(a,b) <= 0:
            raise ValueError("Invalid candle volume")
        lookup[ts] = (a,b)
    covered = matched = 0
    max_btc = max_usdt = Decimal(0)
    for row in rows:
        if row["hour_ms"] not in lookup:
            continue
        covered += 1
        a,b = lookup[row["hour_ms"]]
        da = abs((Decimal(row["buy_btc"])+Decimal(row["sell_btc"]))/a-1)
        db = abs((Decimal(row["buy_usdt"])+Decimal(row["sell_usdt"]))/b-1)
        max_btc, max_usdt = max(max_btc,da), max(max_usdt,db)
        matched += da <= TOL and db <= TOL
    return {"status":"matched" if matched == len(rows) == 24 else "mismatch",
            "covered":covered, "matched":matched, "max_relative_btc":str(max_btc) if covered else None,
            "max_relative_usdt":str(max_usdt) if covered else None,
            "tolerance":str(TOL), "direction_independently_verified":False}


def process(root, venue, day, getter=download, candles=candle_download, *, through=None):
    raw, source, reused = cached(root,venue,day,getter,through=through)
    audit, rows = aggregate(venue,day,unpack(venue,raw))
    folder = root / venue / day
    target = folder / "hourly.json"
    product = {"schema": SCHEMA, "venue":venue, "symbol":"BTCUSDT" if venue=="bybit" else "BTC-USDT",
               "market":"spot", "quote":"USDT", "source":source, "audit":audit,
               "side_semantics":"documented public taker convention; archive sign not independently verified",
               "research_ready":False, "rows":rows}
    write_once(target,json_bytes(product))
    url = candle_url(venue,rows)
    receipt = folder / "candle-source.json"
    try:
        if receipt.exists():
            m = json.loads(receipt.read_bytes())
            h = m["sha256"]
            if m["url"] != url or len(h)!=64 or any(c not in "0123456789abcdef" for c in h):
                raise ValueError("Candle provenance mismatch")
            p = folder / (h + ".candles.json")
            if p.stat().st_size > 1024*1024:
                raise ValueError("Cached candles too large")
            response = p.read_bytes()
            if sha(response)!=h:
                raise ValueError("Cached candles hash mismatch")
        else:
            response = candles(url)
            if len(response)>1024*1024:
                raise ValueError("Candle response too large")
            # Do not permanently cache transient API error responses.
            check = reconcile(venue,rows,response)
            m = {"url":url,"sha256":sha(response),"retrieved_utc":utc()}
            write_once(folder/(m["sha256"]+".candles.json"),response)
            write_once(receipt,json_bytes(m))
        check = reconcile(venue,rows,response)
        check["source"] = m
    except (OSError, ValueError, KeyError, IndexError, TypeError, ArithmeticError) as e:
        check={"status":"unavailable","error":type(e).__name__,"detail":str(e)[:200],"url":url}
        if isinstance(e,HTTPError):
            check["http_status"]=e.code
    return {"venue":venue,"day":day,"status":"aggregated","source":source,"reused":reused,
            "rows":len(rows),"trades":audit["rows"],"hourly_sha256":sha(target.read_bytes()),
            "candle_reconciliation":check}


def run(root, venues, start, end, *, through=None):
    if not 1 <= (end-start).days <= 31:
        raise ValueError("Batch must be 1–31 days, end exclusive")
    if not venues or len(set(venues))!=len(venues):
        raise ValueError("Invalid venue selection")
    if through is not None and Path(root).resolve()==ROOT.resolve():
        raise ValueError("Recent acquisition must not use legacy root")
    entries=[]
    stopped={}
    for venue in venues:
        for i in range((end-start).days):
            day=(start+timedelta(days=i)).isoformat()
            url_for(venue,day,through=through)
    for venue in venues:
        for i in range((end-start).days):
            day=(start+timedelta(days=i)).isoformat()
            if venue in stopped:
                entries.append({"venue":venue,"day":day,"status":"not_attempted","reason":stopped[venue]})
                continue
            try:
                item=process(root,venue,day,through=through)
            except (OSError,ValueError,EOFError,UnicodeError,zipfile.BadZipFile,csv.Error,
                    StopIteration,ArithmeticError) as e:
                item={"venue":venue,"day":day,"status":"unavailable",
                      "error":type(e).__name__,"detail":str(e)[:240]}
                if isinstance(e,HTTPError):
                    item["http_status"]=e.code
            code=item.get("http_status") or item.get("candle_reconciliation",{}).get("http_status")
            if code in (401,403,429):
                stopped[venue]="Source access/rate restriction "+str(code)
            entries.append(item)
            print(json.dumps(item),flush=True)
    return {"schema":SCHEMA,"entries":entries,"acquisition_through":through.isoformat() if through else None,
        "stopped_venues":stopped,"research_eligible":False,"limitations":[
        "No outcome calculations; file-day boundary differs between venues.",
        "Do not infer full archive coverage from occupied hours.",
        "Total candle volume reconciliation cannot prove taker direction.",
        "Research use remains subject to active policy and data approval."]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--venue",choices=(*VENUES,"both"),default="both")
    p.add_argument("--start",type=date.fromisoformat,default=date(2023,11,1))
    p.add_argument("--end",type=date.fromisoformat,default=date(2023,12,1))
    p.add_argument("--root",type=Path,help="Default: legacy or separate recent acquisition root")
    p.add_argument("--through",type=date.fromisoformat,help="Explicit recent OKX completed-date acquisition cutoff")
    args=p.parse_args()
    root=args.root if args.root is not None else (RECENT_ROOT if args.through is not None else ROOT)
    report=run(root,VENUES if args.venue=="both" else (args.venue,),args.start,args.end,through=args.through)
    path=root/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    write_once(path,json_bytes(report))
    print("Report:",path)
    return int(any(x["status"]!="aggregated" or x["candle_reconciliation"]["status"]!="matched" for x in report["entries"]))


if __name__=="__main__":
    raise SystemExit(main())
