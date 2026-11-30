"""Decision evaluation: purchase decisions as computable objects (DEC-01, proposal).

Synthetic-only. Nothing here reads market data, an owner preference or a journal, and nothing
here is a new inference method: skill is the engine's timing covariance and is tested on the
engine's own series (ICD-B). Definitions, derivations and what may not be claimed are in
docs/lab/DECISION_EVALUATION.md.

A decision problem fixes a budget, purchase schedules, a deadline, common terminal dates, fees
and a cash yield. A policy maps what is known at the origin to a split of the budget between
two schedules. Three quantities are reported and never merged:

  skill   timing covariance of the split with the outcome spread of the two schedules;
  value   mean outcome against a stated default = skill + exposure term (+ mix term), reported
          with the drift at which it changes sign, because history does not fix future drift;
  risk    distributions of loss, drawdown and time to recovery along the path.

Every numeric grid below is illustrative. None is an owner tolerance, and no function here
ranks schedules, picks a fraction or returns an optimum.
"""
import argparse
import functools
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy import optimize, stats
from scipy.signal import lfilter

from . import CONTRACT
from . import engine as G
from . import evaluate as E
from . import features as F
from . import policy as P
from . import worlds
from .access import Dataset
from .benchmark import _map
from .canonical import sha256_hex
from .spec import NAME, normalize

TASK = "DEC-01"
SCHEMA = "btc-lab/decision-problem/0"

# Illustrative grids (PLAN-01 O-10: the owner has supplied no parameters).
ILLUSTRATIVE = {
    "deferral_bars": (7, 28),
    "terminal_bars": (28, 90),
    "fractions": (0.0, 0.25, 0.5, 0.75, 1.0),
    "quantiles": (0.1, 0.5, 0.9),
    "further_decline": 0.15,
    "deep_drawdown": 0.5,
    "drift_per_year": (0.0, 0.1, 0.2, 0.4),
}
BARS_PER_YEAR = 365                      # daily bars; used only to print a per-bar drift per year

_FIELDS = ("schema", "parameters", "owner_dated", "budget", "execution_lag", "deadline",
           "terminal", "fee_bps", "fee_bps_at", "cash_yield", "schedules", "default")


# ----------------------------------------------------------------------------------------------
# 1. Decision problem


def problem(obj):
    """Validate and normalise a decision problem. Raises ValueError listing every defect.

    Offsets are bars after the first executable close. A schedule is [[offset, fraction], ...]
    with offsets up to the deadline; fractions summing to less than one leave a cash reserve
    until the terminal date. Fees are proportional and paid inside the budget. `cash_yield` is
    a log yield per bar on undeployed cash. `parameters` states whose numbers these are.
    """
    if not isinstance(obj, dict):
        raise ValueError("decision problem: object required")
    e = [f"unknown field {k}" for k in sorted(set(obj) - set(_FIELDS))]

    def number(key, default, lo, hi, integer=False, value=None):
        v = obj.get(key, default) if value is None else value
        kinds = int if integer else (int, float)
        if isinstance(v, bool) or not isinstance(v, kinds) or not math.isfinite(v) or not lo <= v <= hi:
            e.append(f"{key}: {'integer' if integer else 'number'} in [{lo}, {hi}] required")
            return lo
        return v if integer else float(v)

    if obj.get("schema") != SCHEMA:
        e.append(f"schema: must be {SCHEMA}")
    out = {"schema": SCHEMA, "parameters": obj.get("parameters")}
    if out["parameters"] == "owner":
        out["owner_dated"] = str(obj.get("owner_dated", ""))
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", out["owner_dated"]):
            e.append("owner_dated: owner parameters need the date they were supplied (YYYY-MM-DD)")
    elif out["parameters"] != "illustrative":
        e.append("parameters: must be labelled 'illustrative' or 'owner'")
    elif "owner_dated" in obj:
        e.append("owner_dated: only with parameters 'owner'")
    out["budget"] = number("budget", 1.0, 1e-12, 1e12)
    out["execution_lag"] = number("execution_lag", 1, 1, 30, True)
    deadline = out["deadline"] = number("deadline", None, 0, 2000, True)
    terminal = obj.get("terminal")
    terminal = terminal if isinstance(terminal, list) else [terminal]
    out["terminal"] = [number("terminal", None, deadline, 5000, True, t) for t in terminal]
    if out["terminal"] != sorted(set(out["terminal"])):
        e.append("terminal: ascending distinct offsets required")
    out["fee_bps"] = number("fee_bps", 0.0, 0.0, 1000.0)
    at = obj.get("fee_bps_at", {})
    if not isinstance(at, dict) or not all(re.fullmatch(r"\d+", str(k)) and int(k) <= deadline for k in at):
        e.append("fee_bps_at: object of offset -> basis points required")
        at = {}
    out["fee_bps_at"] = {str(int(k)): number("fee_bps_at", None, 0.0, 1000.0, value=at[k])
                         for k in sorted(at, key=int)}
    out["cash_yield"] = number("cash_yield", 0.0, -0.01, 0.01)
    schedules, out["schedules"] = obj.get("schedules"), {}
    if not isinstance(schedules, dict) or not 1 <= len(schedules) <= 16:
        e.append("schedules: 1 to 16 named schedules required")
        schedules = {}
    for name in sorted(schedules):
        rows = schedules[name]
        good = isinstance(name, str) and NAME.match(name) and isinstance(rows, list) \
            and all(isinstance(r, list) and len(r) == 2 for r in rows)
        if good:
            offsets = [number(f"schedules.{name}", None, 0, deadline, True, r[0]) for r in rows]
            fractions = [number(f"schedules.{name}", None, 1e-12, 1.0, value=r[1]) for r in rows]
            good = offsets == sorted(set(offsets)) and sum(fractions) <= 1.0 + 1e-12
            out["schedules"][name] = [[o, f] for o, f in zip(offsets, fractions)]
        if not good:
            e.append(f"schedules.{name}: [[offset, fraction], ...] with ascending offsets up to "
                     "the deadline and fractions summing to at most 1 required")
    out["default"] = obj.get("default")
    if out["default"] not in out["schedules"]:
        e.append("default: must name one of the schedules")
    if e:
        raise ValueError("decision problem: " + "; ".join(e))
    return out


def deferral_problem(k, terminal=ILLUSTRATIVE["terminal_bars"], cash_yield=0.0, fee_bps=0.0,
                     budget=1.0, lag=1):
    """Illustrative D1 problem: buy now, wait k bars, or half and half; default is buying now."""
    return problem({
        "schema": SCHEMA, "parameters": "illustrative", "budget": budget, "execution_lag": lag,
        "deadline": k, "terminal": sorted({max(t, k) for t in terminal}), "fee_bps": fee_bps,
        "cash_yield": cash_yield, "default": "now",
        "schedules": {"now": [[0, 1.0]], "wait": [[k, 1.0]], "split": [[0, 0.5], [k, 0.5]]}})


def weights(prob, name):
    """A schedule as budget fractions over offsets 0..deadline."""
    w = np.zeros(prob["deadline"] + 1)
    for offset, fraction in prob["schedules"][name]:
        w[offset] = fraction
    return w


def fees(prob):
    """Proportional fee at each offset 0..deadline."""
    f = np.full(prob["deadline"] + 1, prob["fee_bps"] / 1e4)
    for offset, bps in prob["fee_bps_at"].items():
        f[int(offset)] = bps / 1e4
    return f


# ----------------------------------------------------------------------------------------------
# 2. Accounting on price paths. M[i, j] is the price j bars after origin i's first executable
#    close. Nothing is filled in: a path with a missing price where one is needed is not usable.


def windows(price, rows, length):
    """Paths price[r], ..., price[r + length - 1] for each row r; NaN beyond the data."""
    pad = np.concatenate([np.asarray(price, dtype=float), np.full(length, np.nan)])
    return sliding_window_view(pad, length)[np.asarray(rows, dtype=np.int64)]


def usable(M, cols=None):
    """Paths whose prices at `cols` (default: every offset) are present and positive."""
    with np.errstate(invalid="ignore"):
        return (np.asarray(M)[:, slice(None) if cols is None else cols] > 0).all(axis=1)


def _units(prob, w, M):
    """BTC bought at each offset 0..deadline; cash earmarked for a later tranche earns the yield."""
    d = prob["deadline"]
    grow = np.exp(prob["cash_yield"] * np.arange(d + 1))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(w > 0, prob["budget"] * w * grow * (1.0 - fees(prob)) / M[:, :d + 1], 0.0)


def terminal(prob, w, M):
    """Wealth at the last offset of M: BTC bought times the last price, plus the cash reserve."""
    M = np.atleast_2d(np.asarray(M, dtype=float))
    w = np.broadcast_to(np.asarray(w, dtype=float), (len(M), prob["deadline"] + 1))
    reserve = 1.0 - w.sum(axis=1)
    reserve = np.where(np.abs(reserve) < 1e-12, 0.0, reserve)      # fully deployed: no cash term
    cash = prob["budget"] * reserve * math.exp(prob["cash_yield"] * (M.shape[1] - 1))
    return _units(prob, w, M).sum(axis=1) * M[:, -1] + cash


