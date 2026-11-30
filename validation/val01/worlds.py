"""VAL-01 synthetic worlds with known truth. Synthetic data only.

Interface ICD-C of the master plan: make(kind, seed, n, **params) -> (Dataset, truth), where
truth holds at least kind, beta, effect and sources. Random streams are seeded with
[102, stream, seed, component]: namespace 102 belongs to VAL-01, and every component (shocks,
volatility, drift, features, ...) has its own child stream, so changing one parameter never
changes the draws of another component.

Every null world here is one of two kinds, recorded in truth["null"]:

* N1: returns are a martingale difference around a constant mean. Nothing in the past predicts
  them, whatever the feature (price-derived features included).
* N2: the expected return or the volatility has a latent or deterministic component that is
  independent of every feature column. Rules on those features have a population timing
  covariance of exactly zero (signs and phases are randomised), but returns are predictable
  from their own past, so rules computed from the price are NOT null in an N2 world.

The only import from `lab` is the frozen dataset container (ICD-A).
"""
import numpy as np
from scipy import stats
from scipy.signal import lfilter

from lab.access import Dataset

NAMESPACE = 102
VERSION = 1
DAILY_VOL = 0.03
DRIFT = 0.0005
N_FEATURES = 6
RHO = (0.8, 0.9, 0.9, 0.98, 0.9, 0.5)

# Seed ranges. A parameter is chosen on tuning seeds and its error rate is reported on
# reporting seeds; the two never overlap. Fixed inputs for the agreement check have their own.
TUNING_SEED0 = 0
REPORT_SEED0 = 1_000_000
FIXED_SEED0 = 9_000_000

# Frozen: a new kind takes the next free number.
_STREAM = {"mds": 0, "drift_regime": 1, "drift_shift": 2, "calendar": 3, "planted": 4,
           "vol_state": 5}

DEFAULTS = {
    "innov": "t", "df": 5.0,              # "gauss" | "t" | "jump"
    "jump_prob": 0.01, "jump_size": 6.0, "jump_sign": -1.0,
    "vol": "garch",                       # "const" | "garch" | "regime" | "lm" | "break"
    "garch_a": 0.08, "garch_b": 0.90, "gjr": 0.0,
    "vol_len": 400, "vol_lo": 0.015, "vol_hi": 0.045, "vol_break": 1.8, "lm_sd": 0.45,
    "dow_vol": None,                      # seven multipliers of volatility by row % 7
    "drift": DRIFT,
    "drift_regime": 0.0, "regime_len": 400,   # latent +-amplitude Markov regime in the mean
    "drift_break": 0.0,                   # one shift of the mean at a random date, random sign
    "drift_trend": 0.0,                   # linear change of the mean over the sample, random sign
    "dow_mean": None,                     # seven offsets of the mean by row % 7
    "rho": RHO, "feedback": None, "trend": 0.0, "cycle": 0.0, "cycle_len": 1460,
    "common": 0.0,                        # squared loading of all features on one shared factor
    "vol_link": False,                    # f5 tracks log volatility, as in lab.worlds
    "missing": 0.0, "missing_block": 20,
    "beta": 0.0,                          # planted linear effect of f2 on the return two bars on
}
KINDS = {
    "mds": {},
    "drift_regime": {"drift_regime": 0.003, "regime_len": 700, "rho": 0.999},
    "drift_shift": {"drift_break": 0.002, "trend": 3.0},
    "calendar": {"dow_mean": (0.004, 0.002, 0.0, -0.001, -0.001, -0.002, -0.002),
                 "dow_vol": (1.2, 1.1, 1.0, 1.0, 1.0, 0.7, 0.7)},
    "planted": {"beta": 0.06},
    "vol_state": {"vol": "regime", "rho": 0.995},
}


def _rng(kind, seed, component):
    return np.random.default_rng([NAMESPACE, _STREAM[kind], int(seed), int(component)])


def _markov_sign(rng, n, mean_len):
    """A +-1 path that flips with probability 1/mean_len per bar and starts on a random side."""
    path = np.where(np.cumsum(rng.random(n) < 1.0 / mean_len) % 2 == 0, 1.0, -1.0)
    return path * (1.0 if rng.random() < 0.5 else -1.0)


