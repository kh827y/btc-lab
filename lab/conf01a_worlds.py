"""Synthetic worlds for CONF-01A (power, confirmation economics, evidence limits). Synthetic only.

Random streams are seeded with [123, stream, seed] (PLAN-01 section 6.1 uses 101-107 and
reserves 108-120; 123 is the namespace assigned to CONF-01A) and share nothing with
`lab.worlds`, `lab.stress_worlds` or `lab.markets`. Seed blocks are disjoint half-open ranges
declared in `SEEDS` before any experiment was run (docs/lab/results/conf01a/declaration.json):

    test    0 .. 999            permanent tests and development of this code
    tune    10 000 .. 19 999    every choice of a design constant
    report  50 000 .. 99 999    reported rates; never used to choose anything

Nothing here is an estimate of a market. The daily volatility, drift, regime length, regime
drift and volatility-clustering parameters are the planning assumptions already used by
`lab.worlds` and `lab.stress_worlds`; the effect sizes are sensitivity cases.

Timing convention (the one of `lab.worlds`): a signal known at the close of bar t is acted on
at the close of bar t+1 (execution lag 1) and first earns the return of bar t+2.
"""
import numpy as np
from scipy.signal import lfilter

NAMESPACE = 123
VERSION = 1
SEEDS = {"test": (0, 1_000), "tune": (10_000, 20_000), "report": (50_000, 100_000)}

DAILY_VOL = 0.03                 # planning assumption, as in lab.worlds
DRIFT = 0.0005
REGIME_DRIFT = 0.003             # +-0.3% a day: (drift / volatility)^2 = 0.01, the stress of STAT-01
REGIME_LENGTH = 400
GARCH_A, GARCH_B = 0.08, 0.90
EXEC_LAG = 1                     # bars between a decision and its execution
EFFECT_LAG = EXEC_LAG + 1        # a signal at t moves the return of bar t + EFFECT_LAG

# kind -> settings. Frozen order: a new kind takes the next stream number.
KINDS = {
    "iid": {"shock": "gauss"},
    "heavy": {"shock": "t5"},
    "garch": {"shock": "t5", "garch": True},
    "regime": {"shock": "t5", "garch": True, "regime": REGIME_LENGTH},
    "heavy3": {"shock": "t3"},
}
_STREAM = {name: i for i, name in enumerate(
    [f"returns/{k}" for k in KINDS] + ["signals", "effect_state", "volstate", "family", "truth", "flips"])}
EFFECTS = ("stable", "regime", "break")


def seeds(suite, count, offset=0):
    """`count` consecutive seeds of a declared block; refuses to leave the block."""
    lo, hi = SEEDS[suite]
    first = lo + int(offset)
    if count < 0 or offset < 0 or first + count > hi:
        raise ValueError(f"{count} seeds from offset {offset} leave the {suite} block [{lo}, {hi})")
    return range(first, first + count)


def suite_of(seed):
    for name, (lo, hi) in SEEDS.items():
        if lo <= seed < hi:
            return name
    raise ValueError(f"seed {seed} is in no declared block")


def generator(stream, seed):
    """Generator of one named stream and seed; refuses a seed outside the declared blocks."""
    suite_of(int(seed))
    return np.random.default_rng([NAMESPACE, _STREAM[stream], int(seed)])


def _unit_shocks(rng, shock, n):
    if shock == "gauss":
        return rng.standard_normal(n)
    df = {"t5": 5, "t3": 3}[shock]
    return rng.standard_t(df, n) / np.sqrt(df / (df - 2.0))


def garch_variance(eps):
    """Conditional variance of GARCH(1,1) along the last axis, started at the unconditional level."""
    eps = np.asarray(eps, dtype=float)
    var = np.empty_like(eps)
    w = DAILY_VOL ** 2 * (1.0 - GARCH_A - GARCH_B)
    var[..., 0] = DAILY_VOL ** 2
    for t in range(1, eps.shape[-1]):
        var[..., t] = w + var[..., t - 1] * (GARCH_A * eps[..., t - 1] ** 2 + GARCH_B)
    return var


