"""STAT-05: conditional randomisation of the feature. Candidate inference, synthetic study only.

Nothing here is used by `lab.engine`. The estimand, the reasons for the direction and the measured
rates are in docs/lab/results/stat05/; rates are properties of synthetic worlds, not guarantees on
market data.

The STAT-01 / STAT-02 line treats the returns as random and the rule as given: a statistic of the
rule is referred to a law derived from the returns (batch means, sign changes of batches or of
returns). When a feature responds to returns, the weights of the rule move with the very shocks
they multiply, and the t-statistic is skewed. This module turns the question round.

    The realised returns are held fixed. What is random under the null is the part of the
    feature that the return path does not explain.

1. Model of a column. A raw input column is an autoregression driven by two things: a response to
   the return path and innovations of its own. `exogenous_part` estimates the autoregression and
   the response in one fit and returns the own innovations `xi`.
2. Null hypothesis. The own innovations carry no information about the return path and their signs
   are exchangeable given it. Then the column with the signs of `xi` changed at random, and the
   response left as it was, has the same joint law with the returns as the observed column.
3. Test. The rule is recomputed by the unmodified engine on every surrogate column and the timing
   statistic of the rule is referred to its own surrogate law: a randomisation test, one tail at a
   time. No law of the returns is assumed: asymmetry, volatility clustering, jumps and drift
   regimes are in the observed returns and stay there.
4. Domain. A rule is eligible when at least one of its raw inputs can be randomised. A column that
   is the target price, that returns explain almost entirely, that moves in steps or that has a
   gap is held fixed; a rule whose inputs are all held fixed is refused with the reason.
5. Family. `family` changes the signs of the innovations of every column with one set of signs, so
   the dependence between the members is kept, and adjusts by the maximum statistic.

The device is the conditional randomisation test of Candes, Fan, Janson and Lv (2018), with the
residual sign changes of the wild bootstrap (Wu 1986; Liu 1988) as the sampler of the feature given
the returns. It is not a sign randomisation of batch means, not a batch-means t-test and not a
recursive sign flip of returns: no return changes its sign and nothing is batched.
"""
import math

import numpy as np
from scipy.signal import correlate, lfilter

from . import engine as G
from . import inference as I
from . import stat02 as S
from .access import Dataset
from .canonical import canonical
from .spec import used_features

NAMESPACE = 129                       # random streams of this module: [129, stream, seed]
STREAM = {"single": 0, "family": 1, "engine": 2, "worlds": 3, "experiment": 4}
WORLD_BASE = NAMESPACE * 10 ** 9      # integer seed of a foreign world generator: WORLD_BASE + seed
CLASSES = S.CLASSES

# Constants of the method. Chosen on tuning seeds only (docs/lab/results/stat05/).
OPTIONS = {
    "orders": (1, 2, 4, 8, 16),       # candidate autoregressive orders (smallest AIC wins)
    "near": 6,                        # lags 0..near-1 of the return terms are always in the response
    "scan": 260,                      # further lags are scanned up to this many bars ...
    "scan_z": 3.5,                    # ... and enter when |correlation| * sqrt(rows) reaches this
    "scan_max": 6,                    # at most this many scanned lags
    "vol_half": 10,                   # bars either side for the local volatility of a return
    "slow": (),                       # decay rates of exponentially weighted sums of returns in the response
    "sides": "past",                  # those sums run over earlier returns ("past"), earlier and later ones
                                      # ("both"), or later ones get the weights fitted on earlier ones ("mirror")
    "kendall": 1.0,                   # share of the first-order bias correction of the persistence
    "project": False,                 # sign-changed innovations are made orthogonal to the return terms again
    "share_min": 0.2,                 # least share of the innovation variance left unexplained by returns
    "responsive": "refuse",           # "refuse": a column that responds to returns is not randomised at all,
                                      # and a column that does not has all its innovations sign-changed;
                                      # "hold": the fitted response of a column stays fixed in every surrogate
    "own_min": 0.95,                  # with "refuse": least unexplained share of a column that counts as its own
    "step_max": 0.2,                  # largest share of unchanged bars before a column counts as stepwise
    "min_fit": 150,                   # fewest bars a column model is fitted on
    "response": True,                 # False: no response to returns at all
    "break": 20.0,                    # likelihood ratio at which a break of level or scale gets its own constant
    "stat": "bar",                    # timing statistic: "bar", "corr" or "causal" (see `timing`)
    "detrend": 0,                     # bars either side for a local mean taken out of the returns of the label
}
# The two ways a column that responds to returns can be treated; each is OPTIONS with one key set.
# "own" is the method; "hold" is kept as the measured alternative that fails under a hidden drift.
MODES = {"own": {"responsive": "refuse"}, "hold": {"responsive": "hold"}}
REPS = 99                             # surrogate columns of a single test
FAMILY_REPS = 99                      # surrogate datasets of a family test
BLOCK = 25                            # surrogate datasets of a family test between two looks at the stopping rule
LIVE_SHARE = 0.9                      # a family member must be usable on this share of the first block
MIN_ROWS = 100                        # fewest valid decisions of a usable trial, as in lab.sizemap
MIN_LIVE = 39                         # fewest surrogate columns on which a single rule must be usable
DEGENERATE = "rule: usable on too few surrogate columns to form a reference law"
DOMAIN = "domain: no input of the rule has variation of its own to randomise"