def settle(prob, w, M, marks=None):
    """Mark-to-market path of schedule weights `w` (one row, or one row per origin).

    `marks` are the offsets at which wealth is observed (default: every bar); each purchase
    offset must be one of them. Wealth is recorded before and after the purchases at a mark.
    worst_loss is the lowest mark against the budget; max_drawdown the largest fall of the
    marks from their running peak. Both are extremes over the marks, not over a continuous path.
    """
    M = np.atleast_2d(np.asarray(M, dtype=float))
    n, cols = M.shape
    d, budget = prob["deadline"], prob["budget"]
    if cols <= d:
        raise ValueError("price paths must reach the deadline")
    w = np.broadcast_to(np.asarray(w, dtype=float), (n, d + 1))
    marks = np.arange(cols) if marks is None else np.asarray(marks, dtype=np.int64)
    if (w > 0)[:, ~np.isin(np.arange(d + 1), marks)].any():
        raise ValueError("every purchase offset must be a mark")
    # column j: state before the purchases at offset j; column j + 1: after them
    held, spent = np.zeros((n, cols + 1)), np.zeros((n, cols + 1))
    held[:, 1:d + 2], spent[:, 1:d + 2] = np.cumsum(_units(prob, w, M), axis=1), np.cumsum(w, axis=1)
    held[:, d + 2:], spent[:, d + 2:] = held[:, d + 1:d + 2], spent[:, d + 1:d + 2]
    price, grow = M[:, marks], np.exp(prob["cash_yield"] * marks)
    pre = budget * (1.0 - spent[:, marks]) * grow + held[:, marks] * price
    post = budget * (1.0 - spent[:, marks + 1]) * grow + held[:, marks + 1] * price
    seq = np.stack([pre, post], axis=2).reshape(n, -1)
    return {"quantity": held[:, -1], "pre": pre, "post": post, "wealth": post[:, -1],
            "worst_loss": seq.min(axis=1) / budget - 1.0,
            "max_drawdown": (seq / np.maximum.accumulate(seq, axis=1)).min(axis=1) - 1.0}


PILOT_V1 = {"schema": SCHEMA, "parameters": "illustrative", "budget": 100.0, "execution_lag": 1,
            "deadline": 7, "terminal": [28, 90], "fee_bps": 0.0, "cash_yield": 0.0,
            "default": "now",
            "schedules": {"now": [[0, 1.0]], "wait": [[7, 1.0]], "split": [[0, 0.5], [7, 0.5]]}}


def pilot_v1(p0, p7, pt, budget=100.0, f0=0.0, f7=0.0):
    """DECISION-PILOT-v1 arithmetic for one scenario (first entry, +7 days, common terminal).

    Marks are taken at those three points only, before and after the second entry, as the
    pilot card specifies. The card itself is not changed or read by this function.
    """
    prob = problem({**PILOT_V1, "budget": budget, "terminal": [28],
                    "fee_bps_at": {"0": 1e4 * f0, "7": 1e4 * f7}})
    M = np.full((1, 29), np.nan)
    M[0, [0, 7, 28]] = p0, p7, pt
    out = {}
    for name in ("now", "wait", "split"):
        s = settle(prob, weights(prob, name), M, marks=(0, 7, 28))
        out[name] = {"btc": float(s["quantity"][0]), "wealth": float(s["wealth"][0]),
                     "worst_loss": float(s["worst_loss"][0]),
                     "max_drawdown": float(s["max_drawdown"][0])}
    return out


# ----------------------------------------------------------------------------------------------
# 3. Identities


def decompose(p, on, off, log=False):
    """Exact split of a policy's mean outcome against the default into skill and exposure.

    p[t] in [0, 1] is the budget share that follows schedule `on`; the rest follows `off`.
    `on` and `off` are each schedule's terminal wealth divided by the default's, per origin.

    Arithmetic form: value = mean(p*on + (1-p)*off) - 1 = skill + static, for any graded p.
    Log form:        value = mean(log(p*on + (1-p)*off)) = skill + static + mix.

    skill  = cov(p, x_on - x_off), x the outcome in the chosen units: the timing covariance;
    static = mean(p) * mean(x_on) + (1 - mean(p)) * mean(x_off): what the average split earns
             from the two schedules, whatever the timing; for "buy now or wait" against
             buying now it is minus the drift cost;
    mix    = mean(x_policy - p*x_on - (1-p)*x_off): zero in the arithmetic form and for an
             all-or-nothing position, non-negative in the log form (holding both schedules
             at once averages their quantities).
    """
    p, on, off = (np.asarray(v, dtype=float) for v in (p, on, off))
    if p.shape != on.shape or p.shape != off.shape or p.size == 0:
        raise ValueError("p, on and off must be aligned, non-empty vectors")
    if not ((p >= 0) & (p <= 1)).all() or not ((on > 0) & (off > 0)).all():
        raise ValueError("p must be a budget share in [0, 1] and wealth ratios must be positive")
    mixed = p * on + (1.0 - p) * off
    a, b, x = (np.log(on), np.log(off), np.log(mixed)) if log else (on - 1.0, off - 1.0, mixed - 1.0)
    spread, share = a - b, float(p.mean())
    return {"value": float(x.mean()),
            "skill": float(((p - share) * (spread - spread.mean())).mean()),
            "static": share * float(a.mean()) + (1.0 - share) * float(b.mean()),
            "mix": float((x - p * a - (1.0 - p) * b).mean()),
            "exposure": share}


def break_even(prob, p, w_on, w_off, w_default, M, log=True):
    """Uniform per-bar shift of log returns at which the policy's value against the default is
    zero, with the policy's decisions held fixed. None if no shift within +-5% a bar changes the
    sign (a policy identical to the default, for instance).

    Holding decisions fixed is exact for rules that do not read the price and a first-order
    statement for price-derived rules, whose decisions would change with the drift.
    """
    j = np.arange(M.shape[1])

    def value(shift):
        Ms = M * np.exp(shift * j)
        base = terminal(prob, w_default, Ms)
        return decompose(p, terminal(prob, w_on, Ms) / base, terminal(prob, w_off, Ms) / base,
                         log)["value"]

    lo, hi = -0.05, 0.05
    if not value(lo) * value(hi) < 0:
        return None
    return float(optimize.brentq(value, lo, hi, xtol=1e-15, rtol=1e-13))


# ----------------------------------------------------------------------------------------------
# 4. Reading an engine trial as a decision. The spec is contract v1; the decision problem and
#    the policy travel in extensions["DEC-01"], which the engine ignores.


def deferral_spec(dataset, source, prob, transforms=(), op=">", value=0.0, off="wait",
                  family="DEC-01-SYNTHETIC"):
    """Contract-v1 spec of 'buy now where the rule holds, otherwise follow `off`'."""
    k = prob["deadline"]
    return {
        "contract": CONTRACT,
        "title": f"Buy now when {source} {op} {value:g}, otherwise {off} ({k} bars)",
        "question": "Does the rule choose deferral windows with lower returns than its average "
                    "deferral rate explains, and is that worth more than the drift it gives up?",
        "hypothesis": {"statement": "The rule defers ahead of weaker windows.",
                       "expected_sign": "+"},
        "family": family, "evidence_level": "exploratory",
        "provenance": {"origin": "programmatic", "generator": "lab.decision"},
        "data": {"dataset": dataset, "zone": "explore", "step": 1},
        "features": [{"name": "s", "source": source, "transforms": list(transforms)}],
        "signal": {"kind": "feature", "feature": "s"},
        "position": {"kind": "threshold", "op": op, "value": value},
        "target": {"source": "close", "kind": "forward_log_return", "horizon": k,
                   "execution_lag": prob["execution_lag"]},
        "extensions": {TASK: {"decision": prob, "policy": {"on": "now", "off": off}}}}


def share(signal, lo, hi):
    """Graded position proposed for contract v2: the budget share clip((s - lo) / (hi - lo), 0, 1).
    hi < lo gives a share that falls as the signal rises; a missing signal stays missing."""
    if not lo != hi:
        raise ValueError("lo and hi must differ")
    return np.clip((np.asarray(signal, dtype=float) - lo) / (hi - lo), 0.0, 1.0)


def hurdle(exposure, k, drift, cash_yield=0.0):
    """Skill a 'buy now or wait k bars' rule needs for a positive value against buying now when
    the log drift per bar is `drift` (log form, all-or-nothing): the drift cost of its deferrals."""
    return (1.0 - exposure) * (drift - cash_yield) * k


