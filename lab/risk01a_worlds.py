"""RISK-01A synthetic worlds: volatility processes with known truth, and features of known content.

Interface (assignment): ``make(kind, seed, n, **params) -> (Dataset, truth)``.

Every random number comes from ``numpy.random.default_rng([128, stream, seed])``. Seeds
0-999 999 are tests and development, 1 000 000-49 999 999 tuning, 50 000 000 and above
reporting; the exact ranges used are declared in docs/lab/results/risk01a/declaration.json.

Null worlds (``truth["null"]`` is True): returns have no predictable mean and every feature
column is drawn from a stream of its own, independent of the price, so no feature carries
information about future risk. Alternative worlds: ``signal`` (a feature leads log variance)
and ``volstate`` (the two-state world of CONF-01A's risk experiment, same definition and
building blocks, this task's random streams).

Synthetic only. Nothing here is a statement about a market.
"""
import numpy as np
from scipy.signal import lfilter

from . import features as lab_features
from .access import Dataset
from .conf01a_worlds import _unit_shocks, markov_sign
from .worlds import DAILY_VOL, DRIFT

NAMESPACE = 128
VERSION = 1
SEEDS = {"test": (0, 1_000_000), "tune": (1_000_000, 50_000_000), "report": (50_000_000, 2 ** 31)}
_STREAM = {"shocks": 0, "vol": 1, "features": 2, "signal": 3, "table": 4}
BURN = 500                       # discarded bars before the first returned bar

DEFAULTS = {
    "vol": "const", "shock": "t5", "drift": DRIFT,
    "garch_a": 0.08, "garch_b": 0.90, "gjr": 0.0,          # as validation.val01.worlds
    "regime_len": 300, "vol_lo": 0.015, "vol_hi": 0.045,   # latent two-state volatility
    "break_max": 2, "break_factor": 3.0,                   # 1..break_max permanent changes
    "decline": 3.0,                                        # volatility falls by this factor over the sample
    "kappa": 0.0, "sig_rho": 0.95, "base_rho": 0.98, "base_sd": 0.5,   # `signal`
    "ratio": 1.5, "state_len": 60, "accuracy": 1.0,        # `volstate`, as lab.conf01a_worlds.volstate
}
KINDS = {
    "const": {"vol": "const", "shock": "gauss"},
    "garch_t": {"vol": "garch"},
    "regime": {"vol": "regime"},
    "breaks": {"vol": "breaks"},
    "leverage": {"vol": "garch", "garch_a": 0.03, "gjr": 0.10},
    "decline": {"vol": "decline"},
    "signal": {"vol": "signal", "kappa": 0.4},
    "volstate": {"vol": "volstate", "drift": 0.0},
}
NULL_KINDS = ("const", "garch_t", "regime", "breaks", "leverage", "decline")
ALT_KINDS = ("signal", "volstate")
NULL_FEATURES = ("x_ar98", "x_ar999", "x_trend", "x_ar999_z90", "x_trend_z90")
STATIONARY_FEATURES = ("x_ar98", "x_ar999_z90", "x_trend_z90")     # stationary, or standardised causally
Z_WINDOW = 90
ALT_FEATURE = {"signal": "x_sig", "volstate": "x_state"}


def suite_of(seed):
    seed = int(seed)
    for name, (lo, hi) in SEEDS.items():
        if lo <= seed < hi:
            return name
    raise ValueError(f"seed {seed} is in no declared block")


def rng(stream, seed):
    """Generator of one named stream and seed."""
    suite_of(seed)
    return np.random.default_rng([NAMESPACE, _STREAM[stream], int(seed)])


def ar1(g, n, rho):
    """Stationary Gaussian AR(1) with unit variance."""
    e = g.standard_normal(n) * np.sqrt(1.0 - rho * rho)
    e[0] = g.standard_normal()
    return lfilter([1.0], [1.0, -rho], e)


def garch_unit(eps, a, b, gjr=0.0):
    """Conditional variance of a (GJR-)GARCH(1,1) with unit unconditional variance."""
    w = 1.0 - a - 0.5 * gjr - b
    if w <= 0:
        raise ValueError("GARCH parameters are not covariance stationary")
    e = eps.tolist()
    var = [1.0] * len(e)
    v = 1.0
    for t in range(1, len(e)):
        x = e[t - 1]
        v = w + (a + (gjr if x < 0 else 0.0)) * v * x * x + b * v
        var[t] = v
    return np.asarray(var)


def null_features(seed, n):
    """Price-independent features: stationary persistent, near unit root, trending, and the last
    two after the lab's causal trailing z-score (lab.features, window Z_WINDOW).

    Each is symmetric about zero over the ensemble (the trend has a random sign), which is what
    makes the two-sided perturbation of lab.risk01a an exact null of equal accuracy.
    """
    g = rng("features", seed)
    pre = Z_WINDOW - 1                                # earlier bars, so that the z-score has no gap
    out = {"x_ar98": ar1(g, n, 0.98)}
    slow = ar1(g, n + pre, 0.999)
    sign = 1.0 if g.random() < 0.5 else -1.0
    trend = ar1(g, n + pre, 0.9) + sign * np.sqrt(12.0) * ((np.arange(n + pre) - pre) / max(1, n - 1) - 0.5)
    z = {"op": "zscore", "w": Z_WINDOW}
    out.update({"x_ar999": slow[pre:], "x_trend": trend[pre:],
                "x_ar999_z90": lab_features.apply(slow, z)[pre:], "x_trend_z90": lab_features.apply(trend, z)[pre:]})
    return out