def world_seed(seed):
    """Seed handed to a world generator of another namespace for seed `seed` of this one.

    Existing generators draw from their own streams ([101, ...], [103, ...], [121, ...], [1, ...])
    and take an integer. WORLD_BASE + seed lies above every integer earlier tasks used with them and
    below the protected seeds of lab.markets (2**52), so no world of this task was seen before.
    """
    seed = int(seed)
    if not 0 <= seed < 10 ** 9:
        raise ValueError("seed outside the block of namespace 129")
    return WORLD_BASE + seed


def signs(reps, n, seed, stream="single"):
    """(reps, n) signs, +1 or -1, from stream [129, stream, seed]."""
    g = np.random.default_rng([NAMESPACE, STREAM[stream], int(seed)])
    return np.where(g.random((reps, n)) < 0.5, -1.0, 1.0)


# -- the return path as regressors ---------------------------------------------------------------------
def bar_returns(price):
    """Log return of every bar; bar 0 and bars next to a missing price have none (NaN)."""
    price = np.asarray(price, dtype=float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.concatenate([[np.nan], np.diff(np.log(np.where(price > 0, price, np.nan)))])


def return_terms(r, half=10):
    """(d, z, size, z2, ok): demeaned return, return over its local volatility, demeaned size,
    demeaned squared standardised return; observed bars.

    The local volatility of bar t is the root mean square of the demeaned returns of the `half`
    bars either side of t, bar t itself left out: the returns are conditioned on as a whole, so
    nothing here has to be causal.
    """
    r = np.asarray(r, dtype=float)
    ok = np.isfinite(r)
    if ok.sum() < 3:
        zero = np.zeros(len(r))
        return zero, zero.copy(), zero.copy(), zero.copy(), ok
    d = np.where(ok, r - r[ok].mean(), 0.0)
    cs = np.concatenate([[0.0], np.cumsum(d * d)])
    cn = np.concatenate([[0], np.cumsum(ok)])
    idx = np.arange(len(r))
    lo, hi = np.clip(idx - half, 0, None), np.clip(idx + half + 1, None, len(r))
    count = cn[hi] - cn[lo] - ok
    total = cs[hi] - cs[lo] - d * d
    scale = math.sqrt(float(cs[-1]) / int(ok.sum()))
    vol = np.sqrt(np.divide(total, count, out=np.full(len(r), scale * scale), where=count > 0))
    vol = np.maximum(vol, 0.2 * scale) if scale > 0 else np.ones(len(r))
    size = np.where(ok, np.abs(d) - np.abs(d[ok]).mean(), 0.0)
    z = np.where(ok, d / vol, 0.0)
    return d, z, size, np.where(ok, z * z - (z[ok] ** 2).mean(), 0.0), ok


def _lagged(v, k):
    out = np.zeros(len(v), dtype=v.dtype)
    if k < len(v):
        out[k:] = v[:len(v) - k]
    return out


def _scan(v, count, terms, first, last):
    """Lags `first`..`last` at which innovations `v` (zero off their `count` rows) follow a return
    term: [(|correlation| * sqrt(count), lag)], largest first."""
    out = []
    vv = float(v @ v)
    if count < 30 or last < first or vv <= 0:
        return out
    for x in terms:
        xx = float(x @ x)
        if xx <= 0:
            continue
        # c[k] = sum_t v[t] * x[t - k]
        c = correlate(v, x, mode="full", method="fft")[len(v) - 1 + first:len(v) + last]
        z = np.abs(c) / math.sqrt(vv * xx * count / len(v)) * math.sqrt(count)
        out += [(float(a), first + int(k)) for k, a in enumerate(z)]
    return sorted(out, reverse=True)


def _break(v, threshold, edge=0.15):
    """Bar at which the innovations `v` of a column change their level or scale, or 0.

    Likelihood ratio of two Gaussian segments against one, each with its own mean and variance,
    at the best split in the middle of the sample. A definition break moves the level of a column
    for good; an autoregression with one constant reads that as persistence, and its surrogates
    then lose the step. A split that reaches `threshold` gets a constant of its own on each side.
    """
    m = len(v)
    lo, hi = int(edge * m), int((1 - edge) * m)
    if not threshold or hi - lo < 10:
        return 0
    k = np.arange(lo, hi)
    c1, c2 = np.cumsum(v), np.cumsum(v * v)
    left = c2[k - 1] / k - (c1[k - 1] / k) ** 2
    right = (c2[-1] - c2[k - 1]) / (m - k) - ((c1[-1] - c1[k - 1]) / (m - k)) ** 2
    whole = c2[-1] / m - (c1[-1] / m) ** 2
    with np.errstate(divide="ignore", invalid="ignore"):
        lr = m * np.log(whole) - k * np.log(left) - (m - k) * np.log(right)
    lr = np.where(np.isfinite(lr), lr, 0.0)
    best = int(np.argmax(lr))
    return int(k[best]) if lr[best] >= threshold else 0


# -- model of one column -------------------------------------------------------------------------------
def exogenous_part(x, r, options=None):
    """Own innovations of a raw column given the return path: {"ok", "reason", "a", "xi", ...}.

    x[t] = c + sum_j phi[j] x[t-j] + response(return path) + xi[t]. The autoregressive order is
    chosen by AIC. The response holds the four return terms of `return_terms` at lags 0..near-1 and
    at the further lags a scan of the innovations finds, and the exponentially weighted sums of
    returns of OPTIONS["slow"]. Everything is estimated by one least-squares fit. The sum of the
    autoregressive coefficients is then corrected for its first-order small-sample bias (Kendall
    1954; never beyond a unit root) and the other coefficients are fitted again, so that `x` is
    reproduced exactly from `a`, the response and `xi`.

    `xi` is zero on the bars that cannot be modelled (before the column starts, the first bars of
    the autoregression, bars whose return terms are missing): those bars are the same in every
    surrogate. `ok` is False, with the reason, when the column cannot be randomised at all.
    """
    o = dict(OPTIONS, **(options or {}))
    x, n = np.asarray(x, dtype=float), len(x)
    out = {"ok": False, "reason": None, "code": None, "a": np.ones(1), "xi": np.zeros(n), "basis": None,
           "share": 0.0, "order": 0, "alpha": 0.0, "lags": [], "start": 0, "randomised": 0}
    fin = np.isfinite(x)
    if not fin.any():
        return dict(out, code="empty", reason="column: no observed value")
    t0 = int(np.argmax(fin))
    if not fin[t0:].all():
        return dict(out, code="gap", reason="column: a gap inside the column; it is not modelled across a gap")
    xs, m = x[t0:], n - t0
    if m < o["min_fit"]:
        return dict(out, code="short", reason=f"column: {m} bars, {o['min_fit']} are needed to model it")
    dx = np.diff(xs)
    if not np.any(dx):
        return dict(out, code="constant", reason="column: constant")
    if float((dx == 0).mean()) > o["step_max"]:
        return dict(out, code="steps", reason="column: moves in steps; sign changes of its innovations do not "
                                              "reproduce such a column")
    orders = [p for p in o["orders"] if p <= m // 25] or [1]
    pmax = max(orders)
    y = xs[pmax:]
    lag_cols = np.column_stack([xs[pmax - j:m - j] for j in range(1, pmax + 1)])
    one = np.ones((len(y), 1))
    best = None
    for p in orders:
        X = np.hstack([one, lag_cols[:, :p]])
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
        rss = float(((y - X @ beta) ** 2).sum())
        aic = len(y) * math.log(max(rss, 1e-300) / len(y)) + 2.0 * (p + 1)
        if best is None or aic < best[0]:
            best = (aic, p, beta)
    _, p, beta = best
    v0 = np.zeros(n)
    v0[t0 + pmax:] = y - np.hstack([one, lag_cols[:, :p]]) @ beta
    usable = np.zeros(n, dtype=bool)
    usable[t0 + pmax:] = True
    fixed = [np.ones(n)]                                    # deterministic part: the same in every surrogate
    at = _break(v0[t0 + pmax:], o["break"])
    if at:
        fixed.append((np.arange(n) >= t0 + pmax + at).astype(float))

    d, z, size, z2, ok = return_terms(r[:n], o["vol_half"])
    terms = []
    lags = list(range(o["near"])) if o["response"] else []
    if o["response"] and o["scan"] > 0:
        seen = []
        for score, k in _scan(v0, int(usable.sum()), (d, size), o["near"], min(o["scan"], m // 3)):
            if score < o["scan_z"] or len(seen) >= o["scan_max"]:
                break
            if k not in seen:
                seen.append(k)
        lags += sorted(seen)
    for k in lags:
        usable &= _lagged(ok, k)
        terms += [_lagged(d, k), _lagged(z, k), _lagged(size, k), _lagged(z2, k)]
    ahead = lambda lam: lfilter([0.0, lam], [1.0, -lam], d[::-1])[::-1]
    slow = [(lam, lfilter([0.0, lam], [1.0, -lam], d)) for lam in (o["slow"] if o["response"] else ())]
    terms += [past + ahead(lam) if o["sides"] == "both" else past for lam, past in slow]
    if usable.sum() < max(o["min_fit"] // 2, 3 * (len(terms) + p + 1)):
        return dict(out, code="short",
                    reason="column: too few bars with an observed return path to model the response")
    lag_all = np.zeros((n, p))
    for j in range(1, p + 1):
        lag_all[t0 + j:, j - 1] = x[t0:n - j]
    F = np.column_stack(fixed)
    Z = np.column_stack(fixed + terms)
    beta = np.linalg.lstsq(np.hstack([lag_all, Z])[usable], x[usable], rcond=None)[0]
    phi = beta[:p].copy()
    alpha = float(phi.sum())
    count = int(usable.sum())
    alpha_c = min(1.0, alpha + o["kendall"] * (1.0 + 3.0 * alpha) / count) if alpha < 1.0 else alpha
    phi[0] += alpha_c - alpha
    v = np.where(usable, x - lag_all @ phi, 0.0)            # innovations of the autoregression
    own = np.where(usable, v - F @ np.linalg.lstsq(F[usable], v[usable], rcond=None)[0], 0.0)
    gamma = np.linalg.lstsq(Z[usable], v[usable], rcond=None)[0]
    fit = Z @ gamma
    if slow and o["sides"] == "mirror":
        for (lam, _), kappa in zip(slow, gamma[len(gamma) - len(slow):]):
            fit = fit + kappa * ahead(lam)
    xi = np.where(usable, v - fit, 0.0)
    basis = None
    if o["project"] and o["sides"] != "mirror":
        basis = np.zeros((n, Z.shape[1]))
        basis[usable] = np.linalg.qr(Z[usable])[0]
    total = float(own @ own)
    # Share of the innovation variance the return terms leave unexplained, adjusted for their number.
    spare = max(count - Z.shape[1], 1)
    share = min(1.0, float(xi @ xi) / total * (count - F.shape[1]) / spare) if total > 0 else 0.0
    out.update(a=np.concatenate([[1.0], -phi]), xi=xi, basis=basis, share=share, order=int(p), alpha=alpha_c,
               lags=[int(k) for k in lags], start=t0, randomised=count, break_at=(t0 + pmax + at) if at else None)
    if share < o["share_min"]:
        return dict(out, xi=np.zeros(n), basis=None, code="returns",
                    reason=f"column: returns explain {100 * (1 - share):.0f}% of its innovations; "
                           "there is too little of its own to randomise")
    if o["responsive"] == "refuse":
        if share < o["own_min"]:
            return dict(out, xi=np.zeros(n), basis=None, code="responds",
                        reason=f"column: it responds to returns (they explain {100 * (1 - share):.0f}% of its "
                               "innovations); a responsive column is outside the domain")
        # Nothing of the response is held fixed: every innovation beyond the deterministic part is the column's own.
        out.update(xi=own, basis=None)
    return dict(out, ok=True, code="random")


def surrogates(x, part, eta):
    """Surrogate columns (reps, n) for the sign patterns `eta`.

    The column is linear in its innovations, so changing the signs of `xi` and leaving the response
    and the first bars as they were adds the autoregressive filter of the change of the innovations
    to `x`. With OPTIONS["project"] the sign-changed innovations are made uncorrelated with every
    return term of the response, as the observed least-squares residual is (`basis`).
    """
    x = np.asarray(x, dtype=float)
    flipped = eta[:, :len(x)] * part["xi"][None, :]
    if part["basis"] is not None:
        flipped = flipped - (flipped @ part["basis"]) @ part["basis"].T
    return x[None, :] + lfilter([1.0], part["a"], flipped - part["xi"][None, :], axis=1)


# -- the timing statistic ------------------------------------------------------------------------------
def local_demean(r, half):
    """Each bar's return minus the mean of the observed returns of the `half` bars either side of it."""
    ok = np.isfinite(r)
    x = np.where(ok, r, 0.0)
    cs, cn = np.concatenate([[0.0], np.cumsum(x)]), np.concatenate([[0], np.cumsum(ok)])
    idx = np.arange(len(r))
    lo, hi = np.clip(idx - half, 0, None), np.clip(idx + half + 1, None, len(r))
    count = cn[hi] - cn[lo] - ok
    mean = np.divide(cs[hi] - cs[lo] - x, count, out=np.zeros(len(r)), where=count > 0)
    return np.where(ok, r - mean, np.nan)


def label(n, series, stat="corr", detrend=0):
    """What a statistic needs of the returns of one rule: {"Y", "ok", "rc", "lag", "h"}.

    `ok` marks the decisions that have a label. A decision whose holding period contains a bar
    without a return is left out, as in lab.inference.Trial: one missing price removes the
    decisions that hold it and nothing else. `Y` is the label of each decision:
    "corr", "bar": the forward return of the engine;
    "causal":      the sum over the holding period of each bar's return minus the mean of the returns
                   after it (lab.inference.forward_demean), the returns of the STAT-01 statistic.
    `rc` is the return of each bar minus the mean of the observed returns (0 where none is observed).
    With `detrend` the returns first lose their local mean (`local_demean`); the returns are
    conditioned on, so any function of the return path may serve as the label.
    """
    lag, h = n["target"]["execution_lag"], n["target"]["horizon"]
    r, y = series["r"], series["y"]
    first = np.concatenate([[np.nan], r[1:]])           # the engine writes 0 for the return of bar 0
    idx = np.arange(len(r))
    a, b = np.minimum(idx + lag + 1, len(r)), np.minimum(idx + lag + h + 1, len(r))
    missing = np.concatenate([[0], np.cumsum(~np.isfinite(r))])
    ok = np.isfinite(y) & (missing[b] - missing[a] == 0)
    seen = np.isfinite(first)
    out = {"ok": ok, "lag": lag, "h": h, "Y": np.where(ok, y, 0.0),
           "rc": np.where(seen, first - first[seen].mean(), 0.0) if seen.any() else np.zeros(len(r))}
    if not ok.any() or (stat != "causal" and not detrend):
        return out
    if detrend:
        r = local_demean(first, detrend)
    total = np.zeros(len(r) + 1)
    if stat != "causal":
        total[1:] = np.cumsum(np.where(np.isfinite(r), r, 0.0))
        return dict(out, Y=np.where(ok, total[b] - total[a], 0.0), rc=np.where(np.isfinite(r), r, 0.0))
    rows = np.flatnonzero(ok)
    lo, hi = int(rows[0] + lag + 1), int(rows[-1] + lag + h + 1)
    seen = np.isfinite(r[lo:hi])
    total[lo + 1:hi + 1] = np.cumsum(I.forward_demean(np.where(seen, r[lo:hi], 0.0), seen))
    total[hi + 1:] = total[hi]
    return dict(out, Y=np.where(ok, total[b] - total[a], 0.0))


def timing(P, M, lab, stat="corr"):
    """Timing statistic of every row of P over its valid decisions: (c, live).

    "corr":   correlation of position and forward return: the lab's timing covariance (the mean of
              lab.engine.decision_series) over the product of the two standard deviations.
    "bar":    the same covariance written per bar and divided by its own realised variation: with
              w[s] the centred positions of the tranches held over bar s (lab.inference.tranche) and
              e[s] = w[s] * rc[s], the statistic is sum(e) / sqrt(sum(e ** 2)). No batches. A rule
              that happened to hold few long positions has few large weights, and is judged by them.
    "causal": positions centred by the mean of the positions decided so far, times the causal label,
              over the root of the summed squares of the centred positions: the numerator of the
              STAT-01 statistic, whose mean is zero whatever the positions took from earlier returns.
    `live` marks the rows on which the rule is usable by the lab's own standard: at least MIN_ROWS
    valid decisions and a position that varies.
    """
    Y = lab["Y"]
    V = M & lab["ok"][None, :]
    count = V.sum(axis=1).astype(float)
    safe = np.maximum(count, 1.0)
    PV = P * V
    sp = PV.sum(axis=1)
    var_p = (PV * P).sum(axis=1) - sp * sp / safe
    live = (count >= MIN_ROWS) & (var_p > 1e-12 * safe)
    if stat == "corr":
        sy = V @ Y
        cov = PV @ Y - sp * sy / safe
        var_y = V @ (Y * Y) - sy * sy / safe
        live &= var_y > 0
        den = np.where(live, var_p * var_y, 1.0)
        return np.where(live, cov / np.sqrt(den), 0.0), live
    if stat == "bar":
        C = np.where(V, P - (sp / safe)[:, None], 0.0)
        cs = np.cumsum(C, axis=1)
        lag, h, rows = lab["lag"], lab["h"], C.shape[1]
        # W[:, s] = sum of C[:, s-lag-h .. s-lag-1], the arithmetic of lab.inference.tranche.
        W = np.zeros_like(C)
        W[:, lag + 1:lag + h + 1] = cs[:, :max(min(h, rows - lag - 1), 0)]
        if rows > lag + h + 1:
            W[:, lag + h + 1:] = cs[:, h:rows - lag - 1] - cs[:, :rows - lag - h - 1]
        W *= lab["rc"][None, :]
        norm = np.einsum("ij,ij->i", W, W)
        live &= norm > 0
        return np.where(live, W.sum(axis=1) / np.sqrt(np.where(live, norm, 1.0)), 0.0), live
    centre = np.cumsum(PV, axis=1) / np.maximum(np.cumsum(V, axis=1), 1)
    C = np.where(V, P - centre, 0.0)
    norm = (C * C).sum(axis=1)
    live &= norm > 0
    return np.where(live, (C @ Y) / np.sqrt(np.where(live, norm, 1.0)), 0.0), live


def summary(obs, null, live):
    """p-values of each tail and the observed statistic standardised by its surrogate law.

    A trial is judged only when the rule is usable on the observed column, so the reference set is
    the surrogate columns on which it is usable too: with exchangeable columns the observed one is
    then one draw among the usable ones. p_upper = (1 + usable surrogates >= observed) / (1 + usable
    surrogates), and the mirror image for p_lower; ties count against rejection. `t` is the scale on
    which the statistic is referred to its null law; it is used for nothing but the report.
    Returns None when the rule is usable on fewer than MIN_LIVE surrogate columns.
    """
    null = null[live]
    reps = len(null)
    if reps < MIN_LIVE:
        return None
    sd = float(null.std(ddof=1))
    if sd <= 0:
        return None
    p_up = (1.0 + float((null >= obs).sum())) / (reps + 1.0)
    p_lo = (1.0 + float((null <= obs).sum())) / (reps + 1.0)
    return {"t": float((obs - null.mean()) / sd), "p_upper": p_up, "p_lower": p_lo,
            "p_two": min(1.0, 2.0 * min(p_up, p_lo)), "reps": reps, "centre": float(null.mean()),
            "spread": sd, "stat": float(obs)}


# -- rules on surrogate columns ------------------------------------------------------------------------
def usable_reasons(n, series):
    """Why a trial cannot be judged at all, before any column is modelled."""
    tr = I.Trial(n, series)
    if not tr.usable or series["valid"].sum() < MIN_ROWS:
        return ["no usable rows"]
    return S.path_reasons(tr)


def plan(n, ds, parts=None, options=None):
    """How a rule is randomised on a dataset: {"random": {column: part}, "fixed": {column: reason},
    "codes": {column: short code}, "reasons": [...]}. `parts` caches the column models of a dataset
    (column -> exogenous_part)."""
    parts = {} if parts is None else parts
    used = used_features(n)
    target = n["target"]["source"]
    random, fixed, codes = {}, {}, {}
    for f in n["features"]:
        src = f["source"]
        if f["name"] not in used or src in random or src in fixed:
            continue
        if src == target:
            fixed[src], codes[src] = "column: the target price itself", "target"
            continue
        if src not in parts:
            parts[src] = exogenous_part(ds.columns[src], bar_returns(ds.columns[target]), options)
        codes[src] = parts[src]["code"]
        if parts[src]["ok"]:
            random[src] = parts[src]
        else:
            fixed[src] = parts[src]["reason"]
    reasons = []
    if not random:
        reasons = [f"{k}: {v}" for k, v in fixed.items()] or ["rule: it reads no column"]
        reasons.append(DOMAIN)
    return {"random": random, "fixed": fixed, "codes": codes, "reasons": reasons}


def position_key(n):
    """Rules with one key have the same positions on any dataset; they differ in the label only."""
    used = used_features(n)
    feats = sorted((f["name"], f["source"], canonical(f["transforms"])) for f in n["features"] if f["name"] in used)
    return (tuple(feats), canonical([n["signal"], n["position"], n["condition"], n["data"], n["baseline"],
                                     n["target"]["source"], n["target"]["kind"]]))


def _first(specs, members):
    return min(members, key=lambda i: specs[i]["target"]["execution_lag"] + specs[i]["target"]["horizon"])


def prepare(specs, series, ds, parts=None, options=None, classes=None):
    """Everything about a set of rules on one dataset that does not depend on the sign changes.

    Rules that differ only in the horizon or the execution lag have the same positions; they form a
    group whose positions are computed once (for the member whose label matures first; the others
    differ only where their own label is missing, which `timing` handles). The shortcut is taken
    only when the price has no gap, where it changes no number (tested).

    `classes` are the classes of the rules by `lab.stat02.classify`. Where a responsive column is
    refused (OPTIONS["responsive"] == "refuse") a rule of another class than `exogenous` is refused
    as well: the screen of STAT-02 and the column model must both see no response to returns.
    """
    o = dict(OPTIONS, **(options or {}))
    parts = {} if parts is None else parts
    info, groups, random, labels = [], {}, {}, {}
    for i, (n, s) in enumerate(zip(specs, series)):
        one = {"eligible": False, "reasons": usable_reasons(n, s), "random": [], "fixed": {}, "share": None}
        one["code"] = None if not one["reasons"] else "unusable" if one["reasons"] == ["no usable rows"] else "path"
        info.append(one)
        if one["reasons"]:
            continue
        if classes is not None and o["responsive"] == "refuse" and classes[i] != "exogenous":
            one.update(code=f"class:{classes[i]}",
                       reasons=[f"domain: a {classes[i].replace('_', '-')} rule; only rules of class exogenous "
                                "are judged"])
            continue
        pl = plan(n, ds, parts, o)
        one.update(random=sorted(pl["random"]), fixed=pl["fixed"], reasons=pl["reasons"],
                   share=min((p["share"] for p in pl["random"].values()), default=None))
        if pl["reasons"]:
            one["code"] = "domain:" + "+".join(sorted(set(pl["codes"].values())))
            continue
        price = ds.columns[n["target"]["source"]]
        whole = bool(np.isfinite(price).all() and (price > 0).all())
        groups.setdefault(position_key(n) if whole else ("alone", i), []).append(i)
        random.update(pl["random"])
        labels[i] = label(n, s, o["stat"], o["detrend"])
    return {"specs": specs, "ds": ds, "options": o, "info": info, "random": random, "labels": labels,
            "groups": [(_first(specs, members), members) for members in groups.values()]}


def restrict(prep, keep):
    """`prepare` for the members marked in `keep` only (no column of the others is recomputed)."""
    groups = [[i for i in members if keep[i]] for _, members in prep["groups"]]
    return dict(prep, groups=[(_first(prep["specs"], members), members) for members in groups if members])


def statistics(prep, eta=None):
    """Timing statistic of every prepared rule: (C, L), both (rows, rules).

    With `eta` None the one row is the observed dataset; otherwise row j is the dataset in which
    every randomised column has the signs eta[j] on its own innovations: one pattern for all
    columns, which keeps the dependence between columns and between rules. The unmodified engine
    computes every rule on every dataset; a feature that several rules share is computed once.
    """
    specs, ds, o = prep["specs"], prep["ds"], prep["options"]
    reps, rows = (1 if eta is None else len(eta)), len(ds.t)
    C, L = np.zeros((reps, len(specs))), np.zeros((reps, len(specs)), dtype=bool)
    if not prep["groups"]:
        return C, L
    need = set()
    for lead, _ in prep["groups"]:
        used = used_features(specs[lead])
        need |= {specs[lead]["target"]["source"]} | {f["source"] for f in specs[lead]["features"] if f["name"] in used}
    cols = {} if eta is None else {k: surrogates(ds.columns[k], part, eta)
                                   for k, part in prep["random"].items() if k in need}
    P = np.zeros((len(prep["groups"]), reps, rows))
    M = np.zeros((len(prep["groups"]), reps, rows), dtype=bool)
    for j in range(reps):
        one = Dataset(ds.id, ds.t, {k: (np.ascontiguousarray(cols[k][j]) if k in cols else ds.columns[k])
                                    for k in need}, ds.meta)
        cache = {}
        for g, (lead, _) in enumerate(prep["groups"]):
            s = G.compute(specs[lead], one, cache=cache)
            ok = s["eligible"] & np.isfinite(s["p"])
            P[g, j], M[g, j] = np.where(ok, s["p"], 0.0), ok
    for g, (_, members) in enumerate(prep["groups"]):
        for i in members:
            C[:, i], L[:, i] = timing(P[g], M[g], prep["labels"][i], o["stat"])
    return C, L


def test_many(specs, ds, series, eta, parts=None, options=None, classes=None):
    """Conditional randomisation test of every rule: `summary` plus eligibility, reasons and plan."""
    prep = prepare(specs, series, ds, parts, options, classes)
    obs, live = statistics(prep)
    null, alive = statistics(prep, eta)
    out = []
    for i, one in enumerate(prep["info"]):
        res = {"t": 0.0, "p_upper": 1.0, "p_lower": 1.0, "p_two": 1.0, "reps": 0, **one}
        if not one["reasons"]:
            got = summary(obs[0, i], null[:, i], alive[:, i]) if live[0, i] else None
            res.update({"reasons": [DEGENERATE], "code": "degenerate"} if got is None
                       else dict(got, eligible=True, code="eligible"))
        out.append(res)
    return out


def test(n, ds, series, eta, parts=None, options=None, cls=None):
    """`test_many` for one rule."""
    return test_many([n], ds, [series], eta, parts, options, None if cls is None else [cls])[0]


# -- family --------------------------------------------------------------------------------------------
def family(specs, series, ds, reps=FAMILY_REPS, seed=0, sides=None, parts=None, options=None, stop=None,
           classes=None):
    """Selection-adjusted p-values of a declared family by joint conditional randomisation.

    Every dataset of the reference set changes the signs of the own innovations of all randomised
    columns with one pattern, so the members keep their dependence, and the observed dataset and
    the `reps` drawn ones are exchangeable under the null. The adjusted p-value of a member is
    (1 + datasets whose largest statistic reaches the member's own) / (1 + datasets): a single-step
    maximum test (Westfall and Young 1993), which controls the family-wise error for every set of
    true nulls whose columns are randomised under the null. The statistic "bar" is on one scale for
    every member, so no member is standardised by anything estimated from the sample.

    sides[k]: +1 / -1 for a one-sided alternative, 0 for two-sided. `sides` may hold several rows;
    every row is a family test of its own on the same datasets (the report measures each tail).
    stop: a level. Sign patterns are drawn in blocks of BLOCK, and drawing ends as soon as no member
    can reach an adjusted p-value of `stop` or less; every decision at a level up to `stop` is the
    one of the full run (Besag and Clifford 1991). None draws all `reps`.
    A member takes part when its rule is eligible as a single test, usable on the observed dataset
    and usable on LIVE_SHARE of the first block of drawn datasets (a count that does not involve the
    observed statistic); the others get p = 1 and the reason. Where a member is not usable on a
    drawn dataset its statistic there is 0.
    """
    k = len(specs)
    side = np.zeros((1, k)) if sides is None else np.atleast_2d(np.asarray(sides, dtype=float))
    prep = prepare(specs, series, ds, parts, options, classes)
    out = {"p_adj": np.ones((len(side), k)), "t": np.zeros(k), "eligible": np.zeros(k, dtype=bool),
           "reasons": [one["reasons"][-1] if one["reasons"] else None for one in prep["info"]],
           "codes": [one["code"] for one in prep["info"]],
           "random": [one["random"] for one in prep["info"]], "draws": 0, "members": 0}
    members = [i for _, group in prep["groups"] for i in group]
    keep = np.zeros(k, dtype=bool)
    if members:
        obs, live = statistics(prep)
        keep[members] = live[0, members]
        eta = signs(reps, len(ds.t), seed, "family")
        count, done = None, 0
        while done < reps and keep.any():
            step = min(BLOCK, reps - done)
            null, alive = statistics(prep, eta[done:done + step])
            if count is None:
                keep &= alive.mean(axis=0) >= LIVE_SHARE
                if not keep.any():
                    break
                prep = restrict(prep, keep)
                mine = np.where(side == 0, np.abs(obs[0]), obs[0] * side)[:, keep]       # (tests, members)
                count = np.zeros(mine.shape)
            zn = np.where(alive, null, 0.0)[:, keep]
            for v in range(len(side)):
                top = np.where(side[v][keep] == 0, np.abs(zn), zn * side[v][keep]).max(axis=1)
                count[v] += (top[:, None] >= mine[v][None, :]).sum(axis=0)
            done += step
            if stop is not None and ((1.0 + count.min(axis=1)) / (reps + 1.0) > stop).all():
                break
        for i in members:
            if not keep[i]:
                out["reasons"][i], out["codes"][i] = DEGENERATE, "degenerate"
        if keep.any():
            out["p_adj"][:, keep] = (1.0 + count) / (done + 1.0)
            out["t"][keep] = obs[0, keep]
            out["eligible"] = keep
            out.update(draws=done, members=int(keep.sum()))
    if sides is None or np.ndim(sides) == 1:
        out["p_adj"] = out["p_adj"][0]
    return out
