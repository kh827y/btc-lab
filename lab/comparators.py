"""Methods that were measured on the benchmark and NOT adopted for promotion decisions.

They stay in the repository so the comparison can be re-run and so nobody re-introduces them
on the strength of their reputation. Measured behaviour is in docs/lab/BENCHMARK.md:

* Newey-West t-tests with normal critical values over-reject on overlapping labels.
* The stationary-bootstrap max-T (studentised Reality Check) promoted something false in
  roughly one search in eight at a nominal 5% on the lab's null worlds.
* The per-bar Rademacher (wild) max-T is the most powerful rule tested and holds its level
  when nothing is predictable, but it over-promotes unrelated configurations once a real
  effect is present, because other configurations' series are then serially correlated.

Not part of the protected core; tests cross-check the first two against statsmodels and arch.
"""
import math

import numpy as np


def auto_lags(n, overlap):
    """Newey-West bandwidth: at least the label overlap, otherwise the usual rate rule."""
    return int(max(overlap, math.floor(4.0 * (n / 100.0) ** (2.0 / 9.0))))


def nw_se(D, lags):
    """Newey-West (Bartlett kernel) standard error of column means. D is (n,) or (n, K)."""
    X = np.asarray(D, dtype=float)
    X = X.reshape(len(X), -1)
    X = X - X.mean(axis=0)
    n = len(X)
    lrv = (X * X).sum(axis=0) / n
    for j in range(1, min(lags, n - 1) + 1):
        lrv += 2.0 * (1.0 - j / (lags + 1.0)) * (X[j:] * X[:-j]).sum(axis=0) / n
    return np.sqrt(np.maximum(lrv, 0.0) / n)


def default_block(n_rows, overlap):
    """Expected block length for the stationary bootstrap: twice the label overlap or n^(1/3)."""
    return int(max(2 * (overlap + 1), math.ceil(n_rows ** (1.0 / 3.0)), 10))


def pw_block(d):
    """Politis-White (2004, corrected 2009) automatic block length via arch; None if unavailable."""
    try:
        from arch.bootstrap import optimal_block_length
        return float(optimal_block_length(np.asarray(d, dtype=float))["stationary"].iloc[0])
    except Exception:
        return None


def sb_counts(n, reps, block, rng):
    """Stationary-bootstrap resamples (Politis and Romano, 1994) as a (reps, n) count matrix."""
    jump = rng.random((reps, n)) < 1.0 / max(1.0, float(block))
    jump[:, 0] = True
    start = rng.integers(0, n, size=(reps, n))
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(jump, pos, 0), axis=1)
    idx = (np.take_along_axis(start, last, axis=1) + pos - last) % n
    flat = (idx + np.arange(reps)[:, None] * n).ravel()
    return np.bincount(flat, minlength=reps * n).reshape(reps, n).astype(np.float64)


def bootstrap_max_t(D, block, reps, seed, one_sided=False):
    """Single-step max-T with a stationary bootstrap of the joint (n, K) matrix.

    Recentred at the sample means and studentised by the bootstrap standard error: White's
    (2000) Reality Check in the studentised form of Hansen (2005), first step of Romano and
    Wolf (2005).
    """
    D = np.asarray(D, dtype=float)
    counts = sb_counts(len(D), reps, block, np.random.default_rng(seed)) / len(D)
    mean = D.mean(axis=0)
    boot = counts @ D
    se = boot.std(axis=0, ddof=1)
    live = se > 1e-300
    safe = np.where(live, se, 1.0)
    t = np.where(live, mean / safe, 0.0)
    tb = np.where(live, (boot - mean) / safe, 0.0)
    stat, null = (t, tb) if one_sided else (np.abs(t), np.abs(tb))
    p_adj = (1.0 + (null.max(axis=1)[:, None] >= stat[None, :]).sum(axis=0)) / (reps + 1.0)
    p_adj[~live] = 1.0
    return {"t": t, "p_adj": p_adj, "p_global": float(p_adj.min())}


def wild_max_t(E, reps, seed):
    """Max-T under independent sign changes of every bar of a per-bar series E (n, K)."""
    E = np.asarray(E, dtype=float)
    norm = np.sqrt((E ** 2).sum(axis=0))
    norm = np.where(norm > 0, norm, np.inf)
    t = np.abs(E.sum(axis=0) / norm)
    signs = np.where(np.random.default_rng(seed).random((reps, len(E))) < 0.5, -1.0, 1.0)
    null = np.abs(signs @ E / norm).max(axis=1)
    return (1.0 + (null[:, None] >= t[None, :]).sum(axis=0)) / (reps + 1.0)
