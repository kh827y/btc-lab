"""Read-only OI source quality audit, no outcome computations or source changes."""
import json
from datetime import date, timedelta
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_oi_raw import inspect_day
from audit_oi_units import monthly_reference, screen_day, ERRORS

FIRST, END = date(2024, 1, 1), date(2026, 11, 1)
ROOT = Path("/market/acquisition_post2023/binance_derivatives_v1")
WORK = Path("/work")
GRID = ("rows", "valid_slots", "naive_timestamps", "invalid_timestamp",
        "wrong_date", "off_grid", "wrong_symbol", "invalid_values",
        "duplicates", "conflicting_slots")
UNITS = ("plausible", "outside_range", "missing_reference", "unusable_ratio")
COUNTS = ("expected_days", "inspected_days", "complete_days", "unavailable_days",
          "reference_months", "reference_hours", "expected_slots", *GRID, *UNITS)

def audit(root=ROOT, start=FIRST, end=END):
    if not FIRST <= start < end <= END:
        raise ValueError("outside source audit span")
    totals = dict.fromkeys(COUNTS, 0)
    months, days, references = {}, [], []
    prev, bars, day = None, {}, start
    while day < end:
        month = day.replace(day=1)
        key = month.strftime("m%Y%m")
        if month != prev:
            prev = month
            m = months[key] = dict.fromkeys(COUNTS, 0)
            try:
                bars, sha = monthly_reference(root, month)
                m["reference_months"] = 1
                m["reference_hours"] = len(bars)
                references.append(dict(month=key, sha256=sha, hours=len(bars)))
            except ERRORS as exc:
                bars = {}
                references.append(dict(month=key, error_type=type(exc).__name__))
        m["expected_days"] += 1
        m["expected_slots"] += 288
        try:
            grid = inspect_day(root / "metrics", day)
            units = screen_day(root, day, bars)
            if (grid["source_sha256"] != units["source_sha256"] or
                grid["valid_slots"] != units["valid_slots"] or
                sum(units[k] for k in UNITS) != grid["valid_slots"]):
                raise ValueError("inconsistent source or partition")
            m["inspected_days"] += 1
            m["complete_days"] += int(grid["valid_slots"] == 288)
            for k in GRID:
                m[k] += grid[k]
            for k in UNITS:
                m[k] += units[k]
            days.append({"grid": grid, "units": units})
        except ERRORS as exc:
            m["unavailable_days"] += 1
            days.append(dict(date=day.isoformat(), error_type=type(exc).__name__))
        day += timedelta(days=1)
    for m in months.values():
        for k in COUNTS:
            totals[k] += m[k]
    if (totals["expected_days"] != totals["inspected_days"] + totals["unavailable_days"] or
        totals["valid_slots"] != sum(totals[k] for k in UNITS)):
        raise ValueError("aggregate partition mismatch")
    return dict(start=start.isoformat(), end_exclusive=end.isoformat(),
                totals=totals, months=months, days=days, references=references,
                research_eligible=False, units_verified=False, pit_verified=False)

def run(root=ROOT, work=WORK):
    report = audit(root)
    with (work / "oi_source_audit.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, allow_nan=False, indent=2)
    t = report["totals"]
    metrics = dict(t)
    # Bounded numeric metadata only. Detailed per-day receipt hashes stay local.
    for month, counts in report["months"].items():
        for k in ("inspected_days", "valid_slots", "outside_range", "missing_reference",
                  "unusable_ratio", "reference_hours", "invalid_values"):
            metrics[month + "." + k] = counts[k]
    metrics.update(units_verified=False, pit_verified=False)
    return {"version": "lab-work-v1", "status": "ok", "metrics": metrics,
            "research_eligible": False}

if __name__ == "__main__":
    print("BTC_LAB_REPORT " + json.dumps(run(), allow_nan=False), flush=True)
