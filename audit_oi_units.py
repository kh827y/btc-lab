"""Offline source-unit plausibility screen for cached Binance OI.
Uses only contemporaneous same-contract hourly futures price ranges.
No market outcomes, network, writes, unit proof, or eligibility claim.
"""
import argparse
import csv
from datetime import date, timedelta
import json
import math
from pathlib import Path
import zipfile

from audit_oi_raw import ROOT, FIRST, END, inspect_day, read_cached_archive
from binance_minute import ms
from research_derivative_sources import source, parse_hours, HOUR

ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError,
          zipfile.BadZipFile, csv.Error, RuntimeError, NotImplementedError)


def monthly_reference(root, month):
    url, name = source("klines", month)
    raw, h = read_cached_archive(root / "klines" / month.isoformat()[:7], url, name)
    return parse_hours(raw, "klines", month), h


def screen_day(root, day, bars):
    return screen_metrics(root / "metrics", day, bars)


def screen_metrics(metrics_root, day, bars):
    quality, samples = inspect_day(metrics_root, day, include_samples=True)
    counts = dict(plausible=0, outside_range=0, missing_reference=0, unusable_ratio=0)
    for slot, (quantity, value) in samples.items():
        bar = bars.get(ms(day) + (slot // 12) * HOUR)
        if bar is None:
            counts["missing_reference"] += 1
            continue
        # Existing source-readiness heuristic, not an exact valuation model.
        # Strict decimal positivity and exact grid have already been checked.
        try:
            q, v = float(quantity), float(value)
            if not all(math.isfinite(x) and x > 0 for x in (q, v)):
                raise ValueError("outside finite float range")
            ratio = v / q
            if not math.isfinite(ratio) or ratio <= 0:
                raise ValueError("unusable ratio")
        except (ArithmeticError, ValueError):
            counts["unusable_ratio"] += 1
            continue
        key = "plausible" if .9 * bar["low"] <= ratio <= 1.1 * bar["high"] else "outside_range"
        counts[key] += 1
    if sum(counts.values()) != quality["valid_slots"]:
        raise ValueError("partition mismatch")
    return dict(date=day.isoformat(), status="inspected", source_sha256=quality["source_sha256"],
                valid_slots=quality["valid_slots"], **counts)


def audit_units(root=ROOT.parent, start=FIRST, end=END):
    if not FIRST <= start < end <= END:
        raise ValueError("outside audited source interval")
    root = Path(root)
    days, months = [], []
    day, previous, bars = start, None, {}
    while day < end:
        month = day.replace(day=1)
        if month != previous:
            previous = month
            try:
                bars, h = monthly_reference(root, month)
                months.append(dict(month=month.isoformat()[:7], status="inspected",
                                   source_sha256=h, hours=len(bars)))
            except ERRORS as exc:
                bars = {}
                months.append(dict(month=month.isoformat()[:7], status="unavailable",
                                   error_type=type(exc).__name__))
        try:
            days.append(screen_day(root, day, bars))
        except ERRORS as exc:
            days.append(dict(date=day.isoformat(), status="unavailable",
                             error_type=type(exc).__name__))
        day += timedelta(days=1)
    good = [r for r in days if r["status"] == "inspected"]
    totals = {k: sum(r[k] for r in good) for k in
              ("valid_slots", "plausible", "outside_range", "missing_reference", "unusable_ratio")}
    return dict(schema="oi-source-unit-screen-v1", start=start.isoformat(), end_exclusive=end.isoformat(),
                days=days, months=months, inspected_days=len(good), **totals,
                research_eligible=False, units_verified=False, pit_verified=False,
                limitations=["Naive timestamps interpreted as UTC, not independently verified.",
                             "Ratio screen uses 0.9*hourly low to 1.1*hourly high of same-contract traded price.",
                             "Hourly range is a contemporaneous retrospective quality diagnostic, not a PIT feature.",
                             "Missing reference is not evidence of a unit mismatch.",
                             "Passing this broad approximate screen does not establish units or source semantics."])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", type=date.fromisoformat, default=FIRST)
    p.add_argument("--end", type=date.fromisoformat, default=END)
    a = p.parse_args()
    print(json.dumps(audit_units(start=a.start, end=a.end), separators=(",", ":"), allow_nan=False))
