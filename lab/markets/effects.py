"""Planted effects in decision units, and the oracle rule that verifies their strength.

An effect is specified by its **ideal Sharpe ratio**: the annualised Sharpe ratio (365 bars a
year) of a position equal to the planted conditional mean, held one bar. Any rule a researcher
can test earns less. PLAN-01 treats 0.2-1.0 as the plausible range; that range is a planning
prior, not a measurement of any market.

A unit-variance driver g[t], known at the close of bar t, shifts the expected return of bar
t+2, the first bar a decision made at t with execution lag 1 holds (the convention of
lab.worlds). The shift is kappa * g[t] with kappa solved from the requested Sharpe ratio:

    Sharpe / sqrt(365) = kappa / sqrt(V + kappa**2 * (E[g**4] - 1)),   V = E[r0**2]

where r0 is the return without the effect. `verify` then runs the oracle rule through
engine.compute and reports the Sharpe ratio it actually earned.

Types and their sources:

    linear          flow
    threshold       published macro value above 0.8 (the top 21% of its distribution)
    conditional     flow, only while slow > 0 (an observable slow state)
    interaction     sign(flow) * sign(published macro value)
    decaying        flow, with an amplitude that halves every `decay_half` of the sample
    single_regime   flow, only in one state of the latent regime (not observable)

Sources are exogenous columns. Effects on columns that respond to returns (`lev`, `val`) would
need a sequential simulation and are not in this library.
"""
import numpy as np
from scipy import stats

from .. import engine as G
from . import dataset, make, seeds
from .families import rule

ANNUAL = 365
TYPES = ("linear", "threshold", "conditional", "interaction", "decaying", "single_regime")
SOURCES = {"linear": ["flow"], "threshold": ["macro"], "conditional": ["flow", "slow"],
           "interaction": ["flow", "macro"], "decaying": ["flow"], "single_regime": ["flow"]}
LEVELS = (0.2, 0.5, 1.0)
TOLERANCE, RESOLUTION = 0.05, 0.04     # acceptance (d): |realised - specified|, interval half-width


def kappa(sharpe, m4, p):
    """Size of the mean shift per unit of driver that gives the requested ideal Sharpe ratio."""
    s2 = sharpe * sharpe / ANNUAL
    v = p["daily_vol"] ** 2 + p["drift"] ** 2 + p["regime_drift"] ** 2
    if s2 * (m4 - 1) >= 1:
        raise ValueError("Sharpe ratio not attainable by this driver")
    return float(np.sqrt(s2 * v / (1 - s2 * (m4 - 1))))


def driver(effect, sharpe, f, regime, n, burn, p):
    """(g, sources, kappa): the unit-variance driver on the simulated rows (burn-in included)."""
    if effect not in TYPES:
        raise ValueError(f"unknown effect {effect}")
    flow, macro = f["flow"], f["macro"]
    if effect == "linear":
        g, m4 = flow.copy(), 3.0
    elif effect == "threshold":
        q = float(stats.norm.sf(p["threshold"]))
        g, m4 = ((macro > p["threshold"]) - q) / np.sqrt(q * (1 - q)), (1 - 3 * q + 3 * q * q) / (q * (1 - q))
    elif effect == "conditional":
        g, m4 = flow * (f["slow"] > 0) * np.sqrt(2.0), 6.0
    elif effect == "interaction":
        g, m4 = np.sign(flow) * np.sign(macro), 1.0
    elif effect == "decaying":
        a = 0.5 ** (np.arange(n) / (p["decay_half"] * n))
        a = a / np.sqrt((a * a).mean())           # the Sharpe ratio is that of the whole sample
        g, m4 = flow * np.concatenate([np.zeros(burn), a]), 3.0 * float((a ** 4).mean())
    else:
        g, m4 = flow * (regime > 0) * np.sqrt(2.0), 6.0
    return np.nan_to_num(g), list(SOURCES[effect]), kappa(sharpe, m4, p)


# -- oracle -----------------------------------------------------------------------------------------
ORACLE = rule("oracle h1", "oracle", [], {"kind": "score"}, 1, "oracle", "oracle")


def oracle_pnl(ds, truth):
    """Per-bar profit of the oracle rule, computed by the engine's own position and label code.

    The oracle column holds, at decision bar t, the planted mean of bar t+2. If the engine's
    label were not the return of that bar the oracle would earn nothing, so this also verifies
    that planted effects sit where the engine looks.
    """
    planted = truth["hidden"]["planted_mean"]
    cols = dict(ds.columns, oracle=np.concatenate([planted[2:], [np.nan, np.nan]]))
    s = G.compute(ORACLE, dataset(ds.id, cols, "oracle"))
    return s["p"][s["valid"]] * s["y"][s["valid"]]


def _one(task):
    effect, sharpe, seed, n = task
    ds, truth = make("market", seed, n, effect=effect, sharpe=sharpe)
    pnl, planted = oracle_pnl(ds, truth), truth["hidden"]["planted_mean"]
    return (len(pnl), pnl.sum(), (pnl * pnl).sum(), (planted ** 2).sum() / len(planted),
            truth["beta"] * truth["params"]["daily_vol"])


def verify(suite="dev", paths=1000, n=3200, mapper=map, effects=TYPES, levels=LEVELS):
    """Realised ideal Sharpe ratio of every planted effect, pooled over independent paths.

    The interval uses the spread of path means, so it does not assume independent bars.
    """
    out = []
    for effect in effects:
        for sharpe in levels:
            rows = np.array(list(mapper(_one, [(effect, sharpe, s, n) for s in seeds(suite, paths)])))
            bars, k = rows[:, 0].sum(), rows[0, 4]
            mean = rows[:, 1].sum() / bars
            sd = np.sqrt(rows[:, 2].sum() / bars - mean ** 2)
            se = (rows[:, 1] / rows[:, 0]).std(ddof=1) / np.sqrt(len(rows))
            got, half = np.sqrt(ANNUAL) * mean / sd, 1.96 * np.sqrt(ANNUAL) * se / sd
            out.append({"effect": effect, "sharpe": sharpe, "kappa": float(k),
                        "beta": float(k / 0.03), "realised_sharpe": float(got),
                        "ci95": [float(got - half), float(got + half)], "paths": len(rows),
                        "bars": int(bars), "driver_variance": float(rows[:, 3].mean() / k ** 2),
                        "state": "pass" if abs(got - sharpe) <= TOLERANCE and half <= RESOLUTION
                        else "fail"})
    return out
