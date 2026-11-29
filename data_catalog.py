"""Coverage/provenance inventory only; no outcome tests or trading signals.

Read one exact public upstream Git commit. Optional local content-addressed
capture retains original bytes; no secrets, provider APIs or monitoring writes.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import pandas as pd
from history_logic import METRICS, CVD, series_for
from depth_history import MARKETS, BANDS, archive_path, depth_frame

ROOT = Path(__file__).resolve().parent
UPSTREAM = "kh827y/btc-market-data"
API = "https://api.github.com/repos/" + UPSTREAM + "/commits/main"
RAW = "https://raw.githubusercontent.com/" + UPSTREAM + "/"
SHA = re.compile(r"[0-9a-f]{40}")
MAX_BYTES = 32 * 1024 * 1024
PUBLIC_PATHS = sorted({v[0] for v in METRICS.values() if not v[0].startswith("local/")}
                      | {archive_path(m) for m in MARKETS})
LOCAL_PATHS = sorted({v[0] for v in METRICS.values() if v[0].startswith("local/")})
# Current snapshots in addition to the archive files. Preserve original versions
# when captured, but do not interpret latest-only fields as historical series.
SNAPSHOT_PATHS = ["btc-options/data/latest.json", "btc-liquidity/data/latest.json"]


def now_utc():
    return datetime.now(timezone.utc).isoformat()


def hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def fetch(url, limit=MAX_BYTES):
    req = Request(url, headers={"User-Agent": "btc-lab-data-catalog/1", "Accept": "application/json"})
    with urlopen(req, timeout=35) as res:
        raw = res.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Source exceeds byte limit")
    return raw


def decode(raw):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError("Duplicate JSON key")
            out[k] = v
        return out
    doc = json.loads(raw, object_pairs_hook=pairs)
    if not isinstance(doc, dict):
        raise ValueError("Expected JSON object")
    return doc


def capture_blob(raw, root):
    """Keep original bytes, deduplicated by content; never overwrite an old blob."""
    h = hash_bytes(raw)
    folder = Path(root) / "blobs" / h[:2]
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (h + ".json")
    if path.exists():
        if hash_bytes(path.read_bytes()) != h:
            raise ValueError("Existing blob hash mismatch")
        return h
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
            tmp = Path(f.name)
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        # link is exclusive and atomic on the local NTFS/Linux filesystems.
        try:
            os.link(tmp, path)
        except FileExistsError:
            if hash_bytes(path.read_bytes()) != h:
                raise ValueError("Existing blob hash mismatch")
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    return h


def coverage(s, freq):
    valid = s.dropna()
    return {"observations": len(valid), "represented_slots": len(s),
            "null_or_missing_slots": int(s.isna().sum()) if freq else None,
            "first_valid": valid.index[0].isoformat() if len(valid) else None,
            "last_valid": valid.index[-1].isoformat() if len(valid) else None,
            "frequency": freq or "irregular/session",
            "pit": "unverified"}


def describe(path, doc, cutoff):
    rows = {}
    for label, (p, key, freq, unit, note) in METRICS.items():
        if path != p:
            continue
        try:
            rows[label] = {**coverage(series_for(label, doc, cutoff), freq),
                           "unit": unit, "definition": note}
        except (ValueError, TypeError, KeyError, OverflowError) as e:
            rows[label] = {"status": "unavailable", "error": type(e).__name__,
                           "unit": unit, "definition": note, "pit": "unverified"}
    for market in MARKETS:
        if archive_path(market) != path:
            continue
        for band in BANDS:
            try:
                df = depth_frame(doc, market, band, cutoff)
                rows["L2/" + market + "/" + band] = {**coverage(df["bid"], "D"),
                    "unit": "USD (source convention)", "definition": MARKETS[market][0]}
            except (ValueError, TypeError, KeyError, OverflowError) as e:
                rows["L2/" + market + "/" + band] = {"status": "unavailable",
                                                      "error": type(e).__name__, "pit": "unverified"}
    return rows


def cvd_structure(doc, cutoff):
    """Counts only; no sums, values or research outcomes. Not complete-hour proof."""
    out = {}
    for venue, hours in doc.get("hourly", {}).items():
        if not isinstance(hours, dict):
            continue
        dates = []
        complete = proof = 0
        for stamp, row in hours.items():
            if not isinstance(row, dict):
                continue
            try:
                t = pd.Timestamp(stamp)
                if t.tzinfo is None or t != t.floor("h") or t + pd.Timedelta(hours=1) > cutoff:
                    continue
            except (ValueError, TypeError, OverflowError):
                continue
            dates.append(t.tz_convert("UTC"))
            complete += row.get("complete") is True
            proof += row.get("complete") is True and row.get("integrity") == "id_continuous_verified"
        out[venue] = {"closed_hour_records": len(dates), "source_marked_complete": complete,
                      "id_verified_complete": proof if venue == "coinbase" else None,
                      "first": min(dates).isoformat() if dates else None,
                      "last": max(dates).isoformat() if dates else None}
    return out


def public_inventory(commit=None, capture=None, getter=fetch):
    if commit is None:
        commit = decode(getter(API))["sha"]
    if not isinstance(commit, str) or not SHA.fullmatch(commit):
        raise ValueError("Expected exact upstream commit SHA")
    cutoff = pd.Timestamp.now(tz="UTC")
    report = {"upstream": UPSTREAM, "commit": commit, "as_of_utc": cutoff.isoformat(), "files": {}}
    for path in sorted(set(PUBLIC_PATHS + SNAPSHOT_PATHS)):
        entry = {"url": RAW + commit + "/" + path}
        if path == "btc-macro/data/fred_history.json":
            report["files"][path] = {**entry, "status": "restricted_pending_permissions"}
            continue
        try:
            raw = getter(entry["url"])
            entry.update(bytes=len(raw), sha256=hash_bytes(raw), retrieved_utc=now_utc())
            if capture is not None:
                capture_blob(raw, capture)
                entry["captured_locally"] = True
            doc = decode(raw)
            entry["metrics"] = describe(path, doc, cutoff)
            if path == CVD:
                entry["venue_structure"] = cvd_structure(doc, cutoff)
            entry["status"] = "read"
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as e:
            entry.update(status="unavailable", error=type(e).__name__, detail=str(e)[:200])
        report["files"][path] = entry
    return report


def local_inventory(root=ROOT):
    """Explicit owner-local command; no provider keys, outcomes, or private mailboxes."""
    root = Path(root)
    cutoff = pd.Timestamp.now(tz="UTC")
    report = {"as_of_utc": cutoff.isoformat(), "files": {}, "research_reports": []}
    for path in LOCAL_PATHS:
        file = root / "data" / "extended" / Path(path).name
        try:
            with file.open("rb") as f:
                raw = f.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("Source exceeds byte limit")
            report["files"][path] = {"status": "read", "bytes": len(raw), "sha256": hash_bytes(raw),
                                     "metrics": describe(path, decode(raw), cutoff)}
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as e:
            report["files"][path] = {"status": "unavailable", "error": type(e).__name__}
    # Inspect only sizes/presence of explicitly named coverage reports, never outcome CSVs.
    paths = [root / "data" / "binance_1m" / "audit.json"]
    research = root / "data" / "research"
    for name in ("coverage.json", "panel_coverage.json", "source_audit.json"):
        paths.extend(research.glob("*/" + name))
    for p in sorted(set(paths)):
        if p.is_file():
            report["research_reports"].append({"path": p.relative_to(root).as_posix(),
                                                 "bytes": p.stat().st_size})
    db = root / "data" / "history.sqlite3"
    if db.is_file():
        try:
            with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as con:
                rows = con.execute("SELECT metric,version,COUNT(*),COUNT(value),MIN(ts),MAX(ts) "
                                   "FROM observations GROUP BY metric,version ORDER BY metric,version").fetchall()
            report["rolling_db"] = [{"metric": m, "version": v, "records": n,
                                      "numeric_records": k, "first": a, "last": b,
                                      "pit": "unverified; latest revision only"} for m,v,n,k,a,b in rows]
        except sqlite3.Error as e:
            report["rolling_db_error"] = type(e).__name__
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--commit")
    p.add_argument("--local", action="store_true")
    p.add_argument("--capture", action="store_true", help="retain public source bytes locally")
    p.add_argument("--out")
    args = p.parse_args(argv)
    base = ROOT / "data" / "data_catalog"
    report = {"schema": "btc-lab/data-catalog/1"}
    if args.local:
        report["local"] = local_inventory()
    try:
        report["public"] = public_inventory(args.commit, base if args.capture else None)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        if not args.local:
            raise
        public = {"upstream": UPSTREAM, "commit": None, "as_of_utc": now_utc(),
                  "status": "unavailable", "error": type(exc).__name__, "files": {}}
        if isinstance(exc, HTTPError):
            public["http_status"] = exc.code
        report["public"] = public
        print("Public inventory unavailable; retaining local inventory only.", flush=True)
        if isinstance(exc, HTTPError):
            print("HTTP status:", exc.code, flush=True)
        print("No retry or unpinned source fallback.", flush=True)
    report["limitations"] = ["Coverage is not historical publication-time proof.",
        "No market outcomes evaluated; no missing values filled.",
        "Current snapshot dates do not establish initial availability or continuous collection.",
        "Research report presence is not validation of its content."]
    out = Path(args.out) if args.out else base / ("inventory-" +
          datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("Inventory:", out)
    for path, entry in report["public"]["files"].items():
        print(entry["status"], path, "metrics:", len(entry.get("metrics", {})))


if __name__ == "__main__":
    main()
