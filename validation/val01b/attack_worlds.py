"""VAL-01B attack worlds with known truth (ICD-C). Synthetic data only; nothing is fitted to a market.

    make(kind, seed, n, **params) -> (Dataset, truth)

One generator builds every world of part B. `kind` chooses the law of the returns; the columns are
the same in every kind and each is one attack surface of the candidate's classifier and admission:

    x0..x5   exogenous by construction: level + a_slow * slow state + scheduled dip + periodic cycle
             + fast AR(1) noise. With a_slow = weekend = season = 0 they are plain fast features.
             The dip (`weekend`) lowers x on every row of a period after its first `on_days` rows:
             a column that is quiet at weekends, or that only speaks on a weekly or monthly release
             day, and whose level on the other days follows the slow state.
    late     AR(1) whose shocks load on the return `late_lag` bars earlier (response beyond 5 bars)
    momlag   the price change over `mom_window` bars, known `late_lag` bars late (a function of the path)
    absr, signr, thr   AR(1) whose shocks load on |return|, on its sign, on a crash indicator
    rvol     log of the trailing realised volatility (a volatility-mediated function of the path)
    regpx    +-1: the price above or below its own trailing mean, known `late_lag` bars late
    comp     product of an exogenous positive series and the price relative to its trailing mean
    gated    an exogenous feature that is missing for a while after a large move
    rare     an exogenous column that is +1 except in rare short episodes (-1)

Null kinds: "n1" (returns are a martingale difference around a constant mean: every rule is null),
"regime" and "shift" (the expected return has a latent component that is independent of every
exogenous column: rules on x0..x5, gated and rare are null, rules on a function of the returns
are NOT). "planted" adds a linear effect of the fast part of x0 on the return two bars later.

The return laws are VAL-01's (`validation/val01/worlds.py`, imported): innovations, volatility and
mean take the same parameters. Random streams: [126, 100 + number of the kind, seed, component].
"""
import math

import numpy as np
from scipy.signal import lfilter

from . import NAMESPACE

import worlds as W1  # noqa: E402  (validation/val01: return laws only, nothing is modified)
from lab.access import Dataset  # noqa: E402

VERSION = 1
N_X = 6
_KIND = {"n1": 0, "regime": 1, "shift": 2, "planted": 3}        # frozen: a new kind takes the next number
KINDS = {"n1": {}, "regime": {"drift_regime": 0.003, "regime_len": 700},
         "shift": {"drift_break": 0.002}, "planted": {"beta": 0.06}}
RETURN_PARAMS = ("innov", "df", "jump_prob", "jump_size", "jump_sign", "vol", "garch_a", "garch_b", "gjr",
                 "vol_len", "vol_lo", "vol_hi", "vol_break", "lm_sd", "dow_vol", "drift", "drift_regime",
                 "regime_len", "drift_break", "drift_trend", "dow_mean")
DEFAULTS = {
    "level": 0.0, "rho_fast": 0.3,
    "a_slow": 0.0, "slow": "markov", "slow_len": 500, "slow_rho": 0.999,     # slow state of every x
    "weekend": 0.0, "period": 7, "on_days": 5,   # dip of x on every row of a period after its first `on_days`
                                           # (7 and 5: off two days in seven; 30 and 1: a monthly release day)
    "season": 0.0, "season_len": 91,       # amplitude and period of a cycle with a random phase
    "late_lag": 6, "late_mix": 0.9, "late_rho": 0.9, "mom_window": 30,
    "nl_lag": 0, "nl_mix": 0.9, "nl_rho": 0.9, "thr_c": 1.5, "rv_window": 30,
    "reg_window": 200, "comp_sd": 0.5, "comp_window": 200,
    "gate_c": 2.0, "gate_len": 10, "gate_lag": 0, "gate_mode": "abs",
    "rare_p": 0.004, "rare_len": 5,
    "price_gaps": 0, "late_start": 0.0, "beta": 0.0,
}


