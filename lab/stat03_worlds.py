"""Null worlds of STAT-03 with the truth recorded. Synthetic data only.

Two questions need worlds in which the answer is known: does a classifier see that a column
responds to returns (at which lag, how strongly, in which way), and does a randomisation of the
price path hold its level when returns are not symmetric. Returns are unpredictable in every
world of this module (the expected return given the past is the constant DRIFT), so every rule
on every column is a true null.

    make(kind, seed, n) -> (Dataset, truth)        (PLAN-01 ICD-C)

    resp     symmetric returns (GARCH, Student-t shocks) and the response panel below
    respa    the same panel on asymmetric returns (skewed shocks, GJR volatility)
    skew     skewed shocks, symmetric GARCH volatility
    lev      symmetric shocks, volatility that rises after a fall (GJR)
    svjump   stochastic volatility whose shock is negatively correlated with the return shock,
             and compensated downward jumps

`truth["columns"]` says for every feature column whether it responds to returns, how, at what
lag and how strongly. Random streams are seeded [124, stream, seed]; nothing is fitted to a
market.
"""
import numpy as np
from scipy.signal import lfilter

from . import stat03 as S3
from .access import Dataset

VERSION = 1
DAILY_VOL, DRIFT = 0.03, 0.0005
LAGS = (0, 3, 10, 20, 40)                    # bars between a return shock and the response to it
STRENGTHS = (0.1, 0.2, 0.4, 0.6)             # correlation of the feature shock with that return shock
RHO = 0.98                                   # persistence of the columns with a linear response
KINDS = {"resp": "world_resp", "respa": "world_respa", "skew": "world_asym", "lev": "world_lev",
         "svjump": "world_svjump"}                                   # kind -> stream of lab.stat03.STREAMS


def _ar1(rho, shocks, start=0.0):
    c = np.sqrt(1.0 - rho * rho)
    return lfilter([c], [1.0, -rho], shocks, zi=[rho * start])[0]


def _unit(x):
    return (x - x.mean()) / x.std()


def _skewed(g, n):
    """Mean zero, unit variance, negative skew: a two-part normal mixture."""
    low = g.random(n) < 0.1
    eps = np.where(low, -1.5 + 1.6 * g.standard_normal(n), 1.5 / 9 + 0.7 * g.standard_normal(n))
    return eps / np.sqrt(0.1 * (1.5 ** 2 + 1.6 ** 2) + 0.9 * ((1.5 / 9) ** 2 + 0.49))


def _garch(eps, a=0.08, b=0.90, asym=0.0):
    """GARCH(1,1) variance; `asym` > 0 is the GJR term (a fall raises the variance more)."""
    var = np.full(len(eps), DAILY_VOL ** 2)
    w = DAILY_VOL ** 2 * (1 - a - b - asym / 2)
    for t in range(1, len(eps)):
        var[t] = w + (a + asym * (eps[t - 1] < 0)) * var[t - 1] * eps[t - 1] ** 2 + b * var[t - 1]
    return var


def returns(kind, g, n):
    """(return shocks, conditional variance, bar returns) of a kind. The variance of bar t is
    known before bar t and the shocks are independent with mean zero, so returns are
    unpredictable."""
    if kind == "resp":
        eps = g.standard_t(5, n) / np.sqrt(5.0 / 3.0)
        var = _garch(eps)
    elif kind in ("respa", "skew"):
        eps = _skewed(g, n)
        var = _garch(eps, 0.03, 0.90, 0.06) if kind == "respa" else _garch(eps)
    elif kind == "lev":
        eps = g.standard_t(5, n) / np.sqrt(5.0 / 3.0)
        var = _garch(eps, 0.03, 0.90, 0.10)
    else:
        # Log variance: AR(1) whose innovation has correlation -0.5 with the previous return shock.
        z = g.standard_normal(n)
        eta = -0.5 * z + np.sqrt(0.75) * g.standard_normal(n)
        lv = lfilter([0.0, 0.15], [1.0, -0.98], eta)
        var = DAILY_VOL ** 2 * np.exp(lv - lv.var() / 2.0)
        # Compensated jumps: one bar in a hundred falls by about two standard deviations.
        hit = g.random(n) < 0.01
        size = np.where(hit, -2.0 + 1.5 * g.standard_normal(n), 0.0)
        eps = (z + size - 0.01 * -2.0) / np.sqrt(1.0 + 0.01 * (4.0 + 2.25) - (0.01 * 2.0) ** 2)
    return eps, var, DRIFT + np.sqrt(var) * eps