def _ar1(rng, n, rho, shock=None, mix=0.0):
    """Unit-variance AR(1) started from its stationary law. `shock` is a unit-variance series
    whose share `mix` (a correlation) enters the innovations."""
    u = rng.standard_normal(n)
    if shock is not None and mix:
        u = mix * shock + np.sqrt(1.0 - mix * mix) * u
    x0 = rng.standard_normal()
    if rho >= 1.0:                                    # random walk, scaled to the sample
        return (x0 + np.cumsum(u)) / np.sqrt(n)
    return lfilter([np.sqrt(1.0 - rho * rho)], [1.0, -rho], u, zi=[rho * x0])[0]


def _innovations(cfg, rng, n):
    if cfg["innov"] == "gauss":
        return rng.standard_normal(n)
    if cfg["innov"] == "t":
        df = float(cfg["df"])
        e = rng.standard_t(df, n)
        if df > 2.0:
            return e / np.sqrt(df / (df - 2.0))
        # No variance: scale so the interquartile range equals that of a standard normal.
        return e * stats.norm.ppf(0.75) / stats.t.ppf(0.75, df)
    if cfg["innov"] == "jump":                        # rare one-sided jumps, mean 0, variance 1
        lam, a = cfg["jump_prob"], cfg["jump_size"] * cfg["jump_sign"]
        hit = (rng.random(n) < lam).astype(float)
        return (rng.standard_normal(n) + a * (hit - lam)) / np.sqrt(1.0 + a * a * lam * (1 - lam))
    raise ValueError(cfg["innov"])


def _volatility(cfg, rng, n, eps):
    kind = cfg["vol"]
    if kind == "const":
        sig = np.full(n, DAILY_VOL)
    elif kind == "garch":
        a, b, g = cfg["garch_a"], cfg["garch_b"], cfg["gjr"]
        var = np.full(n, DAILY_VOL ** 2)
        w = DAILY_VOL ** 2 * (1.0 - a - 0.5 * g - b)
        e2, neg = eps * eps, (eps < 0).astype(float)
        for t in range(1, n):
            var[t] = w + (a + g * neg[t - 1]) * var[t - 1] * e2[t - 1] + b * var[t - 1]
        sig = np.sqrt(var)
    elif kind == "regime":                            # two volatility states, latent
        state = _markov_sign(rng, n, cfg["vol_len"])
        sig = np.where(state > 0, cfg["vol_hi"], cfg["vol_lo"])
    elif kind == "lm":                                # log-variance with three time scales
        lv = sum(_ar1(rng, n, 0.5 ** (1.0 / hl)) for hl in (10.0, 100.0, 1000.0))
        lv = cfg["lm_sd"] * lv
        sig = DAILY_VOL * np.exp(0.5 * lv - 0.75 * cfg["lm_sd"] ** 2)
    elif kind == "break":                             # one permanent change at a random date
        cut = int(n * (0.3 + 0.4 * rng.random()))
        f = cfg["vol_break"] if rng.random() < 0.5 else 1.0 / cfg["vol_break"]
        sig = np.where(np.arange(n) < cut, DAILY_VOL * np.sqrt(f), DAILY_VOL / np.sqrt(f))
    else:
        raise ValueError(kind)
    if cfg["dow_vol"] is not None:
        sig = sig * np.asarray(cfg["dow_vol"], dtype=float)[np.arange(n) % 7]
    return sig


def _mean(cfg, rng, n):
    mu = np.full(n, float(cfg["drift"]))
    if cfg["drift_regime"]:
        mu = mu + cfg["drift_regime"] * _markov_sign(rng, n, cfg["regime_len"])
    sign = 1.0 if rng.random() < 0.5 else -1.0
    cut = int(n * (0.3 + 0.4 * rng.random()))
    if cfg["drift_break"]:
        mu = mu + sign * cfg["drift_break"] * np.where(np.arange(n) < cut, 1.0, -1.0)
    if cfg["drift_trend"]:
        mu = mu + sign * cfg["drift_trend"] * (1.0 - 2.0 * np.arange(n) / max(1, n - 1))
    if cfg["dow_mean"] is not None:
        mu = mu + np.asarray(cfg["dow_mean"], dtype=float)[np.arange(n) % 7]
    return mu