def frame(n, ds, series=None):
    """Arrays behind a decision reading: the problem, positions, schedule weights and paths."""
    ext = n.get("extensions", {}).get(TASK)
    if not isinstance(ext, dict) or not isinstance(ext.get("policy"), dict):
        raise ValueError(f'spec.extensions["{TASK}"] needs "decision" and "policy"')
    prob, tgt = problem(ext["decision"]), n["target"]
    names = {"on": ext["policy"].get("on"), "off": ext["policy"].get("off"), "default": prob["default"]}
    if not all(v in prob["schedules"] for v in names.values()):
        raise ValueError("policy.on and policy.off must name schedules of the decision problem")
    if tgt["execution_lag"] != prob["execution_lag"] or n["baseline"]["kind"] != "exposure_matched":
        raise ValueError("the spec must share the problem's execution lag and use the "
                         "exposure-matched baseline")
    series = G.compute(n, ds) if series is None else series
    rows = np.flatnonzero(series["valid"])
    p = series["p"][rows]
    if not ((p >= 0) & (p <= 1)).all():
        raise ValueError("the position must be a budget share in [0, 1]")
    W = {k: weights(prob, v) for k, v in names.items()}
    full = all(abs(w.sum() - 1.0) < 1e-12 for w in W.values())
    # Fully deployed schedules are compared on the deferral window alone (identity I1).
    span = prob["deadline"] if full else prob["terminal"][0]
    need = sorted({0, span} | {int(o) for w in W.values() for o in np.flatnonzero(w)})
    M = windows(ds.columns[tgt["source"]], rows + tgt["execution_lag"], span + 1)
    ok = usable(M, need)
    wait = W["off"].copy()
    wait[-1] -= 1.0
    canonical = bool(full and ok.all() and np.isfinite(M).all() and usable(M).all()
                     and W["on"][0] == 1.0 and not np.abs(wait).any()
                     and np.array_equal(W["default"], W["on"]) and span > 0
                     and tgt["kind"] == "forward_log_return" and tgt["horizon"] == span)
    return {"problem": prob, "names": names, "W": W, "rows": rows[ok], "p": p[ok], "M": M[ok],
            "span": span, "excluded": int((~ok).sum()), "canonical": canonical, "series": series}


def reading(n, ds, series=None, trial=None):
    """Decision-level reading of one engine trial: skill, value against the default, break-even.

    The engine's position is the budget share following the policy's `on` schedule. For the
    canonical deferral (on: all now; off: all at the deadline; default: now; forward log return
    over the same window) the descriptive log-form skill equals timing_cov_sample, not the
    corrected causal-block estimand timing_cov. Its interval cannot be transferred to the
    descriptive value or break-even drift. Other policies remain descriptive.
    """
    f = frame(n, ds, series)
    prob, p, M, W, span = f["problem"], f["p"], f["M"], f["W"], f["span"]
    if len(p) == 0:
        raise ValueError("no usable decision rows")
    base = terminal(prob, W["default"], M)
    r_on, r_off = terminal(prob, W["on"], M) / base, terminal(prob, W["off"], M) / base
    ratio = np.log(p * r_on + (1.0 - p) * r_off)
    drift = float(np.log(M[:, span] / M[:, 0]).mean() / span) if span else 0.0
    out = {"task": TASK, "illustrative": prob["parameters"] == "illustrative", "policy": f["names"],
           "origins": int(len(p)), "excluded_missing_price": f["excluded"], "span_bars": span,
           "canonical_deferral": f["canonical"], "all_or_nothing": bool(np.isin(p, (0.0, 1.0)).all()),
           "sample_drift_per_bar": drift}
    for key, log in (("log", True), ("ratio", False)):
        d = decompose(p, r_on, r_off, log)
        shift = break_even(prob, p, W["on"], W["off"], W["default"], M, log)
        d["break_even_shift_per_bar"] = shift
        d["break_even_drift_per_bar"] = None if shift is None else drift + shift
        out[key] = d
    out["log"].update(win_fraction=float((ratio > 0).mean()), loss_fraction=float((ratio < 0).mean()),
                      quantiles={f"{q:g}": float(np.quantile(ratio, q))
                                 for q in ILLUSTRATIVE["quantiles"]})
    out["sign_depends_on_summary"] = bool(out["log"]["value"] * out["ratio"]["value"] < 0)
    if f["canonical"]:
        trial = G.trial_statistics(n, ds, f["series"], P.load()) if trial is None else trial
        inf = {"estimand": "corrected engine timing statistic, not descriptive log-form skill",
               "verdict": trial["verdict"], "diagnostic_only": True,
               "admitted_for_decision_skill": False,
               "note": "No validated interval for economic skill, value or break-even drift."}
        if "timing_cov" in trial:
            inf.update({k: trial[k] for k in ("inference", "t", "p_two", "se", "ci95", "batches",
                                              "purge_gap", "mde80")})
            inf.update(estimate=trial["timing_cov"],
                       sample_covariance=trial["timing_cov_sample"],
                       runtime_admitted=trial["admitted"])
    else:
        inf = {"estimand": "skill (log form), per-decision products", "inference": "per_decision_purged",
               "purge_gap": max(0, math.ceil(span / n["data"]["step"]) - 1),
               "note": "not an admitted inference path; STAT-01 decides admissibility"}
    out["inference"] = inf
    return out


def skill_series(n, ds, series=None):
    """(values, purge gap, kind): diagnostic series, not an admitted economic skill test.

    Canonical deferral: the corrected engine series, which sums to its timing statistic,
    not the descriptive sample covariance. Other policies retain per-decision products
    of centred position and centred log outcome spread for descriptive accounting.
    """
    f = frame(n, ds, series)
    if f["canonical"]:
        d, gap, _ = G.differential(n, f["series"])
        return d, gap, "per_bar_tranche_series"
    prob, W, M, p = f["problem"], f["W"], f["M"], f["p"]
    spread = np.log(terminal(prob, W["on"], M)) - np.log(terminal(prob, W["off"], M))
    gap = max(0, math.ceil(f["span"] / n["data"]["step"]) - 1)
    return (p - p.mean()) * (spread - spread.mean()), gap, "per_decision_purged"


# ----------------------------------------------------------------------------------------------
# 5. Path risk. Distributions only; no schedule or fraction is ranked.


def first_passage(X, level):
    """(bars, reached): first offset j >= 1 with X[i, j] >= level[i].

    Observation of a path ends at its first missing value (end of data or a gap); a path that
    has not reached its level by then is censored at the last observed offset.
    """
    X = np.atleast_2d(np.asarray(X, dtype=float))
    seen = np.logical_and.accumulate(np.isfinite(X), axis=1)
    with np.errstate(invalid="ignore"):
        hit = seen & (X >= np.asarray(level, dtype=float).reshape(-1, 1))
    hit[:, 0] = False
    reached = hit.any(axis=1)
    return np.where(reached, hit.argmax(axis=1), np.maximum(seen.sum(axis=1) - 1, 0)), reached


def kaplan_meier(bars, reached, at):
    """Kaplan-Meier estimate of P(level not yet reached after t bars) for each t in `at`."""
    bars, reached = np.asarray(bars), np.asarray(reached, dtype=bool)
    times = np.unique(bars[reached])
    at_risk = (bars[None, :] >= times[:, None]).sum(axis=1)
    events = (bars[reached][None, :] == times[:, None]).sum(axis=1)
    surv = np.cumprod(1.0 - events / at_risk)
    idx = np.searchsorted(times, np.asarray(at), side="right") - 1
    return np.where(idx >= 0, surv[np.clip(idx, 0, None)] if len(times) else 1.0, 1.0)


def path_risk(prob, w, M, at=None):
    """Per-origin path outcomes of schedule weights `w` on complete paths to a terminal date:
    terminal wealth, worst loss against the budget, maximum drawdown, and bars until wealth is
    first back at the budget (censored at the terminal date), summarised as distributions."""
    s, budget, qs = settle(prob, w, M), prob["budget"], ILLUSTRATIVE["quantiles"]
    bars, reached = first_passage(s["post"] / budget, np.full(len(s["post"]), 1.0 - 1e-12))
    at = [t for t in (7, 28, 90) if t < M.shape[1]] if at is None else at

    def dist(x):
        return {f"{q:g}": float(np.quantile(x, q)) for q in qs}

    return {"origins": int(len(M)), "illustrative": True,
            "terminal_wealth": dist(s["wealth"] / budget), "worst_loss": dist(s["worst_loss"]),
            "max_drawdown": dist(s["max_drawdown"]),
            "not_back_at_budget": {str(t): float(v) for t, v in zip(at, kaplan_meier(bars, reached, at))},
            "censored": int((~reached).sum())}


def deployment(prob, M, fractions=ILLUSTRATIVE["fractions"]):
    """D2 table: path risk for each illustrative initial fraction, the rest held in cash to the
    terminal date. The fractions are a fixed illustrative grid; none is recommended."""
    rest = np.zeros(prob["deadline"])
    return {f"{f:g}": path_risk(prob, np.concatenate([[f], rest]), M) for f in fractions}


# ----------------------------------------------------------------------------------------------
# 6. Proper scoring rules for D2 and D3. Lower is better; skill is reference minus forecast.


def pinball(q, y, tau):
    """Quantile (pinball) loss of the forecast quantile q at level tau; proper for that quantile."""
    d = np.asarray(y, dtype=float) - np.asarray(q, dtype=float)
    return np.maximum(tau * d, (tau - 1.0) * d)


