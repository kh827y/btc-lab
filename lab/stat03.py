"""STAT-03: inference method for the three rule classes of STAT-02. Synthetic study only.

Nothing here is used by `lab.engine`. The adapter an integration would call is
`lab.stat03_engine` (ICD-H); measurements are in docs/lab/results/stat03/. Measured rates are
properties of synthetic worlds, not guarantees on market data.

Random streams of this task are `numpy.random.default_rng([124, stream, seed])`. Seed blocks are
declared in docs/lab/results/stat03/SEEDS.md, which was committed before the first draw from a
tuning or reporting block.
"""
import math

import numpy as np
from scipy import special
from scipy.signal import lfilter

from . import inference as I
from . import stat02 as S2

NAMESPACE = 124
# First and last in-namespace seed of every block (docs/lab/results/stat03/SEEDS.md).
BLOCKS = {
    "test": (0, 999_999),                       # unit tests, development and smoke runs
    "tune_scratch": (1_000_000, 1_999_999),     # exploratory scripts, 10 000 seeds per script
    "tune_suite": (2_000_000, 3_999_999),       # tuning suite, 20 000 seeds per section
    "tune_tournament": (4_000_000, 4_999_999),  # tuning tournament cells, 10 000 seeds per cell
    "report_suite": (50_000_000, 51_999_999),   # reporting suite, 20 000 seeds per section
    "report_tournament": (52_000_000, 52_999_999),  # reporting tournament cells, 10 000 per cell
}
STREAMS = {"randomise": 0, "family": 1, "world_resp": 10, "world_asym": 11}
# Generators of other tasks keep their own namespaces and take one integer seed. They get
# WORLD_BASE + seed, an integer range no other namespace uses, so that a world of this task was
# never drawn by another task and the block of the in-namespace seed is still readable from it.
WORLD_BASE = NAMESPACE * 10 ** 9


def block_of(seed):
    """Name of the declared block an in-namespace seed belongs to, or None."""
    for name, (first, last) in BLOCKS.items():
        if first <= seed <= last:
            return name
    return None


def rng(stream, seed):
    """Generator of one stream of this task: [124, stream, seed]."""
    return np.random.default_rng([NAMESPACE, STREAMS[stream], int(seed)])


def world_seed(seed):
    """Integer seed handed to a generator of another task for in-namespace seed `seed`."""
    seed = int(seed)
    if not 0 <= seed < 10 ** 9:
        raise ValueError("in-namespace seeds are 0 .. 999 999 999")
    return WORLD_BASE + seed


# -- volatility known in advance ----------------------------------------------------------------------
LAMBDA = 0.94                         # decay of the causal variance of returns (per bar)


def causal_variance(r, lam=LAMBDA):
    """v[s]: exponentially weighted variance of the returns before bar s, never bar s itself.

    Each return is measured from the mean of the returns before it, so nothing later than bar
    s - 1 enters v[s]. Bars without a return carry no weight. Bar 0 of a series has no return.
    The first bars, before any return is known, take the first value that exists.
    """
    r = np.asarray(r, dtype=float)
    n = len(r)
    ok = np.isfinite(r)
    ok[:1] = False
    x = np.where(ok, r, 0.0)
    before = np.cumsum(ok) - ok
    mean = np.divide(np.cumsum(x) - x, before, out=np.zeros(n), where=before > 0)
    d2 = np.where(ok, (x - mean) ** 2, 0.0)
    num = lfilter([0.0, 1.0 - lam], [1.0, -lam], d2)
    den = lfilter([0.0, 1.0 - lam], [1.0, -lam], ok.astype(float))
    v = np.divide(num, den, out=np.full(n, np.nan), where=den > 1e-9)
    good = np.flatnonzero(np.isfinite(v) & (v > 0))
    if not len(good):
        return np.ones(n)
    v[:good[0]] = v[good[0]]
    return np.where(np.isfinite(v) & (v > 0), v, v[good[0]])


# -- variance clock -----------------------------------------------------------------------------------
def clock_batches(tr, q, vol=True, lam=LAMBDA):
    """Sums of the causal per-bar terms over `q` batches of equal variance known in advance.

    The clock of a bar is the sum, over the bars before it, of (weight)^2 x (causal variance of
    the return). Both factors are known before the bar, so the batch a bar falls in is decided
    before its return. A batch of equal calendar length has a variance that follows the earlier
    returns whenever the weights or the volatility do, and a t-statistic over such batches is
    skewed; batches of equal predictable variance are the discrete form of a time change that
    makes the sums of a martingale identically distributed (Dambis, Dubins and Schwarz).
    Returns (batch sums, bars per batch).
    """
    e, w = I.causal_bars(tr), tr.weights()
    inc = w * w
    if vol:
        inc = inc * causal_variance(tr.series["r"], lam)[tr.lo:tr.hi]
    total = float(inc.sum())
    if total <= 0 or q < 2:
        return np.zeros(max(q, 0)), np.zeros(max(q, 0), dtype=int)
    before = np.cumsum(inc) - inc
    idx = np.minimum((before * (q / total)).astype(int), q - 1)
    return np.bincount(idx, weights=e, minlength=q), np.bincount(idx, minlength=q)


