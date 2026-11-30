"""Bounded source-format and coverage probe. No strategy, outcome or trade-flow calculation."""
import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import gzip
import hashlib
import io
import json
from pathlib import Path
from urllib.request import Request, urlopen
import zipfile

MAX_DOWNLOAD = 64 * 1024 * 1024
MAX_UNCOMPRESSED = 512 * 1024 * 1024
MAX_ROWS = 2_000_000
MAX_EXPLICIT_ROWS = 5_000_000
DATES = ("2023-01-15", "2023-11-15")
ROOT = Path(__file__).resolve().parent


def source_url(venue, day):
    if day not in DATES:
        raise ValueError("Probe dates are fixed in development history")
    if venue == "bybit":
        return "https://public.bybit.com/spot/BTCUSDT/BTCUSDT_" + day + ".csv.gz"
    if venue == "okx":
        return "https://static.okx.com/cdn/okex/traderecords/trades/daily/" + day.replace("-", "") + "/BTC-USDT-trades-" + day + ".zip"
    raise ValueError("Unknown venue")


def download(url):
    req = Request(url, headers={"User-Agent": "btc-lab-source-probe/1"})
    with urlopen(req, timeout=40) as res:
        if res.status != 200:
            raise ValueError("Non-200 download")
        length = res.headers.get("Content-Length")
        if length and int(length) > MAX_DOWNLOAD:
            raise ValueError("Declared file exceeds compressed cap")
        raw = res.read(MAX_DOWNLOAD + 1)
    if len(raw) > MAX_DOWNLOAD:
        raise ValueError("Compressed cap exceeded")
    return raw


def unpack(venue, raw):
    if len(raw) > MAX_DOWNLOAD:
        raise ValueError("Compressed cap exceeded")
    if venue == "bybit":
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:
            data = f.read(MAX_UNCOMPRESSED + 1)
    elif venue == "okx":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members = [m for m in z.infolist() if not m.is_dir()]
            if len(members) != 1 or not members[0].filename.lower().endswith(".csv"):
                raise ValueError("Expected one CSV member")
            if members[0].file_size > MAX_UNCOMPRESSED:
                raise ValueError("Declared uncompressed cap exceeded")
            with z.open(members[0]) as f:
                data = f.read(MAX_UNCOMPRESSED + 1)
    else:
        raise ValueError("Unknown venue")
    if len(data) > MAX_UNCOMPRESSED:
        raise ValueError("Uncompressed cap exceeded")
    return data


def positive_decimal(value):
    d = Decimal(value)
    return d.is_finite() and d > 0


def inspect_csv(venue, day, data, *, row_limit=None):
    # Explicit per-call capacity for large local archives; default unchanged.
    limit = MAX_ROWS if row_limit is None else row_limit
    if type(limit) is not int or not 1 <= limit <= MAX_EXPLICIT_ROWS:
        raise ValueError("Invalid row limit")
    reader = csv.reader(io.TextIOWrapper(io.BytesIO(data), encoding="utf-8-sig", newline=""))
    header = next(reader)
    fields = [s.split("/")[0].strip().lower() for s in header]
    if len(set(fields)) != len(fields):
        raise ValueError("Duplicate column")
    if venue == "bybit":
        required = ("id", "timestamp", "price", "volume", "side")
        id_name, ts_name, size_name = "id", "timestamp", "volume"
        offset = 0
    elif venue == "okx":
        required = ("trade_id", "created_time", "price", "size", "side")
        id_name, ts_name, size_name = "trade_id", "created_time", "size"
        offset = 8
    else:
        raise ValueError("Unknown venue")
    if not set(required).issubset(fields):
        return {"status": "unrecognized_schema", "header": header}
    idx = {name: fields.index(name) for name in required}
    instrument_idx = fields.index("instrument_name") if "instrument_name" in fields else None
    start = datetime.fromisoformat(day).replace(tzinfo=timezone(timedelta(hours=offset)))
    lower = int(start.timestamp()) * 1000
    upper = lower + 86400000
    seen = set()
    hours = set()
    first = last = prev = None
    invalid = duplicates = outside = backwards = n = 0
    for row in reader:
        n += 1
        if n > limit:
            raise ValueError("Row cap exceeded")
        try:
            if len(row) != len(fields):
                raise ValueError("Unexpected column count")
            if instrument_idx is not None and row[instrument_idx] != "BTC-USDT":
                raise ValueError("Wrong instrument")
            ident = int(row[idx[id_name]])
            ts = int(row[idx[ts_name]])
            if ident < 0 or row[idx["side"]].lower() not in ("buy", "sell"):
                raise ValueError("Invalid ID/side")
            if not positive_decimal(row[idx["price"]]) or not positive_decimal(row[idx[size_name]]):
                raise ValueError("Invalid price/size")
        except (ValueError, InvalidOperation, IndexError):
            invalid += 1
            continue
        if ident in seen:
            duplicates += 1
        seen.add(ident)
        if not lower <= ts < upper:
            outside += 1
        else:
            hours.add((ts - lower) // 3600000)
        first = ts if first is None else min(first, ts)
        last = ts if last is None else max(last, ts)
        if prev is not None and ts < prev:
            backwards += 1
        prev = ts
    id_gaps = (max(seen) - min(seen) + 1 - len(seen)) if seen else None
    return {
        "status": "format_pass" if n and not (invalid or duplicates or outside) and len(hours) == 24 else "needs_review",
        "header": header, "rows": n, "invalid_rows": invalid, "duplicate_ids": duplicates,
        "outside_expected_day": outside, "hours_with_trades": len(hours),
        "expected_day_utc_start": start.astimezone(timezone.utc).isoformat(),
        "first_ms": first, "last_ms": last, "id_range_missing": id_gaps,
        "backwards_timestamp_rows": backwards,
        "complete_trade_tape_proven": False,
    }


def probe():
    entries = []
    for venue in ("bybit", "okx"):
        for day in DATES:
            url = source_url(venue, day)
            item = {"venue": venue, "day": day, "url": url}
            try:
                raw = download(url)
                item.update(compressed_bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                            retrieved_utc=datetime.now(timezone.utc).isoformat())
                data = unpack(venue, raw)
                item["uncompressed_bytes"] = len(data)
                item.update(inspect_csv(venue, day, data))
            except (OSError, ValueError, EOFError, UnicodeError, zipfile.BadZipFile, csv.Error, StopIteration) as exc:
                item.update(status="unavailable", error=type(exc).__name__, detail=str(exc)[:200])
            entries.append(item)
    return {"schema": "btc-lab/spot-archive-probe/1", "entries": entries,
            "limits": {"max_download": MAX_DOWNLOAD, "max_uncompressed": MAX_UNCOMPRESSED,
                       "max_rows": MAX_ROWS},
            "limitations": ["Two development days per venue only; no general coverage claim.",
                            "Valid rows and occupied hours do not establish complete executions.",
                            "Archive side semantics need independent confirmation before CVD aggregation.",
                            "Raw trade archives not retained by this probe; no values or outcomes reported."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True)
    args = p.parse_args()
    report = probe()
    out = Path(args.out)
    with out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