def brier(p, event):
    """Squared error of a probability forecast of a 0/1 event."""
    return (np.asarray(p, dtype=float) - np.asarray(event, dtype=float)) ** 2


def log_score(p, event):
    """Negative log likelihood of a 0/1 event; infinite for a certain forecast that fails."""
    p, event = np.broadcast_arrays(np.asarray(p, dtype=float), np.asarray(event, dtype=float))
    with np.errstate(divide="ignore"):
        return -np.where(event > 0, np.log(p), np.log1p(-p))


def crps_sample(sample, y):
    """CRPS of the empirical distribution of `sample` at each y: E|X - y| - E|X - X'| / 2."""
    x = np.sort(np.asarray(sample, dtype=float))
    m = len(x)
    spread = float(((2 * np.arange(1, m + 1) - m - 1) * x).sum() / m ** 2)
    return np.abs(x[None, :] - np.atleast_1d(np.asarray(y, dtype=float))[:, None]).mean(axis=1) - spread


def murphy(p, event):
    """Exact split of the mean Brier score over the distinct forecast values:
    brier = reliability - resolution + uncertainty."""
    p, event = np.asarray(p, dtype=float), np.asarray(event, dtype=float)
    base, rel, res = float(event.mean()), 0.0, 0.0
    for v in np.unique(p):
        m = p == v
        rel += m.mean() * (v - event[m].mean()) ** 2
        res += m.mean() * (event[m].mean() - base) ** 2
    return {"brier": float(brier(p, event).mean()), "reliability": float(rel),
            "resolution": float(res), "uncertainty": base * (1.0 - base)}


def expanding(label, maturity, rows, state=None, taus=ILLUSTRATIVE["quantiles"], cuts=(),
              min_train=200):
    """Causal empirical forecasts at decision rows: quantiles `taus` of the label and
    P(label <= cut), from labels that have already matured (row j is known `maturity` bars on).

    Without `state` this is the reference forecast: the expanding empirical distribution. With
    `state`, only earlier rows in the same state are used, and the reference pool while that
    state has fewer than min_train matured labels. Rows with fewer than min_train matured labels
    get no forecast (NaN). Probabilities are (count + 1/2) / (n + 1), never exactly 0 or 1.
    """
    label = np.asarray(label, dtype=float)
    known = np.isfinite(label)
    Q = np.full((len(rows), len(taus)), np.nan)
    C = np.full((len(rows), len(cuts)), np.nan)
    for i, r in enumerate(rows):
        m = max(0, int(r) - maturity + 1)
        use = known[:m]
        if state is not None:
            same = use & (state[:m] == state[r])
            use = same if same.sum() >= min_train else use
        pool = label[:m][use]
        if len(pool) < min_train:
            continue
        Q[i] = np.quantile(pool, taus)
        C[i] = [((pool <= c).sum() + 0.5) / (len(pool) + 1.0) for c in cuts]
    return Q, C


# ----------------------------------------------------------------------------------------------
# 7. Synthetic worlds with known decision truth (ICD-C). Random streams are seeded
#    [104, stream, seed] (PLAN-01 section 6.1). Parameters are illustrative, not estimates.

VERSION = 1
NAMESPACE = 104
_STREAM = {"regime": 0, "regime_null": 1, "oracle": 2}          # frozen: new kinds append
REGIME = {"p01": 0.01, "p10": 0.025, "drift": (0.0015, -0.002), "vol": (0.02, 0.05)}
SEEDS = {"dev": 104_000_000, "report": 104_500_000}


def seeds(suite, count):
    """Public, disjoint seed ranges: development (tests, self-check) and reporting (committed
    tables). Nothing in this module is fitted, so no method was tuned on either range."""
    return range(SEEDS[suite], SEEDS[suite] + count)


def make(kind, seed, n=3200, **params):
    """Return (Dataset, truth). Deterministic in (VERSION, kind, seed, n, params).

    `regime`: a two-state Markov regime, calm (0) or turbulent (1), observable at the close of
    each bar, sets the drift and volatility of that bar's Gaussian log return. Risk and return
    are both predictable from the regime, with closed forms. `regime_null`: the same kind of
    regime path, but every bar has the unconditional drift and volatility, so the regime
    predicts nothing about prices. Column `x` is a persistent feature unrelated to anything.
    """
    cfg = {**REGIME, **params}
    rng = np.random.default_rng([NAMESPACE, _STREAM[kind], int(seed)])
    p01, p10 = cfg["p01"], cfg["p10"]
    pi1 = p01 / (p01 + p10)
    state, t, s = np.empty(n, dtype=np.int64), 0, int(rng.random() < pi1)
    while t < n:
        run = int(rng.geometric(p10 if s else p01))
        state[t:t + run] = s
        t, s = t + run, 1 - s
    drift, vol = np.array(cfg["drift"], dtype=float), np.array(cfg["vol"], dtype=float)
    share = np.array([1.0 - pi1, pi1])
    if kind == "regime_null":
        drift, vol = np.full(2, share @ drift), np.full(2, math.sqrt(share @ vol ** 2))
    r = drift[state] + vol[state] * rng.standard_normal(n)
    x = lfilter([math.sqrt(1 - 0.81)], [1.0, -0.9], rng.standard_normal(n + 500))[500:]
    cols = {"close": 100.0 * np.exp(np.cumsum(r)), "regime": state.astype(float), "x": x}
    meta = {k: {"availability_lag": 0, "pit": "synthetic",
                "role": "price" if k == "close" else "feature"} for k in cols}
    ds = Dataset(f"dec-{kind}-{seed}", np.arange(n, dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"lab.decision/{VERSION}"})
    spread = abs(drift[0] - drift[1]) * math.sqrt(share[0] * share[1])
    truth = {"kind": kind, "beta": float(spread / math.sqrt(share @ vol ** 2)),
             "effect": "regime" if spread else None, "sources": ["regime"] if spread else [],
             "params": {"p01": p01, "p10": p10, "drift": drift.tolist(), "vol": vol.tolist()},
             "stationary": share.tolist(), "persistence": 1.0 - p01 - p10,
             "drift_per_bar": float(share @ drift)}
    return ds, truth


def with_columns(ds, **cols):
    """The dataset with extra synthetic feature columns known at the close of their bar."""
    meta = dict(ds.meta, columns={**ds.meta["columns"], **{
        k: {"availability_lag": 0, "pit": "synthetic", "role": "feature"} for k in cols}})
    return Dataset(ds.id, ds.t, {**ds.columns, **{k: np.asarray(v, dtype=float)
                                                  for k, v in cols.items()}}, meta)


def regime_probability(truth, state, h):
    """P(turbulent h bars ahead | regime now): exact for the two-state chain."""
    pi1 = truth["stationary"][1]
    return pi1 + (np.asarray(state, dtype=float) - pi1) * truth["persistence"] ** h


def planted_cross(amp, rho, k, shift):
    """h -> cov(p[t], y[t+h]) = amp * sum_{j=1..k} rho**|h + shift + j| for a k-bar label
    whose bars each load on a driver with autocorrelation rho."""
    j = np.arange(1, k + 1)
    return lambda h: amp * (rho ** np.abs(np.asarray(h, dtype=float)[..., None] + shift + j)).sum(axis=-1)


def expected_sample_cov(cross, n):
    """E[sample covariance over n contiguous rows] = cross(0) - (1/n^2) sum_h (n - |h|) cross(h).
    The second term is the price of centring at sample means."""
    h = np.arange(-(n - 1), n)
    return float(cross(0) - ((n - np.abs(h)) * cross(h)).sum() / n ** 2)


@functools.lru_cache(maxsize=16)
def _oracle(p01, p10, drift, vol, lag, horizon, paths, seed):
    rng = np.random.default_rng([NAMESPACE, _STREAM["oracle"], seed])
    drift, vol, out = np.array(drift), np.array(vol), []
    for start in (0, 1):
        s, total, low = np.full(paths, start), np.zeros(paths), np.full(paths, np.inf)
        for step in range(1, lag + horizon + 1):
            s = np.where(rng.random(paths) < np.where(s == 1, p10, p01), 1 - s, s)
            if step > lag:                       # the entry is the close of bar t + lag
                total = total + drift[s] + vol[s] * rng.standard_normal(paths)
                low = np.minimum(low, total)
        out.append((np.sort(total), np.sort(low)))
    return tuple(out)


def oracle(truth, lag, horizon, paths=20000, seed=0):
    """Simulated law of (endpoint log return, worst log move from entry) given the regime at the
    decision bar, as sorted samples per regime: the forecast that the true model would issue."""
    p = truth["params"]
    return _oracle(p["p01"], p["p10"], tuple(p["drift"]), tuple(p["vol"]), lag, horizon, paths, seed)


# ----------------------------------------------------------------------------------------------
# 8. Evaluation on synthetic worlds (acceptance c and d). Each measured mean is compared with a
#    closed-form expectation and is "within Monte Carlo error" when no comparison of a run
#    rejects at a familywise 1% level (Bonferroni over the run's exact comparisons). That rule
#    was fixed before any simulation was run.