def t_of_sums(B):
    """t-statistic of batch sums and its two one-sided p-values (upper, lower)."""
    q = len(B)
    if q < 2:
        return 0.0, 1.0, 1.0
    sd = float(B.std(ddof=1))
    t = float(B.mean() / (sd / math.sqrt(q))) if sd > 0 else 0.0
    return t, float(special.stdtr(q - 1, -t)), float(special.stdtr(q - 1, t))


def clock_test(tr, rule=None, q_min=None, vol=True, lam=LAMBDA, q=None):
    """Batch t-test on the variance clock: the batch design of STAT-02, batches of equal variance
    known in advance instead of equal length. {"t", "q", "p_upper", "p_lower", "p_two", ...}."""
    q_min = S2.Q_MIN if q_min is None else q_min
    tau = tr.tau()
    need = I.batch_need(tau, rule)
    if q is None:
        q, _ = S2.batch_design(tr.hi - tr.lo, need)
    reasons = S2.path_reasons(tr)
    if q < 2:
        return {"t": 0.0, "q": q, "p_upper": 1.0, "p_lower": 1.0, "p_two": 1.0, "tau": tau, "eligible": False,
                "reasons": reasons + ["effective sample: not even two batches of the needed length fit"]}
    B, bars = clock_batches(tr, q, vol, lam)
    t, up, lo = t_of_sums(B)
    if q < q_min:
        reasons.append(f"effective sample: {q} batches of the needed {need:.0f} bars fit, {q_min} are required")
    return {"t": t, "q": q, "p_upper": up, "p_lower": lo, "p_two": min(1.0, 2.0 * min(up, lo)), "tau": tau,
            "min_bars": int(bars.min()), "eligible": not reasons, "reasons": reasons}


# -- weights of fixed conditional variance ------------------------------------------------------------
def scaled_weights(tr, mode="sign", vol=True, lam=LAMBDA, lam_w=0.99):
    """Weights of the bars of a trial rescaled so that every term has about the same variance
    given the past.

    A rule that follows returns holds more after it has been right and less after it has been
    wrong (or the reverse), so the variance of the sum follows its own path and a statistic
    divided by an estimate of that variance is skewed. The remedy is a weight whose size does
    not follow the path:

    "sign"   sign of the tranche weight;
    "norm"   tranche weight over the root of the exponentially weighted mean of its own earlier
             squares (decay `lam_w`), which keeps the size of a weight relative to its recent
             past and removes the slow changes of scale;
    "raw"    the tranche weight itself (the statistic of STAT-02).

    With `vol` the weight is also divided by the causal standard deviation of the return. Every
    factor is known before the bar.
    """
    w = tr.weights()
    if mode == "sign":
        b = np.sign(w)
    elif mode == "norm":
        w2 = w * w
        num = lfilter([0.0, 1.0 - lam_w], [1.0, -lam_w], w2)
        den = lfilter([0.0, 1.0 - lam_w], [1.0, -lam_w], (w2 > 0).astype(float))
        scale = np.sqrt(np.divide(num, den, out=np.zeros(len(w)), where=den > 1e-9))
        b = np.divide(w, scale, out=np.zeros(len(w)), where=scale > 0)
    else:
        b = w
    if vol:
        b = b / np.sqrt(causal_variance(tr.series["r"], lam)[tr.lo:tr.hi])
    return b


def scaled_test(tr, mode="sign", vol=True, rule=None, q_min=None, lam=LAMBDA, lam_w=0.99, alloc="forward"):
    """Batch t-test of the rescaled weights against forward-demeaned returns, on the batch design
    of STAT-02. `alloc="zero_sum"` writes the same sum per return, with weights that sum to zero
    and the sample mean removed, so that a batch sum is an increment of the martingale."""
    q_min = S2.Q_MIN if q_min is None else q_min
    tau = tr.tau()
    need = I.batch_need(tau, rule)
    q, length = S2.batch_design(tr.hi - tr.lo, need)
    reasons = S2.path_reasons(tr)
    if q < 2:
        return {"t": 0.0, "q": q, "p_upper": 1.0, "p_lower": 1.0, "p_two": 1.0, "tau": tau, "eligible": False,
                "reasons": reasons + ["effective sample: not even two batches of the needed length fit"]}
    b = scaled_weights(tr, mode, vol, lam, lam_w)
    r, ok, mean = tr.returns()
    if alloc == "zero_sum":
        e = I.zero_sum(b, ok) * (r - mean)
    else:
        e = b * tr.forward_returns()
    B = e[:q * (len(e) // q)].reshape(q, -1).sum(axis=1)
    t, up, lo = t_of_sums(B)
    if q < q_min or length < need:
        reasons.append(f"effective sample: {q} batches of {length} bars fit, {q_min} of {need:.0f} are required")
    return {"t": t, "q": q, "p_upper": up, "p_lower": lo, "p_two": min(1.0, 2.0 * min(up, lo)), "tau": tau,
            "eligible": not reasons, "reasons": reasons}
