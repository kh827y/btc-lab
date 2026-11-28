"""Causal feature transforms for data-only experiment specs.

Invariant (tested by truncation): the output at row t depends only on inputs at rows <= t.
There is deliberately no lead, centred window or full-sample statistic in this registry.
A NaN anywhere in a trailing window yields NaN; nothing is interpolated.
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

MAX_WINDOW = 5000

# op -> ((param, type, lower, upper), ...)
REGISTRY = {
    "lag": (("k", int, 0, MAX_WINDOW),),
    "diff": (("k", int, 1, MAX_WINDOW),),
    "logret": (("k", int, 1, MAX_WINDOW),),
    "rmean": (("w", int, 2, MAX_WINDOW),),
    "rstd": (("w", int, 3, MAX_WINDOW),),
    "zscore": (("w", int, 5, MAX_WINDOW),),
    "rank": (("w", int, 5, MAX_WINDOW),),
    "abs": (),
    "sign": (),
    "neg": (),
    "sq": (),
    "clip": (("lo", float, -1e12, 1e12), ("hi", float, -1e12, 1e12)),
}


def _window(x, w, fn):
    out = np.full(len(x), np.nan)
    if len(x) >= w:
        out[w - 1:] = fn(sliding_window_view(x, w))
    return out


def lag(x, k):
    x = np.asarray(x, dtype=float)
    if k == 0:
        return x.copy()
    out = np.full(len(x), np.nan)
    if k < len(x):
        out[k:] = x[:-k]
    return out


def _rank(v):
    r = (v <= v[:, -1:]).mean(axis=1)
    r[np.isnan(v).any(axis=1)] = np.nan
    return r


def apply(x, t):
    """Apply one validated transform dict to a float array."""
    op = t["op"]
    with np.errstate(invalid="ignore", divide="ignore"):
        if op == "lag":
            return lag(x, t["k"])
        if op == "diff":
            return x - lag(x, t["k"])
        if op == "logret":
            safe = np.where(x > 0, x, np.nan)
            return np.log(safe) - np.log(lag(safe, t["k"]))
        if op == "rmean":
            return _window(x, t["w"], lambda v: v.mean(axis=1))
        if op == "rstd":
            return _window(x, t["w"], lambda v: v.std(axis=1, ddof=1))
        if op == "zscore":
            m = _window(x, t["w"], lambda v: v.mean(axis=1))
            s = _window(x, t["w"], lambda v: v.std(axis=1, ddof=1))
            return np.where(s > 0, (x - m) / s, np.nan)
        if op == "rank":
            return _window(x, t["w"], _rank)
        if op == "abs":
            return np.abs(x)
        if op == "sign":
            return np.sign(x)
        if op == "neg":
            return -x
        if op == "sq":
            return x * x
        if op == "clip":
            return np.clip(x, t["lo"], t["hi"])
    raise ValueError(f"unknown transform {op}")


def chain(x, transforms):
    x = np.asarray(x, dtype=float)
    for t in transforms:
        x = apply(x, t)
    return x


def lookback(t):
    """Rows of history a transform consumes before producing its first value."""
    if t["op"] in ("lag", "diff", "logret"):
        return t["k"]
    if t["op"] in ("rmean", "rstd", "zscore", "rank"):
        return t["w"] - 1
    return 0