def path(kind, seed, n, **params):
    """One world as arrays: log returns `r`, their conditional standard deviation `sigma`,
    feature columns, and the resolved configuration. Deterministic in (VERSION, kind, seed, n, params)."""
    if kind not in KINDS:
        raise ValueError(f"unknown world kind {kind}")
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown world parameters {sorted(unknown)}")
    cfg = {**DEFAULTS, **KINDS[kind], **params}
    n = int(n)
    m = n + BURN
    eps = _unit_shocks(rng("shocks", seed), cfg["shock"], m)
    g = rng("vol", seed)
    feats, extra = {}, {}
    vol = cfg["vol"]
    if vol == "const":
        sig = np.full(m, DAILY_VOL)
    elif vol == "garch":
        sig = DAILY_VOL * np.sqrt(garch_unit(eps, cfg["garch_a"], cfg["garch_b"], cfg["gjr"]))
    elif vol == "regime":
        state = markov_sign(g, m, cfg["regime_len"])
        sig = np.where(state > 0, cfg["vol_hi"], cfg["vol_lo"])
        extra["state"] = state[BURN:]
    elif vol == "breaks":
        count = 1 + int(g.integers(0, int(cfg["break_max"])))
        cuts = np.sort(BURN + (n * (0.1 + 0.8 * g.random(count))).astype(int))
        steps = np.where(g.random(count) < 0.5, 1.0, -1.0) * np.log(cfg["break_factor"])
        lv = np.zeros(m)
        for c, s in zip(cuts, steps):
            lv[c:] += s
        lv -= lv[BURN:].mean()                      # geometric mean of the returned path = DAILY_VOL
        sig = DAILY_VOL * np.exp(lv)
        extra["breaks"] = [int(c - BURN) for c in cuts]
    elif vol == "decline":
        x = (np.arange(m) - BURN) / max(1, n - 1)
        sig = (DAILY_VOL * cfg["decline"] ** (0.5 - x)
               * np.sqrt(garch_unit(eps, cfg["garch_a"], cfg["garch_b"])))
    elif vol == "signal":
        base = cfg["base_sd"] * ar1(g, m, cfg["base_rho"])
        x = ar1(rng("signal", seed), m, cfg["sig_rho"])
        lead = np.concatenate([[0.0], x[:-1]])      # x[t] moves the variance of bar t + 1
        lv = base + cfg["kappa"] * lead - 0.5 * (cfg["base_sd"] ** 2 + cfg["kappa"] ** 2)
        sig = DAILY_VOL * np.exp(0.5 * lv)
        feats["x_sig"] = x[BURN:]
    elif vol == "volstate":
        state = markov_sign(g, m, cfg["state_len"])
        wrong = rng("signal", seed).random(m) >= cfg["accuracy"]
        sig = DAILY_VOL * cfg["ratio"] ** (0.5 * state)
        feats["x_state"] = np.where(wrong, -state, state)[BURN:]
        extra["state"] = state[BURN:]
    else:
        raise ValueError(vol)
    r = (cfg["drift"] + sig * eps)[BURN:]
    if kind in NULL_KINDS:
        feats.update(null_features(seed, n))
    return {"kind": kind, "seed": int(seed), "r": r, "sigma": sig[BURN:], "features": feats,
            "cfg": cfg, "extra": extra}


def make(kind, seed, n, **params):
    """Return (Dataset, truth): column `close` and one column per feature."""
    p = path(kind, seed, n, **params)
    cols = {"close": 100.0 * np.exp(np.cumsum(p["r"]))}
    cols.update(p["features"])
    cols = {k: np.asarray(v, dtype=np.float64) for k, v in cols.items()}
    meta = {k: {"availability_lag": 0, "pit": "synthetic", "role": "price" if k == "close" else "feature"}
            for k in cols}
    ds = Dataset(f"risk01a-{kind}-{int(seed)}", np.arange(int(n), dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"lab.risk01a_worlds/{VERSION}"})
    informative = bool(kind in ALT_KINDS and (p["cfg"]["kappa"] if kind == "signal"
                                              else p["cfg"]["ratio"] != 1.0 and p["cfg"]["accuracy"] != 0.5))
    truth = {"kind": kind, "null": not informative,
             "sources": [ALT_FEATURE[kind]] if informative else [],
             "returns_predictable": False,
             "sigma": np.asarray(p["sigma"], dtype=np.float64),
             "params": dict(p["cfg"]), **p["extra"]}
    return ds, truth
