"""Inference registry and the corrected statistic of the lab (STAT-01).

Every way of turning a trial into a test statistic is a named entry of `REGISTRY`: a callable,
the inputs it needs and a predicate that says whether its result may be used for promotion.
The predicates use only what the engine can compute from the spec and the trial's own
positions; none of them looks at the outcome. Measured error rates for every entry are in
docs/lab/results/stat01/ and are summarised in docs/lab/INFERENCE_VALIDITY.md. They are
properties of synthetic worlds, not guarantees on market data.

The adopted statistic, `causal_block`, differs from the one in `lab.engine` at B1 in three ways.

1. Nothing in a term looks back from the future into the weight. The engine centred positions
   and returns by their full-sample means. For a rule driven by past returns the mean position
   depends on later returns, so the statistic is biased (probe A of PLAN-01). Here positions are
   centred by their expanding mean and each bar's return by the mean of the returns after it:
   e[s] = w[s] * (r[s] - mean of r after s). The weight is known before bar s, and whenever the
   expected return given the past is constant the bracket has mean zero given the past, so every
   term has mean zero without knowing that constant and however the positions were derived
   from earlier prices. Written per return the same sum is sum_u a[u] r[u] with weights
   a[u] = w[u] - sum_{s<u} w[s] / (bars after s) that are known in advance and sum to zero
   (`zero_sum`). Forward-demeaned returns of independent returns are uncorrelated (the Helmert
   transformation), so no estimated mean couples the batches either.
2. Batches as long as the weights require. When expected returns move in regimes, the terms
   of a slowly moving weight are dependent for as long as the weight persists. The per-bar
   terms are therefore summed in blocks, so that a batch is long enough for the memory of the
   weights (`batch_need`). A trial that cannot form Q_MIN such batches is computed and recorded
   but not admitted.
3. Bars without a return are explicit. Decisions whose holding period contains such a bar are
   left out and counted; nothing is interpolated and nothing else changes.

Rules driven by past returns (a feature computed from the target price, or a signal whose
changes follow returns) get the same unbiased terms with the batch rule of B1, and are not
admitted: with the few independent episodes such rules have in a few thousand bars the
t-statistic stays skewed (one tail near 7%, the other near 3.5% at a nominal 5%), and a batch
length chosen from their own weights would depend on the path that decides the outcome.
"""
import math
from dataclasses import dataclass

import numpy as np
from scipy import fft as sfft
from scipy import special

from . import evaluate as E

# Design constants. Chosen on tuning seeds only (docs/lab/results/stat01/tuning.json); the
# reporting seeds of report.json never informed them.
STRESS = 0.01        # (regime drift / daily volatility)^2 the batch design must withstand
BATCH_CORR = 0.10    # largest correlation of neighbouring batch sums tolerated under that stress
RULE = ("stress", STRESS, BATCH_CORR)
Q_MIN = 6            # fewer robust batches than this: a single test is not admitted
Q_FAMILY = 12        # fewer than this: the member takes no part in a family test
TREND_WINDOW = 200   # bars of trailing return that define the causal trend state
RESPONSE_LAGS = 6    # a signal is checked for response to the returns of this many latest bars
RESPONSE_CORR = 0.1  # correlation of signal changes with returns that marks a return-driven rule


def tranche(c, lag, h):
    """Summed centred positions of the tranches held over each bar (decisions s-lag-h .. s-lag-1)."""
    cs = np.concatenate([[0.0], np.cumsum(c)])
    idx = np.arange(len(c))
    return cs[np.clip(idx - lag, 0, None)] - cs[np.clip(idx - lag - h, 0, None)]


def zero_sum(w, ok=None):
    """Weights known in advance that sum to zero along the last axis.

    a[u] = w[u] - sum_{s<u} w[s] / k[s], where k[s] counts the observed bars after s. This is
    forward demeaning of the returns, sum_s w[s] * (r[s] - mean of later r), rearranged per
    return. The last observed bar has no later return and keeps only the correction.
    """
    w = np.asarray(w, dtype=float)
    ok = np.ones(w.shape, dtype=bool) if ok is None else np.asarray(ok, dtype=bool)
    w = np.where(ok, w, 0.0)
    later = np.cumsum(ok[..., ::-1], axis=-1)[..., ::-1] - ok
    share = np.divide(w, later, out=np.zeros_like(w), where=later > 0)
    g = np.cumsum(share, axis=-1) - share
    return np.where(ok, np.where(later > 0, w, 0.0) - g, 0.0)


