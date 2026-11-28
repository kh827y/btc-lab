"""Recover public rolling archive versions from Git history, without running research.

Daily samples are a bounded first pass, not a complete revision trail or proof of
availability at the time of observation. Raw snapshots can be retained locally.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd

from data_catalog import (API, RAW, ROOT, SHA, UPSTREAM, capture_blob, decode, fetch,
                          hash_bytes, now_utc)
from history_logic import METRICS, series_for

PATHS = (
    "btc-macro/data/fred_history.json",
    "btc-spot-cvd/data/state.json",
    "btc-derivatives/data/latest.json",
    "btc-options/data/derived_history.json",
)
API_COMMITS = "https://api.github.com/repos/" + UPSTREAM + "/commits"
PER_PAGE, MAX_PAGES = 100, 12


def history(commit, path, getter=fetch):
    items, seen = [], set()
    for page in range(1, MAX_PAGES + 1):
        url = API_COMMITS + "?" + urlencode({"sha": commit, "path": path,
                                               "per_page": PER_PAGE, "page": page})
        data = json.loads(getter(url))
        if not isinstance(data, list) or len(data) > PER_PAGE:
            raise ValueError("Unexpected commit list")
        for row in data:
            sha = row["sha"]
            t = pd.Timestamp(row["commit"]["committer"]["date"])
            if not SHA.fullmatch(sha) or t.tzinfo is None or sha in seen:
                raise ValueError("Invalid or duplicated history entry")
            seen.add(sha)
            items.append((sha, t.tz_convert("UTC")))
        if len(data) < PER_PAGE:
            return items, True
    return items, False


def daily_samples(items):
    """Include both the earliest and latest available commit on each UTC day."""
    groups = defaultdict(list)
    for sha, ts in items:
        groups[ts.date()].append((sha, ts))
    result = {}
    for rows in groups.values():
        rows.sort(key=lambda r: (r[1], r[0]))
        for sha, ts in (rows[0], rows[-1]):
            result[sha] = ts
    return sorted(result.items(), key=lambda r: (r[1], r[0]))


def update_counts(unions, path, doc, cutoff):
    """Use existing metric-specific validation, never merge different series."""
    for label, (source, key, freq, unit, note) in METRICS.items():
        if source != path:
            continue
        try:
            s = series_for(label, doc, cutoff).dropna()
        except (TypeError, ValueError, KeyError, OverflowError):
            continue
        bucket = unions.setdefault(label, {"values": {}, "revised": set(),
                                          "unit": unit, "frequency": freq})
        for ts, value in s.items():
            time = ts.isoformat()
            if time in bucket["values"] and bucket["values"][time] != float(value):
                bucket["revised"].add(time)
            bucket["values"][time] = float(value)


def summaries(unions):
    out = {}
    for label, row in unions.items():
        dates = sorted(row["values"])
        out[label] = {"unit": row["unit"], "frequency": row["frequency"],
                      "unique_valid_observations": len(dates),
                      "first": dates[0] if dates else None,
                      "last": dates[-1] if dates else None,
                      "timestamps_with_different_sampled_values": len(row["revised"]),
                      "pit": "unverified"}
    return out


def run(commit=None, capture=None, getter=fetch):
    if commit is None:
        commit = decode(getter(API))["sha"]
    if not isinstance(commit, str) or not SHA.fullmatch(commit):
        raise ValueError("Expected exact upstream commit SHA")
    report = {"schema": "btc-lab/git-recovery/1", "upstream": UPSTREAM,
              "commit": commit, "retrieved_utc": now_utc(), "paths": {},
              "sampling": "earliest and latest path commit on each represented UTC day"}
    for path in PATHS:
        entry = {"samples": [], "errors": []}
        report["paths"][path] = entry
        if path == PATHS[0]:  # FRED/ALFRED is not approved for archival research use.
            entry["status"] = "restricted_pending_permissions"
            continue
        try:
            items, exhaustive = history(commit, path, getter)
        except (OSError, KeyError, TypeError, ValueError, OverflowError) as e:
            entry.update(status="history_unavailable", error=type(e).__name__,
                         detail=str(e)[:200])
            continue
        samples = daily_samples(items)
        entry.update(commits_listed=len(items), history_listing_exhaustive=exhaustive,
                     selected_samples=len(samples))
        unions = {}
        for sha, ts in samples:
            url = RAW + sha + "/" + path
            rec = {"commit": sha, "commit_time_utc": ts.isoformat(), "url": url}
            entry["samples"].append(rec)
            try:
                raw = getter(url)
                rec.update(bytes=len(raw), sha256=hash_bytes(raw), retrieved_utc=now_utc())
                doc = decode(raw)
                if capture is not None:
                    capture_blob(raw, capture)
                    rec["captured_locally"] = True
                update_counts(unions, path, doc, ts)
                rec["status"] = "read"
            except (OSError, KeyError, TypeError, ValueError, OverflowError) as e:
                rec.update(status="unavailable", error=type(e).__name__, detail=str(e)[:160])
                entry["errors"].append(sha)
        entry["coverage"] = summaries(unions)
        entry["status"] = "partial" if entry["errors"] or not exhaustive else "sampled"
    report["limitations"] = ["Historical Git commit timestamps are not source publication timestamps.",
        "Daily samples omit intra-day revisions; union is not a continuous point-in-time dataset.",
        "No outcome statistics, no fill, no data values in this report.",
        "Locally captured blobs are original sampled public JSON, not an approved research panel."]
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit")
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    base = ROOT / "data" / "data_catalog"
    report = run(args.commit, base if args.capture else None)
    target = Path(args.out) if args.out else base / ("recovery-" +
             datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Recovery manifest:", target)
    for path, entry in report["paths"].items():
        print(path, entry["status"], entry.get("commits_listed"), entry.get("selected_samples"))
        for label, coverage in entry.get("coverage", {}).items():
            print(label, coverage)


if __name__ == "__main__":
    main()
