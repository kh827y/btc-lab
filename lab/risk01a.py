"""RISK-01A: risk targets, proper scores, simple reference forecasts and score-difference tests.

Preparatory theory-and-simulation module. Nothing here is an accepted method, part of the
engine, or a statement about a market. Conventions:

* r[t] is the log return of daily bar t. A forecast issued at decision bar t uses r[:t + 1]
  only and concerns the next h bars, t + 1 .. t + h.
* Losses are lower-is-better. A loss difference d[t] = loss(reference) - loss(candidate) is
  positive where the candidate is better; the "upper" tail of a test favours the candidate.
"""
import functools
import math

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy import fft as sfft
from scipy import stats
from scipy.signal import lfilter

from . import risk01a_worlds as W
from .decision import brier, log_score, pinball

HORIZONS = (7, 28, 56, 90)
BARS = (365, 700, 1065, 1500, 2500)
NOMINAL = 0.05
LEVELS = np.arange(1, 20) / 20.0              # quantile grid of a distribution forecast: 0.05 .. 0.95
TARGETS = ("rv", "mdd", "min")
QLEVEL = {"rv": 0.90, "mdd": 0.90, "min": 0.10}       # the risk tail of each target
EVENT_LEVEL = {"rv": 0.80, "mdd": 0.80, "min": 0.20}  # training quantile that defines the event threshold
SCALE_POWER = {"rv": 1.0, "mdd": 0.5, "min": 0.5}     # target scale as a power of the variance forecast
POINT_SCORES = ("mse_log", "qlike")
GRID_SCORES = ("pinball", "brier", "log", "crps")
TS = tuple([("rv", s) for s in POINT_SCORES] + [(t, s) for t in TARGETS for s in GRID_SCORES])
TS_NAMES = tuple(f"{t}/{s}" for t, s in TS)
VREFS = ("uncond", "roll28", "roll90", "roll365", "ewma94", "ewma97", "garch", "har")
PREFS = VREFS + tuple(f"c:{v}" for v in VREFS)      # point references: raw, and calibrated to the score
DREFS = tuple(["emp", "emp365"] + [f"imp:{v}" for v in VREFS] + [f"fhs:{v}" for v in VREFS])
ROLL = {"roll28": 28, "roll90": 90, "roll365": 365}
EWMA = {"ewma94": 0.94, "ewma97": 0.97}
MIN_BATCHES = 4                               # fewer independent pieces: the statistic is refused
Z95 = 1.6448536269514722


# -- targets ---------------------------------------------------------------------------------------------
def log_price(r):
    return np.cumsum(np.asarray(r, dtype=float))


def realised_variance(r, h, lag=0):
    """RV[t] = sum of r[u]^2 over u = t+lag+1 .. t+lag+h. NaN where the window is incomplete."""
    r = np.asarray(r, dtype=float)
    n = len(r)
    out = np.full(n, np.nan)
    m = n - lag - h
    if m > 0:
        c = np.concatenate([[0.0], np.cumsum(r * r)])
        out[:m] = c[lag + h + 1:lag + h + 1 + m] - c[lag + 1:lag + 1 + m]
    return out


def forward_min(r, h, lag=0):
    """MIN[t] = min over k = 1..h of the log move from close t+lag to close t+lag+k.

    The same label as lab.engine.target(kind="forward_min_return"); it can be positive."""
    lp = log_price(r)
    n = len(lp)
    out = np.full(n, np.nan)
    m = n - lag - h
    if m > 0:
        out[:m] = sliding_window_view(lp[lag + 1:], h).min(axis=1)[:m] - lp[lag:lag + m]
    return out


def max_drawdown(r, h, lag=0):
    """MDD[t] = max over 0 <= j <= k <= h of log close(t+lag+j) - log close(t+lag+k) >= 0."""
    lp = log_price(r)
    n = len(lp)
    out = np.full(n, np.nan)
    m = n - lag - h
    if m > 0:
        w = sliding_window_view(lp[lag:], h + 1)[:m]
        out[:m] = (np.maximum.accumulate(w, axis=1) - w).max(axis=1)
    return out


TARGET_FN = {"rv": realised_variance, "mdd": max_drawdown, "min": forward_min}