def forward_demean(r, ok=None):
    """x[s] = r[s] - mean of the observed r after s, along the last axis; 0 where none follow."""
    r = np.asarray(r, dtype=float)
    ok = np.ones(r.shape, dtype=bool) if ok is None else np.asarray(ok, dtype=bool)
    x = np.where(ok, r, 0.0)
    later = np.cumsum(ok[..., ::-1], axis=-1)[..., ::-1] - ok
    total = np.cumsum(x[..., ::-1], axis=-1)[..., ::-1] - x
    mean = np.divide(total, later, out=np.zeros_like(x), where=later > 0)
    return np.where(ok & (later > 0), x - mean, 0.0)


def memory(a):
    """Integrated autocorrelation time of a weight series, in bars (at least 1).

    Sum of the sample autocorrelations up to the first non-positive one. It uses the weights
    only, never the returns they multiply.
    """
    x = np.asarray(a, dtype=float)
    n = len(x)
    x = x - x.mean()
    if n < 8 or not np.any(x):
        return 1.0
    size = sfft.next_fast_len(2 * n, real=True)
    f = sfft.rfft(x, size)
    acov = sfft.irfft(f * np.conj(f), size)[:n]
    rho = acov / acov[0]
    stop = np.flatnonzero(rho <= 0.0)
    return float(max(1.0, 1.0 + 2.0 * rho[1:stop[0] if len(stop) else n].sum()))


def batch_need(tau, rule=None):
    """Bars one batch must span when the weights remember `tau` bars.

    ("stress", s, c): with an expected return that moves by sqrt(s) daily standard deviations
    between long regimes, the regime part of a batch sum is a share s*tau / (1 + s*tau) of its
    variance, and neighbouring batch sums of weights with exponential memory correlate by
    tau / (4 * length). The batch is made long enough to keep the product at or below c.
    ("kappa", k): k times the memory, the simpler rule measured as an alternative.
    """
    kind, *par = rule or RULE
    if kind == "kappa":
        return par[0] * tau
    stress, corr = par
    return tau * (stress * tau / (1.0 + stress * tau)) / (4.0 * corr)