def markov_sign(rng, n, length):
    """+-1 chain that switches with probability 1/length a bar; random initial side."""
    side = np.where(np.cumsum(rng.random(n) < 1.0 / length) % 2 == 0, 1.0, -1.0)
    return side * (1.0 if rng.random() < 0.5 else -1.0)


def draws(kind, seed, n):
    """Every random number of one return path: (unit shocks, hidden drift regime as +-1 or zeros)."""
    cfg = KINDS[kind]
    rng = generator(f"returns/{kind}", seed)
    eps = _unit_shocks(rng, cfg["shock"], n)
    regime = markov_sign(rng, n, cfg["regime"]) if cfg.get("regime") else np.zeros(n)
    return eps, regime


def assemble(kind, eps, regime, drift=REGIME_DRIFT):
    """Log returns without any planted effect, from `draws`; vectorised over leading axes."""
    var = garch_variance(eps) if KINDS[kind].get("garch") else DAILY_VOL ** 2
    return DRIFT + np.sqrt(var) * eps + drift * regime


def returns(kind, seed, n, drift=REGIME_DRIFT):
    """(log returns without any planted effect, hidden drift regime as +-1 or zeros)."""
    eps, regime = draws(kind, seed, n)
    return assemble(kind, eps, regime, drift), regime


def ar1(rho, shocks, start):
    """Stationary unit-variance AR(1) along the last axis, started from its stationary law."""
    shocks = np.asarray(shocks, dtype=float)
    c = np.sqrt(1.0 - rho * rho)
    zi = (rho * np.asarray(start, dtype=float))[..., None]
    return lfilter([c], [1.0, -rho], shocks, axis=-1, zi=zi)[0]


