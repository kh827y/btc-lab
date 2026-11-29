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
import math
import re

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy import optimize

from . import CONTRACT
from . import engine as G
from . import policy as P
from .spec import NAME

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
    canonical = bool(full and ok.all() and W["on"][0] == 1.0 and not np.abs(wait).any()
                     and np.array_equal(W["default"], W["on"]) and span > 0
                     and tgt["kind"] == "forward_log_return" and tgt["horizon"] == span)
    return {"problem": prob, "names": names, "W": W, "rows": rows[ok], "p": p[ok], "M": M[ok],
            "span": span, "excluded": int((~ok).sum()), "canonical": canonical, "series": series}


def reading(n, ds, series=None, trial=None):
    """Decision-level reading of one engine trial: skill, value against the default, break-even.

    The engine's position is the budget share following the policy's `on` schedule. For the
    canonical deferral (on: all now; off: all at the deadline; default: now; forward log return
    over the same window) the log-form skill is the engine's timing_cov exactly, and inference
    on it is the engine's (ICD-B). Other policies report the per-decision series to be purged.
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
        inf = {"estimand": "skill (log form) = engine timing_cov", "verdict": trial["verdict"]}
        if "timing_cov" in trial:
            inf.update({k: trial[k] for k in ("inference", "t", "p_two", "se", "ci95", "batches",
                                              "purge_gap", "mde80")})
            deferred, be = (1.0 - out["log"]["exposure"]) * span, out["log"]["break_even_drift_per_bar"]
            if out["all_or_nothing"] and be is not None:
                # Log form, all-or-nothing: value is linear in the shift, so the interval of the
                # skill maps onto the break-even drift by the factor 1 / (deferred share * k).
                inf["break_even_drift_ci95_per_bar"] = [be + (x - out["log"]["skill"]) / deferred
                                                        for x in trial["ci95"]]
    else:
        inf = {"estimand": "skill (log form), per-decision products", "inference": "per_decision_purged",
               "purge_gap": max(0, math.ceil(span / n["data"]["step"]) - 1),
               "note": "not an admitted inference path; STAT-01 decides admissibility"}
    out["inference"] = inf
    return out


def skill_series(n, ds, series=None):
    """(values, purge gap, kind): the series on which the log-form skill is to be tested.

    Canonical deferral: the engine's per-bar tranche series (engine.differential), unchanged.
    Anything else: per-decision products of centred position and centred log outcome spread,
    to be purged by the overlap of the windows.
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