def block_design(n_rows, need):
    """(block, batches, batch length in bars) so that the usual batch rule spans `need` bars.

    The per-bar series is summed in blocks of `block` bars and `lab.evaluate.batches` is applied
    to the blocks: at most 40 batches of at least 40 blocks. With block = 1 this is the batch
    rule of B1. If the sample is too short the batch length returned is below `need`.
    """
    q0 = E.batches(n_rows)
    block = 1 if n_rows // q0 >= need else int(math.ceil(need / E.MIN_BATCH_ROWS))
    rows = n_rows // block
    if rows < 4:
        return block, 0, 0
    q = E.batches(rows)
    return block, q, block * (rows // q)


def aggregate(d, block):
    """Sums of consecutive blocks of rows; a trailing incomplete block is dropped."""
    d = np.asarray(d, dtype=float)
    if block <= 1:
        return d
    m = len(d) // block
    return d[:m * block].reshape((m, block) + d.shape[1:]).sum(axis=1)


def return_driven(n, series):
    """Why a rule counts as driven by past returns, or None.

    Either a feature it uses is computed from the target price (known from the spec), or the
    changes of its raw signal correlate with the return of the same or one of the five previous
    bars by at least max(RESPONSE_CORR, 4 / sqrt(rows)). The second check uses inputs only, never
    the returns that follow a decision. It cannot see a responsive column hidden inside a
    product or a condition; those cases are not measured (docs/lab/INFERENCE_VALIDITY.md).
    """
    from .spec import used_features
    used = used_features(n)
    if any(f["source"] == n["target"]["source"] for f in n["features"] if f["name"] in used):
        return "return-driven: a feature is computed from the target price"
    sig, r = np.asarray(series["signal"], dtype=float), series["r"]
    n_rows = len(r)
    if n_rows <= RESPONSE_LAGS + 30:
        return None
    change = np.concatenate([[np.nan], np.diff(sig)])[RESPONSE_LAGS:]
    ok = np.isfinite(change)
    back = [r[RESPONSE_LAGS - lag:n_rows - lag] for lag in range(RESPONSE_LAGS)]
    for b in back:
        ok = ok & np.isfinite(b)
    count = int(ok.sum())
    if count < 30:
        return None
    use = ok.astype(float)
    x = np.where(ok, change, 0.0)
    x = (x - x.sum() / count) * use                       # centred on the rows used, zero elsewhere
    best, at = 0.0, 0
    for lag, b in enumerate(back):
        b = np.where(ok, b, 0.0)
        var = (b @ b - b.sum() ** 2 / count) * (x @ x)    # x sums to zero, so the mean of b drops out
        corr = float(x @ b / math.sqrt(var)) if var > 0 else 0.0
        if abs(corr) > abs(best):
            best, at = corr, lag
    if abs(best) >= max(RESPONSE_CORR, 4.0 / math.sqrt(count)):
        return (f"return-driven: changes of the signal follow the return {at} bars earlier "
                f"(correlation {best:+.2f})")
    return None


class Trial:
    """What inference needs from one trial; intermediate results are cached.

    `series` is the result of lab.engine.compute. Bars without a return (a missing price) are
    handled here: decisions that hold such a bar are dropped from `valid` and counted in
    `gap_rows`, so every remaining term is a product of an observed weight and return.
    """

    def __init__(self, n, series):
        self.n, self.series = n, series
        self.lag, self.h = n["target"]["execution_lag"], n["target"]["horizon"]
        self.additive = bool(series["additive"])
        valid, r = series["valid"], series["r"]
        self.gap_rows = 0
        if self.additive and not np.isfinite(r).all():
            missing = np.concatenate([[0], np.cumsum(~np.isfinite(r))])
            idx = np.arange(len(r))
            a, b = np.minimum(idx + self.lag + 1, len(r)), np.minimum(idx + self.lag + self.h + 1, len(r))
            hit = (missing[b] - missing[a]) > 0
            self.gap_rows = int((valid & hit).sum())
            valid = valid & ~hit
        self.valid = valid
        rows = np.flatnonzero(valid)
        self.rows = len(rows)
        self.usable = self.rows >= 2 and float(series["p"][valid].std()) > 0.0
        if self.rows:
            self.lo, self.hi = int(rows[0] + self.lag + 1), int(rows[-1] + self.lag + self.h + 1)
        self._cache = {}

    def get(self, key, fn):
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    def returns(self):
        """(returns of the bars of the series, mask of observed bars, their mean)."""
        def build():
            r = self.series["r"][self.lo:self.hi]
            ok = np.isfinite(r)
            mean = float(r[ok].mean())
            return np.where(ok, r, mean), ok, mean
        return self.get("returns", build)

    def weights(self, centre="expanding"):
        """Tranche weights of the bars of the series, with positions centred as requested.

        "expanding": by the mean of the eligible positions decided so far (known in advance).
        Rows before the first valid decision count if the rule was already defined there, as in
        a reserve check, where the exposure of the rule on exploration rows is known;
        "full": by the full-sample mean, as the engine did at B1;
        a number: by that fixed design exposure.
        """
        def build():
            p, v = self.series["p"], self.valid
            pv = np.where(v, p, 0.0)
            if centre == "expanding":
                known = self.series["eligible"] & np.isfinite(p)
                mean = np.cumsum(np.where(known, p, 0.0)) / np.maximum(np.cumsum(known), 1)
            elif centre == "full":
                mean = float(p[v].mean())
            else:
                mean = float(centre)
            return tranche(np.where(v, pv - mean, 0.0), self.lag, self.h)[self.lo:self.hi]
        return self.get(("w", centre), build)

    def forward_returns(self):
        """Each bar's return minus the mean of the observed returns after it (0 where none follow)."""
        return self.get("fwd", lambda: forward_demean(*self.returns()[:2]))

    def tau(self):
        return self.get("tau", lambda: memory(self.weights()))

    def driven(self):
        return self.get("driven", lambda: return_driven(self.n, self.series))


# -- per-bar series ---------------------------------------------------------------------------------
def legacy_bars(tr, mean=None):
    """The per-bar series of lab.engine.differential at B1: full-sample centring of both factors.

    `mean` replaces the sample mean of returns by a known drift (simulations only)."""
    r, ok, own = tr.returns()
    return tr.weights("full") * (r - (own if mean is None else mean))


def causal_bars(tr, centre="expanding"):
    """Per-bar terms w[s] * (r[s] - mean of the returns after s), with w known before bar s.

    The total equals sum_u zero_sum(w)[u] * r[u]: no mean return is estimated from the sample.
    """
    return tr.weights(centre) * tr.forward_returns()


def _test(d, q=None, gap=0):
    """lab.evaluate.batch_means without its slow scipy.stats call (same numbers; tested)."""
    q = E.batches(len(d), gap) if q is None else q
    m = len(d) // q
    means = d[:m * q].reshape(q, m)[:, gap:].mean(axis=1)
    mean, se = float(means.mean()), float(means.std(ddof=1) / math.sqrt(q))
    t = mean / se if se > 0 else 0.0
    return {"q": q, "gap": gap, "t": t, "p_two": float(2.0 * special.stdtr(q - 1, -abs(t)))}


def _result(tr, d, bm, block=1, tau=None, need=0.0, q_min=1, extra=()):
    length = block * (len(d) // bm["q"])
    reasons = list(extra)
    if bm["q"] < q_min or length < need:
        reasons.append(f"effective sample: the weights remember about {tau:.0f} bars, so a batch needs "
                       f"{need:.0f} bars; {bm['q']} batches of {length} bars fit, {q_min} are required")
    return {"t": bm["t"], "q": bm["q"], "p_two": bm["p_two"], "block": block, "batch_bars": length,
            "tau": tau, "sum": float(np.sum(d)), "admitted": not reasons, "reasons": reasons}


def _path_reasons(tr):
    n = tr.n
    out = []
    if not tr.additive:
        out.append("path: the per-bar statistic needs a forward log return against matched exposure; "
                   "forward_min_return and the controls baseline use the per-decision path, which is "
                   "not admitted")
    if n["signal"]["kind"] in ("linear_wf", "plugin"):
        out.append(f"signal: {n['signal']['kind']} signals are not admitted (size not established)")
    elif tr.additive and tr.driven():
        out.append(tr.driven() + "; its t-statistic is skewed with few independent episodes, not admitted")
    return out


# -- single-trial methods -----------------------------------------------------------------------------
def fullsample_batch_t(tr):
    """B1 statistic: full-sample centring, at most 40 batches of at least 40 bars."""
    d = legacy_bars(tr)
    return _result(tr, d, _test(d))


def causal_batch_t(tr, centre="expanding"):
    """Zero-sum causal weights with the batch rule of B1 (no blocks). Isolates the bias repair."""
    d = causal_bars(tr, centre)
    return _result(tr, d, _test(d), tau=tr.tau())


def corrected_series(tr, rule=None):
    """(block sums of the corrected per-bar terms, design).

    This is what lab.engine.differential returns after the core patch: `lab.evaluate.batches`
    applied to it gives batches of the length the weights require. A return-driven rule keeps
    one bar per block, because a block chosen from its own weights would depend on the path
    that decides its outcome.
    """
    e, tau = causal_bars(tr), tr.tau()
    need = 0.0 if tr.driven() else batch_need(tau, rule)
    block, q, length = block_design(len(e), need)
    return aggregate(e, block), {"block": block, "q": q, "batch_bars": length, "tau": tau, "need": need,
                                 "sum": float(e.sum())}


def causal_block(tr, rule=None, q_min=None):
    """Adopted statistic: causal weights, forward-demeaned returns, batches as long as needed."""
    q_min = Q_MIN if q_min is None else q_min
    d, design = corrected_series(tr, rule)
    block, q, tau, need = design["block"], design["q"], design["tau"], design["need"]
    if q < 2:
        return {"t": 0.0, "q": q, "p_two": 1.0, "block": block, "batch_bars": 0, "tau": tau,
                "sum": design["sum"], "admitted": False,
                "reasons": _path_reasons(tr) + [f"effective sample: the weights remember about {tau:.0f} "
                                                "bars; not even two batches of the required length fit"]}
    return {**_result(tr, d, _test(d, q), block, tau, need, q_min, _path_reasons(tr)), "sum": design["sum"]}


def causal_purged(tr, kappa=1.0):
    """Rejected alternative: keep the batch rule and purge kappa * memory bars between batches."""
    e, tau = causal_bars(tr), tr.tau()
    gap = int(math.ceil(kappa * tau))
    q = E.batches(len(e), gap)
    if len(e) // q <= gap:
        return {"t": 0.0, "q": q, "p_two": 1.0, "block": 1, "batch_bars": 0, "tau": tau,
                "sum": float(e.sum()), "admitted": False, "reasons": ["effective sample"]}
    return _result(tr, e, _test(e, q, gap), tau=tau)


def causal_ladder(tr):
    """Rejected alternative: the test must hold at 1x, 2x and 4x the batch length of B1.

    Returns the rung with the largest two-sided p-value in `t`/`q` and all rungs in `rungs`.
    """
    e = causal_bars(tr)
    q0 = E.batches(len(e))
    rungs = [_test(e, q) for q in sorted({q0, max(4, q0 // 2), max(4, q0 // 4)}, reverse=True)]
    worst = max(rungs, key=lambda b: b["p_two"])
    return {**_result(tr, e, worst, tau=tr.tau()), "rungs": rungs}


def within_block(tr, q=None):
    """Information beyond the price regime: weights sum to zero inside every batch.

    Each batch is forward-demeaned on its own, so an expected return that is constant within a
    batch (a regime longer than the batch) cancels exactly, for any feature persistence. The
    price: variation of the weights between batches is discarded, so a feature that hardly moves
    within a batch has almost no power. It answers a narrower question than `causal_block`.
    """
    r, ok, _ = tr.returns()
    w = tr.weights()
    q = E.batches(len(w)) if q is None else q
    m = len(w) // q
    shape = (q, m)
    means = (w[:q * m].reshape(shape) * forward_demean(r[:q * m].reshape(shape), ok[:q * m].reshape(shape))
             ).sum(axis=1) / m
    se = float(means.std(ddof=1) / math.sqrt(q))
    t = float(means.mean() / se) if se > 0 else 0.0
    return {"t": t, "q": q, "p_two": float(2.0 * special.stdtr(q - 1, -abs(t))), "block": 1, "batch_bars": m,
            "tau": tr.tau(), "sum": float(means.sum() * m), "admitted": not _path_reasons(tr),
            "reasons": _path_reasons(tr)}


def expanding_back(tr):
    """Rejected alternative: expanding centring of positions and of returns (backward means).

    The backward mean of returns is known in advance, but it is correlated with a return-driven
    weight, so the product keeps a bias.
    """
    r, ok, _ = tr.returns()
    seen = np.cumsum(ok) - ok
    past = np.divide(np.cumsum(np.where(ok, r, 0.0)) - np.where(ok, r, 0.0), seen,
                     out=np.zeros(len(r)), where=seen > 0)
    d = np.where(ok & (seen > 0), tr.weights() * (r - past), 0.0)
    return _result(tr, d, _test(d), tau=tr.tau())


def bias_corrected(tr):
    """Rejected alternative: the B1 statistic plus a plug-in estimate of its bias.

    The bias of sum (w - mean w)(r - mean r) is minus the sum over lags k >= 1 of the covariance
    of a weight with the return k bars earlier. Those covariances are estimated from the same
    sample up to the lookback of the rule plus the holding period and added back.
    """
    from .spec import lookback_rows, maturity_rows
    r_all = tr.series["r"]
    r, ok, mean = tr.returns()
    k = lookback_rows(tr.n) + maturity_rows(tr.n)
    dev = np.where(np.isfinite(r_all), r_all - mean, 0.0)
    dev[0] = 0.0
    cs = np.concatenate([[0.0], np.cumsum(dev)])
    idx = np.arange(tr.lo, tr.hi)
    past = cs[idx] - cs[np.clip(idx - k, 0, None)]
    d = tr.weights("full") * ((r - mean) + past / len(r))
    return _result(tr, d, _test(d), tau=tr.tau())


def trend_state(r_all, window=TREND_WINDOW):
    """Causal trend state of each bar: sign of the return over the `window` bars before it."""
    cs = np.concatenate([[0.0], np.cumsum(np.where(np.isfinite(r_all), r_all, 0.0))])
    idx = np.arange(len(r_all))
    x = np.sign(cs[idx] - cs[np.clip(idx - window, 0, None)])
    x[:window] = 0.0
    return x


def trend_residual(tr, rule=None, min_fit=250):
    """Returns residualised on a causal trend state, then `causal_block`.

    The coefficient of each bar is an expanding least-squares fit on earlier bars only. It asks
    whether a feature says more than "the market has been rising or falling". Measured as a
    candidate remedy for slow regimes.
    """
    r, ok, mean = tr.returns()
    x = trend_state(tr.series["r"])[tr.lo:tr.hi]
    use = ok & (x != 0)
    n = np.cumsum(use) - use
    sx, sy = (np.cumsum(np.where(use, v, 0.0)) - np.where(use, v, 0.0) for v in (x, r))
    sxy, sxx = (np.cumsum(np.where(use, v, 0.0)) - np.where(use, v, 0.0) for v in (x * r, x * x))
    den = sxx - sx * sx / np.maximum(n, 1)
    slope = np.divide(sxy - sx * sy / np.maximum(n, 1), den, out=np.zeros(len(r)),
                      where=(n >= min_fit) & (den > 1e-12))
    e = tr.weights() * forward_demean(r - slope * x, ok)
    tau = tr.tau()
    need = batch_need(tau, rule)
    block, q, _ = block_design(len(e), need)
    d = aggregate(e, block)
    if q < 2:
        return {"t": 0.0, "q": q, "p_two": 1.0, "block": block, "batch_bars": 0, "tau": tau,
                "sum": float(e.sum()), "admitted": False, "reasons": ["effective sample"]}
    return _result(tr, d, _test(d, q), block, tau, need, 1, _path_reasons(tr))


def per_decision(tr):
    """B1 statistic for targets that are not sums of bar returns: per-decision products, batches
    purged by the label overlap. Measured, not admitted."""
    from .spec import overlap_rows
    v = tr.series["valid"]
    p, y = tr.series["p"][v], tr.series["y"][v]
    d, gap = (p - p.mean()) * (y - y.mean()), overlap_rows(tr.n)
    q = E.batches(len(d), gap)
    if len(d) // q <= gap:
        return {"t": 0.0, "q": q, "p_two": 1.0, "admitted": False, "reasons": ["too few rows to purge"]}
    return {**_result(tr, d, _test(d, q, gap)), "admitted": False,
            "reasons": ["path: per-decision statistic, not admitted"]}


# -- family methods ---------------------------------------------------------------------------------
def family_blocks(specs, series, rule=None, q_min=None, trials=None):
    """Block sums of the corrected series of a family on one calendar: (D, info).

    A member takes part only if Q_FAMILY batches of the length its own weights require fit into
    the family's rows; the others get a column of zeros, which no test can reject. All admitted
    members share the longest block any of them needs, so one set of batches serves the family
    and joint sign changes keep their dependence.
    """
    q_min = Q_FAMILY if q_min is None else q_min
    trials = trials or [Trial(n, s) for n, s in zip(specs, series)]
    cols = np.zeros((len(series[0]["valid"]), len(trials)))
    need = np.full(len(trials), np.inf)
    for k, tr in enumerate(trials):
        if tr.usable and not _path_reasons(tr):
            cols[tr.lo:tr.hi, k] = causal_bars(tr)
            need[k] = batch_need(tr.tau(), rule)
    live = np.flatnonzero(np.abs(cols).sum(axis=1) > 0)
    info = {"block": 1, "admitted": np.zeros(len(trials), dtype=bool), "need": need, "rows": 0}
    if not len(live):
        return np.zeros((4 * E.MIN_BATCH_ROWS, len(trials))), info
    cols = cols[live[0]:live[-1] + 1]
    design = [block_design(len(cols), m) if np.isfinite(m) else (1, 0, 0) for m in need]
    ok = np.array([q >= q_min and length >= m for (_, q, length), m in zip(design, need)])
    block = max([d[0] for d, good in zip(design, ok) if good], default=1)
    cols[:, ~ok] = 0.0
    info.update(block=block, admitted=ok, rows=len(cols))
    return aggregate(cols, block), info


def legacy_family(specs, series, trials=None, mean=None):
    """The family matrix of lab.engine.family_matrix at B1 for per-bar members (purge gap 0)."""
    trials = trials or [Trial(n, s) for n, s in zip(specs, series)]
    cols = np.zeros((len(series[0]["valid"]), len(trials)))
    for k, tr in enumerate(trials):
        cols[tr.lo:tr.hi, k] = legacy_bars(tr, mean)
    live = np.flatnonzero(np.abs(cols).sum(axis=1) > 0)
    return cols[live[0]:live[-1] + 1]


def sign_flip_pooled(Bm, reps=4999, seed=0, sides=None):
    """Global test for weak effects spread over many hypotheses: mean squared t under joint
    sign changes of the batch means. One-sided hypotheses contribute only in their direction.

    It rejects "no member of the family has an effect" and names no member, so it cannot
    promote a configuration. Columns of zeros are ignored.
    """
    live = (Bm ** 2).sum(axis=0) > 0
    if not live.any():
        return {"p_global": 1.0, "stat": 0.0, "members": 0}
    t = E.sign_flip_t(Bm[:, live], reps, seed)
    if sides is not None:
        side = np.asarray(sides, dtype=float)[live]
        t = np.where(side == 0, t, np.maximum(t * side, 0.0))
    stat = (t ** 2).mean(axis=1)
    return {"p_global": float((stat >= stat[0]).mean()), "stat": float(stat[0]), "members": int(live.sum())}


# -- registry ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Method:
    name: str
    fn: object              # fn(Trial) -> {"t", "q", "p_two", "admitted", "reasons", ...}
    requires: tuple         # what the trial must provide
    admissible: object      # (Trial, result) -> list of reasons; empty means admitted
    status: str             # adopted | legacy | diagnostic | rejected
    summary: str


REGISTRY = {}


def register(name, fn, requires, admissible, status, summary):
    REGISTRY[name] = Method(name, fn, tuple(requires), admissible, status, summary)
    return REGISTRY[name]


def _never(reason):
    return lambda tr, res: [reason]


_BARS = ("series.p", "series.valid", "series.r", "target.kind == forward_log_return",
         "baseline.kind == exposure_matched")
register("causal_block", causal_block, _BARS, lambda tr, res: list(res["reasons"]), "adopted",
         "zero-sum causal weights; batches as long as the weights require; at least Q_MIN batches")
register("within_block", within_block, _BARS, lambda tr, res: list(res["reasons"]), "diagnostic",
         "weights sum to zero inside each batch: information beyond a regime longer than a batch")
register("fullsample_batch_t", fullsample_batch_t, _BARS,
         _never("legacy: biased for return-driven rules and oversized for slow weights under regime drift"),
         "legacy", "statistic of lab.engine at B1")
register("per_decision", per_decision, ("series.p", "series.valid", "series.y"),
         _never("path: per-decision statistic, not admitted"), "legacy",
         "B1 statistic for forward_min_return and the controls baseline")
for _name, _fn, _why in (
        ("causal_batch_t", causal_batch_t, "oversized under drift regimes for slow weights and long horizons "
                                           "(it is what return-driven rules are computed with)"),
        ("causal_purged", causal_purged, "holds its level but finds a planted effect about a fifth less often "
                                         "than blocks"),
        ("causal_ladder", causal_ladder, "rejects half as often as nominal and loses a quarter of the power"),
        ("expanding_back", expanding_back, "biased for return-driven rules, as much as the B1 statistic"),
        ("bias_corrected", bias_corrected, "plug-in correction leaves most of the bias in short samples"),
        ("trend_residual", trend_residual, "no better than blocks alone: a causal trend state sees too little "
                                           "of a hidden regime")):
    register(_name, _fn, _BARS, _never("rejected alternative: " + _why), "rejected", _why)


def run(name, n, series):
    """Evaluate one registered method on a trial: its result plus the admission decision."""
    tr = Trial(n, series)
    method = REGISTRY[name]
    if not tr.usable:
        return {"admitted": False, "reasons": ["no usable rows"], "method": name}
    if "series.r" in method.requires and not tr.additive:
        res = per_decision(tr)
        return {**res, "method": "per_decision"}
    res = method.fn(tr)
    reasons = method.admissible(tr, res)
    return {**res, "method": name, "admitted": not reasons, "reasons": reasons}
