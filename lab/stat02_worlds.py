"""Null worlds for STAT-02: weak and delayed responses to returns. Synthetic data only.

`lab.stress_worlds` has features that are exogenous or respond strongly (0.8) to the same day's
return shock. A screen for responsive features is decided between those two: the cases that
matter for it are a response too weak to be detected, a response that arrives after the lags
the screen looks at, a response to the size of a return rather than its sign, and a slow average
of the price offered as a column. Returns are unpredictable in every world of this module, so
every rule on every column is a true null.

    make(kind, seed, n) -> (Dataset, truth)        (PLAN-01 ICD-C)

Random streams are seeded [121, stream, seed]. Nothing here is fitted to market data.
"""
import numpy as np
from scipy.signal import lfilter

from .access import Dataset

NAMESPACE = 121
VERSION = 1
DAILY_VOL, DRIFT = 0.03, 0.0005
WEAK = (0.05, 0.1, 0.2, 0.4)                 # correlation of the feature shock with the return shock
RHO = {"90": 0.9, "98": 0.98, "995": 0.995}
KINDS = {"weak": 10, "endo": 11}             # kind -> stream; a new kind takes the next number


def _ar1(rho, shocks, start):
    c = np.sqrt(1.0 - rho * rho)
    return lfilter([c], [1.0, -rho], shocks, zi=[rho * start])[0]


def _garch(eps, a=0.08, asym=0.0):
    """GARCH(1,1) variance; `asym` > 0 adds the GJR term: a negative shock raises the variance more."""
    var = np.full(len(eps), DAILY_VOL ** 2)
    b = 0.90
    w = DAILY_VOL ** 2 * (1 - a - b - asym / 2)
    for t in range(1, len(eps)):
        var[t] = w + (a + asym * (eps[t - 1] < 0)) * var[t - 1] * eps[t - 1] ** 2 + b * var[t - 1]
    return var


def make(kind, seed, n=4000):
    """weak: GARCH returns with Student-t(5) shocks; columns w{d}_{rho}, AR(1) features whose shock
          has correlation d/100 with the same day's return shock (d = 5, 10, 20, 40).
    endo: GJR-GARCH returns with skewed shocks (the conditional law is not symmetric); columns
          lag3 (responds to the return shock three bars earlier, correlation 0.6), lag10 (the
          same ten bars earlier, beyond the lags a screen inspects), cum (a slow average of past
          returns plus noise), absr (responds to the size of the return shock), ma200 (the
          200-bar mean of the log price) and x90 (exogenous)."""
    rng = np.random.default_rng([NAMESPACE, KINDS[kind], int(seed)])
    if kind == "weak":
        eps = rng.standard_t(5, n) / np.sqrt(5.0 / 3.0)
        r = DRIFT + np.sqrt(_garch(eps)) * eps
        cols = {"close": 100.0 * np.exp(np.cumsum(r))}
        for d in WEAK:
            for name, rho in RHO.items():
                shock = d * eps + np.sqrt(1 - d * d) * rng.standard_normal(n)
                cols[f"w{round(100 * d)}_{name}"] = _ar1(rho, shock, rng.standard_normal())
    else:
        # A two-part normal mixture with mean zero, unit variance and negative skew.
        low = rng.random(n) < 0.1
        eps = np.where(low, -1.5 + 1.6 * rng.standard_normal(n), 1.5 / 9 + 0.7 * rng.standard_normal(n))
        eps = (eps - 0.0) / np.sqrt(0.1 * (1.5 ** 2 + 1.6 ** 2) + 0.9 * ((1.5 / 9) ** 2 + 0.49))
        r = DRIFT + np.sqrt(_garch(eps, a=0.04, asym=0.08)) * eps
        lp = np.cumsum(r)
        cols = {"close": 100.0 * np.exp(lp)}
        for name, k in (("lag3", 3), ("lag10", 10)):
            past = np.concatenate([np.zeros(k), eps[:-k]])
            cols[name] = _ar1(0.98, 0.6 * past + 0.8 * rng.standard_normal(n), rng.standard_normal())
        keep = 1 - 1.0 / 100
        cum = lfilter([np.sqrt(1 - keep * keep)], [1.0, -keep], eps)
        cols["cum"] = (cum + 0.5 * rng.standard_normal(n)) / np.sqrt(1.25)
        size = (np.abs(eps) - np.abs(eps).mean()) / np.abs(eps).std()
        cols["absr"] = _ar1(0.9, 0.7 * size + np.sqrt(1 - 0.49) * rng.standard_normal(n), rng.standard_normal())
        ma = np.full(n, np.nan)
        if n >= 200:
            cs = np.concatenate([[0.0], np.cumsum(lp)])
            ma[199:] = (cs[200:] - cs[:-200]) / 200
        cols["ma200"] = ma
        cols["x90"] = _ar1(0.9, rng.standard_normal(n), rng.standard_normal())
    cols = {k: np.asarray(v, dtype=np.float64) for k, v in cols.items()}
    meta = {k: {"availability_lag": 0, "pit": "synthetic", "role": "price" if k == "close" else "feature"}
            for k in cols}
    ds = Dataset(f"stat02-{kind}-{seed}", np.arange(n, dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"lab.stat02_worlds/{VERSION}"})
    return ds, {"kind": kind, "beta": 0.0, "effect": None, "sources": [], "returns_predictable": False}