def _rng(kind, seed, component):
    return np.random.default_rng([NAMESPACE, 100 + _KIND[kind], int(seed), int(component)])


def _slow(rng, n, kind, length, rho):
    """A unit-scale slow state, independent of everything else, with a random sign or phase."""
    t = np.arange(n)
    sign = 1.0 if rng.random() < 0.5 else -1.0
    if kind == "markov":
        return W1._markov_sign(rng, n, length)
    if kind == "ar":
        return W1._ar1(rng, n, rho)
    if kind == "trend":
        return sign * math.sqrt(12.0) * (t / max(1, n - 1) - 0.5)
    if kind == "step":
        return sign * np.where(t < int(n * (0.3 + 0.4 * rng.random())), 1.0, -1.0)
    raise ValueError(kind)


def _lagged(x, lag):
    """x known `lag` bars late; the first rows repeat the first value (nothing later is used)."""
    return x if lag <= 0 else np.concatenate([np.full(lag, x[0]), x[:-lag]])


def _trailing_mean(x, window):
    """Mean of the last `window` values up to and including each row (shorter at the start)."""
    c = np.concatenate([[0.0], np.cumsum(x)])
    i = np.arange(1, len(x) + 1)
    lo = np.maximum(i - window, 0)
    return (c[i] - c[lo]) / (i - lo)


def _loaded(rng, n, rho, load, mix):
    """AR(1) with unit-variance shocks that load `mix` on the series `load` (mean 0, variance 1)."""
    u = mix * load + math.sqrt(max(0.0, 1.0 - mix * mix)) * rng.standard_normal(n)
    return lfilter([math.sqrt(1.0 - rho * rho)], [1.0, -rho], u)


