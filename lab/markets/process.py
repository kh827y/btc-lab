"""Market-like price process and feature panel. Synthetic; parameters are assumptions.

One world is a daily price with

* a latent two-state regime of long random duration; the expected return follows it only when
  `regime_drift` is set (it is zero by default, so returns are unpredictable in the null world);
* log-volatility that is the sum of three autoregressive components with time constants of
  days, weeks and a year or more, which gives the slowly decaying autocorrelation of absolute
  returns that a GARCH(1,1) lacks;
* a leverage effect: yesterday's return shock moves today's volatility the other way;
* compound-Poisson jumps;

and a panel with the feature classes real panels have:

    flow      flow-like: moves with the same day's return shock (contemporaneous feedback)
    lev       leverage-like: accumulates past returns
    val       slow valuation-like: log price against its own slow average (price-derived)
    slow      slow and exogenous (persistence 0.995)
    macro     monthly step series, first print, published `macro_pub_lag` bars after month end
    macro_r1  the same months after one revision, published a month later
    event     sparse 0/1 events
    late      a series that starts 40% into the sample
    brk       a series whose level and scale change at a definition break
    rvol      trailing realised volatility (price-derived)
    regime    observable trend state: close above its 200-bar mean (price-derived)

Whether a column is null depends on the world. With unpredictable returns every column is. With
drift regimes the price-derived and return-driven columns are genuinely related to future
returns (trend following works in such a world), so they are listed as `entangled` and only the
exogenous columns are certified null.
"""
import json
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.signal import lfilter

from . import dataset, rng

PARAMS_FILE = Path(__file__).with_name("params_v1.json")
BURN = 2010                      # 67 macro months; five times the slowest volatility component
EXOGENOUS = ("flow", "slow", "macro", "macro_r1", "late", "brk", "event")
PRICE_DRIVEN = ("close", "regime", "lev", "val", "rvol")
_PARAMS = {}


def defaults():
    """Process, feature and effect parameters of the parameter file, as one flat dict."""
    if not _PARAMS:
        saved = json.loads(PARAMS_FILE.read_text("utf-8"))
        for part in ("process", "features", "effects"):
            _PARAMS.update(saved[part])
    return dict(_PARAMS)


def resolve(overrides):
    p = defaults()
    unknown = sorted(set(overrides) - set(p))
    if unknown:
        raise ValueError(f"unknown market parameters {unknown}")
    p.update(overrides)
    return p


def ar1(rho, shocks):
    """Unit-variance AR(1) driven by unit-variance shocks (after the burn-in)."""
    return lfilter([np.sqrt(1 - rho * rho)], [1.0, -rho], shocks)


def log_vol_variance(p):
    """Variance of the summed log-volatility components, exactly; they share the leverage shock."""
    rho, w = 1 - 1 / np.asarray(p["vol_tau"], float), np.sqrt(p["vol_share"])
    v = float((w * w).sum())
    for i in range(len(rho)):
        for j in range(i + 1, len(rho)):
            v += 2 * w[i] * w[j] * p["leverage"] ** 2 \
                * np.sqrt((1 - rho[i] ** 2) * (1 - rho[j] ** 2)) / (1 - rho[i] * rho[j])
    return v


def jump_variance(p):
    return p["jump_rate"] * (p["jump_sd"] ** 2 + p["jump_mean"] ** 2) \
        - (p["jump_rate"] * p["jump_mean"]) ** 2