FAMILYWISE = 0.01
D1_CELLS = (             # illustrative worlds, rules, deferral lengths and cash yields
    {"cell": "null_iid_k7", "world": "null_iid", "k": 7},
    {"cell": "null_iid_k7_yield", "world": "null_iid", "k": 7, "cash_yield": 0.001},
    {"cell": "null_garch_k7", "world": "null_garch", "k": 7},
    {"cell": "null_garch_k28", "world": "null_garch", "k": 28},
    {"cell": "regime_null_k7", "world": "regime_null", "k": 7},
    {"cell": "null_garch_k7_dip", "world": "null_garch", "k": 7, "rule": "dip"},
    {"cell": "linear_b02_k7", "world": "linear", "k": 7, "beta": 0.02},
    {"cell": "linear_b06_k7", "world": "linear", "k": 7, "beta": 0.06},
    {"cell": "linear_b06_k28", "world": "linear", "k": 28, "beta": 0.06},
    {"cell": "regime_k7", "world": "regime", "k": 7},
    {"cell": "regime_k28", "world": "regime", "k": 28},
)
RISK_CELLS = tuple({"cell": f"{w}_h{h}", "world": w, "horizon": h}
                   for w in ("regime_null", "regime") for h in ILLUSTRATIVE["deferral_bars"])


def _world(cell, seed, n):
    if cell["world"] in _STREAM:
        return make(cell["world"], seed, n)
    ds, truth = worlds.make_world(cell["world"], seed, n, cell.get("beta", 0.0))
    return ds, {**truth, "drift_per_bar": worlds.DRIFT}


def _rule(cell):
    """The illustrative rule of a cell: buy now where it holds, otherwise wait."""
    if cell.get("rule") == "dip":                # price-derived: 30-bar log return below -15%
        return {"source": "close", "transforms": [{"op": "logret", "k": 30}], "op": "<", "value": -0.15}
    if cell["world"] in _STREAM:
        return {"source": "regime", "op": "<", "value": 0.5}          # buy now when calm
    return {"source": "f2"}                                            # buy now when f2 > 0


def skill_test(n, series, hurdle=0.0):
    """Synthetic diagnostic for the corrected timing statistic, with a numerical null shift.

    Not a validated test of economic skill or its hurdle; report power only as a diagnostic."""
    d, gap, _ = G.differential(n, series)
    shift = hurdle * int(series["valid"].sum()) / len(d) if series["additive"] else hurdle
    bm = E.batch_means(d - shift, E.batches(len(d), gap), gap)
    return {"t": bm["t"], "p_one": float(stats.t.sf(bm["t"], bm["q"] - 1)), "batches": bm["q"],
            "diagnostic_only": True, "admitted_for_decision_skill": False}


def _gauss_mean(fn, mean, sd, nodes=120):
    x, w = np.polynomial.hermite_e.hermegauss(nodes)
    return float((w * fn(mean + sd * x)).sum() / math.sqrt(2.0 * math.pi))


def d1_truth(cell, n, lag=1, horizon=28):
    """Closed-form expectations of a D1 cell. `skill_sample` is the exact expectation of the
    sample covariance; `value` and `skill` are population values, which the uncentred estimators
    `value` and `drift_free_value` hit without bias."""
    k, c = cell["k"], cell.get("cash_yield", 0.0)
    out = {"skill": 0.0, "skill_sample": None, "value": None}
    if cell["world"] in _STREAM:
        t = make(cell["world"], 0, 8)[1]
        (pi0, pi1), (m0, m1) = t["stationary"], t["params"]["drift"]
        mu, deferred = t["drift_per_bar"], pi1
        cross = planted_cross((m0 - m1) * pi0 * pi1, t["persistence"], k, lag)
    else:
        mu, deferred = worlds.DRIFT, 0.5
        cross = planted_cross(cell.get("beta", 0.0) * worlds.DAILY_VOL * stats.norm.pdf(0.0),
                              worlds.RHO[2], k, lag - 2)
    out["drift_per_bar"] = mu
    if cell.get("rule") == "dip":                # exposure has no closed form; skill is zero
        return out
    out.update(skill=float(cross(0)), skill_sample=expected_sample_cov(cross, n - lag - k),
               deferred_share=deferred)
    out["value"] = out["skill"] + deferred * (c - mu) * k
    out["break_even_drift"] = c + out["skill"] / (deferred * k)
    if cell["world"] == "null_iid":              # Gaussian, independent: every form is closed
        var = worlds.DAILY_VOL ** 2
        m = mu + var / 2.0
        out["ratio_skill"] = 0.0
        out["ratio_value"] = deferred * math.expm1((c - mu + var / 2.0) * k)
        out["wealth_value"] = deferred * (math.exp(c * k + m * (horizon - k)) - math.exp(m * horizon))
        out["split_value"] = _gauss_mean(lambda v: np.log(0.5 + 0.5 * np.exp(v)), (c - mu) * k,
                                         math.sqrt(var * k))
    return out


def _d1(task):
    cell, seed, n = task
    k, c = cell["k"], cell.get("cash_yield", 0.0)
    ds, truth = _world(cell, seed, n)
    prob = deferral_problem(k, terminal=(28,), cash_yield=c)
    spec = normalize(deferral_spec(ds.id, prob=prob, **_rule(cell)))
    f = frame(spec, ds)
    p, W, ones = f["p"], f["W"], np.ones(len(f["p"]))
    wait = terminal(prob, W["off"], f["M"]) / terminal(prob, W["on"], f["M"])
    lg, ar = decompose(p, ones, wait, True), decompose(p, ones, wait)
    deferred = 1.0 - lg["exposure"]
    horizon = prob["terminal"][0]
    M = windows(ds.columns["close"], f["rows"] + prob["execution_lag"], horizon + 1)
    ok = usable(M, [0, k, horizon])
    gap = terminal(prob, W["off"], M[ok]) - terminal(prob, W["on"], M[ok])
    return {"skill": lg["skill"], "value": lg["value"], "deferred_share": deferred,
            "drift_free_value": lg["value"] + deferred * (truth["drift_per_bar"] - c) * k,
            "ratio_skill": ar["skill"], "ratio_value": ar["value"],
            "wealth_value": float(((1.0 - p[ok]) * gap).mean() / prob["budget"]),
            "split_value": decompose(np.full(len(p), 0.5), ones, wait, True)["value"],
            "break_even_drift": c + lg["skill"] / (deferred * k) if deferred > 0 else float("nan"),
            "reject_skill": float(skill_test(spec, f["series"])["p_one"] < 0.05)}


def risk_reading(ds, truth, horizon, lag=1, step=7, min_train=200):
    """D2/D3 forecast scores on one regime world: mean score differences (reference minus
    forecast, positive = the forecast is better) for one horizon.

    Targets: the regime `horizon` bars ahead (D3), the worst log move from entry and the
    endpoint log return (D2), and the event 'further decline of 15% or more'. Forecasts: the
    expanding empirical reference, the same within the current regime, and the true model.
    """
    price, state = ds.columns["close"], ds.columns["regime"]
    tgt = {"execution_lag": lag, "horizon": horizon}
    end = G.target(price, {**tgt, "kind": "forward_log_return"})
    low = G.target(price, {**tgt, "kind": "forward_min_return"})
    rows = np.arange(0, len(price) - lag - horizon, step)
    taus, cut = np.array(ILLUSTRATIVE["quantiles"]), math.log1p(-ILLUSTRATIVE["further_decline"])
    now = state[rows].astype(int)
    out = {}
    # D3, exact: the true conditional probability against the true base rate.
    later, base = state[rows + horizon], truth["stationary"][1]
    prob = regime_probability(truth, now, horizon)
    out["regime_brier_skill"] = float((brier(base, later) - brier(prob, later)).mean())
    out["regime_log_skill"] = float((log_score(base, later) - log_score(prob, later)).mean())
    # D2: empirical forecasts, issued only from matured labels.
    scored = {}
    for name, label in (("worst", low), ("endpoint", end)):
        ref_q, ref_c = expanding(label, lag + horizon, rows, None, taus, (cut,), min_train)
        con_q, con_c = expanding(label, lag + horizon, rows, state, taus, (cut,), min_train)
        ok = np.isfinite(ref_q[:, 0])
        y = label[rows][ok]
        scored[name] = (ok, y, ref_q[ok])
        loss = pinball(ref_q[ok], y[:, None], taus) - pinball(con_q[ok], y[:, None], taus)
        out[f"{name}_pinball_skill"] = float(loss.mean())
        if name == "worst":
            event = (y <= cut).astype(float)
            out["decline_brier_skill"] = float((brier(ref_c[ok, 0], event)
                                                - brier(con_c[ok, 0], event)).mean())
            out["decline_base_rate"] = float(event.mean())
    # The true model's forecast, and an overconfident copy (spread halved around the median).
    law = oracle(truth, lag, horizon)
    ok, y, ref_q = scored["worst"]
    true_q = np.array([np.quantile(law[s][1], taus) for s in (0, 1)])[now[ok]]
    narrow = true_q[:, 1:2] + 0.5 * (true_q - true_q[:, 1:2])
    true_loss = pinball(true_q, y[:, None], taus)
    out["worst_pinball_skill_true_model"] = float((pinball(ref_q, y[:, None], taus) - true_loss).mean())
    out["overconfidence_penalty"] = float((pinball(narrow, y[:, None], taus) - true_loss).mean())
    # CRPS of the true conditional law against the true unconditional law (no estimation noise).
    ok, y, _ = scored["endpoint"]
    thin = [law[s][0][::10] for s in (0, 1)]
    take = np.round(np.array(truth["stationary"]) * len(thin[0])).astype(int)
    pooled = np.concatenate([thin[s][np.linspace(0, len(thin[s]) - 1, take[s]).astype(int)]
                             for s in (0, 1)])
    cond = np.where(now[ok] == 1, crps_sample(thin[1], y), crps_sample(thin[0], y))
    out["endpoint_crps_skill_true_model"] = float((crps_sample(pooled, y) - cond).mean())
    return out


