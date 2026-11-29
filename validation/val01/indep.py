"""VAL-01 independent re-implementation of the lab's inference layer.

Written from the definitions in docs/lab/CONTRACT_AND_LEDGER.md section 1 (timing, primary
metric) and docs/lab/SCIENTIFIC_RATIONALE.md D1-D2, plus the docstrings of the frozen ICD-B
functions. It imports nothing from `lab`; numpy, pandas and scipy only. The algorithms are
deliberately different from the lab's (scatter-add instead of cumulative sums, direct
variances instead of the sum-of-squares shortcut, pandas rolling windows instead of strided
views), so agreement is evidence against a shared arithmetic or indexing mistake. It is not
evidence that the statistical method is valid.

Not re-implemented: walk-forward fitting (`linear_wf`, `controls`) and plugins.
"""
import itertools
import math

import numpy as np
import pandas as pd
from scipy import stats

MAX_BATCHES = 40
MIN_BATCH_ROWS = 40


# -- causal transforms: trailing windows only, a missing value in a window gives a missing value
def transform(x, t):
    s = pd.Series(np.asarray(x, dtype=float))
    op = t["op"]
    if op == "lag":
        return s.shift(t["k"]).to_numpy()
    if op == "diff":
        return (s - s.shift(t["k"])).to_numpy()
    if op == "logret":
        lp = np.log(s.where(s > 0))
        return (lp - lp.shift(t["k"])).to_numpy()
    if op == "rmean":
        return s.rolling(t["w"]).mean().to_numpy()
    if op == "rstd":
        return s.rolling(t["w"]).std(ddof=1).to_numpy()
    if op == "zscore":
        m, sd = s.rolling(t["w"]).mean(), s.rolling(t["w"]).std(ddof=1)
        return ((s - m) / sd.where(sd > 0)).to_numpy()
    if op == "rank":                       # share of the window that is <= the newest value
        return s.rolling(t["w"]).rank(method="max", pct=True).to_numpy()
    if op == "abs":
        return s.abs().to_numpy()
    if op == "sign":
        return np.sign(s.to_numpy())
    if op == "neg":
        return -s.to_numpy()
    if op == "sq":
        return (s * s).to_numpy()
    if op == "clip":
        return s.clip(t["lo"], t["hi"]).to_numpy()
    raise ValueError(op)


def feature(column, availability_lag, transforms):
    x = pd.Series(np.asarray(column, dtype=float)).shift(availability_lag).to_numpy()
    for t in transforms:
        x = transform(x, t)
    return x


# -- labels -------------------------------------------------------------------------------------
def log_price(price):
    price = np.asarray(price, dtype=float)
    out = np.full(len(price), np.nan)
    ok = price > 0
    out[ok] = np.log(price[ok])
    return out


def label(price, kind, horizon, lag):
    """Decision at bar t enters at close t+lag and is measured over the next `horizon` bars."""
    lp, n = log_price(price), len(price)
    y = np.full(n, np.nan)
    m = n - lag - horizon
    if m <= 0:
        return y
    entry = lp[lag:lag + m]
    if kind == "forward_log_return":
        y[:m] = lp[lag + horizon:lag + horizon + m] - entry
    elif kind == "forward_min_return":
        worst = np.full(m, np.inf)
        for j in range(1, horizon + 1):
            worst = np.minimum(worst, lp[lag + j:lag + j + m])     # NaN propagates
        y[:m] = worst - entry
    else:
        raise ValueError(kind)
    return y


# -- the two inference series -------------------------------------------------------------------
def per_bar_series(p, valid, price, horizon, lag):
    """e[s] = w[s] * (r[s] - mean r): w[s] is the summed centred position of the decisions held
    over bar s. Returns (e, first bar). Decision t is held on bars t+lag+1 .. t+lag+horizon."""
    n = len(p)
    centred = np.zeros(n)
    centred[valid] = p[valid] - p[valid].mean()
    w = np.zeros(n)
    for j in range(1, horizon + 1):
        k = lag + j
        if k < n:
            w[k:] += centred[:n - k]
    rows = np.flatnonzero(valid)
    lo, hi = rows[0] + lag + 1, rows[-1] + lag + horizon          # inclusive bar range
    lp = log_price(price)
    r = lp[lo:hi + 1] - lp[lo - 1:hi]
    return w[lo:hi + 1] * (r - r.mean()), int(lo)


def per_decision_series(p, y, valid):
    a, b = p[valid], y[valid]
    return (a - a.mean()) * (b - b.mean())