def market(seed, n, effect=None, sharpe=0.0, **overrides):
    """ICD-C world. `effect` and `sharpe` plant an effect from lab.markets.effects; any other
    keyword overrides a parameter of the parameter file, e.g. regime_drift=0.003."""
    p = resolve(overrides)
    total = BURN + n
    g = rng("market.regime", seed)
    regime = np.where(np.cumsum(g.random(total) < 1.0 / p["regime_len"]) % 2 == 0, 1.0, -1.0)
    regime = regime * (1.0 if g.random() < 0.5 else -1.0)

    z = rng("market.shock", seed).standard_normal(total)
    g, lam = rng("market.vol", seed), p["leverage"]
    z_prev = np.concatenate([[0.0], z[:-1]])
    h = sum(np.sqrt(share) * ar1(1 - 1 / tau, -lam * z_prev
                                 + np.sqrt(1 - lam * lam) * g.standard_normal(total))
            for tau, share in zip(p["vol_tau"], p["vol_share"]))
    diffusive = p["daily_vol"] ** 2 - jump_variance(p)
    if diffusive <= 0:
        raise ValueError("jumps alone exceed the daily variance")
    # E[vol**2] = diffusive exactly: h is Gaussian with the variance computed above.
    vol = np.sqrt(diffusive) * np.exp(p["vol_logsd"] * h - p["vol_logsd"] ** 2 * log_vol_variance(p))
    g = rng("market.jump", seed)
    jump = (g.random(total) < p["jump_rate"]) * (p["jump_mean"] + p["jump_sd"] * g.standard_normal(total))
    noise = vol * z + jump - p["jump_rate"] * p["jump_mean"]

    # Exogenous features: nothing below depends on returns except through the same-day shock z.
    k = p["flow_feedback"]
    flow = ar1(p["flow_rho"], k * z + np.sqrt(1 - k * k) * rng("market.flow", seed).standard_normal(total))
    slow = ar1(p["slow_rho"], rng("market.slow", seed).standard_normal(total))
    g, period = rng("market.macro", seed), p["macro_period"]
    months = total // period + 2
    level = ar1(p["macro_rho"], g.standard_normal(months + 50))[50:]
    scale = np.sqrt(1 + p["macro_revision_sd"] ** 2)
    first = (level + p["macro_revision_sd"] * g.standard_normal(months)) / scale
    month = np.arange(total) // period
    macro, macro_r1 = first[month], (level / scale)[month]
    pub = period - 1 + p["macro_pub_lag"]              # bars from a reference bar to its release
    known = np.concatenate([np.full(pub, np.nan), macro[:-pub]])   # what was public at each bar
    event = (rng("market.event", seed).random(total) < p["event_rate"]).astype(float)
    late = ar1(p["late_rho"], rng("market.late", seed).standard_normal(total))
    brk = ar1(p["brk_rho"], rng("market.brk", seed).standard_normal(total))

    planted, signal, sources, kappa = np.zeros(total), np.zeros(total), [], 0.0
    if effect:
        from . import effects
        signal, sources, kappa = effects.driver(
            effect, sharpe, {"flow": flow, "slow": slow, "macro": known}, regime, n, BURN, p)
        planted[BURN + 2:] = kappa * signal[BURN:-2]
    r = p["drift"] + p["regime_drift"] * regime + planted + noise

    # Features that are functions of the price path.
    a = p["lev_response"]
    past = np.concatenate([[0.0], (r[:-1] - p["drift"]) / p["daily_vol"]])
    lev = ar1(p["lev_rho"], a * past + np.sqrt(1 - a * a) * rng("market.lev", seed).standard_normal(total))
    keep = 1 - 1.0 / p["val_span"]
    val = lfilter([keep], [1.0, -keep], r) / (p["daily_vol"] * keep / np.sqrt(1 - keep * keep))
    w = p["rvol_window"]
    rvol = np.full(total, np.nan)
    rvol[w - 1:] = 0.5 * np.log(sliding_window_view(r * r, w).mean(axis=1)) - np.log(p["daily_vol"])
    lp = np.cumsum(r)
    close = 100.0 * np.exp(lp - lp[BURN - 1])
    w = p["trend_window"]
    trend = np.full(total, np.nan)
    trend[w - 1:] = np.where(close[w - 1:] > sliding_window_view(close, w).mean(axis=1), 1.0, -1.0)

    s = slice(BURN, None)
    late, brk = late[s].copy(), brk[s].copy()
    late[:int(p["late_start"] * n)] = np.nan
    at = int(p["brk_at"] * n)
    brk[at:] = p["brk_scale"] * brk[at:] + p["brk_shift"]
    cols = {"close": close[s], "regime": trend[s], "flow": flow[s], "lev": lev[s], "val": val[s],
            "slow": slow[s], "macro": macro[s], "late": late, "brk": brk, "event": event[s],
            "rvol": rvol[s], "macro_r1": macro_r1[s]}
    entangled = list(PRICE_DRIVEN) if p["regime_drift"] else []
    truth = {"kind": "market", "beta": kappa / p["daily_vol"], "effect": effect or None,
             "sources": sources, "sharpe": float(sharpe) if effect else 0.0,
             "null_columns": [c for c in cols if c not in entangled and c not in sources],
             "entangled": entangled, "params": p,
             "hidden": {"planted_mean": planted[s], "signal": signal[s], "regime": regime[s],
                        "vol": vol[s], "macro_known": known[s], "break_at": at}}
    return dataset(f"mkt-market-{seed}", cols, "market",
                   {"macro": pub, "macro_r1": pub + period}), truth