def make(kind, seed, n, **params):
    """Return (Dataset, truth). Deterministic in (VERSION, kind, seed, n, params)."""
    unknown = set(params) - set(DEFAULTS) - set(RETURN_PARAMS)
    if unknown:
        raise ValueError(f"unknown world parameters {sorted(unknown)}")
    n = int(n)
    cfg = {**W1.DEFAULTS, **{k: v for k, v in KINDS[kind].items() if k in RETURN_PARAMS},
           **{k: v for k, v in params.items() if k in RETURN_PARAMS}}
    p = {**DEFAULTS, **{k: v for k, v in KINDS[kind].items() if k in DEFAULTS},
         **{k: v for k, v in params.items() if k in DEFAULTS}}
    eps = W1._innovations(cfg, _rng(kind, seed, 0), n)
    sig = W1._volatility(cfg, _rng(kind, seed, 1), n, eps)
    mu = W1._mean(cfg, _rng(kind, seed, 2), n)
    sd = eps.std()
    shock = eps / sd if np.isfinite(sd) and sd > 0 else eps
    t = np.arange(n)

    frng, srng = _rng(kind, seed, 3), _rng(kind, seed, 4)
    weekend = ((t % int(p["period"])) >= int(p["on_days"])).astype(float)
    cols, fast0 = {}, None
    for i in range(N_X):
        fast = W1._ar1(frng, n, float(p["rho_fast"]))
        fast0 = fast if i == 0 else fast0
        x = p["level"] + fast - p["weekend"] * weekend
        slow = _slow(srng, n, p["slow"], p["slow_len"], p["slow_rho"])      # drawn always: fixed streams
        phase = srng.random()
        if p["a_slow"]:
            x = x + p["a_slow"] * slow
        if p["season"]:
            x = x + p["season"] * math.sqrt(2.0) * np.sin(2.0 * math.pi * (t / p["season_len"] + phase))
        cols[f"x{i}"] = x

    r = mu + sig * eps
    if p["beta"]:
        r[2:] = r[2:] + p["beta"] * W1.DAILY_VOL * fast0[:-2]
    lp = np.cumsum(r)

    lrng = _rng(kind, seed, 5)
    cols["late"] = _loaded(lrng, n, p["late_rho"], _lagged(shock, p["late_lag"]), p["late_mix"])
    mom = lp - _lagged(lp, p["mom_window"])
    cols["momlag"] = _lagged(mom, p["late_lag"]) / (W1.DAILY_VOL * math.sqrt(p["mom_window"]))
    back = _lagged(shock, p["nl_lag"])
    c = float(p["thr_c"])
    p0 = 0.5 * math.erfc(c / math.sqrt(2.0))
    cols["absr"] = _loaded(lrng, n, p["nl_rho"], (np.abs(back) - 0.75) / 0.66, p["nl_mix"])
    cols["signr"] = _loaded(lrng, n, p["nl_rho"], np.sign(back), p["nl_mix"])
    cols["thr"] = _loaded(lrng, n, p["nl_rho"], ((back < -c) - p0) / math.sqrt(p0 * (1.0 - p0)), p["nl_mix"])
    rv = np.sqrt(np.maximum(_trailing_mean(r * r, p["rv_window"]), 1e-12))
    cols["rvol"] = np.log(rv / W1.DAILY_VOL)
    cols["regpx"] = _lagged(np.where(lp >= _trailing_mean(lp, p["reg_window"]), 1.0, -1.0), p["late_lag"])
    crng = _rng(kind, seed, 7)
    cols["comp"] = np.exp(p["comp_sd"] * W1._ar1(crng, n, 0.9) + lp - _trailing_mean(lp, p["comp_window"]))

    grng = _rng(kind, seed, 6)
    gated = W1._ar1(grng, n, float(p["rho_fast"]))
    hit = np.abs(shock) > p["gate_c"] if p["gate_mode"] == "abs" else shock < -p["gate_c"]
    for start in np.flatnonzero(hit):
        a = start + 1 + int(p["gate_lag"])
        gated[a:a + int(p["gate_len"])] = np.nan
    cols["gated"] = gated
    rare = np.ones(n)
    for start in np.flatnonzero(grng.random(n) < p["rare_p"]):
        rare[start:start + int(p["rare_len"])] = -1.0
    cols["rare"] = rare

    close = 100.0 * np.exp(lp)
    if p["price_gaps"] and n > 20:
        close[grng.choice(np.arange(10, n - 10), min(int(p["price_gaps"]), n - 20), replace=False)] = np.nan
    if p["late_start"]:
        for i in range(N_X):
            cols[f"x{i}"][:int(p["late_start"] * n)] = np.nan
    cols = {"close": close, **{k: np.asarray(v, dtype=float) for k, v in cols.items()}}
    meta = {k: {"availability_lag": 0, "pit": "synthetic", "role": "price" if k == "close" else "feature"}
            for k in cols}
    ds = Dataset(f"val01b-{kind}-{seed}", t.astype(np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"validation.val01b.attack_worlds/{VERSION}"})
    predictable = bool(cfg["drift_regime"] or cfg["drift_break"] or cfg["drift_trend"] or cfg["dow_mean"] is not None)
    driven = ("late", "momlag", "absr", "signr", "thr", "rvol", "regpx", "comp", "gated")
    truth = {"kind": kind, "beta": float(p["beta"]), "effect": "linear" if p["beta"] else None,
             "sources": ["x0"] if p["beta"] else [],
             "null": None if p["beta"] else ("N2" if predictable else "N1"),
             "class": {**{f"x{i}": "exogenous" for i in range(N_X)}, "rare": "exogenous",
                       **{k: "responsive" for k in driven}, "close": "price_path"},
             "null_columns": [f"x{i}" for i in range(N_X)] + ["rare"] + ([] if predictable else list(driven)),
             "params": {**{k: (list(v) if isinstance(v, tuple) else v) for k, v in cfg.items()
                           if k in RETURN_PARAMS}, **p}}
    return ds, truth