# -- batch means and the t-test -----------------------------------------------------------------
def n_batches(n_rows, gap=0):
    """At most 40 batches, each at least 40 rows and three purge gaps, never fewer than 4."""
    return int(min(MAX_BATCHES, max(4, n_rows // max(3 * (gap + 1), MIN_BATCH_ROWS))))


def batch_means(X, q, gap=0):
    X = np.asarray(X, dtype=float)
    X = X.reshape(len(X), -1)
    m = len(X) // q
    return np.array([X[b * m + gap:(b + 1) * m].mean(axis=0) for b in range(q)])


def t_test(means):
    means = np.asarray(means, dtype=float)
    q = len(means)
    sd = means.std(ddof=1)
    t = float(means.mean() / (sd / math.sqrt(q))) if sd > 0 else 0.0
    return {"q": q, "t": t, "p_two": float(2.0 * stats.t.sf(abs(t), q - 1))}


# -- joint sign changes of batches, maximum statistic -------------------------------------------
def exhaustive_signs(q):
    """All 2**q sign patterns, the identity first."""
    return np.array(list(itertools.product((1.0, -1.0), repeat=q)))


def flip_t(B, signs):
    """t-statistics of every column of B (q, K) under every sign pattern (R, q). Returns (R, K)."""
    q = B.shape[0]
    out = np.empty((len(signs), B.shape[1]))
    for lo in range(0, len(signs), 128):
        X = signs[lo:lo + 128, :, None] * B[None, :, :]
        mean, sd = X.mean(axis=1), X.std(axis=1, ddof=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = mean / (sd / math.sqrt(q))
        out[lo:lo + 128] = np.where(sd > 0, t, 0.0)
    return out


def flip_max_t(B, signs, sides=None):
    """Selection-adjusted p-values: share of patterns whose maximum statistic reaches the
    observed statistic. signs[0] must be the identity. sides: +1/-1 one-sided, 0 two-sided."""
    if not (signs[0] == 1.0).all():
        raise ValueError("the first sign pattern must be the observed sample")
    k = B.shape[1]
    sides = np.zeros(k) if sides is None else np.asarray(sides, dtype=float)
    t = flip_t(B, signs)
    stat = np.where(sides == 0, np.abs(t), t * sides)
    null_max = stat.max(axis=1)
    p_adj = np.array([(null_max >= stat[0, j]).mean() for j in range(k)])
    p_adj[np.abs(B).sum(axis=0) == 0] = 1.0          # a column that holds nothing tests nothing
    return {"t": t[0], "p_adj": p_adj, "p_global": float(p_adj.min()), "patterns": len(signs)}


# -- a data-only spec, evaluated end to end -----------------------------------------------------
def positions(spec, columns, lags, t=None):
    """(p, y, valid) for a normalised contract-v1 spec with a `feature` or `product` signal and
    the exposure-matched baseline. columns: name -> float array; lags: name -> availability lag."""
    feats = {f["name"]: feature(columns[f["source"]], lags.get(f["source"], 0), f["transforms"])
             for f in spec["features"]}
    sig = spec["signal"]
    if sig["kind"] == "feature":
        s = feats[sig["feature"]]
    elif sig["kind"] == "product":
        s = feats[sig["features"][0]] * feats[sig["features"][1]]
    else:
        raise NotImplementedError(sig["kind"])
    if spec["baseline"]["kind"] != "exposure_matched":
        raise NotImplementedError(spec["baseline"]["kind"])
    pos = spec["position"]
    if pos["kind"] == "threshold":
        with np.errstate(invalid="ignore"):
            hit = s > pos["value"] if pos["op"] == ">" else s < pos["value"]
        p = np.where(np.isnan(s), np.nan, hit.astype(float))
    else:
        p = s.copy()
    tgt, data = spec["target"], spec["data"]
    price = columns[tgt["source"]]
    y = label(price, tgt["kind"], tgt["horizon"], tgt["execution_lag"])
    n = len(y)
    t = np.arange(n) if t is None else np.asarray(t)
    eligible = np.isfinite(y)
    if data["start"] is not None:
        eligible &= t >= data["start"]
    if data["end"] is not None:
        eligible &= t < data["end"]
    eligible &= np.arange(n) % data["step"] == 0
    cond = spec.get("condition")
    if cond:
        c = feats[cond["feature"]]
        with np.errstate(invalid="ignore"):
            eligible &= (c > cond["value"]) if cond["op"] == ">" else (c < cond["value"])
    return p, y, eligible & np.isfinite(p)


def series(spec, columns, lags, t=None, valid_mask=None):
    """(values, purge gap in rows of `values`, first bar or None, usable)."""
    p, y, valid = positions(spec, columns, lags, t)
    if valid_mask is not None:
        valid = valid & valid_mask
    tgt = spec["target"]
    if valid.sum() < 2 or p[valid].std() == 0:
        return None
    if tgt["kind"] == "forward_log_return":
        e, lo = per_bar_series(p, valid, columns[tgt["source"]], tgt["horizon"],
                               tgt["execution_lag"])
        return {"values": e, "gap": 0, "first": lo, "rows": int(valid.sum()), "valid": valid}
    gap = max(0, math.ceil(tgt["horizon"] / spec["data"]["step"]) - 1)
    return {"values": per_decision_series(p, y, valid), "gap": gap, "first": None,
            "rows": int(valid.sum()), "valid": valid}


def single_test(spec, columns, lags, t=None, valid_mask=None, min_rows=100):
    s = series(spec, columns, lags, t, valid_mask)
    if s is None or s["rows"] < min_rows:
        return None
    q = n_batches(len(s["values"]), s["gap"])
    out = t_test(batch_means(s["values"], q, s["gap"])[:, 0])
    out["gap"] = s["gap"]
    return out


def family_matrix(specs, columns, lags, t=None):
    """Inference series of a family on one calendar, trimmed to the rows where anything is held.

    The purge gap is in rows of this matrix, which are bars. The written requirement is that
    label windows in different batches share no prices, so for per-decision series the gap is
    horizon - 1 bars whatever the decision step. (The lab uses ceil(horizon / step) - 1 here,
    which is the same number only when step is 1: see the VAL-01 report.)
    """
    done = [series(n, columns, lags, t) for n in specs]
    additive = all(n["target"]["kind"] == "forward_log_return" for n in specs)
    n_rows = len(next(iter(columns.values())))
    M = np.zeros((n_rows, len(specs)))
    for k, (n, s) in enumerate(zip(specs, done)):
        if additive:
            M[s["first"]:s["first"] + len(s["values"]), k] = s["values"]
        else:
            p, y, valid = positions(n, columns, lags, t)
            M[valid, k] = per_decision_series(p, y, valid)
    held = np.flatnonzero(np.abs(M).sum(axis=1) > 0)
    gap = 0 if additive else max(n["target"]["horizon"] for n in specs) - 1
    return M[held[0]:held[-1] + 1], gap


def wilson(k, n, z=1.959963984540054):
    """Wilson score interval for k successes in n trials."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)
