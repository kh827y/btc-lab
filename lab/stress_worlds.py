"""Stress worlds for the inference size map (STAT-01). Synthetic data only.

`lab.worlds` is frozen in wave 1 and covers one configuration: exogenous, quickly standardised
features and regimes of about 100 bars. These worlds span what `lab.sizemap` has to map:
returns that are independent, volatility-clustered, autocorrelated or driven by a hidden drift
regime of a chosen mean length, and features that are exogenous at persistence 0.5 to 0.999,
respond to the same day's return, are functions of the price, or follow volatility.

Interface (PLAN-01 section 6.1, ICD-C): make(kind, seed, n, **params) -> (Dataset, truth).
Random streams are seeded with [101, stream, seed] and never share a stream with `lab.worlds`.
Nothing here says anything about real markets: the drift size, the regime lengths and the
feedback strength are stress assumptions, not estimates.
"""
import numpy as np
from scipy.signal import lfilter

from . import worlds
from .access import Dataset

NAMESPACE = 101
VERSION = 1
DAILY_VOL, DRIFT = worlds.DAILY_VOL, worlds.DRIFT
REGIME_DRIFT = 0.003                         # +-0.3% a day, as in probe B of PLAN-01
EXOGENOUS = {"x50": 0.5, "x90": 0.9, "x98": 0.98, "x995": 0.995, "x999": 0.999}
FEEDBACK = {"fb90": 0.9, "fb98": 0.98, "fb995": 0.995}
FEEDBACK_CORR = 0.8                          # correlation of feature shock and same-day return shock
VALUE_WINDOW = 365
# kind -> settings. Frozen order: a new kind takes the next stream number.
KINDS = {
    "indep": {"garch": False, "heavy": False},
    "garch": {},
    "ar": {"phi": 0.1},
    "drift100": {"regime": 100},
    "drift400": {"regime": 400},
    "drift700": {"regime": 700},
    "drift1400": {"regime": 1400},
    "dense": {"dense": True},
}
_STREAM = {k: i for i, k in enumerate(KINDS)}
NULLS = tuple(k for k in KINDS if k != "dense")


def _ar1(rho, shocks, start):
    """Stationary AR(1) with unit variance, started from its stationary law (no burn-in)."""
    c = np.sqrt(1.0 - rho * rho)
    return lfilter([c], [1.0, -rho], shocks, zi=[rho * start])[0]


def _garch(eps):
    var = np.full(len(eps), DAILY_VOL ** 2)
    a, b = 0.08, 0.90
    w = DAILY_VOL ** 2 * (1 - a - b)
    for t in range(1, len(eps)):
        var[t] = w + a * var[t - 1] * eps[t - 1] ** 2 + b * var[t - 1]
    return var


def _dense(seed, n, beta):
    """`lab.worlds` null_garch with a weak effect spread over f0..f4 (pooled-statistic power).

    Each of the five features shifts the return two bars later by beta/sqrt(5) daily standard
    deviations, so the combined signal has daily signal-to-noise `beta` and no single feature
    carries more than beta/sqrt(5).
    """
    ds, _ = worlds.make_world("null_garch", seed, n, 0.0)
    cols = {k: v.copy() for k, v in ds.columns.items()}
    g = sum(cols[f"f{i}"] for i in range(5)) / np.sqrt(5.0)
    extra = np.zeros(n)
    extra[2:] = beta * DAILY_VOL * g[:-2]
    cols["close"] = cols["close"] * np.exp(np.cumsum(extra))
    out = Dataset(f"stress-dense-{seed}", ds.t, cols, {**ds.meta, "source": f"lab.stress_worlds/{VERSION}"})
    return out, {"kind": "dense", "beta": float(beta), "effect": "dense" if beta else None,
                 "sources": [f"f{i}" for i in range(5)] if beta else [], "returns_predictable": bool(beta)}


def make(kind, seed, n=4000, beta=0.0, drift=REGIME_DRIFT):
    """Return (Dataset, truth). Deterministic in (VERSION, kind, seed, n, beta, drift).

    Columns: close; x50..x999 exogenous AR(1) features; fb90..fb995 features whose shocks are
    0.8-correlated with the same day's return shock; `vol`, tied to the conditional variance
    (missing in worlds without volatility clustering); `val`, the log ratio of the close to its
    trailing 365-bar mean, a price-derived column the spec does not reveal as such; `state`, an
    observable two-state chain unrelated to anything, for conditional rules.
    """
    cfg = KINDS[kind]
    if cfg.get("dense"):
        return _dense(seed, n, beta)
    rng = np.random.default_rng([NAMESPACE, _STREAM[kind], int(seed)])
    if cfg.get("heavy", True):
        eps = rng.standard_t(5, n) / np.sqrt(5.0 / 3.0)
    else:
        eps = rng.standard_normal(n)
    var = _garch(eps) if cfg.get("garch", True) else np.full(n, DAILY_VOL ** 2)
    r = DRIFT + np.sqrt(var) * eps
    regime = np.zeros(n)
    if cfg.get("regime"):
        regime = np.where(np.cumsum(rng.random(n) < 1.0 / cfg["regime"]) % 2 == 0, 1.0, -1.0)
        regime = regime * (1.0 if rng.random() < 0.5 else -1.0)
        r = r + drift * regime
    if cfg.get("phi"):
        r = lfilter([1.0], [1.0, -cfg["phi"]], r)
    close = 100.0 * np.exp(np.cumsum(r))
    cols = {"close": close}
    for name, rho in EXOGENOUS.items():
        cols[name] = _ar1(rho, rng.standard_normal(n), rng.standard_normal())
    for name, rho in FEEDBACK.items():
        shock = FEEDBACK_CORR * eps + np.sqrt(1 - FEEDBACK_CORR ** 2) * rng.standard_normal(n)
        cols[name] = _ar1(rho, shock, rng.standard_normal())
    noise = rng.standard_normal(n)
    if cfg.get("garch", True):
        lv = np.log(var)
        cols["vol"] = 0.7 * (lv - lv.mean()) / lv.std() + np.sqrt(1 - 0.49) * noise
    else:
        cols["vol"] = np.full(n, np.nan)
    val = np.full(n, np.nan)
    if n >= VALUE_WINDOW:
        cs = np.concatenate([[0.0], np.cumsum(close)])
        val[VALUE_WINDOW - 1:] = np.log(close[VALUE_WINDOW - 1:]) - np.log(
            (cs[VALUE_WINDOW:] - cs[:-VALUE_WINDOW]) / VALUE_WINDOW)
    cols["val"] = val
    cols["state"] = np.where(np.cumsum(rng.random(n) < 0.01) % 2 == 0, 1.0, -1.0)
    cols = {k: np.asarray(v, dtype=np.float64) for k, v in cols.items()}
    meta = {k: {"availability_lag": 0, "pit": "synthetic",
                "role": "price" if k == "close" else "feature"} for k in cols}
    ds = Dataset(f"stress-{kind}-{seed}", np.arange(n, dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"lab.stress_worlds/{VERSION}"})
    truth = {"kind": kind, "beta": 0.0, "effect": None, "sources": [],
             "returns_predictable": bool(cfg.get("regime") or cfg.get("phi")),
             "regime_length": cfg.get("regime"), "drift": float(drift) if cfg.get("regime") else 0.0}
    return ds, truth