def make(kind, seed, n, **params):
    """Return (Dataset, truth). Deterministic in (VERSION, kind, seed, n, params)."""
    unknown = set(params) - set(DEFAULTS)
    if unknown:
        raise ValueError(f"unknown world parameters {sorted(unknown)}")
    cfg = {**DEFAULTS, **KINDS[kind], **params}
    n = int(n)
    eps = _innovations(cfg, _rng(kind, seed, 0), n)
    sig = _volatility(cfg, _rng(kind, seed, 1), n, eps)
    mu = _mean(cfg, _rng(kind, seed, 2), n)

    frng = _rng(kind, seed, 3)
    rho = cfg["rho"] if isinstance(cfg["rho"], (tuple, list)) else (cfg["rho"],) * N_FEATURES
    feedback = cfg["feedback"] or (0.0,) * N_FEATURES
    shock = eps / eps.std() if np.isfinite(eps.std()) and eps.std() > 0 else eps
    f = [_ar1(frng, n, float(r), shock, float(k)) for r, k in zip(rho, feedback)]
    if cfg["common"]:
        g = _ar1(_rng(kind, seed, 5), n, float(rho[0]))
        f = [np.sqrt(cfg["common"]) * g + np.sqrt(1.0 - cfg["common"]) * fi for fi in f]
    x = np.arange(n) / max(1, n - 1)
    for i in range(N_FEATURES):                       # independent of returns by construction
        s = 1.0 if frng.random() < 0.5 else -1.0
        phase = frng.random()
        if cfg["trend"]:
            f[i] = f[i] + s * cfg["trend"] * np.sqrt(12.0) * (x - 0.5)
        if cfg["cycle"]:
            saw = (np.arange(n) / cfg["cycle_len"] + phase) % 1.0
            f[i] = f[i] + cfg["cycle"] * np.sqrt(12.0) * (saw - 0.5)
    if cfg["vol_link"]:
        lv = np.log(sig)
        sd = lv.std()
        z = (lv - lv.mean()) / sd if sd > 0 else np.zeros(n)
        f[5] = 0.7 * z + np.sqrt(1.0 - 0.49) * frng.standard_normal(n)

    r = mu + sig * eps
    if cfg["beta"]:
        r[2:] = r[2:] + cfg["beta"] * DAILY_VOL * f[2][:-2]
    xrng = _rng(kind, seed, 4)
    regime = np.where(np.cumsum(xrng.random(n) < 0.01) % 2 == 0, 1.0, -1.0)   # unrelated to all
    cols = {"close": 100.0 * np.exp(np.cumsum(r)), "regime": regime}
    cols.update({f"f{i}": np.asarray(f[i], dtype=float) for i in range(N_FEATURES)})
    if cfg["missing"]:
        block = int(cfg["missing_block"])
        for i in range(N_FEATURES):
            for start in xrng.integers(0, max(1, n - block), int(cfg["missing"] * n / block)):
                cols[f"f{i}"][start:start + block] = np.nan
    meta = {k: {"availability_lag": 0, "pit": "synthetic",
                "role": "price" if k == "close" else "feature"} for k in cols}
    ds = Dataset(f"val01-{kind}-{seed}", np.arange(n, dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"validation.val01.worlds/{VERSION}"})
    predictable = bool(cfg["drift_regime"] or cfg["drift_break"] or cfg["drift_trend"]
                       or cfg["dow_mean"] is not None)
    truth = {"kind": kind, "beta": float(cfg["beta"]),
             "effect": "linear" if cfg["beta"] else None,
             "sources": ["f2"] if cfg["beta"] else [],
             "null": None if cfg["beta"] else ("N2" if predictable else "N1"),
             "params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in cfg.items()}}
    return ds, truth


def head(ds, rows):
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)