@functools.lru_cache(maxsize=None)
def _walk_table(paths=100_000, chunk=25_000):
    """Standardised MIN and MDD of a driftless Gaussian random walk, by simulation on one fixed
    development seed (stream `table`, seed 0): {target: (len(HORIZONS), len(LEVELS))}, in units of
    the h-bar standard deviation."""
    g = W.rng("table", 0)
    hmax = max(HORIZONS)
    vals = {"min": [], "mdd": []}
    for _ in range(paths // chunk):
        cs = np.cumsum(g.standard_normal((chunk, hmax)), axis=1)
        run_min = np.minimum.accumulate(cs, axis=1)
        peak = np.maximum(np.maximum.accumulate(cs, axis=1), 0.0)
        run_dd = np.maximum.accumulate(peak - cs, axis=1)
        vals["min"].append(np.stack([run_min[:, h - 1] / math.sqrt(h) for h in HORIZONS]))
        vals["mdd"].append(np.stack([run_dd[:, h - 1] / math.sqrt(h) for h in HORIZONS]))
    return {k: np.quantile(np.concatenate(v, axis=1), LEVELS, axis=1).T for k, v in vals.items()}


def standard_quantiles(target, h):
    """Quantile grid of the target under constant Gaussian volatility, per unit of the target's
    scale: RV / (h-bar variance) is chi-square(h) / h; MIN and MDD / (h-bar volatility) by table."""
    if target == "rv":
        return stats.chi2.ppf(LEVELS, h) / h
    return _walk_table()[target][HORIZONS.index(h)]


# -- scores ----------------------------------------------------------------------------------------------
def qlike(y, f):
    """QLIKE loss y/f - log(y/f) - 1 >= 0 of a variance forecast f for a realised variance y."""
    ratio = np.asarray(y, dtype=float) / np.asarray(f, dtype=float)
    return ratio - np.log(ratio) - 1.0


def mse_log(y, u):
    """Squared error of a forecast u of log(y)."""
    return (np.log(np.asarray(y, dtype=float)) - np.asarray(u, dtype=float)) ** 2


def grid_cdf(Q, c):
    """P(Y <= c) under the quantile grid Q (rows, len(LEVELS)), linear between grid points.

    Beyond the grid half of the outer tail mass is assigned: 0.025 below the 5% quantile and
    0.975 above the 95% quantile, so a probability is never 0 or 1."""
    Q = np.asarray(Q, dtype=float)
    c = np.broadcast_to(np.asarray(c, dtype=float), Q.shape[:1])
    k = (Q < c[:, None]).sum(axis=1)
    j = len(LEVELS)
    lo = np.clip(k - 1, 0, j - 1)
    hi = np.clip(k, 0, j - 1)
    rows = np.arange(len(Q))
    q0, q1 = Q[rows, lo], Q[rows, hi]
    with np.errstate(divide="ignore", invalid="ignore"):
        w = np.where(q1 > q0, (c - q0) / (q1 - q0), 0.0)
    inner = LEVELS[lo] + (LEVELS[hi] - LEVELS[lo]) * w
    return np.where(k == 0, 0.5 * LEVELS[0], np.where(k == j, 1.0 - 0.5 * (1.0 - LEVELS[-1]), inner))


def grid_losses(target, Q, y, threshold, scale=None):
    """Losses of a distribution forecast given as a quantile grid, optionally rescaled by a
    positive factor per row: {"pinball", "brier", "log", "crps"} -> (rows,).

    pinball: at QLEVEL[target]. brier/log: for the event beyond `threshold` in the risk direction.
    crps: twice the mean pinball loss over the grid (a quadrature of the CRPS integral)."""
    Q = np.asarray(Q, dtype=float)
    y = np.asarray(y, dtype=float)
    thr = np.broadcast_to(np.asarray(threshold, dtype=float), y.shape)
    if scale is not None:
        scale = np.asarray(scale, dtype=float)
        Q = Q * scale[:, None]
    below = grid_cdf(Q, thr)
    if target == "min":
        p, event = below, y < thr
    else:
        p, event = 1.0 - below, y > thr
    j = int(np.argmin(np.abs(LEVELS - QLEVEL[target])))
    return {"pinball": pinball(Q[:, j], y, LEVELS[j]),
            "brier": brier(p, event),
            "log": log_score(p, event),
            "crps": 2.0 * pinball(Q, y[:, None], LEVELS[None, :]).mean(axis=1)}


# -- reference forecasts ---------------------------------------------------------------------------------
def refit_bars(n, origin, refit):
    return list(range(origin, n, refit))


def garch_fit(x, start=None):
    """(omega, alpha, beta) of a zero-mean Gaussian GARCH(1,1), quasi-maximum likelihood by the
    pinned `arch` package, optionally started at an earlier estimate. None when the optimiser
    fails or the estimate is not usable."""
    from arch import arch_model
    usable = start is not None and start[0] > 0 and start[1] > 0 and start[2] > 0 and start[1] + start[2] < 0.999
    sv = np.array([start[0] * 1e4, start[1], start[2]]) if usable else None
    try:
        res = arch_model(100.0 * np.asarray(x, dtype=float), mean="Zero", vol="GARCH", p=1, q=1,
                         dist="normal", rescale=False).fit(disp="off", show_warning=False, starting_values=sv)
        w, a, b = (float(v) for v in res.params)
    except Exception:                     # any optimiser failure is a counted fallback, never a crash
        return None
    if res.convergence_flag != 0 or not all(map(math.isfinite, (w, a, b))) or w <= 0 or a < 0 or b < 0:
        return None
    return w / 1e4, a, b


def garch_forecasts(r, origin, refit, horizons=HORIZONS):
    """Aggregated h-bar variance forecasts of GARCH(1,1), refitted on r[:m] at every refit bar m.

    Bars before `origin` use the first fit (in sample; they are never evaluated). Returns
    ((len(horizons), n) array, number of fits that fell back to the previous parameters)."""
    r = np.asarray(r, dtype=float)
    n = len(r)
    r2 = r * r
    s2 = float(r2[:origin].mean())
    par, fallbacks, last = (0.02 * s2, 0.08, 0.90), 0, None
    w_t, a_t, b_t = np.empty(n), np.empty(n), np.empty(n)
    start = 0
    for m in refit_bars(n, origin, refit):
        fit = garch_fit(r[:m], last)
        if fit is None:
            fallbacks += 1
        else:
            par = last = fit
        w_t[start:], a_t[start:], b_t[start:] = par
        start = m + refit
    wl, al, bl, xl = w_t.tolist(), a_t.tolist(), b_t.tolist(), r2.tolist()
    v1 = [0.0] * n
    v = s2
    for t in range(n):                    # v1[t] = variance of bar t + 1 given bars <= t
        v = wl[t] + al[t] * xl[t] + bl[t] * v
        v1[t] = v
    v1 = np.asarray(v1)
    p = a_t + b_t
    out = np.empty((len(horizons), n))
    for i, h in enumerate(horizons):
        with np.errstate(divide="ignore", invalid="ignore"):
            lr = w_t / (1.0 - p)
            stat = h * lr + (v1 - lr) * (1.0 - p ** h) / (1.0 - p)
        out[i] = np.where(p < 0.999, stat, h * v1 + w_t * h * (h - 1) / 2.0)
    return out, fallbacks


def _rolling_mean(c, t1, width):
    lo = np.maximum(t1 - width, 0)
    return (c[t1] - c[lo]) / (t1 - lo)


def variance_states(r):
    """One-bar variance state of the flat references at every bar: {name: (n,)}."""
    r = np.asarray(r, dtype=float)
    r2 = r * r
    c = np.concatenate([[0.0], np.cumsum(r2)])
    t1 = np.arange(1, len(r) + 1)
    out = {"uncond": c[1:] / t1}
    for name, width in ROLL.items():
        out[name] = _rolling_mean(c, t1, width)
    init = float(r2[:28].mean())
    for name, lam in EWMA.items():
        out[name] = lfilter([1.0 - lam], [1.0, -lam], r2, zi=[lam * init])[0]
    return out


def har_forecasts(r, origin, refit, horizons=HORIZONS):
    """Direct h-bar HAR on daily squared returns: RV_h on (1, last day, 7-day mean, 28-day mean),
    least squares on targets complete at each refit bar, floored at a tenth of the
    unconditional forecast."""
    r = np.asarray(r, dtype=float)
    n = len(r)
    r2 = r * r
    c = np.concatenate([[0.0], np.cumsum(r2)])
    t1 = np.arange(1, n + 1)
    unit = float(r2[:origin].mean())
    X = np.column_stack([np.ones(n), r2 / unit, _rolling_mean(c, t1, 7) / unit, _rolling_mean(c, t1, 28) / unit])
    floor = 0.1 * c[1:] / t1
    out = np.empty((len(horizons), n))
    for i, h in enumerate(horizons):
        y = realised_variance(r, h) / unit
        start = 0
        for m in refit_bars(n, origin, refit):
            rows = slice(27, m - h)
            beta = np.linalg.lstsq(X[rows], y[rows], rcond=None)[0]
            out[i, start:] = X[start:] @ beta * unit
            start = m + refit
        out[i] = np.maximum(out[i], h * floor)
    return out


def variance_forecasts(r, origin, refit=365, horizons=HORIZONS):
    """Forecasts of RV over the next h bars from every simple reference: ({name: (H, n)}, info)."""
    hs = np.asarray(horizons, dtype=float)[:, None]
    F = {k: hs * v[None, :] for k, v in variance_states(r).items()}
    F["garch"], fallbacks = garch_forecasts(r, origin, refit, horizons)
    F["har"] = har_forecasts(r, origin, refit, horizons)
    return {k: F[k] for k in VREFS}, {"garch_fallbacks": fallbacks}


def log_calibrated(F, y, h):
    """Forecast of log(y) from a forecast F of its mean: log F plus the expanding mean of the
    past errors log y[s] - log F[s] over windows complete at t (s <= t - h). Squared error on a
    logarithm elicits the mean of the logarithm, which lies below the logarithm of the mean."""
    lf = np.log(F)
    e = np.where(np.isfinite(y), np.log(np.where(np.isfinite(y), y, 1.0)) - lf, 0.0)
    cum = np.cumsum(e)
    n = len(lf)
    b = np.zeros(n)
    b[h:] = cum[:n - h] / np.arange(1, n - h + 1)
    return lf + b


def mean_calibrated(F, y, h):
    """Forecast F times the expanding mean of the past ratios y[s] / F[s] over windows complete
    at t (s <= t - h): the constant rescaling that QLIKE rewards, estimated causally."""
    ratio = np.where(np.isfinite(y), np.where(np.isfinite(y), y, 1.0) / F, 0.0)
    cum = np.cumsum(ratio)
    n = len(F)
    k = np.ones(n)
    k[h:] = cum[:n - h] / np.arange(1, n - h + 1)
    return F * k


def expanding_quantiles(Z, counts):
    """Empirical quantiles (LEVELS, linear interpolation) of Z[c, :L] for each column c and each
    prefix length L in `counts`: (len(counts), C, len(LEVELS)). Z is (C, n); one sort per column."""
    Z = np.ascontiguousarray(Z, dtype=float)
    order = np.argsort(Z, axis=1, kind="stable")
    sz = np.take_along_axis(Z, order, axis=1)
    out = np.empty((len(counts), Z.shape[0], len(LEVELS)))
    for k, L in enumerate(counts):
        cnt = np.cumsum(order < L, axis=1, dtype=np.int32)
        pos = LEVELS * (L - 1)
        lo = np.floor(pos).astype(int)
        frac = pos - lo
        hi = np.minimum(lo + 1, L - 1)
        for c in range(Z.shape[0]):
            i0 = np.searchsorted(cnt[c], lo + 1)
            i1 = np.searchsorted(cnt[c], hi + 1)
            out[k, c] = sz[c, i0] * (1.0 - frac) + sz[c, i1] * frac
    return out


def quantile_refs(target, y, F, h, origin, refresh=28):
    """Distribution references for one target and horizon over the bars origin .. n-1.

    {name: (n - origin, len(LEVELS))}. `emp`: expanding empirical quantiles of past outcomes;
    `emp365`: of the last 365 completed outcomes; `imp:<v>`: the scale implied by variance
    reference v times the Gaussian constant-volatility quantiles; `fhs:<v>`: that scale times the
    expanding empirical quantiles of past outcomes divided by their own forecast scale.
    Empirical quantiles are refreshed every `refresh` bars from outcomes complete at the refresh."""
    n = len(y)
    power = SCALE_POWER[target]
    scale = np.stack([F[v] ** power for v in VREFS])                    # (V, n)
    marks = np.arange(origin, n, refresh)
    counts = marks - h + 1                                               # outcomes complete at each mark
    which = (np.arange(origin, n) - origin) // refresh
    with np.errstate(invalid="ignore"):
        Z = np.concatenate([y[None, :], y[None, :] / scale])
    eq = expanding_quantiles(Z, counts)                                  # (K, 1 + V, J)
    out = {"emp": eq[which, 0]}
    if counts.min() >= 365:
        roll = np.quantile(y[counts[:, None] - 365 + np.arange(365)[None, :]], LEVELS, axis=1).T
    else:
        roll = np.stack([np.quantile(y[max(0, L - 365):L], LEVELS) for L in counts])
    out["emp365"] = roll[which]
    std = standard_quantiles(target, h)
    for i, v in enumerate(VREFS):
        s = scale[i, origin:, None]
        out[f"imp:{v}"] = s * std[None, :]
        out[f"fhs:{v}"] = s * eq[which, 1 + i]
    return {d: out[d] for d in DREFS}


def base_vref(name):
    """The variance reference whose errors calibrate a nested candidate built on reference `name`."""
    if ":" in name:
        return name.split(":", 1)[1]
    return {"emp": "uncond", "emp365": "roll365"}.get(name, name)


def references(r, origin, refit=365, refresh=28, horizons=HORIZONS):
    """Targets, thresholds and every reference forecast of one path."""
    r = np.asarray(r, dtype=float)
    F, info = variance_forecasts(r, origin, refit, horizons)
    Y = {t: np.stack([TARGET_FN[t](r, h) for h in horizons]) for t in TARGETS}
    # Point forecasts by name: FQ for QLIKE (a forecast of the mean), U for squared log error (a
    # forecast of the mean logarithm). "c:<v>" is reference v calibrated to that score.
    FQ, U = dict(F), {v: np.log(F[v]) for v in VREFS}
    for v in VREFS:
        FQ[f"c:{v}"] = np.stack([mean_calibrated(F[v][i], Y["rv"][i], h) for i, h in enumerate(horizons)])
        U[f"c:{v}"] = np.stack([log_calibrated(F[v][i], Y["rv"][i], h) for i, h in enumerate(horizons)])
    thr = {t: np.array([np.quantile(Y[t][i, :origin - h + 1], EVENT_LEVEL[t]) for i, h in enumerate(horizons)])
           for t in TARGETS}
    Q = {t: [quantile_refs(t, Y[t][i], {v: F[v][i] for v in VREFS}, h, origin, refresh)
             for i, h in enumerate(horizons)] for t in TARGETS}
    return {"Y": Y, "F": F, "FQ": FQ, "U": U, "thr": thr, "Q": Q, "info": info, "origin": origin}


def gamma_hat(F, y, z, origin, h):
    """Slope of log(y/F) on a feature over the history windows complete at `origin`, and the
    feature mean it is centred on: the frozen coefficient of a nested candidate F * exp(g*(z - m))."""
    rows = slice(28, origin - h + 1)
    e = np.log(y[rows]) - np.log(F[rows])
    x = z[rows]
    m = float(x.mean())
    xc = x - m
    den = float(xc @ xc)
    return (float(xc @ (e - e.mean())) / den if den > 0 else 0.0), m


def qlike_per_bar(r2, fa, fb, a, b, h):
    """Exact regrouping of QLIKE differences over realisation bars.

    d[t] = qlike(y[t], fb[t]) - qlike(y[t], fa[t]) = y[t] * w[t] + g[t] with w = 1/fb - 1/fa and
    g = log(fb/fa), because QLIKE is linear in the realised variance y[t] = sum of r2 over
    t+1 .. t+h. For decision bars a <= t < b the same total is the sum over bars u = a+1 .. b+h-1
    of D[u] = r2[u] * sum(w[t]) + sum(g[t]) / h, both sums over max(a, u-h) <= t <= min(b-1, u-1).
    Given the past, D[u] is noisy only through the single squared return r2[u].
    fa, fb: (b - a, C). Returns (b - a + h - 1, C)."""
    w = 1.0 / fb - 1.0 / fa
    g = np.log(fb / fa)
    zero = np.zeros((1,) + w.shape[1:])
    cw = np.concatenate([zero, np.cumsum(w, axis=0)])
    cg = np.concatenate([zero, np.cumsum(g, axis=0)])
    u = np.arange(a + 1, b + h)
    lo = np.maximum(a, u - h) - a
    hi = np.minimum(b - 1, u - 1) - a + 1
    return r2[u][:, None] * (cw[hi] - cw[lo]) + (cg[hi] - cg[lo]) / h


# -- tests of a mean loss difference ---------------------------------------------------------------------
TESTS = {"hln": ("hln",), "nw1": ("nw", 1.0), "nw3": ("nw", 3.0),
         "fb02": ("fb", 0.2), "fb05": ("fb", 0.5), "fb10": ("fb", 1.0),
         "bm12h1": ("bm", 12, 1), "bm12": ("bm", 12, 2), "bm8": ("bm", 8, 2), "bm4": ("bm", 4, 2),
         "sub": ("sub",), "iid": ("iid",)}
FAMILIES = {"nw": ("nw1", "nw3"), "fb": ("fb02", "fb05", "fb10"), "bm": ("bm12h1", "bm12", "bm8", "bm4")}
ALWAYS = ("hln", "sub")
TUNE_TESTS = ALWAYS + FAMILIES["nw"] + FAMILIES["fb"] + FAMILIES["bm"]
PB_ALWAYS = ("iid",)
PB_FAMILIES = {"fb": FAMILIES["fb"], "bm": ("bm12", "bm8", "bm4")}
PB_TUNE_TESTS = PB_ALWAYS + PB_FAMILIES["fb"] + PB_FAMILIES["bm"]


def kv_cv95(b):
    """One-sided 5% critical value of the fixed-b t statistic with the Bartlett kernel and
    bandwidth b * sample size (Kiefer and Vogelsang 2005, cubic fit; checked by simulation in
    tests/test_lab_risk01a.py)."""
    return 1.6449 + 2.1859 * b + 0.3142 * b * b - 0.3427 * b ** 3


def autocovariances(X, maxlag=None):
    """Biased autocovariances of the columns of X (rows in time order) at lags 0 .. maxlag
    (default P - 1). Zero padding by at least maxlag keeps the circular sums exact."""
    P = X.shape[0]
    maxlag = P - 1 if maxlag is None else min(int(maxlag), P - 1)
    nfft = sfft.next_fast_len(P + maxlag, real=True)
    f = sfft.rfft(X - X.mean(axis=0), nfft, axis=0)
    return sfft.irfft(f.real ** 2 + f.imag ** 2, nfft, axis=0)[:maxlag + 1] / P


def score_tests(D, h, names):
    """t statistics of H0: mean(D) = 0 for each column of D (P, C), by each named test.

    Returns {name: (t, crit, code)}: t (C,) with NaN where refused, the one-sided 5% critical
    value, and code (C,): 0 computed, 1 refused by the design (too few independent pieces),
    2 refused numerically (degenerate series or a non-positive variance estimate).

    hln   Diebold-Mariano with a truncated kernel of h-1 lags and the small-sample factor and
          Student critical value of Harvey, Leybourne and Newbold.
    nw    Bartlett long-run variance, bandwidth ceil(m*h) + 1, normal critical value.
    fb    Bartlett long-run variance, bandwidth max(ceil(b*P), 2h) capped at P, fixed-b critical
          value at the realised bandwidth share.
    bm    means of k = min(K, P // L) consecutive batches of L = max(m*h, P // K) rows (the latest
          rows), Student t(k-1).
    sub   every h-th row counted back from the last (non-overlapping windows), Student t.
    iid   sum / sqrt(sum of squares), normal: valid only for a martingale difference series.
    """
    D = np.asarray(D, dtype=float)
    P, C = D.shape
    mean = D.mean(axis=0)
    lags = [0]
    for k in names:
        spec = TESTS[k]
        if spec[0] == "hln":
            lags.append(min(h - 1, P - 1))
        elif spec[0] == "nw":
            lags.append(min(P, int(math.ceil(spec[1] * h)) + 1) - 1)
        elif spec[0] == "fb":
            lags.append(min(P, max(int(math.ceil(spec[1] * P)), 2 * h)) - 1)
    need_ac = len(lags) > 1
    if need_ac:
        ac = autocovariances(D, max(lags))
        k1 = np.arange(1, len(ac))[:, None]
        s1 = np.concatenate([np.zeros((1, C)), np.cumsum(ac[1:], axis=0)])              # s1[L] = sum lags 1..L
        s2 = np.concatenate([np.zeros((1, C)), np.cumsum(k1 * ac[1:], axis=0)])
        flat = ac[0] <= 1e-300
    else:
        flat = D.var(axis=0) <= 1e-300
    cs = None
    out = {}

    def finish(t, crit, bad):
        code = np.where(bad, 2, 0).astype(np.int8)
        return np.where(bad, np.nan, t), float(crit), code

    def refused():
        return np.full(C, np.nan), float("nan"), np.ones(C, dtype=np.int8)

    for name in names:
        spec = TESTS[name]
        kind = spec[0]
        with np.errstate(divide="ignore", invalid="ignore"):
            if kind == "hln":
                lags = min(h - 1, P - 1)
                corr = (P + 1 - 2 * h + h * (h - 1) / P) / P
                if corr <= 0 or P < 3:
                    out[name] = refused()
                    continue
                v = ac[0] + 2.0 * s1[lags]
                t = mean / np.sqrt(v / P) * math.sqrt(corr)
                out[name] = finish(t, stats.t.ppf(1.0 - NOMINAL, P - 1), flat | ~(v > 0) | ~np.isfinite(t))
            elif kind in ("nw", "fb"):
                if kind == "nw":
                    M = min(P, int(math.ceil(spec[1] * h)) + 1)
                    crit = Z95
                else:
                    M = min(P, max(int(math.ceil(spec[1] * P)), 2 * h))
                    crit = kv_cv95(M / P)
                v = ac[0] + 2.0 * (s1[M - 1] - s2[M - 1] / M)
                t = mean / np.sqrt(v / P)
                out[name] = finish(t, crit, flat | ~(v > 0) | ~np.isfinite(t))
            elif kind == "bm":
                L = max(spec[2] * h, P // spec[1])
                k = min(spec[1], P // L)
                if k < MIN_BATCHES:
                    out[name] = refused()
                    continue
                if cs is None:
                    cs = np.concatenate([np.zeros((1, C)), np.cumsum(D, axis=0)])
                edges = P - L * np.arange(k, -1, -1)
                bm = (cs[edges[1:]] - cs[edges[:-1]]) / L
                sd = bm.std(axis=0, ddof=1)
                t = math.sqrt(k) * bm.mean(axis=0) / sd
                out[name] = finish(t, stats.t.ppf(1.0 - NOMINAL, k - 1), flat | ~(sd > 0) | ~np.isfinite(t))
            elif kind == "sub":
                x = D[np.arange(P - 1, -1, -h)[::-1]]
                k = len(x)
                if k < MIN_BATCHES:
                    out[name] = refused()
                    continue
                sd = x.std(axis=0, ddof=1)
                t = math.sqrt(k) * x.mean(axis=0) / sd
                out[name] = finish(t, stats.t.ppf(1.0 - NOMINAL, k - 1), flat | ~(sd > 0) | ~np.isfinite(t))
            elif kind == "iid":
                ss = (D * D).sum(axis=0)
                t = D.sum(axis=0) / np.sqrt(ss)
                out[name] = finish(t, Z95, flat | ~(ss > 0) | ~np.isfinite(t))
            else:
                raise ValueError(name)
    return out


def wilson(k, n):
    """Rate with its two-sided 95% Wilson interval."""
    if n <= 0:
        return {"k": int(k), "n": 0, "rate": None, "lo": None, "hi": None}
    z = 1.959963984540054
    p = k / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return {"k": int(k), "n": int(n), "rate": p, "lo": max(0.0, mid - half), "hi": min(1.0, mid + half)}
