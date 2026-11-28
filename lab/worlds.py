"""Synthetic research environments with known truth.

Each world is a daily "price" with volatility clustering and heavy tails, six exogenous
features of varying persistence (one tied to volatility) and an observable two-state regime.
A planted effect, if any, shifts the conditional mean of returns by a signal with unit
variance, so `beta` is the daily signal-to-noise ratio in every world and beta**2 is the
daily R-squared. Worlds establish how a research method behaves when the truth is known; they
say nothing about whether real markets contain such effects (docs/lab/BENCHMARK.md).
"""
import hashlib
import hmac

import numpy as np
from scipy.signal import lfilter

from .access import Dataset

VERSION = 1
N_FEATURES = 6
RHO = (0.8, 0.9, 0.9, 0.98, 0.9, 0.5)      # f5 is replaced by a volatility-linked series
DAILY_VOL = 0.03
DRIFT = 0.0005
P_TAIL = 0.2118554                          # P(N(0,1) > 0.8)
# Random stream of each kind. Frozen: a new kind takes the next free number, so adding one
# never changes the worlds of the others.
_STREAM = {k: i for i, k in enumerate((
    "break", "delayed", "interaction", "leak_declared", "leak_undeclared", "linear", "missing",
    "null_ar", "null_feedback", "null_garch", "null_iid", "null_persistent", "regime",
    "threshold", "ushape", "null_drift"))}

# kind -> settings. `sources` and `abs` describe which searched signals are truly predictive.
KINDS = {
    "null_iid": {"garch": False, "heavy": False},
    "null_garch": {},
    "null_ar": {"phi": 0.1},
    "null_persistent": {"rho": (0.995, 0.995, 0.995, 0.995, 0.995, 0.995)},
    # Features that respond to returns (as valuation, drawdown, funding or flow measures do):
    # feature shocks are correlated with the same day's return shock. Returns stay unpredictable.
    "null_feedback": {"feedback": (0.8, -0.8, 0.8, 0.8, -0.8, 0.0)},
    # Expected return follows the regime: +0.35% a day in one state, -0.25% in the other, mean
    # regime length 100 bars. No feature is related to the regime or to returns, so every
    # searched configuration is false, but returns are predictable, which the lab's inference
    # assumes away.
    "null_drift": {"drift": 0.003},
    "linear": {"effect": "linear", "sources": ["f2"]},
    "threshold": {"effect": "threshold", "sources": ["f1"]},
    "ushape": {"effect": "ushape", "sources": ["f0"]},
    "interaction": {"effect": "interaction", "sources": ["f2", "f4"]},
    "regime": {"effect": "regime", "sources": ["f2"]},
    "delayed": {"effect": "delayed", "sources": ["f2"]},
    "break": {"effect": "break", "sources": ["f2"]},
    "missing": {"effect": "linear", "sources": ["f2"], "missing": 0.10},
    "leak_declared": {"leak": 9},
    "leak_undeclared": {"leak": 0},
}


def _signal(effect, f, regime, n, break_at):
    """Unit-variance driver g[s] of the return at bar s+2, the first bar a decision at s holds."""
    if effect == "linear" or effect == "break":
        g = f[2].copy()
        if effect == "break":
            g[break_at:] = 0.0
    elif effect == "threshold":
        g = ((f[1] > 0.8) - P_TAIL) / np.sqrt(P_TAIL * (1 - P_TAIL))
    elif effect == "ushape":
        g = (f[0] ** 2 - 1.0) / np.sqrt(2.0)
    elif effect == "interaction":
        g = np.sign(f[2]) * np.sign(f[4])
    elif effect == "regime":
        g = f[2] * (regime > 0) * np.sqrt(2.0)
    elif effect == "delayed":
        g = np.concatenate([np.zeros(10), f[2][:-10]])
    else:
        raise ValueError(effect)
    return g


