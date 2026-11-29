"""python -m lab.pit.selfcheck: the DATA-01 acceptance checks (a) to (f) on synthetic fixtures.

Counts are taken on random stream 2 (`[105, 2, seed]`). The unit tests and all development
runs used stream 1, and no parameter of the layer was chosen by looking at stream 2. Every
rate comes with its number of trials and a 95% Wilson interval. A trial of (a) is one fresh
random store with one random cut, so trials are independent.

The result is deterministic. `selfcheck_result.json` next to this file is the committed copy;
tests/test_lab_pit_selfcheck.py fails when it is not what this code produces.
"""
import argparse
import json
import math
import platform
import sys
import tempfile
from pathlib import Path

import numpy as np

from . import NAMESPACE
from . import fixtures as X
from ..access import AccessError
from ..canonical import canonical, plain, sha256_hex
from .asof import asof_index
from .build import build, calendar_times, write, zone_plan
from .measure import measure

FORMAT = "btc-lab/pit-selfcheck/1"
HERE = Path(__file__).resolve().parent
RESULT = HERE / "selfcheck_result.json"
TRIALS, MARKETS, DAYS = 500, 12, 180
# Snapshot hashes recorded on Linux. Acceptance (d) asks that every platform reproduces them.
ANCHORS = {
    "literal_explore": "18ce912757bcb0a1e868690825fdd2c6b1ecc5b89a3af5ff9538ec3291955740",
    "literal_evaluate": "fd9a7aa828c51a7b1bb955fbc99f83d26337fed28a61c4ebe54128b56aa244ee",
    "market_evaluate": "db56d906b299126dfdade82f3433e35efa7a5d4dc1a8bc8e6f494c5e3670539f",
}
OUTCOME_WORDS = ("return", "forward", "future", "outcome", "target", "profit", "pnl", "next", "label")


def code_sha256():
    """Hash of the package source, insensitive to CRLF checkouts."""
    names = sorted(p.name for p in HERE.iterdir() if p.suffix == ".py")
    return sha256_hex("".join(
        f"{n}:{sha256_hex((HERE / n).read_bytes().replace(b'\r\n', b'\n'))}\n" for n in names).encode())


def wilson(k, n, z=1.959963984540054):
    """95% Wilson score interval of k successes in n trials."""
    if not n:
        return [None, None]
    p, zz = k / n, z * z / n
    centre, half = (p + zz / 2) / (1 + zz), z * math.sqrt(p * (1 - p) / n + zz / (4 * n)) / (1 + zz)
    return [0.0 if k == 0 else max(0.0, centre - half), 1.0 if k == n else min(1.0, centre + half)]


def _same(a, b):
    return bool(np.array_equal(a, b, equal_nan=True))


def _cells(rows, idx):
    out = np.full(len(idx), np.nan)
    out[idx >= 0] = rows.value[idx[idx >= 0]]
    return out


def _control(rows, times, max_age, lag=0):
    return _cells(rows, X.naive_latest_index(rows.known_at, rows.obs_time, times, max_age + lag, lag))


def check_truncation(root, registry, trials, stream=X.STREAM_REPORT):
    """(a) and the random part of (b): one fresh random store and one random cut per trial."""
    a = {"trials": trials, "bars_compared": 0, "violations": 0, "hash_comparisons": 0, "hash_mismatches": 0}
    b = {"trials": trials, "differs_from_as_of": 0, "fails_truncation": 0, "constant_lag_fails_truncation": 0}
    for seed in range(trials):
        store, spec, plan = X.random_store(root / f"r{seed}", seed, stream)
        calendar = calendar_times(spec["calendar"])
        cut = int(X.rng(stream, 1_000_000 + seed).integers(int(calendar[0]), int(calendar[-1]) + 1))
        open_plan = zone_plan(spec["dataset"], {d: (int(calendar[-1]) + 1, None) for d in plan["domains"]})
        full = build(store, registry, spec, open_plan, "explore")[0]
        part = build(store.truncated(cut), registry, spec, open_plan, "explore")[0]
        upto = calendar <= cut
        a["bars_compared"] += int(upto.sum()) * len(full.columns)
        a["violations"] += not all(_same(full.columns[c][upto], part.columns[c][upto]) for c in full.columns)
        prefix = {**spec, "calendar": {**spec["calendar"], "n": int(upto.sum())}}
        for view in ("explore", "evaluate"):
            try:
                one = build(store, registry, prefix, plan, view)[0].content_sha256
            except ValueError as e:
                if "is empty" not in str(e):                     # only: the view has no bar before the cut
                    raise
                continue
            a["hash_comparisons"] += 1
            a["hash_mismatches"] += one != build(store.truncated(cut), registry, prefix, plan, view)[0].content_sha256
        differs = fails = lag_fails = False
        for c in spec["columns"]:
            rows = store.rows(c["series"]).only(c["definitions"])
            if not len(rows):
                continue
            age = store.series(c["series"])["max_age"] if c["max_age"] is None else c["max_age"]
            known = rows.known_by(cut)
            obs, first = np.unique(rows.obs_time, return_index=True)
            lag = int((rows.known_at[first] - obs).max())        # hindsight: longest first-release delay
            differs |= not _same(_control(rows, calendar, age), full.columns[c["name"]])
            fails |= not _same(_control(rows, calendar, age)[upto], _control(known, calendar, age)[upto])
            lag_fails |= not _same(_control(rows, calendar, age, lag)[upto], _control(known, calendar, age, lag)[upto])
        b["differs_from_as_of"] += differs
        b["fails_truncation"] += fails
        b["constant_lag_fails_truncation"] += lag_fails
    a["violation_rate_95"] = wilson(a["violations"], trials)
    a["pass"] = a["violations"] == 0 and a["hash_mismatches"] == 0
    for key in ("differs_from_as_of", "fails_truncation", "constant_lag_fails_truncation"):
        b[key + "_rate_95"] = wilson(b[key], trials)
    return a, b


