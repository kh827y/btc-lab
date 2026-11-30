"""RISK-01A tables and decisions: every criterion is applied here, from committed result files.

    python -m lab.risk01a_tables --select-refs docs/lab/results/risk01a/refs.json
    python -m lab.risk01a_tables --select-tests docs/lab/results/risk01a/tuning.json
    python -m lab.risk01a_tables --render docs/lab/results/risk01a --out docs/lab/results/risk01a/tables.md

`--select-refs` and `--select-tests` write docs/lab/results/risk01a/choice.json by the rules of
the declaration. `--render` reads report.json (and tuning.json, choice.json) and writes
tables.md, decisions.json, combinations.csv and power.csv next to it.

Decision rule for acceptance criterion (a), per (target/score, horizon, bars, test):

* a null cell is one world x feature x mode. It is complete when the statistic was computed in
  at least MIN_SIMS simulations; rates and the mean use the computed simulations only.
* a rate passes when the upper end of its two-sided 95% Wilson interval is <= 0.075; the mean
  passes when |mean t| <= 0.1.
* reading `strict`: every sym_best and nest_best cell passes both one-sided rates and the mean.
  Reading `upper`: sym_best as before, nest_best on its upper rate only (the tail that would
  claim a better candidate). Reading `stress`: the sym_stress cells (non-adaptive reference).
* a reading is "valid" when every cell is complete and passes, "failed" when a complete cell
  violates, otherwise "incomplete" (too few computed simulations, including design refusals).
* each reading is given twice: over every null feature (the criterion as written), and with the
  suffix `_d1` over the stationary or causally standardised features only
  (lab.risk01a_worlds.STATIONARY_FEATURES), a smaller domain outside which use is refused.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from . import risk01a as R
from . import risk01a_sim as S
from . import risk01a_worlds as W

BOUND = 0.075
MEAN_BOUND = 0.1
MIN_SIMS = 2000
TUNE_SHARE = 0.9                 # tuning: a member must be computed in this share of paths
TIE = 0.02                       # tuning: members within this share of entries are tied
POWER_OK = 0.80                  # "confirmable": lower Wilson bound of the detection rate
POWER_NO = 0.50                  # "not confirmable": upper Wilson bound below this
READINGS = ("upper", "strict", "stress")
STATUSES = ("valid", "failed", "incomplete", "not run")
DIR = Path("docs/lab/results/risk01a")
VAL01_WORLDS = ("regime", "breaks", "decline")       # volatility has levels
VAL01_FEATURES = ("x_ar999", "x_trend")              # persistent or trending, independent of the price


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _mean(rec, sims):
    return np.asarray(rec[0], dtype=float) / sims


# -- best simple reference -----------------------------------------------------------------------------
def reference_means(doc, key):
    """Mean score of every reference in one world cell: ({ts_name: (refs, H, NB)}, {ts_name: names})."""
    cell = doc["cells"][key]
    point, grid = _mean(cell["ref_point"], cell["sims"]), _mean(cell["ref_grid"], cell["sims"])
    means, names = {}, {}
    for (t, s), ts_name in zip(R.TS, R.TS_NAMES):
        if s in R.POINT_SCORES:
            means[ts_name], names[ts_name] = point[:, R.POINT_SCORES.index(s)], R.PREFS
        else:
            means[ts_name], names[ts_name] = grid[:, R.TARGETS.index(t), R.GRID_SCORES.index(s)], R.DREFS
    return means, names


def best_references(doc):
    """{cell: {ts_name: [reference per horizon]}}: lowest mean score at the longest sample."""
    out = {}
    for key in doc["cells"]:
        means, names = reference_means(doc, key)
        out[key] = {ts: [names[ts][int(np.argmin(means[ts][:, hi, -1]))] for hi in range(len(R.HORIZONS))]
                    for ts in R.TS_NAMES}
    return out


# -- criterion (a) -------------------------------------------------------------------------------------
def combos(doc):
    """Every reported (ts index, test name, kind, test index): ordinary tests for every target/score,
    per-bar tests (prefixed pb_) for rv/qlike only."""
    out = [(tsi, name, "stats", ti) for tsi in range(len(R.TS)) for ti, name in enumerate(doc["grid"]["tests"])]
    q = R.TS_NAMES.index("rv/qlike")
    return out + [(q, f"pb_{name}", "pb", ti) for ti, name in enumerate(doc["grid"]["pb_tests"])]


def null_cells(doc):
    """(world, variant index, feature, mode) of every null cell present in a result document."""
    return [(key, vi, f, m) for key, cell in doc["cells"].items() if cell["null"]
            for vi, (f, m) in enumerate(cell["variants"])]


def cell_numbers(doc, key, vi, tsi, kind, ti, hi, ni):
    """Counts of one cell and combination: dict with sims, eligible, refused, upper, lower, sum_t."""
    cell = doc["cells"][key]
    rec = cell[kind]
    ix = (vi, tsi, hi, ni, ti) if kind == "stats" else (vi, hi, ni, ti)
    out = {"sims": cell["sims"]}
    for f in S.FIELDS:
        v = rec[f]
        for i in ix:
            v = v[i]
        out[f] = v
    return out


def wilson_hi(k, n):
    """Upper end of the two-sided 95% Wilson interval, elementwise; NaN where n is 0."""
    z = 1.959963984540054
    k, n = np.asarray(k, dtype=float), np.asarray(n, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        p = k / n
        return ((p + z * z / (2 * n)) + z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def cell_arrays(doc, key):
    """One world's counts with every combination on one axis: {field: (variants, combos, H, NB)},
    combinations in the order of combos(doc)."""
    cell = doc["cells"][key]
    out = {}
    for f in S.FIELDS:
        a = np.asarray(cell["stats"][f], dtype=float)                    # (V, TS, H, NB, T)
        a = np.moveaxis(a, 4, 2).reshape(a.shape[0], -1, a.shape[2], a.shape[3])
        b = np.asarray(cell["pb"][f], dtype=float)                       # (V, H, NB, Tpb)
        out[f] = np.concatenate([a, np.moveaxis(b, 3, 1)], axis=1) if b.size else a
    return out


def verdicts(doc, min_sims=MIN_SIMS):
    """Per null cell: (world, feature, mode, complete, upper bound, lower bound, |mean t|, computed),
    arrays of shape (combos, H, NB)."""
    out = []
    for key, cell in doc["cells"].items():
        if not cell["null"]:
            continue
        a = cell_arrays(doc, key)
        e = a["eligible"]
        with np.errstate(divide="ignore", invalid="ignore"):
            mean = np.abs(a["sum_t"] / e)
        up, lo = wilson_hi(a["upper"], e), wilson_hi(a["lower"], e)
        for vi, (feat, mode) in enumerate(cell["variants"]):
            out.append((key, feat, mode, e[vi] >= min_sims, up[vi], lo[vi], mean[vi], e[vi]))
    return out


def cell_pass(mode, reading, up, lo, mean):
    """Whether a complete cell satisfies the rule of a reading."""
    if mode == "nest_best" and reading == "upper":
        return up <= BOUND
    return (up <= BOUND) & (lo <= BOUND) & (mean <= MEAN_BOUND)


def decide(doc, min_sims=MIN_SIMS):
    """One record per (target/score, horizon, bars, test): the readings over every feature and over
    the stationary features, and the worst cells behind them."""
    cells = verdicts(doc, min_sims)
    labels = combos(doc)
    shape = (len(labels), len(R.HORIZONS), len(R.BARS))
    status = {}
    for reading in READINGS:
        for dom in ("", "_d1"):
            fail, short, n = np.zeros(shape, bool), np.zeros(shape, bool), 0
            for key, feat, mode, complete, up, lo, mean, _ in cells:
                if (mode == "sym_stress") != (reading == "stress") or (dom and feat not in W.STATIONARY_FEATURES):
                    continue
                n += 1
                fail |= complete & ~cell_pass(mode, reading, up, lo, mean)
                short |= ~complete
            status[reading + dom] = (np.where(fail, "failed", np.where(short, "incomplete", "valid")) if n
                                     else np.full(shape, "not run"))

    def worst(select, value):
        best, where = np.full(shape, -1.0), np.full(shape, "", dtype=object)
        for key, feat, mode, complete, up, lo, mean, _ in cells:
            if not select(feat, mode):
                continue
            v = np.where(complete, value(up, lo, mean), -1.0)
            better = v > best
            best = np.where(better, v, best)
            where[better] = f"{key}/{feat}"
        return best, where

    def both(up, lo, mean):
        return np.maximum(up, lo)

    def only_up(up, lo, mean):
        return up

    def only_mean(up, lo, mean):
        return mean

    def d1(f):
        return f in W.STATIONARY_FEATURES

    w = {"worst_sym": worst(lambda f, m: m == "sym_best", both),
         "worst_sym_d1": worst(lambda f, m: m == "sym_best" and d1(f), both),
         "worst_nest_upper": worst(lambda f, m: m == "nest_best", only_up),
         "worst_nest_upper_d1": worst(lambda f, m: m == "nest_best" and d1(f), only_up),
         "worst_stress": worst(lambda f, m: m == "sym_stress", both),
         "max_abs_mean_sym": worst(lambda f, m: m == "sym_best", only_mean),
         "max_abs_mean_sym_d1": worst(lambda f, m: m == "sym_best" and d1(f), only_mean)}
    elig = np.min([c[7] for c in cells], axis=0) if cells else np.zeros(shape)
    short = np.sum([~c[3] for c in cells], axis=0) if cells else np.zeros(shape)
    out = []
    for ci, (tsi, name, _, _) in enumerate(labels):
        for hi, h in enumerate(R.HORIZONS):
            for ni, n in enumerate(R.BARS):
                rec = {"ts": R.TS_NAMES[tsi], "horizon": h, "bars": n, "test": name}
                rec.update({k: str(v[ci, hi, ni]) for k, v in status.items()})
                rec.update({"cells": len(cells), "cells_incomplete": int(short[ci, hi, ni]),
                            "min_eligible": int(elig[ci, hi, ni])})
                for k, (best, where) in w.items():
                    v = float(best[ci, hi, ni])
                    rec[k] = None if v < 0 else v
                    rec[k + "_cell"] = where[ci, hi, ni] or None
                out.append(rec)
    return out


# -- tuning: one test per family -----------------------------------------------------------------------
def family_shares(doc):
    """Per test of the tuning suite: entries (null cell x target/score x horizon x bars) that pass
    the rule of reading `upper` with completeness at TUNE_SHARE of the paths, and their share."""
    sims = min(c["sims"] for c in doc["cells"].values() if c["null"])
    cells = verdicts(doc, int(np.ceil(TUNE_SHARE * sims)))
    labels = combos(doc)
    passed, total = np.zeros(len(labels)), 0
    for key, feat, mode, complete, up, lo, mean, _ in cells:
        if mode == "sym_stress":
            continue
        passed += (complete & cell_pass(mode, "upper", up, lo, mean)).sum(axis=(1, 2))
        total += complete[0].size
    out = {}
    for ci, (_, name, _, _) in enumerate(labels):
        k = out.setdefault(name, {"passed": 0, "entries": 0})
        k["passed"] += int(passed[ci])
        k["entries"] += int(total)
    for k in out.values():
        k["share"] = k["passed"] / k["entries"] if k["entries"] else 0.0
    return out


def select_tests(doc):
    shares = family_shares(doc)

    def pick(members, prefix=""):
        best = max(shares[prefix + m]["share"] for m in members)
        return next(m for m in members if shares[prefix + m]["share"] >= best - TIE)

    tests = list(R.ALWAYS) + [pick(R.FAMILIES[f]) for f in ("nw", "fb", "bm")]
    pb = list(R.PB_ALWAYS) + [pick(R.PB_FAMILIES[f], "pb_") for f in ("fb", "bm")]
    return {"tests": tests, "pb_tests": pb, "tuning_shares": shares}


def write_choice(update, path=None):
    path = Path(path or S.CHOICE)
    choice = load(path) if path.exists() else {"format": "btc-lab/risk01a-choice/1"}
    choice.update(update)
    path.write_text(json.dumps(choice, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return choice


# -- rendering -----------------------------------------------------------------------------------------
def pct(x, digits=1):
    return "–" if x is None else f"{100 * x:.{digits}f}%"


def rate_text(k, n):
    w = R.wilson(k, n)
    if not n:
        return "– (0/0)"
    return f"{pct(w['rate'])} [{100 * w['lo']:.1f}, {100 * w['hi']:.1f}] ({w['k']}/{w['n']})"


def _table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


SYMBOL = {"valid": "V", "failed": "F", "incomplete": "–", "not run": "."}


def validity_maps(decisions, reading):
    """Per test: target/score x horizon, and per sample size two symbols: every feature, then the
    stationary features only."""
    out = []
    tests = list(dict.fromkeys(d["test"] for d in decisions))
    look = {(d["ts"], d["horizon"], d["bars"], d["test"]): SYMBOL[d[reading]] + SYMBOL[d[reading + "_d1"]]
            for d in decisions}
    for test in tests:
        rows = [[ts] + [" ".join(look[ts, h, n, test] for n in R.BARS) for h in R.HORIZONS]
                for ts in R.TS_NAMES if (ts, R.HORIZONS[0], R.BARS[0], test) in look]
        out.append(f"**{test}**\n\n" + _table(["target/score"] + [f"h = {h}" for h in R.HORIZONS], rows))
    return "\n\n".join(out)


def val01_rows(doc, mode):
    """The VAL-01 mechanism: persistent or trending price-independent features in worlds whose
    volatility has levels. Per target/score and test, the largest one-sided rejection rate over
    those cells, horizons and sample sizes, with its counts and place."""
    cells = [c for c in null_cells(doc) if c[0] in VAL01_WORLDS and c[2] in VAL01_FEATURES and c[3] == mode]
    rows = []
    for tsi, name, kind, ti in combos(doc):
        best = None
        for key, vi, feat, _ in cells:
            for hi, h in enumerate(R.HORIZONS):
                for ni, n in enumerate(R.BARS):
                    c = cell_numbers(doc, key, vi, tsi, kind, ti, hi, ni)
                    if not c["eligible"]:
                        continue
                    for tail in ("upper", "lower"):
                        r = c[tail] / c["eligible"]
                        if best is None or r > best[0]:
                            best = (r, c[tail], c["eligible"], f"{key}/{feat}", h, n, tail)
        if best:
            rows.append([R.TS_NAMES[tsi], name, rate_text(best[1], best[2]), best[3], best[4], best[5], best[6]])
    return rows


def best_reference_rows(report, choice):
    rows = []
    for key in report["cells"]:
        means, names = reference_means(report, key)
        for ts in R.TS_NAMES:
            stress = S.STRESS["point" if names[ts] is R.PREFS else "grid"]
            for hi, h in enumerate(R.HORIZONS):
                m = means[ts][:, hi, -1]
                now = names[ts][int(np.argmin(m))]
                frozen = choice["best"][key][ts][hi]
                rows.append([key, ts, h, frozen, f"{m[names[ts].index(frozen)]:.5g}", now, f"{m.min():.5g}",
                             f"{m[names[ts].index(stress)]:.5g}"])
    return rows


def effect_sizes(report, choice, key):
    """Improvement of the frozen nested candidate over the best reference at 2 500 bars, by horizon:
    QLIKE ratio, gain in out-of-sample R2 of log variance (against the calibrated unconditional
    reference), and relative pinball gain per target. Ratios of means over paths."""
    cell = report["cells"][key]
    means, names = reference_means(report, key)
    dbar = _mean(cell["dbar"], cell["sims"])[0]         # (ts, H, NB): the single nest_best variant
    out = []
    for hi, h in enumerate(R.HORIZONS):
        def ref(ts):
            return means[ts][names[ts].index(choice["best"][key][ts][hi]), hi, -1]

        def gain(ts):
            return dbar[R.TS_NAMES.index(ts), hi, -1]
        uncond = means["rv/mse_log"][R.PREFS.index("c:uncond"), hi, -1]
        out.append({"horizon": h,
                    "qlike_ratio": 1.0 - gain("rv/qlike") / ref("rv/qlike"),
                    "r2_gain": gain("rv/mse_log") / uncond,
                    "r2_reference": 1.0 - ref("rv/mse_log") / uncond,
                    **{f"pinball_gain_{t}": gain(f"{t}/pinball") / ref(f"{t}/pinball") for t in R.TARGETS}})
    return out


def power_records(report, decisions):
    """Detection rate (upper tail) of every combination in every alternative cell."""
    status = {(d["ts"], d["horizon"], d["bars"], d["test"]): d for d in decisions}
    out = []
    for key, cell in report["cells"].items():
        if cell["null"]:
            continue
        for tsi, name, kind, ti in combos(report):
            for hi, h in enumerate(R.HORIZONS):
                for ni, n in enumerate(R.BARS):
                    c = cell_numbers(report, key, 0, tsi, kind, ti, hi, ni)
                    w = R.wilson(c["upper"], c["eligible"])
                    d = status[R.TS_NAMES[tsi], h, n, name]
                    out.append({"cell": key, "ts": R.TS_NAMES[tsi], "horizon": h, "bars": n, "test": name,
                                "detected": c["upper"], "computed": c["eligible"], "sims": c["sims"],
                                "rate": w["rate"], "lo": w["lo"], "hi": w["hi"],
                                **{r + dom: d[r + dom] for r in READINGS for dom in ("", "_d1")}})
    return out


def best_valid(power, reading):
    """Per (alternative cell, target/score, horizon, bars): the valid test with the highest
    detection rate under one reading, or nothing."""
    rows = {}
    for p in power:
        if p[reading] != "valid" or not p["computed"]:
            continue
        k = (p["cell"], p["ts"], p["horizon"], p["bars"])
        if k not in rows or p["rate"] > rows[k]["rate"]:
            rows[k] = p
    return rows


def verdict(p):
    if p is None:
        return "no valid test"
    if p["lo"] >= POWER_OK:
        return "confirmable"
    return "not confirmable" if p["hi"] < POWER_NO else "marginal"


def analytic():
    """Closed forms quoted in the report (no simulation except the fixed random-walk table)."""
    from scipy import special
    rows = []
    for h in R.HORIZONS:
        std = {t: R.standard_quantiles(t, h) for t in R.TARGETS}
        mid = len(R.LEVELS) // 2
        rows.append({
            "h": h,
            "mean_log_bias": float(special.digamma(h / 2.0) + np.log(2.0 / h)),     # E log(chi2_h / h)
            "sd_log_rv": float(np.sqrt(special.polygamma(1, h / 2.0))),            # sd of log(chi2_h / h)
            "p_min_positive": float(special.comb(2 * h, h, exact=True) / 4 ** h),   # symmetric walk stays above entry
            "min_q10": float(std["min"][1]), "min_median": float(std["min"][mid]),
            "mdd_median": float(std["mdd"][mid]), "mdd_q90": float(std["mdd"][-2]),
            "rv_q90": float(std["rv"][-2]),
            "windows": {n: (n - h) / h for n in R.BARS}})
    return rows


def render(directory):
    d = Path(directory)
    report, choice = load(d / "report.json"), load(d / "choice.json")
    decisions = decide(report)
    power = power_records(report, decisions)
    code = S.code_sha256()
    L = ["# RISK-01A tables", "",
         "Rendered by `python -m lab.risk01a_tables --render` from `report.json` (suite "
         f"`{report['suite']}`, complete: {report['complete']}, code `{report['code_sha256'][:12]}`, "
         f"choice `{(report.get('choice_sha256') or '')[:12]}`). Rates are `rate [95% Wilson] (count/computed)`.",
         "Synthetic worlds only; nothing here is a statement about a market.", ""]
    if report["code_sha256"] != code:
        L += [f"**The code has changed since the result file was written (now `{code[:12]}`).**", ""]

    head = ["target/score", "test", "largest rate", "cell", "h", "bars", "tail"]
    L += ["## T1. The VAL-01 mechanism, stated first", "",
          "Worlds whose volatility has levels (`regime`, `breaks`, `decline`), features that are persistent "
          "(`x_ar999`) or trending (`x_trend`) and independent of the price. For each target/score and test: "
          "the largest one-sided 5% rejection rate over those cells, the four horizons and the five sample "
          "sizes, for the symmetric pair, which is an exact null of equal accuracy.", "",
          "### T1a. Against a non-adaptive reference (unconditional variance, expanding empirical quantiles)", "",
          _table(head, val01_rows(report, "sym_stress")),
          "", "### T1b. Against the best simple reference of each world", "",
          _table(head, val01_rows(report, "sym_best")), ""]

    keys = [r + dom for r in READINGS for dom in ("", "_d1")]
    counts = {}
    for x in decisions:
        c = counts.setdefault(x["test"], {k: dict.fromkeys(STATUSES, 0) for k in keys})
        for k in keys:
            c[k][x[k]] += 1
    L += ["## T2. Criterion (a): validity of every combination", "",
          f"{len(decisions)} combinations of target/score, horizon, bars and test; "
          f"{len(null_cells(report))} null cells each. Bound on each rate: Wilson upper <= {BOUND}; "
          f"|mean t| <= {MEAN_BOUND}; at least {MIN_SIMS} computed simulations per cell. "
          "Counts are valid / failed / incomplete. `_d1`: the stationary or standardised features only "
          f"({', '.join(W.STATIONARY_FEATURES)}). Every combination with its numbers is in `combinations.csv`.", "",
          _table(["test"] + keys,
                 [[t] + [" / ".join(str(c[k][s]) for s in STATUSES[:3]) for k in keys] for t, c in counts.items()]), "",
          "Maps: per sample size (" + ", ".join(str(n) for n in R.BARS) + " bars) two symbols, every feature "
          "then stationary features only: V valid, F failed, – incomplete or refused.", "",
          "### T2a. Reading `upper` (exact-null cells in both tails and the mean; nested cells in the upper tail)", "",
          validity_maps(decisions, "upper"), "",
          "### T2b. Reading `strict` (every cell in both tails and the mean)", "",
          validity_maps(decisions, "strict"), "",
          "### T2c. Reading `stress` (exact-null cells against the non-adaptive reference)", "",
          validity_maps(decisions, "stress"), ""]

    L += ["## T3. Simple references on the same worlds", "",
          "Mean score at 2 500 prospective bars. `frozen` was chosen on tuning seeds (suite `refs`) and is the "
          "reference of every comparison; `best now` is the lowest mean on the reporting paths.", "",
          _table(["world", "target/score", "h", "frozen", "its mean", "best now", "its mean", "non-adaptive mean"],
                 best_reference_rows(report, choice)), ""]

    L += ["## T4. Power of the frozen nested candidate against the best reference", ""]
    full, d1 = best_valid(power, "upper"), best_valid(power, "upper_d1")

    def best_of(k):
        return (full[k], "") if k in full else ((d1[k], "†") if k in d1 else (None, ""))

    for key, cell in report["cells"].items():
        if cell["null"]:
            continue
        eff = effect_sizes(report, choice, key)
        L += [f"### {key} ({cell['sims']} simulations)", "",
              "Size of the improvement at 2 500 bars (ratio of means over paths):", "",
              _table(["h", "QLIKE ratio", "R2 gain (log variance)", "R2 of reference", "pinball gain rv",
                      "pinball gain mdd", "pinball gain min"],
                     [[e["horizon"], f"{e['qlike_ratio']:.4f}", f"{e['r2_gain']:+.4f}", f"{e['r2_reference']:.4f}",
                       pct(e["pinball_gain_rv"], 2), pct(e["pinball_gain_mdd"], 2), pct(e["pinball_gain_min"], 2)]
                      for e in eff]), "",
              "Detection rate of the most powerful test that is valid at that horizon and sample size under the "
              "reading `upper`; † valid for stationary features only; `no valid test` where none is. "
              "Every test is in `power.csv`.", ""]
        rows = []
        for ts in R.TS_NAMES:
            for h in R.HORIZONS:
                row = [ts, h]
                for n in R.BARS:
                    p, mark = best_of((key, ts, h, n))
                    row.append("no valid test" if p is None
                               else f"{rate_text(p['detected'], p['computed'])} {p['test']}{mark}")
                rows.append(row)
        L += [_table(["target/score", "h"] + [f"{n} bars" for n in R.BARS], rows), ""]

    L += ["## T5. Confirmable within one, two and three years", "",
          f"`confirmable`: lower Wilson bound of the best valid detection rate >= {POWER_OK}; `not confirmable`: "
          f"upper bound < {POWER_NO}; otherwise `marginal`. Columns: 365, 700 and 1 065 bars. † as in T4.", ""]
    rows = []
    for key, cell in report["cells"].items():
        if cell["null"]:
            continue
        for ts in R.TS_NAMES:
            for h in R.HORIZONS:
                row = [key, ts, h]
                for n in R.BARS[:3]:
                    p, mark = best_of((key, ts, h, n))
                    row.append(verdict(p) + mark)
                rows.append(row)
    L += [_table(["cell", "target/score", "h", "one year", "two years", "three years"], rows), ""]

    L += ["## T6. CONF-01A result 9, measured again", "",
          "One-sided 5% Welch test on non-overlapping windows that the window is riskier after a "
          f"high-volatility signal (at least {S.CONF9_MIN_WINDOWS} windows, else refused). `ratio1` is the null.", ""]
    for key, cell in report["conf9"].items():
        st = cell["stats"]
        rows = []
        for si, stat in enumerate(S.CONF9_STATS):
            for hi, h in enumerate(R.HORIZONS):
                rows.append([stat, h] + [rate_text(st["upper"][hi][ni][si], st["eligible"][hi][ni][si])
                                         if st["eligible"][hi][ni][si]
                                         else f"refused ({st['refused'][hi][ni][si]}/{cell['sims']})"
                                         for ni in range(len(R.BARS))])
        L += [f"### {key} ({cell['sims']} simulations)", "",
              _table(["statistic", "h"] + [f"{n} bars" for n in R.BARS], rows), ""]

    if (d / "tuning.json").exists():
        tune = load(d / "tuning.json")
        fs = family_shares(tune)

        def reported(t):
            return t in choice["tests"] or (t.startswith("pb_") and t[3:] in choice["pb_tests"])

        L += ["## T7. Tuning: candidate tests on tuning seeds", "",
              f"Suite `tune` (code `{tune['code_sha256'][:12]}`): entries (null cell x target/score x horizon x "
              f"bars) that pass the rule of reading `upper`, with completeness at {int(100 * TUNE_SHARE)}% of "
              f"paths. Chosen for the report: {', '.join(choice['tests'])}; per bar: "
              f"{', '.join(choice['pb_tests'])}.", "",
              _table(["test", "passing entries", "entries", "share", "reported"],
                     [[t, c["passed"], c["entries"], f"{c['share']:.4f}", "yes" if reported(t) else "no"]
                      for t, c in fs.items()]), ""]

    an = analytic()
    L += ["## T8. Analytical constants", "",
          "Constant Gaussian volatility. `E log` and `sd log`: mean and standard deviation of "
          "log(RV / E[RV]); `P(MIN > 0)`: a symmetric walk never closes below entry; MIN and MDD in units "
          "of the h-bar standard deviation (fixed simulated table, 100 000 walks); `windows`: independent "
          "h-bar windows, (bars - h) / h.", "",
          _table(["h", "E log", "sd log", "P(MIN > 0)", "MIN 10%", "MIN median", "MDD median", "MDD 90%",
                  "RV 90% / mean"] + [f"windows at {n}" for n in R.BARS],
                 [[a["h"], f"{a['mean_log_bias']:.4f}", f"{a['sd_log_rv']:.4f}", f"{a['p_min_positive']:.4f}",
                   f"{a['min_q10']:.3f}", f"{a['min_median']:.3f}", f"{a['mdd_median']:.3f}", f"{a['mdd_q90']:.3f}",
                   f"{a['rv_q90']:.3f}"] + [f"{a['windows'][n]:.1f}" for n in R.BARS] for a in an]), ""]

    garch = {k: c["garch_fallbacks"] for k, c in report["cells"].items()}
    sims = {k: c["sims"] for k, c in report["cells"].items()}
    sims.update({f"conf9/{k}": c["sims"] for k, c in report["conf9"].items()})
    L += ["## T9. Run record", "",
          f"Runtime {report['runtime']['seconds']:.0f} s in {report['runtime']['sessions']} session(s), "
          f"{report['runtime']['workers']} workers, {report['runtime']['done']}/{report['runtime']['tasks']} tasks. "
          f"GARCH fits that fell back to the previous parameters: {sum(garch.values())} "
          f"({', '.join(f'{k}: {v}' for k, v in garch.items() if v) or 'none'}).", "",
          _table(["cell", "simulations", "first seed", "last seed"],
                 [[k, sims.get(k, 0), a, b] for k, (a, b) in report["seed_ranges"].items()]), ""]
    return "\n".join(L), decisions, power


def write_csv(path, records, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in records:
            w.writerow({k: (f"{r[k]:.6g}" if isinstance(r[k], float) else r[k]) for k in fields})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--select-refs", metavar="REFS_JSON")
    ap.add_argument("--select-tests", metavar="TUNING_JSON")
    ap.add_argument("--render", metavar="DIR")
    ap.add_argument("--out")
    ap.add_argument("--choice", default=str(S.CHOICE))
    a = ap.parse_args(argv)
    if a.select_refs:
        doc = load(a.select_refs)
        write_choice({"best": best_references(doc), "refs_sha256": S.file_sha256(a.select_refs),
                      "refs_code_sha256": doc["code_sha256"]}, a.choice)
        print(f"best references written to {a.choice}")
    if a.select_tests:
        doc = load(a.select_tests)
        write_choice({**select_tests(doc), "tuning_sha256": S.file_sha256(a.select_tests),
                      "tuning_code_sha256": doc["code_sha256"]}, a.choice)
        print(f"tests written to {a.choice}")
    if a.render:
        d = Path(a.render)
        text, decisions, power = render(d)
        out = Path(a.out or d / "tables.md")
        out.write_text(text + "\n", encoding="utf-8")
        keys = [r + dom for r in READINGS for dom in ("", "_d1")]
        meta = {"format": "btc-lab/risk01a-decisions/1", "report_sha256": S.file_sha256(d / "report.json"),
                "report_code_sha256": load(d / "report.json")["code_sha256"],
                "tables_sha256": S.file_sha256(Path(__file__)), "bound": BOUND, "mean_bound": MEAN_BOUND,
                "min_sims": MIN_SIMS, "combinations": len(decisions),
                "counts": {k: {s: sum(x[k] == s for x in decisions) for s in STATUSES} for k in keys}}
        (d / "decisions.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        write_csv(d / "combinations.csv", decisions, list(decisions[0]))
        write_csv(d / "power.csv", power, list(power[0]))
        print(f"{out}: {len(decisions)} combinations, {len(power)} power entries; counts {meta['counts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