def make_world(kind, seed, n=3200, beta=0.0, break_at=None):
    """Return (Dataset, truth). Deterministic in (VERSION, kind, seed, n, beta, break_at)."""
    cfg = KINDS[kind]
    rng = np.random.default_rng([VERSION, _STREAM[kind], int(seed)])
    flips = rng.random(n) < 0.01
    regime = np.where(np.cumsum(flips) % 2 == 0, 1.0, -1.0)
    rho = np.array(cfg.get("rho", RHO))
    shocks = [rng.standard_normal(n + 500) for _ in rho]
    if cfg.get("heavy", True):
        eps = rng.standard_t(5, n) / np.sqrt(5.0 / 3.0)
    else:
        eps = rng.standard_normal(n)
    for i, k in enumerate(cfg.get("feedback", ())):
        shocks[i][500:] = k * eps + np.sqrt(1 - k * k) * shocks[i][500:]
    f = [lfilter([np.sqrt(1 - r * r)], [1.0, -r], u)[500:] for r, u in zip(rho, shocks)]
    var = np.full(n, DAILY_VOL ** 2)
    if cfg.get("garch", True):
        a, b = 0.08, 0.90
        w = DAILY_VOL ** 2 * (1 - a - b)
        for t in range(1, n):
            var[t] = w + a * var[t - 1] * eps[t - 1] ** 2 + b * var[t - 1]
        lv = np.log(var)
        f[5] = 0.7 * (lv - lv.mean()) / lv.std() + np.sqrt(1 - 0.49) * rng.standard_normal(n)
    noise = np.sqrt(var) * eps
    mean = np.zeros(n)
    effect = cfg.get("effect")
    break_at = n // 2 if break_at is None else break_at
    if effect and beta:
        g = _signal(effect, f, regime, n, break_at)
        mean[2:] = beta * DAILY_VOL * g[:-2]
    r = DRIFT + mean + noise
    if cfg.get("drift"):
        r = r + cfg["drift"] * regime
    if cfg.get("phi"):
        r = lfilter([1.0], [1.0, -cfg["phi"]], r)
    cols = {"close": 100.0 * np.exp(np.cumsum(r)), "regime": regime}
    cols.update({f"f{i}": np.asarray(f[i], dtype=float) for i in range(N_FEATURES)})
    meta = {k: {"availability_lag": 0, "pit": "synthetic",
                "role": "price" if k == "close" else "feature"} for k in cols}
    if "leak" in cfg:
        # A column that contains the next week's return. Declared honestly (lag 9) the engine
        # delays it and it is harmless; declared as lag 0 it is a planted availability error.
        future = np.concatenate([np.convolve(r, np.ones(7), "valid")[2:], np.full(8, np.nan)])
        cols["leak"] = future + 0.02 * rng.standard_normal(n)
        meta["leak"] = {"availability_lag": cfg["leak"], "pit": "synthetic", "role": "feature"}
    if cfg.get("missing"):
        for i in range(N_FEATURES):        # block gaps plus a few defective spikes
            for start in rng.integers(0, n - 30, int(cfg["missing"] * n / 20)):
                cols[f"f{i}"][start:start + 20] = np.nan
            cols[f"f{i}"][rng.integers(0, n, 5)] *= 50.0
    ds = Dataset(f"world-{kind}-{seed}", np.arange(n, dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"lab.worlds/{VERSION}"})
    truth = {"kind": kind, "beta": float(beta) if effect else 0.0, "effect": effect,
             "sources": cfg.get("sources", []) if beta else [],
             "break_at": break_at if effect == "break" else None}
    return ds, truth


def seeds(suite, count, key=None):
    """Development seeds are public. Protected seeds need a secret the optimiser never holds."""
    if suite == "dev":
        return list(range(1000, 1000 + count))
    if suite != "protected" or not key:
        raise PermissionError("the protected suite needs the owner's benchmark key")
    return [int.from_bytes(hmac.new(key, f"btc-lab-world-{i}".encode(), hashlib.sha256).digest()[:6],
                           "big") for i in range(count)]