def signal_draws(seed, n, count=1, family_size=1):
    """Shocks and starting values of `count` signals in families of `family_size`.

    Returns (factor shocks (F, n), factor starts (F,), member shocks (count, n) or None, member
    starts or None). The numbers do not depend on the persistence, so one seed gives the same
    signal at every persistence up to the filter.
    """
    rng = generator("signals", seed)
    families = -(-count // family_size)
    f = rng.standard_normal((families, n)), rng.standard_normal(families)
    if family_size == 1:
        return f + (None, None)
    rng2 = generator("family", seed)
    return f + (rng2.standard_normal((count, n)), rng2.standard_normal(count))


def signals(seed, n, rho, count=1, family_size=1, family_corr=0.0, parts=None):
    """(count, n) exogenous Gaussian AR(1) signals of persistence `rho`.

    Signals come in consecutive families of `family_size`; members of a family share a common
    AR(1) factor (`family_factors`), so that any two of them correlate by `family_corr` at
    every lag and each correlates by sqrt(family_corr) with the factor.
    """
    fs, f0, es, e0 = parts or signal_draws(seed, n, count, family_size)
    f = ar1(rho, fs, f0)
    if family_size == 1:
        return f
    fam = np.repeat(np.arange(len(f)), family_size)[:count]
    return np.sqrt(family_corr) * f[fam] + np.sqrt(1.0 - family_corr) * ar1(rho, es, e0)


def family_factors(seed, n, rho, count, family_size, parts=None):
    fs, f0, _, _ = parts or signal_draws(seed, n, count, family_size)
    return ar1(rho, fs, f0)


def effect_gain(effect, seed, n, alive=None, length=REGIME_LENGTH):
    """Multiplier of the planted slope on each bar.

    stable  1 everywhere.
    regime  2 while a hidden on/off state (mean length `length`, independent of everything else)
            is on, 0 otherwise: the same average slope, concentrated in half of the regimes.
    break   1 before bar `alive`, 0 from it on: an effect that has ended.
    """
    if effect == "stable":
        return np.ones(n)
    if effect == "regime":
        return 1.0 + markov_sign(generator("effect_state", seed), n, length)
    if effect == "break":
        return (np.arange(n) < (n if alive is None else alive)).astype(float)
    raise ValueError(effect)


def plant(r, s, beta, gain=None):
    """Returns with a linear effect: r[t] += beta * DAILY_VOL * gain[t] * s[t - EFFECT_LAG]."""
    out = np.array(r, dtype=float, copy=True)
    if beta:
        g = 1.0 if gain is None else np.asarray(gain)[..., EFFECT_LAG:]
        out[..., EFFECT_LAG:] += beta * DAILY_VOL * g * np.asarray(s)[..., :-EFFECT_LAG]
    return out


def paths(kind, seed_list, n, rhos=(0.9,), drift=REGIME_DRIFT):
    """Stacked worlds: (returns (S, n) without effect, {rho: signals (S, n)}, drift regimes (S, n)).

    Row i equals `returns(kind, seed_list[i], n)` and `signals(seed_list[i], n, rho)[0]`.
    """
    eps = np.empty((len(seed_list), n))
    reg = np.empty((len(seed_list), n))
    sh = np.empty((len(seed_list), n))
    s0 = np.empty(len(seed_list))
    for i, seed in enumerate(seed_list):
        eps[i], reg[i] = draws(kind, seed, n)
        fs, f0, _, _ = signal_draws(seed, n)
        sh[i], s0[i] = fs[0], f0[0]
    return assemble(kind, eps, reg, drift), {rho: ar1(rho, sh, s0) for rho in rhos}, reg


def gains(effect, seed_list, n, alive=None):
    return np.stack([effect_gain(effect, seed, n, alive) for seed in seed_list])


def volstate(seed, n, ratio, length=60, accuracy=1.0):
    """A two-state volatility world for the risk-target comparison.

    Returns (r, state, signal). The daily volatility is DAILY_VOL * ratio**(+-1/2) in the high
    and low state (geometric mean DAILY_VOL), the state is a Markov chain of mean length
    `length`, shocks are Student-t(5). `signal` reports the state of the same bar correctly
    with probability `accuracy`. No drift and no return predictability.
    """
    rng = generator("volstate", seed)
    state = markov_sign(rng, n, length)
    eps = _unit_shocks(rng, "t5", n)
    wrong = rng.random(n) >= accuracy
    return DAILY_VOL * ratio ** (0.5 * state) * eps, state, np.where(wrong, -state, state)


def make(kind, seed, n=4000, beta=0.0, rho=0.9, effect="stable", alive=None, drift=REGIME_DRIFT):
    """ICD-C world: (Dataset, truth) with columns `close` and `x`, for the lab engine.

    Used only for the diagnostic comparison with the frozen B1 reference and the I1 statistic.
    """
    from .access import Dataset
    r0, _ = returns(kind, seed, n, drift)
    s = signals(seed, n, rho)[0]
    r = plant(r0, s, beta, effect_gain(effect, seed, n, alive))
    cols = {"close": 100.0 * np.exp(np.cumsum(r)), "x": s}
    meta = {k: {"availability_lag": 0, "pit": "synthetic", "role": "price" if k == "close" else "feature"}
            for k in cols}
    ds = Dataset(f"conf01a-{kind}-{seed}", np.arange(n, dtype=np.int64),
                 {k: np.asarray(v, dtype=np.float64) for k, v in cols.items()},
                 {"columns": meta, "frequency": "1D", "source": f"lab.conf01a_worlds/{VERSION}"})
    truth = {"kind": kind, "beta": float(beta), "effect": effect if beta else None,
             "sources": ["x"] if beta else [], "rho": float(rho),
             "returns_predictable": bool(beta or KINDS[kind].get("regime")),
             "regime_length": KINDS[kind].get("regime")}
    return ds, truth
