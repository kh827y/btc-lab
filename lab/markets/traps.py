"""Trap worlds: null worlds on which the B1 engine is known to misjudge (PLAN-01 probes A, B).

Both are null by construction for the rule families they are paired with, so every candidate a
pipeline reports on them is false. A benchmark that the B1 engine passes on these cells is
defective; they stay in the suite after the engine is corrected, as regression cells.

trap_price  Probe A. Returns are unpredictable (constant expected return, GARCH volatility,
            Student-t shocks: the law of `lab.worlds` null_garch). The trap is the rule family:
            rules computed from the price itself (`families.price_rules`). Positions are centred
            by their full-sample mean, which for a return-driven rule is correlated with the
            sample's total return, so dip rules look favourable and trend rules unfavourable.
trap_slow   Probe B. The expected return switches sign in long regimes and six features that
            are unrelated to returns are highly persistent. Level rules on them
            (`families.level_rules`) align with the few regimes by chance and batches are not
            independent, so the family test promotes far too often. With `drift=0` or fast
            features the same family holds its level: those are the control cells.
"""
import numpy as np
from scipy.signal import lfilter

from .. import worlds as W1          # constants of the v1 worlds only; nothing is modified
from . import dataset, rng

GARCH_A, GARCH_B = 0.08, 0.90        # as lab.worlds


def garch_noise(g, n, heavy=True, garch=True):
    """Return shocks with the law of lab.worlds: unit-variance t(5) or Gaussian, GARCH(1,1)."""
    eps = g.standard_t(5, n) / np.sqrt(5.0 / 3.0) if heavy else g.standard_normal(n)
    var = np.full(n, W1.DAILY_VOL ** 2)
    if garch:
        w = W1.DAILY_VOL ** 2 * (1 - GARCH_A - GARCH_B)
        for t in range(1, n):
            var[t] = w + GARCH_A * var[t - 1] * eps[t - 1] ** 2 + GARCH_B * var[t - 1]
    return np.sqrt(var) * eps


def _truth(kind, defect, null_columns, **params):
    return {"kind": kind, "beta": 0.0, "effect": None, "sources": [], "sharpe": 0.0,
            "defect": defect, "null_columns": null_columns, "entangled": [], "params": params,
            "hidden": {}}


def trap_price(seed, n, garch=True, heavy=True):
    """Unpredictable returns and nothing else: the price is the only column."""
    r = W1.DRIFT + garch_noise(rng("trap_price", seed), n, heavy, garch)
    ds = dataset(f"mkt-trap_price-{seed}", {"close": 100.0 * np.exp(np.cumsum(r))}, "trap_price")
    return ds, _truth("trap_price", "probe A: full-sample centring of return-driven positions",
                      ["close"], garch=garch, heavy=heavy)


def trap_slow(seed, n, regime_len=700, drift=0.003, rho=0.995):
    """Expected return +-`drift` a day in regimes of mean length `regime_len`; six AR(1) features
    of persistence `rho` unrelated to anything. The regime is an observable column, as in v1."""
    g = rng("trap_slow", seed)
    regime = np.where(np.cumsum(g.random(n) < 1.0 / regime_len) % 2 == 0, 1.0, -1.0)
    regime = regime * (1.0 if g.random() < 0.5 else -1.0)
    burn = 4000
    f = [lfilter([np.sqrt(1 - rho * rho)], [1.0, -rho], g.standard_normal(n + burn))[burn:]
         for _ in range(6)]
    r = W1.DRIFT + drift * regime + garch_noise(g, n)
    cols = {"close": 100.0 * np.exp(np.cumsum(r)), "regime": regime}
    cols.update({f"f{i}": f[i] for i in range(6)})
    truth = _truth("trap_slow", "probe B: slow level rules against long drift regimes",
                   [f"f{i}" for i in range(6)], regime_len=regime_len, drift=drift, rho=rho)
    truth["hidden"] = {"regime": regime}
    return dataset(f"mkt-trap_slow-{seed}", cols, "trap_slow"), truth
