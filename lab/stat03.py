"""STAT-03: inference method for the three rule classes of STAT-02. Synthetic study only.

Nothing here is used by `lab.engine`. The adapter an integration would call is
`lab.stat03_engine` (ICD-H); measurements are in docs/lab/results/stat03/. Measured rates are
properties of synthetic worlds, not guarantees on market data.

Random streams of this task are `numpy.random.default_rng([124, stream, seed])`. Seed blocks are
declared in docs/lab/results/stat03/SEEDS.md, which was committed before the first draw from a
tuning or reporting block.
"""
import hashlib
import math

import numpy as np
from scipy import special
from scipy.signal import lfilter

from . import engine as G
from . import inference as I
from . import stat02 as S2
from .access import Dataset
from .spec import used_features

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
STREAMS = {"randomise": 0, "family": 1, "world_resp": 10, "world_asym": 11, "world_respa": 12, "world_lev": 13,
           "world_svjump": 14}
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


# -- class of a rule ----------------------------------------------------------------------------------
RESPONSE_LAGS = 60                    # the scan looks at the return of each of this many latest bars
RESPONSE_WINDOWS = (5, 10, 20, 40, 80, 160, 320)   # and at sums over this many latest bars
RESPONSE_Z = 5.0                      # |correlation| x sqrt(rows) that marks a response in the scan
HOW = ("linear", "size", "sign")      # a response to the return, to its size, to its sign


def response_basis(r):
    """Regressors of the response scan of one return series: (B, B squared, labels).

    For the return, its absolute value and its sign: the value k bars earlier (k = 0 .. 59) and
    the sum over the latest K bars (K of RESPONSE_WINDOWS). labels[j] = (how, lag, window). A bar
    without a return contributes zero to the regressors that contain it and nothing else.
    """
    r = np.asarray(r, dtype=float)
    n = len(r)
    ok = np.isfinite(r)
    ok[:1] = False
    x = np.where(ok, r, 0.0)
    cols, labels = [], []
    idx = np.arange(1, n + 1)
    for how, f in zip(HOW, (x, np.abs(x), np.sign(x))):
        for k in range(RESPONSE_LAGS):
            b = np.zeros(n)
            b[k:] = f[:n - k]
            cols.append(b)
            labels.append((how, k, 1))
        cs = np.concatenate([[0.0], np.cumsum(f)])
        for window in RESPONSE_WINDOWS:
            cols.append(cs[idx] - cs[np.clip(idx - window, 0, None)])
            labels.append((how, 0, window))
    B = np.column_stack(cols)
    B2 = B * B
    # The last entry remembers what was already computed with this basis (`response_scan`,
    # `_stat02_class`): the rules of a family share their inputs, and a result is a function of
    # the content of the inputs only, so remembering it changes no number.
    return B, B2, labels, B[RESPONSE_LAGS:].sum(axis=0), B2[RESPONSE_LAGS:].sum(axis=0), {}


def _content(x):
    """Key of the content of a series."""
    x = np.ascontiguousarray(x, dtype=float)
    return len(x), hashlib.blake2b(x.tobytes(), digest_size=16).digest()


def response_scan(x, basis):
    """(correlation, label, rows) of the strongest response of the changes of `x` in the scan.

    Rows before RESPONSE_LAGS and rows without a change of `x` are left out. A series that
    changes on fewer than 30 rows (an eligibility mask that only ends with the sample) is not
    scanned. Inputs only.
    """
    x = np.asarray(x, dtype=float)[:len(basis[0])]
    memo = basis[5] if len(basis) > 5 else None
    if memo is None:
        return _scan(x, basis)
    key = ("scan",) + _content(x)
    if key not in memo:
        memo[key] = _scan(x, basis)
    return memo[key]


def _scan(x, basis):
    B, B2, labels, sum_b, sum_b2 = basis[:5]
    change = np.concatenate([[np.nan], np.diff(x)])
    ok = np.isfinite(change)
    ok[:RESPONSE_LAGS] = False
    count = int(ok.sum())
    if count < 100:
        return 0.0, None, count
    c = np.where(ok, change, 0.0)
    if np.count_nonzero(c) < 30:
        return 0.0, None, count
    c = (c - c.sum() / count) * ok
    cc = float(c @ c)
    if cc <= 0:
        return 0.0, None, count
    if count == len(B) - RESPONSE_LAGS:          # every row is used: the sums are those of the basis
        var = sum_b2 - sum_b ** 2 / count
    else:
        use = ok.astype(float)
        var = use @ B2 - (use @ B) ** 2 / count
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.where(var > 1e-300, (c @ B) / np.sqrt(cc * var), 0.0)
    j = int(np.argmax(np.abs(corr)))
    return float(corr[j]), labels[j], count