def risk_truth(cell):
    """Closed forms for the D3 regime forecast: Brier skill = variance of the true probability;
    log skill = expected Kullback-Leibler divergence from the base rate."""
    t = make(cell["world"], 0, 8)[1]
    pi = np.array(t["stationary"])
    p = regime_probability(t, np.array([0.0, 1.0]), cell["horizon"])
    kl = p * np.log(p / pi[1]) + (1 - p) * np.log((1 - p) / pi[0])
    return {"regime_brier_skill": float(pi[0] * pi[1] * t["persistence"] ** (2 * cell["horizon"])),
            "regime_log_skill": float(pi @ kl)}


def _risk(task):
    cell, seed, n = task
    ds, truth = make(cell["world"], seed, n)
    return risk_reading(ds, truth, cell["horizon"])


def _summary(x, truth=None):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    mean, se = float(x.mean()), float(x.std(ddof=1) / math.sqrt(len(x)))
    out = {"n": int(len(x)), "mean": mean, "se": se, "ci95": [mean - 1.96 * se, mean + 1.96 * se]}
    if truth is not None:
        out.update(truth=truth, z=(mean - truth) / se if se > 0 else 0.0)
    return out


def _rate(x):
    k, n = int(np.sum(x)), len(x)
    lo, hi = E.wilson(k, n)                  # rounding can leave the bound a hair inside the rate
    return {"n": n, "rate": k / n, "ci95": [max(0.0, min(lo, k / n)), min(1.0, max(hi, k / n))]}


def code_sha256():
    return sha256_hex(Path(__file__).read_bytes().replace(b"\r\n", b"\n"))


def _header(kind, suite, **counts):
    import scipy
    return {"task": TASK, "kind": kind, "suite": suite, "seed_base": SEEDS[suite], **counts,
            "illustrative": True, "synthetic_only": True, "code_sha256": code_sha256(),
            "decision_inference_status": "diagnostic_only_unvalidated_after_STAT-01",
            "compute_fingerprint": P.compute_fingerprint(),
            "versions": {"python": sys.version.split()[0], "numpy": np.__version__,
                         "scipy": scipy.__version__}}


def report(suite="report", sims=2000, risk_sims=400, n=3200, workers=1):
    """Monte Carlo evaluation of the D1 identities and the D2/D3 scores on synthetic worlds."""
    out = _header("evaluation", suite, sims=sims, risk_sims=risk_sims, rows=n)
    out["cells"], out["risk"], exact = [], [], []
    for cell in D1_CELLS:
        res = _map(_d1, [(cell, s, n) for s in seeds(suite, sims)], workers, 16)
        truth = d1_truth(cell, n)
        pairs = {"value": truth["value"], "drift_free_value": truth["skill"],
                 "skill": truth["skill_sample"],
                 **{k: truth[k] for k in ("ratio_skill", "ratio_value", "wealth_value", "split_value")
                    if k in truth}}
        entry = {**cell, "truth": truth, "measured": {}, "informational": {
            "deferred_share": _summary([r["deferred_share"] for r in res]),
            "break_even_drift": _summary([r["break_even_drift"] for r in res]),
            "reject_skill_one_sided_5pct": _rate([r["reject_skill"] for r in res])}}
        for key in ("skill", "value", "drift_free_value", "ratio_skill", "ratio_value",
                    "wealth_value", "split_value"):
            entry["measured"][key] = _summary([r[key] for r in res], pairs.get(key))
            if pairs.get(key) is not None:
                exact.append(entry["measured"][key])
        out["cells"].append(entry)
    for cell in RISK_CELLS:
        res = _map(_risk, [(cell, s, n) for s in seeds(suite, risk_sims)], workers, 4)
        truth = risk_truth(cell)
        entry = {**cell, "truth": truth, "measured": {
            k: _summary([r[k] for r in res], truth.get(k)) for k in res[0]}}
        exact += [entry["measured"][k] for k in truth]
        out["risk"].append(entry)
    out["exact_comparisons"] = len(exact)
    out["z_limit"] = float(stats.norm.ppf(1.0 - FAMILYWISE / (2 * len(exact))))
    for m in exact:
        m["within_mc_error"] = bool(abs(m["z"]) <= out["z_limit"])
    out["all_within_mc_error"] = all(m["within_mc_error"] for m in exact)
    return out


def selfcheck(sims=150, risk_sims=40, workers=1):
    """Acceptance checks of DEC-01 on development seeds. Returns a report with `passed`."""
    checks, rng = {}, np.random.default_rng([NAMESPACE, 99, 0])
    # (a) identities on random inputs and on the engine's own arrays
    worst = 0.0
    for _ in range(200):
        m = int(rng.integers(5, 300))
        on, off = np.exp(0.3 * rng.standard_normal((2, m)))
        for p in (rng.random(m), (rng.random(m) < 0.4).astype(float)):
            for log in (False, True):
                d = decompose(p, on, off, log)
                worst = max(worst, abs(d["value"] - d["skill"] - d["static"] - d["mix"]))
    checks["a_decomposition_residual"] = {"max_abs": worst, "passed": worst < 1e-12}
    ds, _ = worlds.make_world("linear", SEEDS["dev"], 2000, 0.06)
    prob = deferral_problem(7, cash_yield=0.0003)
    spec = normalize(deferral_spec(ds.id, "f2", prob))
    series = G.compute(spec, ds)
    read, trial = reading(spec, ds, series), G.trial_statistics(spec, ds, series, P.load())
    gap = abs(read["log"]["skill"] - trial["timing_cov_sample"])
    closed = 0.0003 + read["log"]["skill"] / ((1 - read["log"]["exposure"]) * 7)
    checks["a_skill_equals_engine_sample_covariance"] = {"abs_diff": gap, "passed": gap < 1e-14}
    checks["a_break_even_closed_form"] = {
        "abs_diff": abs(read["log"]["break_even_drift_per_bar"] - closed),
        "passed": abs(read["log"]["break_even_drift_per_bar"] - closed) < 1e-10}
    # (b) the pilot card's normalised example
    fall, rise, order = pilot_v1(100, 80, 100), pilot_v1(100, 120, 100), ("now", "wait", "split")
    got = [[round(fall[k]["wealth"], 4) for k in order], [round(rise[k]["wealth"], 4) for k in order],
           [round(100 * fall[k]["worst_loss"], 4) for k in order],
           [round(100 * rise[k]["max_drawdown"], 4) for k in order],
           [round(100 * rise[k]["worst_loss"], 4) for k in order]]
    want = [[100.0, 125.0, 112.5], [100.0, 83.3333, 91.6667], [-20.0, 0.0, -10.0],
            [-16.6667] * 3, [0.0, -16.6667, -8.3333]]
    checks["b_pilot_v1_example"] = {"passed": got == want}
    # (c), (d) Monte Carlo on development seeds
    rep = report("dev", sims, risk_sims, workers=workers)
    checks["c_d_closed_forms_within_mc_error"] = {
        "comparisons": rep["exact_comparisons"], "z_limit": rep["z_limit"],
        "largest_abs_z": max(abs(m["z"]) for c in rep["cells"] + rep["risk"]
                             for m in c["measured"].values() if "z" in m),
        "passed": rep["all_within_mc_error"]}
    by = {c["cell"]: c["measured"] for c in rep["risk"]}

    def above(m):
        return m["mean"] - 3.0 * m["se"] > 0

    planted = [by[f"regime_h{h}"] for h in ILLUSTRATIVE["deferral_bars"]]
    null = [by[f"regime_null_h{h}"] for h in ILLUSTRATIVE["deferral_bars"]]
    checks["d_risk_forecasts_recover_planted_predictability"] = {"passed": all(
        above(m[k]) for m in planted for k in ("worst_pinball_skill", "worst_pinball_skill_true_model",
                                               "endpoint_crps_skill_true_model"))}
    checks["c_no_risk_skill_on_null"] = {"passed": not any(
        above(m[k]) for m in null for k in ("worst_pinball_skill", "endpoint_pinball_skill",
                                            "endpoint_crps_skill_true_model"))}
    checks["d_proper_scores_penalise_overconfidence"] = {"passed": all(
        above(m["overconfidence_penalty"]) for m in planted + null)}
    # (e) labels
    checks["e_grids_labelled_illustrative"] = {"passed": bool(
        rep["illustrative"] and prob["parameters"] == "illustrative" and read["illustrative"]
        and PILOT_V1["parameters"] == "illustrative")}
    return {"task": TASK, "kind": "selfcheck", "passed": all(c["passed"] for c in checks.values()),
            "checks": checks, "report": rep}