def check_revisions(stores):
    """(b) on the fixture with planted revisions and a rebasing: every bar is tried as the cut."""
    out = {"fixtures": len(stores), "cuts": 0, "as_of_violations": 0, "control_violations": 0,
           "fixtures_where_control_differs": 0, "fixtures_where_control_fails": 0}
    for store, spec in stores:
        times = calendar_times(spec["calendar"])
        rows = store.rows("macro.index.1m")
        age = store.series("macro.index.1m")["max_age"]
        as_of = _cells(rows, asof_index(rows.known_at, rows.obs_time, times, age))
        control, failed = _control(rows, times, age), 0
        for cut in times.tolist():
            known, upto = rows.known_by(cut), times <= cut
            out["as_of_violations"] += not _same(
                _cells(known, asof_index(known.known_at, known.obs_time, times, age))[upto], as_of[upto])
            failed += not _same(_control(known, times, age)[upto], control[upto])
        out["cuts"] += len(times)
        out["control_violations"] += failed
        out["fixtures_where_control_differs"] += not _same(control, as_of)
        out["fixtures_where_control_fails"] += failed > 0
    # Cuts of one fixture are not independent trials, so the intervals are over fixtures.
    for key in ("fixtures_where_control_differs", "fixtures_where_control_fails"):
        out[key + "_rate_95"] = wilson(out[key], len(stores))
    out["pass"] = (out["as_of_violations"] == 0 and out["fixtures_where_control_differs"] == len(stores)
                   and out["fixtures_where_control_fails"] == len(stores))
    return out


def check_permissions(root, registry, store, spec, plan):
    """(c): series of a source on hold, of a source with unchecked terms and of an unknown source."""
    out = {"attempts": 0, "refused": 0}
    held = {**spec, "columns": spec["columns"] + [X.column("extra", "held.rate.1d")]}
    unchecked = {**spec, "columns": spec["columns"] + [X.column("extra", "unchecked.gauge.1d")]}
    unknown = X.registry([e for e in X.SOURCES_SYNTHETIC if e["id"] != "syn-agency"])
    for candidate, reg in ((held, registry), (unchecked, registry), (spec, unknown)):
        for view in ("explore", "evaluate"):
            out["attempts"] += 1
            try:
                write(store, reg, candidate, plan, view, root / "refused")
            except AccessError:
                out["refused"] += 1
    out["nothing_written"] = not (root / "refused").exists()
    out["permitted_snapshot_written"] = write(store, registry, spec, plan, "explore", root / "ok")["n_rows"] > 0
    out["pass"] = out["refused"] == out["attempts"] and out["nothing_written"] and out["permitted_snapshot_written"]
    return out


def check_hashes(root, registry):
    """(d): the recorded snapshot hashes are reproduced on this platform."""
    store, spec, plan = X.literal_store(root / "literal")
    got = {"literal_" + view: build(store, registry, spec, plan, view)[0].content_sha256
           for view in ("explore", "evaluate")}
    market = X.market_store(root / "market0", 0, 240, X.STREAM_TEST)
    got["market_evaluate"] = build(market, registry, X.market_spec(240), X.market_plan(240), "evaluate")[0].content_sha256
    return {"hashes": got, "matches_recorded": {k: got[k] == ANCHORS[k] for k in sorted(got)},
            "pass": got == ANCHORS}


def check_gaps(registry, stores):
    """(e): a cell is filled exactly when the definition says so, and only with a stored value."""
    out = {"fixtures": len(stores), "cells_checked": 0, "mismatches": 0, "empty_cells": 0,
           "late_start_bars": 0, "late_start_bars_filled": 0, "cells_not_copied": 0}
    for store, spec in stores:
        times = calendar_times(spec["calendar"])
        plan = zone_plan(spec["dataset"], {d: (int(times[-1]) + 1, None) for d in ("price", "macro", "onchain")})
        ds = build(store, registry, spec, plan, "explore")[0]
        for c in spec["columns"]:
            rows = store.rows(c["series"]).only(c["definitions"])
            age, cells = store.series(c["series"])["max_age"], ds.columns[c["name"]]
            for i, bar in enumerate(times.tolist()):
                known = rows.known_at <= bar
                expected = False
                if known.any():
                    latest = int(rows.obs_time[known].max())
                    vintage = np.flatnonzero(known & (rows.obs_time == latest))[-1]      # sorted by known_at
                    expected = bar - latest <= age and not np.isnan(rows.value[vintage])
                out["mismatches"] += bool(np.isfinite(cells[i])) != bool(expected)
            before = times < rows.known_at.min()
            out["cells_checked"] += len(times)
            out["empty_cells"] += int(np.isnan(cells).sum())
            out["late_start_bars"] += int(before.sum())
            out["late_start_bars_filled"] += int(np.isfinite(cells[before]).sum())
            out["cells_not_copied"] += len(set(cells[~np.isnan(cells)].tolist())
                                           - set(rows.value[~np.isnan(rows.value)].tolist()))
    out["pass"] = (out["mismatches"] == 0 and out["late_start_bars_filled"] == 0 and out["cells_not_copied"] == 0
                   and out["empty_cells"] > 0 and out["late_start_bars"] > 0)
    return out


