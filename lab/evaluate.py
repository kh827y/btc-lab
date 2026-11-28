"""Statistics used to judge trials and families. Protected core.

The lab's inference rests on two ideas, both chosen because they can be checked on synthetic
worlds and because their assumptions are weak (docs/lab/SCIENTIFIC_RATIONALE.md):

1. The engine turns overlapping multi-day decisions into a per-bar series whose terms are
   uncorrelated when returns are unpredictable (lab.engine.differential). That removes the
   overlap problem by construction instead of estimating a long-run variance around it.
2. Uncertainty comes from the means of contiguous batches of that series: a t-test for one
   hypothesis, joint sign changes of the batches for many. Batches may differ in variance, so
   volatility regimes are allowed, and no long-run variance estimate is needed.

Measured error rates are in docs/lab/BENCHMARK.md. None of them is a guarantee on market data.
Methods that were measured and not adopted live in lab/comparators.py.
"""
import math

import numpy as np
from scipy import stats

MIN_BATCH_ROWS = 40


def batches(n_rows, gap=0, cap=40):
    """Number of contiguous batches: at most `cap`, each at least 40 rows and three purge gaps.

    More batches give lighter-tailed t-statistics, which matters most for the maximum over many
    hypotheses; longer batches absorb more leftover serial dependence.
    """
    return int(min(cap, max(4, n_rows // max(3 * (gap + 1), MIN_BATCH_ROWS))))


def batch_matrix(D, q, gap=0):
    """Means of q contiguous batches of an (n, K) matrix, dropping the first `gap` rows of each.

    The gap is used only for series built from overlapping labels: with gap = label overlap,
    label windows in different batches share no prices.
    """
    D = np.asarray(D, dtype=float)
    D = D.reshape(len(D), -1)
    m = len(D) // q
    return D[:m * q].reshape(q, m, D.shape[1])[:, gap:, :].mean(axis=1)


def batch_means(d, q, gap=0):
    """t-test on q contiguous batch means (Ibragimov and Mueller, 2010)."""
    means = batch_matrix(d, q, gap)[:, 0]
    mean, se = float(means.mean()), float(means.std(ddof=1) / math.sqrt(q))
    t = mean / se if se > 0 else 0.0
    return {"q": q, "gap": gap, "t": t, "p_two": float(2.0 * stats.t.sf(abs(t), q - 1))}


def sign_flip_t(Bm, reps=4999, seed=0):
    """t-statistics of K hypotheses under joint sign changes of q batch means. Returns (R, K).

    Row 0 is the observed sample. With q <= 12 all 2**q patterns are enumerated; otherwise
    random patterns are drawn (`reps` of them). The same pattern is applied to every
    hypothesis, which preserves their dependence.
    """
    q = Bm.shape[0]
    if 2 ** q <= 2 * (reps + 1):
        S = 1.0 - 2.0 * ((np.arange(2 ** q)[:, None] >> np.arange(q)) & 1)
    else:
        flips = np.random.default_rng(seed).random((reps, q)) < 0.5
        S = np.vstack([np.ones(q), np.where(flips, -1.0, 1.0)])
    ss = (Bm ** 2).sum(axis=0)
    means = S @ Bm / q
    se = np.sqrt(np.maximum(ss - q * means ** 2, 0.0) / (q * (q - 1.0)))
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(se > 0, means / se, np.sign(means) * 1e12)


def sign_flip_max_t(Bm, reps=4999, seed=0, sides=None):
    """Selection-adjusted p-values from joint sign changes of batch means. Bm is (q, K).

    Randomisation test under approximate symmetry (Canay, Romano and Shaikh, 2017) combined
    with a max-statistic over the K hypotheses (Westfall and Young, 1993; Romano and Wolf,
    2005). It needs batch means that are roughly independent and symmetric about zero under
    the null. Valid for a FIXED family only: it says nothing about configurations that were
    tried, or could have been tried, but are not columns of Bm.
    sides[k]: +1 / -1 for one-sided alternatives, 0 for two-sided.
    """
    k = Bm.shape[1]
    sides = np.zeros(k) if sides is None else np.asarray(sides, dtype=float)
    t = sign_flip_t(Bm, reps, seed)
    stat = np.where(sides == 0, np.abs(t), t * sides)
    null_max = stat.max(axis=1)
    p_adj = (null_max[:, None] >= stat[0][None, :]).mean(axis=0)
    p_adj[(Bm ** 2).sum(axis=0) <= 0] = 1.0
    return {"t": t[0], "p_adj": p_adj, "p_global": float(p_adj.min()), "q": int(Bm.shape[0]),
            "patterns": int(len(t)),
            "null_max_quantiles": {x: float(np.quantile(null_max, float(x)))
                                   for x in ("0.5", "0.9", "0.95", "0.99")}}


def wilson(k, n, level=0.95):
    """Wilson interval for a binomial proportion (Monte Carlo error of simulated rates)."""
    from statsmodels.stats.proportion import proportion_confint
    lo, hi = proportion_confint(k, n, alpha=1 - level, method="wilson")
    return float(lo), float(hi)


def adjust(p, method):
    """Holm ('holm') or Benjamini-Yekutieli ('fdr_by') adjusted p-values via statsmodels."""
    from statsmodels.stats.multitest import multipletests
    return multipletests(np.asarray(p, dtype=float), method=method)[1]