def _panel(g, n, eps, var):
    """Columns of the response panel and their truth."""
    cols, truth = {}, {}

    def add(name, values, cls, how=None, lag=None, strength=None):
        cols[name] = values
        truth[name] = {"class": cls, "how": how, "lag": lag, "strength": strength}

    for lag in LAGS:
        past = np.concatenate([np.zeros(lag), eps[:n - lag]])
        for d in STRENGTHS:
            shock = d * past + np.sqrt(1 - d * d) * g.standard_normal(n)
            add(f"l{lag}_d{round(100 * d)}", _ar1(RHO, shock, g.standard_normal()), "responsive", "linear", lag, d)
    d = 0.6
    rest = np.sqrt(1 - d * d)
    big = eps * (np.abs(eps) > 1.5)
    for name, driver, how in (("sign", np.sign(eps), "sign"), ("size", _unit(np.abs(eps)), "size"),
                              ("big", big / big.std(), "threshold"),
                              ("volm", _unit(np.log(var)), "volatility")):
        add(name, _ar1(0.9, d * driver + rest * g.standard_normal(n), g.standard_normal()), "responsive", how, 0, d)
    # A slow average of past returns offered as a column, plus noise: a response spread over 60 bars.
    cs = np.concatenate([[0.0], np.cumsum(eps)])
    mean60 = (cs[1:] - cs[np.clip(np.arange(1, n + 1) - 60, 0, None)]) / np.sqrt(60.0)
    add("cum60", (mean60 + 0.5 * g.standard_normal(n)) / np.sqrt(1.25), "responsive", "cumulative", 0, None)
    # A 0/1 state that follows the same day's return shock: used as the condition of a rule, so
    # that the response reaches the rule through its eligibility mask only.
    gate = _ar1(0.9, d * eps + rest * g.standard_normal(n), g.standard_normal())
    add("gate", (gate > 0).astype(float), "responsive", "mask", 0, d)
    for name, rho in (("e50", 0.5), ("e90", 0.9), ("e98", 0.98), ("e995", 0.995)):
        add(name, _ar1(rho, g.standard_normal(n), g.standard_normal()), "exogenous")
    return cols, truth


def make(kind, seed, n=4000):
    """(Dataset, truth) of one world; deterministic in (VERSION, kind, seed, n)."""
    g = S3.rng(KINDS[kind], seed)
    eps, var, r = returns(kind, g, n)
    cols = {"close": 100.0 * np.exp(np.cumsum(r))}
    if kind in ("resp", "respa"):
        panel, truth = _panel(g, n, eps, var)
    else:
        panel = {"e90": _ar1(0.9, g.standard_normal(n), g.standard_normal()),
                 "e98": _ar1(0.98, g.standard_normal(n), g.standard_normal())}
        truth = {k: {"class": "exogenous", "how": None, "lag": None, "strength": None} for k in panel}
    cols.update(panel)
    cols = {k: np.asarray(v, dtype=np.float64) for k, v in cols.items()}
    meta = {k: {"availability_lag": 0, "pit": "synthetic", "role": "price" if k == "close" else "feature"}
            for k in cols}
    ds = Dataset(f"stat03-{kind}-{seed}", np.arange(n, dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"lab.stat03_worlds/{VERSION}"})
    return ds, {"kind": kind, "beta": 0.0, "effect": None, "sources": [], "returns_predictable": False,
                "columns": truth}