def _keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _keys(v)


def check_measurement(root, registry, stores, stream=X.STREAM_REPORT):
    """(f): the report is blind to values, bounded by as_of, and names no outcome quantity."""
    out = {"fixtures": len(stores), "value_relabelling_changed_report": 0, "later_knowledge_changed_report": 0,
           "times_after_as_of": 0, "outcome_like_keys": []}
    for n, (store, spec) in enumerate(stores):
        times = calendar_times(spec["calendar"])
        as_of = int(times[int(0.7 * len(times))]) + 5 * X.HOUR
        report = measure(store, registry, spec, as_of)
        g, table = X.rng(stream, 2_000_000 + n), {}

        def relabel(sid, value):                                 # injective per series, otherwise arbitrary
            return table.setdefault((sid, value), 1e6 * (len(table) + 1) + float(g.integers(0, 1000)))

        out["value_relabelling_changed_report"] += canonical(report) != canonical(
            measure(X.copy_store(store, root / f"relabel{n}", relabel=relabel), registry, spec, as_of))
        out["later_knowledge_changed_report"] += canonical(report) != canonical(
            measure(X.copy_store(store, root / f"cut{n}", cut=as_of), registry, spec, as_of))
        for column in report["columns"].values():
            stamps = [column["last_bar_with_value"], (column["known_at"] or {}).get("max"),
                      (column["obs_time"] or {}).get("max")]
            out["times_after_as_of"] += sum(t is not None and t > as_of for t in stamps)
        out["times_after_as_of"] += report["last_bar"] is not None and report["last_bar"] > as_of
        out["outcome_like_keys"] = sorted(set(out["outcome_like_keys"]) | {
            k for k in _keys(report) if any(w in k.lower() for w in OUTCOME_WORDS)})
    out["pass"] = (out["value_relabelling_changed_report"] == 0 and out["later_knowledge_changed_report"] == 0
                   and out["times_after_as_of"] == 0 and not out["outcome_like_keys"])
    return out


def run(trials=TRIALS, markets=MARKETS, stream=X.STREAM_REPORT):
    registry = X.registry()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        a, b_random = check_truncation(root, registry, trials, stream)
        stores = [(X.market_store(root / f"m{seed}", seed, DAYS, stream, hourly=False),
                   X.market_spec(DAYS, hourly=False)) for seed in range(markets)]
        b = {"random_stores": b_random, "revised_fixture": check_revisions(stores)}
        b["pass"] = b["revised_fixture"]["pass"] and a["pass"]
        checks = {
            "a_truncation": a, "b_latest_value_control": b,
            "c_permissions": check_permissions(root, registry, stores[0][0], stores[0][1],
                                               X.market_plan(DAYS, hourly=False)),
            "d_hashes": check_hashes(root, registry),
            "e_gaps": check_gaps(registry, stores),
            "f_measurement": check_measurement(root, registry, stores, stream),
        }
    return plain({"selfcheck": FORMAT, "code_sha256": code_sha256(),
                  "seeds": {"namespace": NAMESPACE, "stream": stream, "trials": trials, "markets": markets},
                  "checks": checks, "pass": all(c["pass"] for c in checks.values())})


def environment():
    return {"system": platform.system(), "machine": platform.machine(), "python": platform.python_version(),
            "numpy": np.__version__, "byteorder": sys.byteorder}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m lab.pit.selfcheck", description=__doc__.split("\n")[0])
    parser.add_argument("--out", help="write the result as JSON to this new file")
    parser.add_argument("--stream", type=int, default=X.STREAM_REPORT,
                        help="random stream [105, stream, seed]; another value measures on seeds nobody used")
    parser.add_argument("--trials", type=int, default=TRIALS, help="random stores for (a) and (b)")
    parser.add_argument("--markets", type=int, default=MARKETS, help="market-like fixtures for (b), (e), (f)")
    args = parser.parse_args(argv)
    result = {**run(args.trials, args.markets, args.stream), "environment": environment()}
    text = json.dumps(result, indent=1, sort_keys=True) + "\n"
    if args.out:
        with open(args.out, "x", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(text, end="")
    for name, check in result["checks"].items():
        print(f"{'PASS' if check['pass'] else 'FAIL'}  {name}", file=sys.stderr)
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