# ----------------------------------------------------------------------------------------------
# 9. Claim ceilings: how much independent evidence a sample holds and what the engine's own
#    test can detect in the best case (one prespecified rule, no selection). Synthetic worlds
#    only; counts of real episodes are not computed here.

# Illustrative grids of the ceiling tables; none is an owner horizon, tolerance or target.
CEILING = {"sample_bars": (1460, 2920, 4380), "power_rows": (2500, 4000),
           "signal_to_noise": (0.0, 0.02, 0.03, 0.06), "daily_vol": (0.02, 0.03, 0.04),
           "prospective_bars": (180, 365, 730), "risk_horizons": (1, 7, 28), "train_bars": 1500,
           "state_rule_bars": 28}
STATE_RULES = {          # buy now where the rule holds, otherwise wait
    "regime": {"source": "regime", "op": "<", "value": 0.5},
    "trend": {"source": "close", "transforms": [{"op": "zscore", "w": 200}]},
    "deep_drawdown": {"source": "depth", "op": "<", "value": ILLUSTRATIVE["deep_drawdown"]},
}


def drawdown(price):
    """Depth below the running maximum, and the row of that maximum (the episode's peak)."""
    price = np.asarray(price, dtype=float)
    if not (price > 0).all():
        raise ValueError("drawdown needs a complete, positive price series")
    peak = np.maximum.accumulate(price)
    at = np.maximum.accumulate(np.where(price >= peak, np.arange(len(price)), 0))
    return 1.0 - price / peak, at


def episodes(mask, key=None):
    """Counts of a state: rows in it, entries into it and, with `key` (for a drawdown, the row
    of its peak), distinct episodes. Rows of one episode are not independent observations."""
    mask = np.asarray(mask, dtype=bool)
    out = {"rows": int(mask.sum()),
           "entries": int((mask & ~np.concatenate([[False], mask[:-1]])).sum())}
    if key is not None:
        out["distinct"] = int(len(np.unique(np.asarray(key)[mask])))
    return out


def drift_se_per_year(vol, bars):
    """Standard error of the annualised log drift estimated from `bars` daily returns."""
    return vol * BARS_PER_YEAR / math.sqrt(bars)


def _count(task):
    world, seed, n = task
    ds, _ = _world({"world": world}, seed, n)
    price = ds.columns["close"]
    depth, peak = drawdown(price)
    with np.errstate(invalid="ignore"):
        trend = price > F.chain(price, [{"op": "rmean", "w": 200}])
        dip = trend & (F.chain(price, [{"op": "logret", "k": 30}]) < -0.10)
    deep = episodes(depth >= ILLUSTRATIVE["deep_drawdown"], peak)
    return {"trend_entries": episodes(trend)["entries"], "dip_in_trend_entries": episodes(dip)["entries"],
            "deep_drawdown_rows": deep["rows"], "deep_drawdown_episodes": deep["distinct"]}


def _power(task):
    seed, n, beta = task
    ds, _ = worlds.make_world("linear", seed, n, beta)
    out, cache, policy = {}, {}, P.load()
    for k in ILLUSTRATIVE["deferral_bars"]:
        spec = normalize(deferral_spec(ds.id, "f2", deferral_problem(k)))
        series = G.compute(spec, ds, cache=cache)
        trial = G.trial_statistics(spec, ds, series, policy)
        row = {"mde80_drift_per_year": trial["mde80"] / hurdle(trial["exposure"], k, 1.0) * BARS_PER_YEAR}
        for drift in ILLUSTRATIVE["drift_per_year"]:      # drift in excess of the cash yield
            need = hurdle(trial["exposure"], k, drift / BARS_PER_YEAR)
            row[f"{drift:g}"] = float(skill_test(spec, series, need)["p_one"] < 0.05)
        out[str(k)] = row
    return out


def _state(task):
    world, seed, n = task
    ds, truth = make(world, seed, n)
    depth, peak = drawdown(ds.columns["close"])
    ds = with_columns(ds, depth=depth)
    k, out, policy = CEILING["state_rule_bars"], {}, P.load()
    for name, rule in STATE_RULES.items():
        spec = normalize(deferral_spec(ds.id, prob=deferral_problem(k), **rule))
        series = G.compute(spec, ds)
        trial = G.trial_statistics(spec, ds, series, policy)
        p, y = series["p"][series["valid"]], series["y"][series["valid"]]
        waiting = p == 0.0
        seen = episodes(waiting, peak[series["valid"]] if name == "deep_drawdown" else None)
        row = {"testable": float("timing_cov" in trial),
               "episodes": seen.get("distinct", seen["entries"]),
               # unbiased for the population skill whatever the rule: centred at the true drift
               "skill_true_drift": float(((1.0 - p) * (truth["drift_per_bar"] * k - y)).mean()),
               "skill_sample": trial.get("timing_cov_sample", float("nan"))}
        if row["testable"]:
            t = skill_test(spec, series)
            row.update(favourable=float(t["p_one"] < 0.05), unfavourable=float(t["p_one"] > 0.95))
        out[name] = row
    return out


def _prospective(task):
    world, seed = task
    train, span, lag = CEILING["train_bars"], max(CEILING["prospective_bars"]), 1
    ds, _ = make(world, seed, train + span + lag + max(CEILING["risk_horizons"]))
    price, state, taus = ds.columns["close"], ds.columns["regime"], np.array(ILLUSTRATIVE["quantiles"])
    rows, out = np.arange(train, train + span), {}
    for h in CEILING["risk_horizons"]:
        low = G.target(price, {"kind": "forward_min_return", "horizon": h, "execution_lag": lag})
        y = low[rows][:, None]
        ref = pinball(expanding(low, lag + h, rows, None, taus)[0], y, taus).mean(axis=1)
        con = pinball(expanding(low, lag + h, rows, state, taus)[0], y, taus).mean(axis=1)
        d, row = ref - con, {"relative_skill": float((ref - con).mean() / ref.mean())}
        for bars in CEILING["prospective_bars"]:
            q = E.batches(bars, h - 1)
            bm = E.batch_means(d[:bars], q, h - 1)       # purge gap: overlap of the labels
            row[str(bars)] = float(stats.t.sf(bm["t"], q - 1) < 0.05)
        out[str(h)] = row
    return out


def _spread(x):
    x = np.asarray(x, dtype=float)
    return {"n": int(len(x)), "median": float(np.median(x)), "p05": float(np.quantile(x, 0.05)),
            "p95": float(np.quantile(x, 0.95)), "share_zero": float((x == 0).mean())}