def _stat02_class(n, series, raw, basis):
    """`lab.stat02.classify`, remembered with the basis of the same returns: it is a function of
    the sources the rule reads, its target, and the content of its signal, mask and raw inputs."""
    memo = basis[5] if basis is not None and len(basis) > 5 else None
    if memo is None:
        return S2.classify(n, series, raw)
    used, rows = used_features(n), len(series["r"])
    key = ("stat02", tuple(f["source"] for f in n["features"] if f["name"] in used), n["target"]["source"],
           _content(series["signal"]), _content(series["eligible"].astype(float)),
           tuple(_content(x[:rows]) for x in raw or []))
    if key not in memo:
        memo[key] = S2.classify(n, series, raw)
    return memo[key]


def classify(n, series, raw=None, basis=None):
    """{"class", "response", "lag", "how", "window", "quiet", "reason"} of a rule on one dataset.

    The classes are those of `lab.stat02.classify`, and everything that function calls responsive
    or price_path keeps its class. A rule it calls exogenous is scanned further: the signal, the
    eligibility mask and every raw input are checked for a response to the return, to its size
    and to its sign at lags 0 .. 59 and over windows of up to 320 bars, and the rule is
    responsive if any of these reaches max(RESPONSE_CORR, RESPONSE_Z / sqrt(rows)). So a response
    that arrives ten bars later, one to the size or the sign of a return, one spread over many
    bars and one that reaches the rule through its eligibility mask are seen; a response weaker
    than that threshold is not. Only inputs are used, never a return that follows a decision.
    `basis` is `response_basis(series["r"])` when the caller already has it.
    """
    first = _stat02_class(n, series, raw, basis)
    out = dict(first, how="linear" if first["class"] == "responsive" else None, window=1, stage="stat02")
    if first["class"] != "exogenous":
        return out
    r = series["r"]
    basis = response_basis(r) if basis is None else basis
    tested = [series["signal"], series["eligible"].astype(float)]
    for v in raw or []:                   # a raw column that is the signal itself is scanned once
        if not (len(v) >= len(r) and np.array_equal(v[:len(r)], tested[0], equal_nan=True)):
            tested.append(v[:len(r)])
    for x in tested:
        corr, label, count = response_scan(x, basis)
        if label is not None and abs(corr) >= max(I.RESPONSE_CORR, RESPONSE_Z / math.sqrt(count)):
            how, lag, window = label
            where = f"{lag} bars earlier" if window == 1 else f"of the latest {window} bars"
            return {"class": "responsive", "response": corr, "lag": lag, "how": how, "window": window,
                    "quiet": False, "stage": "scan",
                    "reason": f"an input follows the {how} return {where} (correlation {corr:+.2f})"}
    return out


# -- volatility known in advance ----------------------------------------------------------------------
LAMBDA = 0.94                         # decay of the causal variance of returns (per bar)
_VARIANCE = {}                        # the latest results of `causal_variance`, by content of the returns


def causal_variance(r, lam=LAMBDA):
    """v[s]: exponentially weighted variance of the returns before bar s, never bar s itself.

    Each return is measured from the mean of the returns before it, so nothing later than bar
    s - 1 enters v[s]. Bars without a return carry no weight. Bar 0 of a series has no return.
    The first bars, before any return is known, take the first value that exists. The result
    is remembered by the content of `r`: every rule of one price path asks for the same one.
    """
    r = np.asarray(r, dtype=float)
    key = (lam, len(r), hash(r.tobytes()))
    if key in _VARIANCE:
        return _VARIANCE[key]
    v = _causal_variance(r, lam)
    v.setflags(write=False)
    if len(_VARIANCE) >= 16:
        _VARIANCE.clear()
    _VARIANCE[key] = v
    return v