def ceilings(suite="report", sims=1000, risk_sims=500, workers=1):
    """Claim-ceiling tables: drift uncertainty (analytic), episodes available, and the power of
    the engine's test for skill, for value at an illustrative drift, and for a risk forecast."""
    out = _header("claim_ceilings", suite, sims=sims, risk_sims=risk_sims)
    out["grids"] = {k: list(v) if isinstance(v, tuple) else v
                    for k, v in {**ILLUSTRATIVE, **CEILING}.items()}
    out["drift_uncertainty"] = [
        {"daily_vol": v, "bars": n, "se_drift_per_year": drift_se_per_year(v, n),
         "nonoverlapping_windows": {str(k): n // k for k in (7, 28, 90)}}
        for v in CEILING["daily_vol"] for n in CEILING["sample_bars"]]
    out["episodes"] = []
    for world in ("null_garch", "regime"):
        for n in CEILING["sample_bars"]:
            res = _map(_count, [(world, s, n) for s in seeds(suite, sims)], workers, 32)
            out["episodes"].append({"world": world, "bars": n,
                                    **{k: _spread([r[k] for r in res]) for k in res[0]}})
    out["timing_power"] = []
    for n in CEILING["power_rows"]:
        for beta in CEILING["signal_to_noise"]:
            res = _map(_power, [(s, n, beta) for s in seeds(suite, sims)], workers, 16)
            for k in map(str, ILLUSTRATIVE["deferral_bars"]):
                cell = next(c for c in D1_CELLS if c["world"] == "linear")
                truth = d1_truth({**cell, "k": int(k), "beta": beta}, n)
                out["timing_power"].append({
                    "rows": n, "signal_to_noise": beta, "k": int(k),
                    "break_even_drift_per_year": truth["break_even_drift"] * BARS_PER_YEAR,
                    "mde80_drift_per_year_median": float(np.median(
                        [r[k]["mde80_drift_per_year"] for r in res])),
                    "reject": {d: _rate([r[k][d] for r in res])
                               for d in (f"{x:g}" for x in ILLUSTRATIVE["drift_per_year"])}})
    out["state_power"] = []
    for world in ("regime_null", "regime"):
        bars = max(CEILING["sample_bars"])
        res = _map(_state, [(world, s, bars) for s in seeds(suite, sims)], workers, 16)
        for name in STATE_RULES:
            rows = [r[name] for r in res]
            ok = [r for r in rows if r["testable"]]
            entry = {"world": world, "rule": name, "bars": bars, "k": CEILING["state_rule_bars"],
                     "testable": _rate([r["testable"] for r in rows]),
                     "episodes": _spread([r["episodes"] for r in rows]),
                     "skill_true_drift": _summary([r["skill_true_drift"] for r in rows]),
                     "skill_sample": _summary([r["skill_sample"] for r in ok]) if len(ok) > 1 else None}
            for side in ("favourable", "unfavourable"):
                entry[f"reject_{side}"] = _rate([r[side] for r in ok]) if ok else None
            out["state_power"].append(entry)
    out["risk_track"] = []
    for world in ("regime_null", "regime"):
        res = _map(_prospective, [(world, s) for s in seeds(suite, risk_sims)], workers, 4)
        for h in map(str, CEILING["risk_horizons"]):
            out["risk_track"].append({
                "world": world, "horizon": int(h),
                "relative_skill": _summary([r[h]["relative_skill"] for r in res]),
                "reject": {str(b): _rate([r[h][str(b)] for r in res])
                           for b in CEILING["prospective_bars"]}})
    return out


def tables(saved):
    """Markdown tables of a saved report, so the document quotes the committed JSON."""
    def ci(m, scale=1e4, digits=2):
        if m is None:
            return "—"
        return "{:+.{d}f} [{:+.{d}f}, {:+.{d}f}]".format(
            *(scale * v for v in (m["mean"], *m["ci95"])), d=digits)

    def rate(r):
        if r is None:
            return "—"
        return "{:.1f}% [{:.1f}, {:.1f}]".format(*(100 * v for v in (r["rate"], *r["ci95"])))

    def spread(e):
        return f"{e['median']:.0f} [{e['p05']:.0f}, {e['p95']:.0f}]"

    def table(title, head, rows):
        return ["", title, "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + \
            ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]

    def scored(cells, keep):
        return [(f"`{c['cell']}`", key, ci(m),
                 "—" if m.get("truth") is None else f"{1e4 * m['truth']:+.2f}",
                 f"{m['z']:+.2f}" if "z" in m else "—")
                for c in cells for key, m in c["measured"].items() if keep(key, m)]

    out = [f"Source: `{saved['kind']}`, suite `{saved['suite']}`, seeds from {saved['seed_base']}, "
           f"code `{saved['code_sha256'][:16]}`."]
    if saved["kind"] == "evaluation":
        head = ("Cell", "Estimand", "Mean [95% interval]", "Closed form", "z")
        out += table(f"D1: {saved['sims']} worlds of {saved['rows']} bars per cell; basis points "
                     "of budget per decision.", head,
                     scored(saved["cells"], lambda k, m: "truth" in m or k == "skill"))
        year = 100 * BARS_PER_YEAR
        out += table("D1, informational (not acceptance comparisons): break-even drift is a ratio "
                     "estimate; the last column is the engine's test of skill.",
                     ("Cell", "Deferred share", "Break-even drift, % a year", "Closed form",
                      "Skill test rejects, one-sided 5%"),
                     [(f"`{c['cell']}`", f"{c['informational']['deferred_share']['mean']:.3f}",
                       ci(c["informational"]["break_even_drift"], year, 1),
                       "—" if "break_even_drift" not in c["truth"]
                       else f"{year * c['truth']['break_even_drift']:+.1f}",
                       rate(c["informational"]["reject_skill_one_sided_5pct"]))
                      for c in saved["cells"]])
        out += table(f"D2/D3: {saved['risk_sims']} worlds of {saved['rows']} bars per cell; score "
                     "differences, reference minus forecast, times 1e4.", head,
                     scored(saved["risk"], lambda k, m: k != "decline_base_rate"))
        return "\n".join(out + ["", f"Exact comparisons: {saved['exact_comparisons']}; |z| limit "
                                f"{saved['z_limit']:.2f}; all within Monte Carlo error: "
                                f"{saved['all_within_mc_error']}."])
    out += table("Drift uncertainty (analytic).",
                 ("Daily volatility", "Bars", "SE of drift, % a year",
                  "Non-overlapping 7 / 28 / 90-bar windows"),
                 [(f"{100 * r['daily_vol']:.0f}%", r["bars"], f"{100 * r['se_drift_per_year']:.1f}",
                   " / ".join(str(r["nonoverlapping_windows"][k]) for k in ("7", "28", "90")))
                  for r in saved["drift_uncertainty"]])
    out += table(f"Episodes: {saved['sims']} worlds per row; median [5%, 95%].",
                 ("World", "Bars", "Trend entries", "Dip-in-trend entries",
                  "Deep-drawdown episodes", "Worlds with no deep drawdown"),
                 [(f"`{r['world']}`", r["bars"], spread(r["trend_entries"]),
                   spread(r["dip_in_trend_entries"]), spread(r["deep_drawdown_episodes"]),
                   f"{100 * r['deep_drawdown_episodes']['share_zero']:.1f}%")
                  for r in saved["episodes"]])
    drifts = list(saved["timing_power"][0]["reject"])
    out += table(f"Timing power: {saved['sims']} worlds per row; rejection rate of the engine's "
                 "one-sided 5% test that skill exceeds the hurdle of a drift d a year above the "
                 "cash yield (d = 0% is the test of skill).",
                 ("Rows", "Signal-to-noise", "k", "True break-even drift, % a year",
                  "Median MDE, % a year", *(f"d = {100 * float(d):.0f}%" for d in drifts)),
                 [(r["rows"], f"{r['signal_to_noise']:g}", r["k"],
                   f"{100 * r['break_even_drift_per_year']:.1f}",
                   f"{100 * r['mde80_drift_per_year_median']:.0f}",
                   *(rate(r["reject"][d]) for d in drifts)) for r in saved["timing_power"]])
    out += table(f"State rules: {saved['sims']} worlds of {saved['state_power'][0]['bars']} bars per "
                 f"row, k = {saved['state_power'][0]['k']}; skill in basis points per decision.",
                 ("World", "Rule", "Episodes: median [5%, 95%]", "Testable", "True skill",
                  "Mean sample skill", "Rejected as favourable", "Rejected as unfavourable"),
                 [(f"`{r['world']}`", r["rule"], spread(r["episodes"]), rate(r["testable"]),
                   ci(r["skill_true_drift"]), ci(r["skill_sample"]), rate(r["reject_favourable"]),
                   rate(r["reject_unfavourable"])) for r in saved["state_power"]])
    bars = list(saved["risk_track"][0]["reject"])
    out += table(f"Risk track: {saved['risk_sims']} worlds per row; rejection rate of the one-sided "
                 "5% test that the regime-conditional quantile forecast scores better than the "
                 "reference, after N daily forecasts.",
                 ("World", "Horizon", "Relative skill, %", *(f"N = {b}" for b in bars)),
                 [(f"`{r['world']}`", r["horizon"], ci(r["relative_skill"], 100, 1),
                   *(rate(r["reject"][b]) for b in bars)) for r in saved["risk_track"]])
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m lab.decision", description=__doc__.split("\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--selfcheck", action="store_true", help="acceptance checks on development seeds")
    mode.add_argument("--report", action="store_true", help="evaluation tables on synthetic worlds")
    mode.add_argument("--ceilings", action="store_true", help="claim-ceiling tables on synthetic worlds")
    mode.add_argument("--tables", nargs="+", metavar="JSON", help="markdown tables of saved reports")
    parser.add_argument("--suite", choices=tuple(SEEDS), default="report")
    parser.add_argument("--sims", type=int)
    parser.add_argument("--risk-sims", type=int)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", help="write the full JSON here")
    args = parser.parse_args(argv)
    if args.tables:
        for path in args.tables:
            text = tables(json.loads(Path(path).read_text(encoding="utf-8")))
            sys.stdout.buffer.write((text + "\n\n").encode("utf-8"))
        return 0
    if args.selfcheck:
        result = selfcheck(args.sims or 150, args.risk_sims or 40, args.workers)
        shown = {k: result[k] for k in ("task", "kind", "passed", "checks")}
    elif args.ceilings:
        result = shown = ceilings(args.suite, args.sims or 1000, args.risk_sims or 500, args.workers)
    else:
        result = shown = report(args.suite, args.sims or 2000, args.risk_sims or 400,
                                workers=args.workers)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n",
                                  encoding="utf-8", newline="\n")
        shown = {k: v for k, v in shown.items() if not isinstance(v, list)}
    json.dump(shown, sys.stdout, indent=1, sort_keys=True)
    print()
    return 0 if result.get("passed", True) else 1


if __name__ == "__main__":
    # Run under the importable name so worker processes can unpickle the tasks.
    from lab.decision import main as _main
    raise SystemExit(_main())