def _causal_variance(r, lam):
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
def scaled_weights(tr, mode="sign", vol=True, lam=LAMBDA, lam_w=0.99, centre=False):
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
    factor is known before the bar. Rescaling moves the mean of the weights whenever their size
    or the volatility goes with their sign (a rule that is on when volatility is high); with
    `centre` the mean of the rescaled weights of the earlier bars is taken off again, so that
    the weights of a batch sum to about zero and the forward means do not tie batches together.
    """
    w = I.Trial.weights(tr)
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
    if centre:
        seen = np.arange(len(b))
        b = b - np.divide(np.cumsum(b) - b, seen, out=np.zeros(len(b)), where=seen > 0)
    return b


def scaled_test(tr, mode="sign", vol=True, rule=None, q_min=None, lam=LAMBDA, lam_w=0.99, alloc="forward",
                centre=False):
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
    b = scaled_weights(tr, mode, vol, lam, lam_w, centre)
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
            "batch_bars": length, "sum": float(e.sum()), "eligible": not reasons, "reasons": reasons}


# -- the batch statistic of the candidate ---------------------------------------------------------------
# Chosen on tuning seeds (docs/lab/results/stat03/experiments/e02, e04, e06, e07): tranche weights over
# the root of the exponentially weighted mean of their own earlier squares, over the causal
# volatility of the return, with the mean of the earlier rescaled weights taken off again.
WEIGHTS = {"mode": "norm", "vol": True, "lam": LAMBDA, "lam_w": 0.90, "centre": True}


def batch_test(tr, rule=None, q_min=None):
    """Single test of a rule that is not a function of the price path: `scaled_test` with the
    weights of the candidate. The same statistic serves exogenous and responsive rules, so a
    response the classifier does not see meets a statistic that was built for responses."""
    return scaled_test(tr, rule=rule, q_min=q_min, **WEIGHTS)


class ScaledTrial(I.Trial):
    """A trial whose bar weights are those of the candidate, for functions written for
    `lab.inference.Trial` (the family test of STAT-02). The memory that sizes the batches stays
    that of the tranche weights, as in the single test."""

    def weights(self, centre="expanding"):
        if centre != "expanding":
            return I.Trial.weights(self, centre)
        return self.get(("w", "scaled"), lambda: scaled_weights(self, **WEIGHTS))

    def tau(self):
        return self.get("tau", lambda: I.memory(I.Trial.weights(self)))


# -- randomised price paths ---------------------------------------------------------------------------
MIN_ROWS = 100                        # fewer valid decisions than this: no test (as lab.sizemap)
SCHEMES = ("flip", "mammen", "perm", "block", "gjr", "sflip", "lflip")
BLOCK_BARS = 60                       # scheme "block": standardised returns are permuted inside windows
GJR_DEFAULT = (0.05, 0.05, 0.90)      # (alpha, gamma, beta) when the fit of scheme "gjr" fails


def warm_variance(dev, lam=LAMBDA, warm=30):
    """Exponentially weighted variance of the deviations before each bar, started from the mean
    square of the first `warm` deviations. Used to build reference paths only: it is not a
    quantity a decision could use, because the start looks at the first bars."""
    d2 = dev * dev
    v0 = float(d2[:warm].mean()) if len(d2) else 1.0
    v0 = v0 if v0 > 0 else 1.0
    return lfilter([0.0, 1.0 - lam], [1.0, -lam], d2, zi=[lam * v0])[0]


def gjr_fit(dev):
    """(alpha, gamma, beta) of a GJR-GARCH(1,1) of the deviations by quasi maximum likelihood."""
    try:
        from arch import arch_model
        scale = float(dev.std())
        res = arch_model(dev / scale, mean="Zero", vol="GARCH", p=1, o=1, q=1, rescale=False).fit(
            disp="off", show_warning=False)
        a, g, b = (float(res.params[k]) for k in ("alpha[1]", "gamma[1]", "beta[1]"))
        if np.isfinite([a, g, b]).all() and a >= 0 and b >= 0 and a + g >= 0 and a + g / 2 + b < 0.999:
            return a, g, b
    except Exception:           # a failed fit is not an error of the test: the default is used
        pass
    return GJR_DEFAULT


def gjr_variance(dev, a, g, b):
    """Variance path of the GJR recursion on observed deviations, with the sample variance as its
    long-run level."""
    n, level = len(dev), float(dev.var())
    omega = level * (1.0 - a - g / 2.0 - b)
    v = np.empty(n)
    v[0] = level
    for t in range(1, n):
        v[t] = omega + (a + g * (dev[t - 1] < 0)) * dev[t - 1] ** 2 + b * v[t - 1]
    return v, omega


def random_steps(r, reps, rng, scheme="flip"):
    """`reps` randomised series of bar returns that have the law of `r` if returns are
    unpredictable and the assumption of the scheme holds. Row order follows the draws of `rng`.

    flip    signs of the demeaned returns changed at random (STAT-02): exact if the conditional
            law of a return is symmetric about a constant mean; any volatility path.
    mammen  demeaned returns multiplied by a two-point variable with mean 0, variance 1 and third
            moment 1: keeps the third moment in expectation, not the law.
    perm    returns standardised by a variance path, the standardised returns permuted, the
            variance path kept in place: exact if the standardised shocks are exchangeable given
            the volatility (independent shocks of any shape, volatility not driven by them).
    block   the same with the permutation inside windows of BLOCK_BARS bars.
    gjr     a GJR-GARCH(1,1) fitted to the returns; its standardised shocks permuted and the
            variance regenerated from them: keeps skewed shocks and the leverage effect if the
            volatility follows that recursion.
    """
    r = np.asarray(r, dtype=float)
    n, mean = len(r), float(r.mean())
    dev = r - mean
    if scheme == "flip":
        return mean + np.where(rng.random((reps, n)) < 0.5, -1.0, 1.0) * dev
    if scheme == "mammen":
        lo, hi, p_lo = -(math.sqrt(5) - 1) / 2, (math.sqrt(5) + 1) / 2, (math.sqrt(5) + 1) / (2 * math.sqrt(5))
        return mean + np.where(rng.random((reps, n)) < p_lo, lo, hi) * dev
    if scheme in ("perm", "block"):
        sd = np.sqrt(warm_variance(dev))
        z = dev / sd
        if scheme == "perm":
            order = np.argsort(rng.random((reps, n)), axis=1)
        else:
            order = np.argsort(rng.random((reps, n)) + (np.arange(n) // BLOCK_BARS)[None, :], axis=1)
        return mean + sd[None, :] * z[order]
    if scheme == "gjr":
        a, g, b = gjr_fit(dev)
        v, omega = gjr_variance(dev, a, g, b)
        z = dev / np.sqrt(v)
        zs = z[np.argsort(rng.random((reps, n)), axis=1)]
        out = np.empty((reps, n))
        var = np.full(reps, v[0])
        for t in range(n):
            out[:, t] = np.sqrt(var) * zs[:, t]
            var = omega + (a + g * (zs[:, t] < 0)) * var * zs[:, t] ** 2 + b * var
        return mean + out
    if scheme in ("sflip", "lflip"):
        # Signs redrawn, sizes kept in place: every bar keeps |r - mean| and takes a new sign that
        # is positive with the share of positive signs among the observed bars of like size
        # ("sflip": five classes of the size relative to the variance path), or of like size and
        # like size of the next bar ("lflip": five by three classes, which keeps the leverage
        # effect as far as it shows in the next bar). The sizes, hence the whole volatility
        # path, stay exactly as observed; the skewness of the shocks stays because large and
        # small moves keep their own shares of falls.
        size = np.abs(dev) / np.sqrt(warm_variance(dev))
        group = np.searchsorted(np.quantile(size, [0.2, 0.4, 0.6, 0.8]), size)
        if scheme == "lflip":
            nxt = np.concatenate([size[1:], [np.median(size)]])
            group = group * 3 + np.searchsorted(np.quantile(nxt, [1 / 3, 2 / 3]), nxt)
        up = np.bincount(group, weights=(dev > 0).astype(float), minlength=group.max() + 1)
        share = (up + 0.5) / (np.bincount(group, minlength=group.max() + 1) + 1.0)
        return mean + np.where(rng.random((reps, n)) < share[group][None, :], 1.0, -1.0) * np.abs(dev)
    raise ValueError(scheme)


def price_returns(price):
    """Bar returns of a price without gaps, or None (nothing is interpolated)."""
    price = np.asarray(price, dtype=float)
    if len(price) < 3 or not np.isfinite(price).all() or (price <= 0).any():
        return None
    return np.diff(np.log(price))


def paths_from(price, steps):
    """Price paths that start at the first observed price and take the given bar returns."""
    start = np.zeros((len(steps), 1))
    return price[0] * np.exp(np.concatenate([start, np.cumsum(steps, axis=1)], axis=1))


# -- statistics of one trial that a randomised path can be given ---------------------------------------
def bar_stat(tr):
    """Causal sum over the root of its realised quadratic variation (lab.stat02.bar_t), or NaN
    when the trial has no test on this path: no varying position, or fewer than MIN_ROWS valid
    decisions."""
    if not tr.usable or tr.rows < MIN_ROWS or not tr.additive:
        return np.nan
    return S2.bar_t(tr)


def scaled_stat(mode="norm", vol=True, lam_w=0.90, centre=True):
    """The same with rescaled weights (`scaled_weights`); no batches, so nothing is designed on
    the path."""
    def stat(tr):
        if not tr.usable or tr.rows < MIN_ROWS or not tr.additive:
            return np.nan
        e = scaled_weights(tr, mode, vol, LAMBDA, lam_w, centre) * tr.forward_returns()
        v = float(e @ e)
        return float(e.sum() / math.sqrt(v)) if v > 0 else np.nan
    return stat


def path_statistics(specs, ds, paths, stat):
    """T[j, k]: statistic of spec k with the target price replaced by path j (NaN: no test there).
    All specs share one target price."""
    target = specs[0]["target"]["source"]
    T = np.full((len(paths), len(specs)), np.nan)
    for j, path in enumerate(paths):
        one = Dataset(ds.id, ds.t, {**ds.columns, target: path}, ds.meta)
        cache = {}
        for k, n in enumerate(specs):
            T[j, k] = stat(I.Trial(n, G.compute(n, one, cache=cache)))
    return T


def reference_p(obs, ref):
    """(standardised statistic, upper p, lower p) of an observed statistic in its reference law."""
    reps = len(ref)
    sd = float(np.std(ref, ddof=1)) if reps > 1 else 0.0
    z = float((obs - np.mean(ref)) / sd) if sd > 0 else 0.0
    return z, float((1 + (ref >= obs).sum()) / (reps + 1.0)), float((1 + (ref <= obs).sum()) / (reps + 1.0))


def recursive_test(specs, ds, seed, reps=99, scheme="flip", stat=bar_stat, rounds=4):
    """Randomisation test of rules that are functions of the target price, one result per spec.

    The reference law of a statistic is its value on randomised price paths with the rule
    recomputed on each. A path on which the trial has no test (`stat` returns NaN: the rule never
    varies there, or too few decisions) is not part of the reference law and is replaced by a
    further draw: the test is conditional on the event that decides whether a test is made, so a
    rule that is usable on few paths is not flattered. Up to `rounds` x `reps` paths are drawn;
    a spec whose reference law is still short of `reps` paths is not eligible.
    """
    price = np.asarray(ds.columns[specs[0]["target"]["source"]], dtype=float)
    r = price_returns(price)
    out = [{"t": 0.0, "p_upper": 1.0, "p_lower": 1.0, "p_two": 1.0, "eligible": False, "reasons": [],
            "paths": 0, "drawn": 0} for _ in specs]
    obs = path_statistics(specs, ds, [price], stat)[0]
    if r is None:
        for o in out:
            o["reasons"].append("price path: a bar without a price; the rule cannot be recomputed on "
                                "randomised paths")
        return out
    ref = [[] for _ in specs]
    gen = rng("randomise", seed)
    for _ in range(rounds):
        todo = [k for k in range(len(specs)) if np.isfinite(obs[k]) and len(ref[k]) < reps]
        if not todo:
            break
        T = path_statistics([specs[k] for k in todo], ds, paths_from(price, random_steps(r, reps, gen, scheme)), stat)
        for i, k in enumerate(todo):
            got = T[np.isfinite(T[:, i]), i]
            ref[k].extend(got[:reps - len(ref[k])].tolist())
            out[k]["drawn"] += reps
    for k, o in enumerate(out):
        o["paths"] = len(ref[k])
        if not np.isfinite(obs[k]):
            o["reasons"].append("no usable rows")
        elif len(ref[k]) < reps:
            o["reasons"].append(f"reference: the rule has a test on {len(ref[k])} of {o['drawn']} randomised "
                                f"paths, {reps} are required")
        else:
            z, up, lo = reference_p(obs[k], np.array(ref[k]))
            o.update(t=z, p_upper=up, p_lower=lo, p_two=min(1.0, 2.0 * min(up, lo)), eligible=True)
    return out


# -- family -------------------------------------------------------------------------------------------
def recursive_tier(specs, ds, seed, sides, reps, scheme, stat):
    """Price-path members of a family judged together: (adjusted p, standardised statistic, member
    has a test, reason).

    All members are recomputed on the same `reps` randomised paths, so their dependence is kept,
    and the largest standardised statistic over members gives p-values adjusted for the search
    (single-step max-T). A member is standardised by its own values on the paths where it has a
    test and counts as zero on the others: there it could not have been claimed. It takes part
    if it has a test on the observed path and on at least half of the randomised ones.
    """
    k = len(specs)
    p, z0, admitted, reasons = np.ones(k), np.zeros(k), np.zeros(k, dtype=bool), [None] * k
    price = np.asarray(ds.columns[specs[0]["target"]["source"]], dtype=float)
    r = price_returns(price)
    if r is None:
        return p, z0, admitted, ["price path: a bar without a price; the rule cannot be recomputed on "
                                 "randomised paths"] * k
    obs = path_statistics(specs, ds, [price], stat)[0]
    T = path_statistics(specs, ds, paths_from(price, random_steps(r, reps, rng("randomise", seed), scheme)), stat)
    have = np.isfinite(T)
    count = have.sum(axis=0)
    filled = np.where(have, T, 0.0)
    mean = filled.sum(axis=0) / np.maximum(count, 1)
    var = (np.where(have, (T - mean) ** 2, 0.0)).sum(axis=0) / np.maximum(count - 1, 1)
    sd = np.sqrt(var)
    admitted = np.isfinite(obs) & (2 * count >= reps) & (sd > 0)
    for j in range(k):
        if not np.isfinite(obs[j]):
            reasons[j] = "no usable rows"
        elif not admitted[j]:
            reasons[j] = (f"reference: the rule has a test on {int(count[j])} of {reps} randomised paths, "
                          f"{(reps + 1) // 2} are required")
    if not admitted.any():
        return p, z0, admitted, reasons
    m = np.flatnonzero(admitted)
    Z = np.where(have[:, m], (T[:, m] - mean[m]) / sd[m], 0.0)
    z_obs = (obs[m] - mean[m]) / sd[m]
    side = np.asarray(sides, dtype=float)[m]
    null = np.where(side == 0, np.abs(Z), Z * side).max(axis=1)
    own = np.where(side == 0, np.abs(z_obs), z_obs * side)
    p[m] = (1.0 + (null[:, None] >= own[None, :]).sum(axis=0)) / (reps + 1.0)
    z0[m] = z_obs
    return p, z0, admitted, reasons


def family_test(specs, series, ds=None, reps=1999, seed=0, sides=None, classes=None, exclude=(),
                two_sided=("responsive", "price_path"), paths=None, scheme=None, stat=None):
    """Selection-adjusted p-values of a declared family: the result of `lab.stat02.family_test`.

    Members that are not functions of the price path go through the tiered sign-flip test of
    STAT-02 unchanged, with the batch statistic of this module (`ScaledTrial`) in place of the
    causal sum. With `paths` > 0 price-path members form a tier of their own that is judged by
    that many randomised paths (`recursive_tier`); with `paths` = 0 they stay in the batch tiers
    like every other member. The level is shared between all tiers by their number of members.
    `two_sided` lists the classes whose members are tested two-sided whatever `sides` says;
    `exclude` lists classes that take no part. Sign patterns are drawn from [124, 1, seed] and
    randomised paths from [124, 0, seed].
    """
    k_all = len(specs)
    paths = FAMILY_PATHS if paths is None else paths
    scheme = SCHEME if scheme is None else scheme
    stat = PATH_STAT if stat is None else stat
    trials = [ScaledTrial(n, s) for n, s in zip(specs, series)]
    if classes is None:
        bases, classes = {}, []
        for n, s in zip(specs, series):
            key = (n["target"]["source"], len(s["r"]))
            if key not in bases:
                bases[key] = response_basis(s["r"])
            classes.append(classify(n, s, S2.sources(n, ds) if ds is not None else None, bases[key]))
    declared = np.zeros(k_all) if sides is None else np.array(sides, dtype=float)
    res = S2.family_test(specs, series, ds, reps, [NAMESPACE, STREAMS["family"], int(seed)], declared.copy(),
                         trials=trials, classes=classes,
                         exclude=tuple(exclude) + (("price_path",) if paths else ()),
                         two_sided=two_sided)
    p_adj, t, admitted = res["p_adj"].copy(), res["t"].copy(), res["admitted"].copy()
    length, reasons = res["length"].copy(), list(res["reasons"])
    in_batch = int(admitted.sum())
    price = [k for k in range(k_all) if classes[k]["class"] == "price_path"]
    if "price_path" in exclude or not paths:
        price = []
    usable = [k for k in price if trials[k].usable and not S2.path_reasons(trials[k])]
    for k in price:
        if k not in usable:
            reasons[k] = S2.path_reasons(trials[k])[0] if trials[k].usable else "no usable rows"
    tiers = []
    if usable and ds is None:
        for k in usable:
            reasons[k] = "price path: no dataset to recompute the rule on randomised paths"
    elif usable:
        for target in sorted({specs[k]["target"]["source"] for k in usable}):
            members = [k for k in usable if specs[k]["target"]["source"] == target]
            side = np.zeros(len(members)) if "price_path" in two_sided else declared[members]
            p, z, ok, why = recursive_tier([specs[k] for k in members], ds, seed, side, paths, scheme, stat)
            for i, k in enumerate(members):
                reasons[k] = why[i]
            tiers.append((members, p, z, ok))
    total = in_batch + sum(int(ok.sum()) for _, _, _, ok in tiers)
    if in_batch:
        p_adj[admitted] = np.minimum(1.0, p_adj[admitted] * total / in_batch)
    for members, p, z, ok in tiers:
        got = np.array(members)[ok]
        if len(got):
            p_adj[got] = np.minimum(1.0, p[ok] * total / len(got))
            t[got], admitted[got], length[got] = z[ok], True, -1
    return {"p_adj": p_adj, "t": t, "admitted": admitted, "length": length, "reasons": reasons,
            "classes": [c["class"] for c in classes], "tiers": res["tiers"], "members": int(admitted.sum())}


# -- constants of the candidate (chosen on tuning seeds; the reporting seeds never informed them) -------
SCHEME = "flip"                       # randomisation of the price path (see e05, e08)
PATH_STAT = scaled_stat(**{k: WEIGHTS[k] for k in ("mode", "vol", "lam_w", "centre")})
SINGLE_PATHS = 99                     # reference paths of the single test of a price-path rule
FAMILY_PATHS = 0                      # 0: price-path members of a family stay in the batch tiers (e08)


# -- tournament interface (ICD-F) ---------------------------------------------------------------------
def procedure(alpha=0.10, reps=1999, **options):
    """`family_test` as a tournament procedure: promoted means admitted and adjusted p <= alpha."""
    def run(specs, series, ds, seed):
        res = family_test(specs, series, ds, reps, seed, **options)
        return {"promoted": res["admitted"] & (res["p_adj"] <= alpha), "p_adj": res["p_adj"], "stat": res["t"]}
    return run


def single(alpha=0.10):
    """One prespecified hypothesis: the randomisation test for a price-path rule, the batch test
    for every other rule. A trial that is not eligible gets p = 1 and cannot be claimed."""
    def run(specs, series, ds, seed):
        t, p = np.zeros(len(specs)), np.ones(len(specs))
        for k, (n, s) in enumerate(zip(specs, series)):
            tr = I.Trial(n, s)
            if not tr.usable or S2.path_reasons(tr):
                continue
            if classify(n, s, S2.sources(n, ds))["class"] == "price_path":
                res = recursive_test([n], ds, seed, SINGLE_PATHS, SCHEME, PATH_STAT)[0]
            else:
                res = batch_test(tr)
            if res["eligible"]:
                t[k], p[k] = res["t"], res["p_two"]
        return {"promoted": p <= alpha, "p_adj": p, "stat": t}
    return run


# Pipelines for `python -m lab.tournament --pipeline lab.stat03:<name>`.
#   pipeline          every class takes part; undirected families are tested two-sided
#   pipeline_refuse   members of class responsive take no part (what reading R1 gives while no
#                     one-sided test of a responsive rule is validated for its cell)
VARIANTS = {"pipeline": {}, "pipeline_refuse": {"exclude": ("responsive",)}}
_BUILT = {}


def __getattr__(name):
    if name in VARIANTS:
        if name not in _BUILT:
            from . import tournament as T
            _BUILT[name] = T.family_pipeline(f"stat03_{name}", "stat03-candidate",
                                             procedure(0.10, **VARIANTS[name]), single(0.10))
        return _BUILT[name]
    raise AttributeError(name)
