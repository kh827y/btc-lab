"""Bounded synthetic experiments for CONF-01A. Synthetic data only, random namespace 123.

    python -m lab.conf01a_sim --suite report --out docs/lab/results/conf01a/report.json

Suites (each writes one JSON file with the code hash, the seeds and counts for a 95% interval):

  smoke    every experiment at toy scale on TEST seeds (development and permanent tests);
  tune     the candidate settings of the sequential designs, on tuning seeds only;
  check    the report at small scale on TUNING seeds (a dry run that never touches reporting seeds);
  report   every experiment on reporting seeds, with the sequential settings frozen in
           `lab.conf01a_choice.SEQ_CHOICE`.

Experiments:

  size_power   rejection rates of four ways of testing one prespecified rule, over sample
               length x horizon x signal persistence x effect size x world;
  comparators  the frozen B1 reference and the I1 statistic on the same worlds, through the lab
               engine. Diagnostic only: neither is treated as an accepted method;
  search       1 000 correlated candidates searched on one history, then checked on a reserve;
  sequential   fixed-horizon, alpha-spending and anytime-valid designs under optional stopping;
  risk         a volatility-state target against sample length and horizon.

The statistics implemented here are instruments for measuring information content. They are
not the lab's inference and are not proposed as such. A rate measured here is a property of a
synthetic world, not a statement about a market.
"""
import argparse
import functools
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

from . import conf01a as C
from . import conf01a_choice
from . import conf01a_worlds as W

FORMAT = "btc-lab/conf01a-sim/1"
NOMINAL = 0.05

# Seed offsets inside the declared blocks of lab.conf01a_worlds.SEEDS. `comparators` reuses the
# worlds of `size_power` on purpose (the same paths, a different statistic).
OFFSET = {"test": {"size_power": 0, "comparators": 0, "search": 400, "sequential": 500, "risk": 900},
          "tune": {"size_power": 0, "comparators": 0, "search": 4000, "sequential": 5000, "risk": 9000},
          "report": {"size_power": 0, "comparators": 0, "search": 10000, "sequential": 20000, "risk": 30000}}
# Simulations per cell: (size_power, comparators, search worlds, sequential null, sequential
# alternative, risk).
PLAN = {"smoke": (40, 6, 4, 100, 60, 60),
        "check": (200, 40, 20, 400, 200, 200),
        "tune": (0, 0, 0, 3000, 1000, 0),
        "report": (2000, 500, 300, 4000, 2000, 2000)}

ROWS = (365, 730, 1065, 1461, 2500, 3652, 4717)      # 1, 2, 2.9, 4, 6.8, 10 and 12.9 years
HORIZONS = C.EXTRA_HORIZONS[:1] + C.HORIZONS + C.EXTRA_HORIZONS[1:]
RHOS = (0.5, 0.9, 0.98, 0.995)
BETAS = (0.0, 0.02, 0.03, 0.06, 0.12)                # daily signal-to-noise; 0.02-0.06 as in PLAN-01 probe E
WORLDS = (("iid", "stable"), ("heavy", "stable"), ("garch", "stable"), ("regime", "stable"),
          ("garch", "regime"))
STATS = ("overlap_naive", "non_overlap", "per_bar", "batch", "ideal")
MIN_DECISIONS = 60                                   # fewer valid decisions: the cell is not computed
MIN_WINDOWS = 8                                      # fewer non-overlapping windows: no window test


# -- statistics (vectorised over simulations along the first axis) ----------------------------------
def tranche(c, h, lag=W.EXEC_LAG):
    """w[..., s] = sum of c[..., s-lag-h .. s-lag-1]: the positions held over bar s (lab.inference.tranche)."""
    n = c.shape[-1]
    cs = np.concatenate([np.zeros(c.shape[:-1] + (1,)), np.cumsum(c, axis=-1)], axis=-1)
    idx = np.arange(n)
    return cs[..., np.clip(idx - lag, 0, None)] - cs[..., np.clip(idx - lag - h, 0, None)]


def weights(p, h, lag=W.EXEC_LAG):
    """Per-bar weights of the bars a block of decisions earns, positions centred on their mean.

    `p` holds the positions of the bars of one period. Decisions whose h held bars end inside
    the period are used; the result covers bars lag+1 .. end of the period.
    """
    n = p.shape[-1]
    valid = n - lag - h
    c = np.zeros(p.shape)
    c[..., :valid] = p[..., :valid] - p[..., :valid].mean(axis=-1, keepdims=True)
    return tranche(c, h, lag)[..., lag + 1:]


def bars(p, r, h, lag=W.EXEC_LAG):
    """Per-bar series of the B1 statistic: weight times the return centred on its sample mean."""
    x = r[..., lag + 1:]
    return weights(p, h, lag) * (x - x.mean(axis=-1, keepdims=True))


def batch_matrix(d, q):
    m = d.shape[-1] // q
    return d[..., :m * q].reshape(d.shape[:-1] + (q, m)).mean(axis=-1)


def t_of_batches(bm):
    """t-statistic of batch means along the last axis (nan where the batch means do not vary)."""
    q = bm.shape[-1]
    mean, sd = bm.mean(axis=-1), bm.std(axis=-1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 0, mean / (sd / math.sqrt(q)), np.nan)


def batch_t(d, q=None):
    """(t, q): t-test on the means of q contiguous batches, q from the lab's batch rule."""
    q = C.lab_batches(d.shape[-1]) if q is None else q
    return t_of_batches(batch_matrix(d, q)), q


def per_bar_z(d):
    """Sum over root sum of squares: valid when the terms are martingale differences."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return d.sum(axis=-1) / np.sqrt((d * d).sum(axis=-1))


def corr_t(p, y):
    """(t, degrees of freedom) of the correlation of positions and outcomes, rows as independent."""
    n = p.shape[-1]
    pc, yc = p - p.mean(axis=-1, keepdims=True), y - y.mean(axis=-1, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        rr = (pc * yc).sum(axis=-1) / np.sqrt((pc * pc).sum(axis=-1) * (yc * yc).sum(axis=-1))
        return rr * np.sqrt((n - 2.0) / (1.0 - rr * rr)), n - 2


def outcomes(r, h, lag=W.EXEC_LAG):
    """Forward h-bar log return of every decision whose label matures: (S, n - lag - h)."""
    cs = np.concatenate([np.zeros(r.shape[:-1] + (1,)), np.cumsum(r, axis=-1)], axis=-1)
    n = r.shape[-1]
    t = np.arange(n - lag - h)
    return cs[..., t + lag + h + 1] - cs[..., t + lag + 1]


def tally(t, crit):
    """[simulations, usable, upper rejections, lower rejections, sum t, sum t^2] at a critical value."""
    ok = np.isfinite(t)
    tt = t[ok]
    return np.array([t.size, ok.sum(), (tt > crit).sum(), (tt < -crit).sum(), tt.sum(), (tt * tt).sum()])


def single_stats(p, s, r, h):
    """The five statistics of one cell. Returns {name: tally}; `ideal` only at h = 1."""
    out = {}
    y = outcomes(r, h)
    pv = p[..., :y.shape[-1]]
    t, df = corr_t(pv, y)
    out["overlap_naive"] = tally(t, stats.t.isf(NOMINAL, df))
    if y[..., ::h].shape[-1] >= MIN_WINDOWS:
        t, df = corr_t(pv[..., ::h], y[..., ::h])
        out["non_overlap"] = tally(t, stats.t.isf(NOMINAL, df))
    d = bars(p, r, h)
    out["per_bar"] = tally(per_bar_z(d), C.zq(NOMINAL))
    t, q = batch_t(d)
    out["batch"] = tally(t, stats.t.isf(NOMINAL, q - 1))
    if h == 1:
        out["ideal"] = tally(per_bar_z(bars(s, r, 1)), C.zq(NOMINAL))
    return out


def size_power_chunk(task):
    kind, effect, seed_list, rows_list, horizons, rhos, betas = task
    n_max = max(rows_list)
    r0, sig, _ = W.paths(kind, seed_list, n_max, rhos)
    gain = None if effect == "stable" else W.gains(effect, seed_list, n_max)
    out = np.zeros((len(rhos), len(betas), len(rows_list), len(horizons), len(STATS), 6))
    for a, rho in enumerate(rhos):
        s = sig[rho]
        p = (s > 0).astype(float)
        for b, beta in enumerate(betas):
            r = W.plant(r0, s, beta, gain)
            for c, n in enumerate(rows_list):
                for e, h in enumerate(horizons):
                    if n - W.EXEC_LAG - h < MIN_DECISIONS:
                        continue
                    res = single_stats(p[:, :n], s[:, :n], r[:, :n], h)
                    for name, v in res.items():
                        out[a, b, c, e, STATS.index(name)] = v
    return out


# -- diagnostic comparators through the lab engine ---------------------------------------------------
COMP_ROWS = (1065, 2500, 3652)
COMP_HORIZONS = (7, 28, 90)
COMP_RHOS = (0.9, 0.98)
COMP_BETAS = (0.0, 0.03, 0.06)
COMP_WORLDS = ("garch", "regime")
COMP_STATS = ("b1_reference", "i1_causal_block", "i1_admitted_only")


def _spec(h):
    from . import search
    from .spec import normalize
    return normalize(search._spec("CONF01A", "world", f"x>0 h{h}", [{"name": "x", "source": "x", "transforms": []}],
                                  {"kind": "feature", "feature": "x"},
                                  {"kind": "threshold", "op": ">", "value": 0.0}, h, "conf01a", ["x"]))


def _head_series(n, s, rows):
    """engine.compute on the first `rows` rows, cut from the result on all rows (as lab.sizemap.head_series)."""
    keep = np.arange(rows) < rows - n["target"]["execution_lag"] - n["target"]["horizon"]
    return {"p": s["p"][:rows], "y": np.where(keep, s["y"][:rows], np.nan), "valid": s["valid"][:rows] & keep,
            "eligible": s["eligible"][:rows] & keep, "signal": s["signal"][:rows], "r": s["r"][:rows],
            "additive": s["additive"]}


def comparators_chunk(task):
    """One-sided 5% rejections of the frozen B1 reference and of I1 `causal_block`.

    `i1_causal_block` counts every rejection of the statistic; `i1_admitted_only` counts a trial
    that the method does not admit as a miss, which is how the lab would use it.
    """
    from . import engine as G
    from . import evaluate as E
    from . import inference as I
    from .markets import b1_reference as B1
    kind, seed_list = task
    specs = {h: _spec(h) for h in COMP_HORIZONS}
    out = np.zeros((len(COMP_RHOS), len(COMP_BETAS), len(COMP_ROWS), len(COMP_HORIZONS), len(COMP_STATS), 6))
    adm = np.zeros((len(COMP_RHOS), len(COMP_BETAS), len(COMP_ROWS), len(COMP_HORIZONS), 2))
    for seed in seed_list:
        for a, rho in enumerate(COMP_RHOS):
            for b, beta in enumerate(COMP_BETAS):
                ds, _ = W.make(kind, seed, max(COMP_ROWS), beta, rho)
                for e, h in enumerate(COMP_HORIZONS):
                    full = G.compute(specs[h], ds)
                    for c, rows in enumerate(COMP_ROWS):
                        s = full if rows == max(COMP_ROWS) else _head_series(specs[h], full, rows)
                        d, gap, _ = B1.differential(specs[h], s)
                        bm = E.batch_means(d, E.batches(len(d), gap), gap)
                        i1 = I.run("causal_block", specs[h], s)
                        t1, q1 = i1.get("t", float("nan")), i1.get("q", 0)
                        hit = q1 >= 2 and t1 > stats.t.isf(NOMINAL, q1 - 1)
                        low = q1 >= 2 and t1 < -stats.t.isf(NOMINAL, q1 - 1)
                        crit = stats.t.isf(NOMINAL, bm["q"] - 1)
                        out[a, b, c, e, 0] += [1, 1, bm["t"] > crit, bm["t"] < -crit, bm["t"], bm["t"] ** 2]
                        out[a, b, c, e, 1] += [1, 1, hit, low, t1, t1 ** 2]
                        ok = bool(i1["admitted"])
                        out[a, b, c, e, 2] += [1, ok, hit and ok, low and ok, t1 * ok, t1 ** 2 * ok]
                        adm[a, b, c, e] += [ok, q1]
    return out, adm


# -- search over correlated candidates, then a reserve check ------------------------------------------
SEARCH = {"K": 1000, "family_size": 20, "family_corr": 0.8, "rho": 0.9, "h": 28, "rows": 4717,
          "fwer": 0.10, "alpha_reserve": 0.05, "flips": 999}
SEARCH_SPLITS = (0.10, 1065 / 4717, 0.35, 0.50)       # the second is the proposed boundary at 12.9 years
SEARCH_PRIORS = (0.0,) + C.PRIORS
SEARCH_BETAS = (0.06, 0.12, 0.18)
SEARCH_WORLDS = ("garch", "regime")
SEARCH_RULES = ("bonferroni", "unadjusted", "top1", "sign_flip_max")
SEARCH_FIELDS = ("worlds", "selected", "true_selected", "any_selected", "any_false", "any_true",
                 "est_sharpe_true_sum", "est_sharpe_false_sum", "true_replicated", "false_replicated",
                 "true_families_found", "true_families", "pooled_tested", "pooled_rejected",
                 "any_true_found_and_replicated", "false_found_and_replicated", "top1_true",
                 "true_candidates")


def search_scenarios():
    """(prior, beta, persistence in the reserve). Persistence 0 is an effect that ended at the boundary."""
    out = [(0.0, 0.0, 1.0)]
    out += [(p, b, 1.0) for p in C.PRIORS for b in SEARCH_BETAS]
    out += [(0.05, b, 0.0) for b in SEARCH_BETAS[1:]]
    return out


def _period_matrices(P, r0, G, a, b, h):
    """Batch means of every candidate's series on bars [a, b), split by source of return.

    Returns (base (K, q), effect (K, q, F), bars): the series of candidate k under returns
    r0 + sum_f c_f * G[f] has batch means base[k] + sum_f c_f * effect[k, :, f], because the
    series is linear in the returns once the positions are fixed.
    """
    w = weights(P[:, a:b], h)
    x0 = r0[a + W.EXEC_LAG + 1:b]
    g = G[:, a + W.EXEC_LAG + 1:b]
    x0, g = x0 - x0.mean(), g - g.mean(axis=1, keepdims=True)
    n = w.shape[1]
    q = C.lab_batches(n)
    m = n // q
    wb = w[:, :m * q].reshape(len(w), q, m)
    base = np.einsum("kqm,qm->kq", wb, x0[:m * q].reshape(q, m)) / m
    gb = g[:, :m * q].reshape(len(g), q, m)
    eff = np.matmul(wb.transpose(1, 0, 2), gb.transpose(1, 2, 0)).transpose(1, 0, 2) / m
    return base, eff, n


def sign_flip_max(bm, flips, seed):
    """Two-sided selection-adjusted p-values by joint sign changes of batch means. bm is (K, q).

    The procedure of lab.evaluate.sign_flip_max_t with the sign patterns drawn from this
    module's own random namespace.
    """
    q = bm.shape[1]
    S = np.vstack([np.ones(q), np.where(W.generator("flips", seed).random((flips, q)) < 0.5, -1.0, 1.0)])
    ss = (bm * bm).sum(axis=1)
    means = S @ bm.T / q
    se = np.sqrt(np.maximum(ss - q * means ** 2, 0.0) / (q * (q - 1.0)))
    with np.errstate(divide="ignore", invalid="ignore"):
        stat = np.abs(np.where(se > 0, means / se, np.sign(means) * 1e12))
    return (stat.max(axis=1)[:, None] >= stat[0][None, :]).mean(axis=0)


def search_chunk(task):
    kind, seed_list, with_flips = task
    cfg = SEARCH
    K, fam, h, n = cfg["K"], cfg["family_size"], cfg["h"], cfg["rows"]
    F = K // fam
    member = np.repeat(np.arange(F), fam)
    scen = search_scenarios()
    out = np.zeros((len(SEARCH_SPLITS), len(scen), len(SEARCH_RULES), len(SEARCH_FIELDS)))
    f_ix = {name: i for i, name in enumerate(SEARCH_FIELDS)}
    for seed in seed_list:
        r0, _ = W.returns(kind, seed, n)
        parts = W.signal_draws(seed, n, K, fam)
        P = (W.signals(seed, n, cfg["rho"], K, fam, cfg["family_corr"], parts) > 0).astype(float)
        fac = W.family_factors(seed, n, cfg["rho"], K, fam, parts)
        G = np.zeros((F, n))
        G[:, W.EFFECT_LAG:] = W.DAILY_VOL * fac[:, :-W.EFFECT_LAG]
        u = W.generator("truth", seed).random(F)
        for si, share in enumerate(SEARCH_SPLITS):
            ne = int(round(n * (1.0 - share)))
            base_e, eff_e, bars_e = _period_matrices(P, r0, G, 0, ne, h)
            base_r, eff_r, bars_r = _period_matrices(P, r0, G, ne, n, h)
            qe, qr = base_e.shape[1], base_r.shape[1]
            crit_bonf = stats.t.isf(cfg["fwer"] / (2.0 * K), qe - 1)
            crit_un = stats.t.isf(NOMINAL / 2.0, qe - 1)
            crit_res = stats.t.isf(cfg["alpha_reserve"], qr - 1)
            for ci, (prior, beta, persist) in enumerate(scen):
                true_f = u < prior
                bm_e = base_e + beta * eff_e[:, :, true_f].sum(axis=2)
                bm_r = base_r + beta * persist * eff_r[:, :, true_f].sum(axis=2)
                te, tr = t_of_batches(bm_e), t_of_batches(bm_r)
                true_k = true_f[member]
                size = np.nan_to_num(np.abs(te))
                est, top = size * math.sqrt(C.DAYS / bars_e), int(np.argmax(size))
                rules = {"bonferroni": size > crit_bonf, "unadjusted": size > crit_un,
                         "top1": np.arange(K) == top}
                if with_flips and si == 1:
                    rules["sign_flip_max"] = sign_flip_max(bm_e, cfg["flips"], seed) <= cfg["fwer"]
                for ri, name in enumerate(SEARCH_RULES):
                    if name not in rules:
                        continue
                    sel = rules[name]
                    good = sel & true_k & (te > 0)
                    bad = sel & ~good
                    rep = sel & (np.sign(te) * tr > crit_res)
                    row = out[si, ci, ri]
                    row[f_ix["worlds"]] += 1
                    row[f_ix["selected"]] += sel.sum()
                    row[f_ix["true_selected"]] += good.sum()
                    row[f_ix["any_selected"]] += sel.any()
                    row[f_ix["any_false"]] += bad.any()
                    row[f_ix["any_true"]] += good.any()
                    row[f_ix["est_sharpe_true_sum"]] += est[good].sum()
                    row[f_ix["est_sharpe_false_sum"]] += est[bad].sum()
                    row[f_ix["true_replicated"]] += (rep & good).sum()
                    row[f_ix["false_replicated"]] += (rep & bad).sum()
                    row[f_ix["true_families_found"]] += len(np.unique(member[good]))
                    row[f_ix["true_families"]] += true_f.sum()
                    row[f_ix["true_candidates"]] += true_k.sum()
                    row[f_ix["any_true_found_and_replicated"]] += (rep & good).any()
                    row[f_ix["false_found_and_replicated"]] += (rep & bad).sum()
                    row[f_ix["top1_true"]] += bool(true_k[top] and te[top] > 0)
                    if sel.any():
                        pooled = (np.sign(te[sel])[:, None] * bm_r[sel]).sum(axis=0)
                        tp = t_of_batches(pooled)
                        row[f_ix["pooled_tested"]] += 1
                        row[f_ix["pooled_rejected"]] += bool(tp > crit_res)
    return out


# -- sequential designs --------------------------------------------------------------------------------
SEQ = {"pre": 1460, "bars": 1825, "look": 91, "h": 28, "alpha": NOMINAL}
SEQ_BATCHES = (14, 28, 56, 91, 182)                    # bars per batch; a look uses complete batches only
SEQ_TAU2 = (0.02, 0.08, 0.3)
SEQ_NULLS = (("iid", 0.9), ("heavy", 0.9), ("heavy3", 0.9), ("garch", 0.9), ("regime", 0.9), ("regime", 0.98))
SEQ_SHARPES = (0.5, 1.0, 1.5)                          # timing Sharpe of the tested rule
SEQ_ALTS = (("garch", "stable"), ("garch", "regime"))
# Candidate settings per design family, in order of preference on ties.
SEQ_CANDIDATES = {
    "fixed": [("fixed", b, v) for v in ("pooled", "prospective") for b in SEQ_BATCHES],
    "naive": [("naive", 28, "prospective")],
    "gs_obf": [("gs_obf", b, v) for v in ("pooled", "prospective") for b in SEQ_BATCHES],
    "gs_pocock": [("gs_pocock", b, v) for v in ("pooled", "prospective") for b in SEQ_BATCHES],
    "mix_plugin": [("mix_plugin", b, t) for b in SEQ_BATCHES[:4] for t in SEQ_TAU2],
    "mix_selfnorm": [("mix_selfnorm", b, t) for b in SEQ_BATCHES[:4] for t in SEQ_TAU2],
}


def seq_beta(sharpe, rho, h=None):
    """Daily signal-to-noise that gives the sign rule a timing Sharpe of `sharpe` (lab.conf01a.capture)."""
    return sharpe / (C.capture(SEQ["h"] if h is None else h, rho) * math.sqrt(C.DAYS))


def seq_stream(kind, rho, effect, beta, seed_list):
    """(pre-period terms, prospective terms) of a frozen sign rule, nothing centred on the future.

    The position is centred on its design exposure (one half, known when the rule is frozen)
    and the return on the mean return of the pre-period.
    """
    pre, n = SEQ["pre"], SEQ["pre"] + SEQ["bars"]
    r0, sig, _ = W.paths(kind, seed_list, n, (rho,))
    s = sig[rho]
    gain = None if effect == "stable" else W.gains(effect, seed_list, n)
    r = W.plant(r0, s, beta, gain)
    w = tranche((s > 0) - 0.5, SEQ["h"])
    d = w * (r - r[:, :pre].mean(axis=1, keepdims=True))
    return d[:, SEQ["h"] + W.EXEC_LAG + 1:pre], d[:, pre:]


def _sums(d, b):
    q = d.shape[1] // b
    return d[:, :q * b].reshape(len(d), q, b).sum(axis=2)


def seq_run(design, pre, pro):
    """(rejected, stopping bar) for one design: the bar of the first crossing, or the last bar."""
    name, b, par = design
    alpha, n, look = SEQ["alpha"], SEQ["bars"], SEQ["look"]
    x, x0 = _sums(pro, b), _sums(pre, b)
    S, q0 = len(x), x0.shape[1]
    cs, css = np.cumsum(x, axis=1), np.cumsum(x * x, axis=1)
    pre_ss = (x0 * x0).sum(axis=1)
    if name.startswith("mix"):
        j = np.arange(1, x.shape[1] + 1)
        if name == "mix_plugin":
            var = (pre_ss[:, None] + np.concatenate([np.zeros((S, 1)), css[:, :-1]], axis=1)) / (q0 + j - 1)
            s_j, t_j = np.cumsum(x / np.sqrt(var), axis=1), j[None, :]
        else:
            scale = np.sqrt(pre_ss / q0)[:, None]
            s_j, t_j = cs / scale, css / scale ** 2
        cross = C.mixture_log_e(s_j, t_j, par) >= math.log(1.0 / alpha)
        hit = cross.any(axis=1)
        return hit, np.where(hit, (cross.argmax(axis=1) + 1) * b, n)
    looks = np.arange(look, n + 1, look)
    if name == "fixed":
        looks = looks[-1:]
    qk = looks // b
    keep = qk >= 4
    qk, first = np.unique(qk[keep], return_index=True)     # a look that completes no new batch is skipped
    looks = looks[keep][first]
    if name == "naive" or name == "fixed":
        zb = np.full(len(looks), C.zq(alpha))
    else:
        zb = _bounds(tuple(int(x) for x in looks), n, alpha, name[3:])
    s_k, ss_k = cs[:, qk - 1], css[:, qk - 1]
    if par == "pooled":
        z = s_k / np.sqrt((pre_ss[:, None] + ss_k) * qk[None, :] / (q0 + qk[None, :]))
        cross = z >= zb[None, :]
    else:
        with np.errstate(divide="ignore", invalid="ignore"):
            z = s_k / np.sqrt(ss_k)
            t = z * np.sqrt((qk[None, :] - 1.0) / np.maximum(qk[None, :] - z * z, 1e-12))
        cross = t >= stats.t.isf(stats.norm.sf(zb), qk - 1)[None, :]
    hit = cross.any(axis=1)
    return hit, np.where(hit, looks[cross.argmax(axis=1)], n)


@functools.lru_cache(maxsize=None)
def _bounds(looks, n, alpha, kind):
    return C.gs_bounds(np.array(looks) / n, alpha, kind)


def sequential_chunk(task):
    kind, rho, effect, sharpe, seed_list, designs = task
    pre, pro = seq_stream(kind, rho, effect, seq_beta(sharpe, rho) if sharpe else 0.0, seed_list)
    out = np.zeros((len(designs), 4))
    for i, design in enumerate(designs):
        hit, stop = seq_run(tuple(design), pre, pro)
        out[i] = [len(hit), hit.sum(), stop.sum(), stop[hit].sum()]
    return out


def select(cells, sims_null):
    """The predeclared tuning rule: per design family, the setting with the highest mean power
    among those whose null rejection rate stays within two standard errors of the nominal level
    in every tuning null world; if none does, the setting with the smallest worst null rate.
    """
    limit = NOMINAL + 2.0 * math.sqrt(NOMINAL * (1.0 - NOMINAL) / sims_null)
    choice = {}
    for family, cands in SEQ_CANDIDATES.items():
        rows = []
        for cand in cands:
            key = design_key(cand)
            nulls = [c["rate"] for c in cells if c["design"] == key and c["sharpe"] == 0.0]
            alts = [c["rate"] for c in cells if c["design"] == key and c["sharpe"] > 0.0]
            rows.append((cand, max(nulls), float(np.mean(alts))))
        ok = [r for r in rows if r[1] <= limit]
        best = max(ok, key=lambda r: r[2]) if ok else min(rows, key=lambda r: r[1])
        choice[family] = {"design": list(best[0]), "worst_null_rate": best[1], "mean_power": best[2],
                          "held_level": bool(ok), "limit": limit,
                          "candidates": [{"design": list(c), "worst_null_rate": a, "mean_power": p}
                                         for c, a, p in rows]}
    return choice


def design_key(design):
    return "/".join(str(x) for x in design)


# -- risk target ---------------------------------------------------------------------------------------
RISK_ROWS = (180, 365, 730, 1825, 3652)
RISK_HORIZONS = (1, 7, 28, 90)
RISK_RATIOS = (1.0, 1.25, 1.5, 2.0)
RISK_ACCURACY = (1.0, 0.75)
RISK_STATS = ("log_variance", "decline_event")


def _welch(y, on):
    """Welch t (on minus off) along the last axis, groups given by a boolean mask of the same shape."""
    n1, n0 = on.sum(axis=-1), (~on).sum(axis=-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        m1, m0 = (y * on).sum(axis=-1) / n1, (y * ~on).sum(axis=-1) / n0
        v1 = (((y - m1[..., None]) ** 2) * on).sum(axis=-1) / (n1 - 1)
        v0 = (((y - m0[..., None]) ** 2) * ~on).sum(axis=-1) / (n0 - 1)
        t = (m1 - m0) / np.sqrt(v1 / n1 + v0 / n0)
    return np.where((n1 > 2) & (n0 > 2), t, np.nan)


def risk_chunk(task):
    """One-sided 5% tests that the next h bars are riskier after a high-volatility signal.

    Non-overlapping windows. `log_variance`: Welch test on the log realised variance of the
    window. `decline_event`: Welch test on the indicator that the log price falls by one
    h-bar standard deviation (at the planning volatility) at some point inside the window.
    """
    ratio, accuracy, seed_list = task
    n_max = max(RISK_ROWS)
    r = np.empty((len(seed_list), n_max))
    sig = np.empty((len(seed_list), n_max))
    for i, seed in enumerate(seed_list):
        r[i], _, sig[i] = W.volstate(seed, n_max, ratio, accuracy=accuracy)
    out = np.zeros((len(RISK_ROWS), len(RISK_HORIZONS), len(RISK_STATS), 6))
    crit = C.zq(NOMINAL)
    for a, n in enumerate(RISK_ROWS):
        for b, h in enumerate(RISK_HORIZONS):
            k = (n - 1) // h
            if k < 12:
                continue
            win = r[:, 1:1 + k * h].reshape(len(r), k, h)
            on = sig[:, 0:k * h:h] > 0
            y = np.log(np.maximum((win * win).mean(axis=2), 1e-12))
            out[a, b, 0] = tally(_welch(y, on), crit)
            fell = (np.cumsum(win, axis=2).min(axis=2) <= -W.DAILY_VOL * math.sqrt(h)).astype(float)
            out[a, b, 1] = tally(_welch(fell, on), crit)
    return out


# -- runner --------------------------------------------------------------------------------------------
def code_sha256():
    """Hash of the files that produce these numbers (CRLF-insensitive)."""
    from . import policy as P
    from .canonical import sha256_hex
    here = Path(__file__).resolve().parent
    names = ("conf01a.py", "conf01a_worlds.py", "conf01a_sim.py")
    return sha256_hex("".join(f"{n}:{P._file_hash(here / n)}\n" for n in names).encode())


def _chunks(seed_range, size):
    s = list(seed_range)
    return [s[i:i + size] for i in range(0, len(s), size)]


def rate(k, n):
    """Rate with its 95% Wilson interval."""
    if n <= 0:
        return {"k": int(k), "n": 0, "rate": None, "lo": None, "hi": None}
    z = 1.959963984540054
    p = k / n
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return {"k": int(k), "n": int(n), "rate": p, "lo": max(0.0, mid - half), "hi": min(1.0, mid + half)}


def cell(v):
    """A tally as a record: upper and lower one-sided rejection rates, mean and variance of t."""
    sims, usable, up, lo, st, stt = (float(x) for x in v)
    if sims == 0:
        return None
    mean = st / usable if usable else None
    return {"sims": int(sims), "usable": int(usable), "upper": rate(up, sims), "lower": rate(lo, sims),
            "mean_t": mean, "var_t": (stt / usable - mean * mean) if usable else None}


class Runner:
    def __init__(self, suite, workers, scale, verbose=True):
        self.suite, self.scale, self.verbose = suite, scale, verbose
        self.block = {"report": "report", "smoke": "test"}.get(suite, "tune")
        self.pool = ProcessPoolExecutor(workers) if workers > 1 else None
        self.log = {}

    def sims(self, n):
        return int(max(10, round(n * self.scale))) if n else 0

    def seeds(self, experiment, count):
        return W.seeds(self.block, count, OFFSET[self.block][experiment])

    def map(self, fn, tasks):
        return list(self.pool.map(fn, tasks)) if self.pool else [fn(t) for t in tasks]

    def timed(self, name, fn):
        t0 = time.time()
        out = fn()
        self.log[name] = round(time.time() - t0, 1)
        if self.verbose:
            print(f"  {name}: {self.log[name]:.0f} s", flush=True)
        return out

    def seed_record(self, experiment, count):
        s = self.seeds(experiment, count)
        return {"block": self.block, "first": s[0], "last": s[-1], "count": count} if count else None


def run_size_power(R, sims):
    cells = []
    for kind, effect in WORLDS:
        tasks = [(kind, effect, s, ROWS, HORIZONS, RHOS, BETAS) for s in _chunks(R.seeds("size_power", sims), 125)]
        arr = sum(R.timed(f"size_power {kind}/{effect}", lambda: R.map(size_power_chunk, tasks)))
        for a, rho in enumerate(RHOS):
            for b, beta in enumerate(BETAS):
                for c, n in enumerate(ROWS):
                    for e, h in enumerate(HORIZONS):
                        rec = {name: cell(arr[a, b, c, e, i]) for i, name in enumerate(STATS)}
                        rec = {k: v for k, v in rec.items() if v}
                        if rec:
                            cells.append({"world": kind, "effect": effect, "rho": rho, "beta": beta, "rows": n,
                                          "horizon": h, "stats": rec})
    return {"cells": cells, "seeds": R.seed_record("size_power", sims), "position": "sign of the signal",
            "nominal": NOMINAL}


def run_comparators(R, sims):
    cells = []
    for kind in COMP_WORLDS:
        tasks = [(kind, s) for s in _chunks(R.seeds("comparators", sims), 10)]
        parts = R.timed(f"comparators {kind}", lambda: R.map(comparators_chunk, tasks))
        arr, adm = sum(p[0] for p in parts), sum(p[1] for p in parts)
        for a, rho in enumerate(COMP_RHOS):
            for b, beta in enumerate(COMP_BETAS):
                for c, n in enumerate(COMP_ROWS):
                    for e, h in enumerate(COMP_HORIZONS):
                        rec = {name: cell(arr[a, b, c, e, i]) for i, name in enumerate(COMP_STATS)}
                        cells.append({"world": kind, "rho": rho, "beta": beta, "rows": n, "horizon": h,
                                      "stats": rec, "i1_admitted": rate(adm[a, b, c, e, 0], sims),
                                      "i1_mean_batches": float(adm[a, b, c, e, 1] / sims)})
    return {"cells": cells, "seeds": R.seed_record("comparators", sims), "nominal": NOMINAL,
            "note": "diagnostic comparators; neither method is treated as accepted"}


def run_search(R, sims):
    scen = search_scenarios()
    cells = []
    for kind in SEARCH_WORLDS:
        tasks = [(kind, s, True) for s in _chunks(R.seeds("search", sims), 5)]
        arr = sum(R.timed(f"search {kind}", lambda: R.map(search_chunk, tasks)))
        for si, share in enumerate(SEARCH_SPLITS):
            for ci, (prior, beta, persist) in enumerate(scen):
                for ri, rule in enumerate(SEARCH_RULES):
                    v = dict(zip(SEARCH_FIELDS, (float(x) for x in arr[si, ci, ri])))
                    if v["worlds"]:
                        cells.append({"world": kind, "reserve_share": share, "prior": prior, "beta": beta,
                                      "persistence": persist, "rule": rule, **v})
    true_sharpe = {b: b * C.capture(SEARCH["h"], SEARCH["rho"]) * math.sqrt(SEARCH["family_corr"] * C.DAYS)
                   for b in SEARCH_BETAS}
    return {"cells": cells, "config": SEARCH, "member_true_sharpe": true_sharpe,
            "seeds": R.seed_record("search", sims)}


def run_sequential(R, sims_null, sims_alt, designs):
    cells, keys = [], [design_key(d) for d in designs]
    grid = [(k, rho, "stable", 0.0, sims_null) for k, rho in SEQ_NULLS]
    grid += [(k, 0.9, eff, s, sims_alt) for k, eff in SEQ_ALTS for s in SEQ_SHARPES]
    for kind, rho, effect, sharpe, sims in grid:
        tasks = [(kind, rho, effect, sharpe, s, designs) for s in _chunks(R.seeds("sequential", sims), 250)]
        arr = sum(R.timed(f"sequential {kind}/{rho}/{effect}/{sharpe}", lambda: R.map(sequential_chunk, tasks)))
        for i, key in enumerate(keys):
            n, k, stop, stop_hit = (float(x) for x in arr[i])
            cells.append({"world": kind, "rho": rho, "effect": effect, "sharpe": sharpe, "design": key,
                          **rate(k, n), "mean_stop_years": stop / n / C.DAYS,
                          "mean_stop_years_when_rejecting": stop_hit / k / C.DAYS if k else None})
    return {"cells": cells, "config": SEQ, "sims_null": sims_null, "sims_alt": sims_alt,
            "seeds": {"null": R.seed_record("sequential", sims_null), "alt": R.seed_record("sequential", sims_alt)}}


def run_risk(R, sims):
    cells = []
    for ratio in RISK_RATIOS:
        for acc in RISK_ACCURACY:
            tasks = [(ratio, acc, s) for s in _chunks(R.seeds("risk", sims), 250)]
            arr = sum(R.timed(f"risk {ratio}/{acc}", lambda: R.map(risk_chunk, tasks)))
            for a, n in enumerate(RISK_ROWS):
                for b, h in enumerate(RISK_HORIZONS):
                    rec = {name: cell(arr[a, b, i]) for i, name in enumerate(RISK_STATS)}
                    if rec["log_variance"]:
                        cells.append({"vol_ratio": ratio, "accuracy": acc, "rows": n, "horizon": h, "stats": rec})
    return {"cells": cells, "seeds": R.seed_record("risk", sims), "state_length": 60, "nominal": NOMINAL}


def run(suite, workers=2, scale=1.0, sections=None, verbose=True):
    R = Runner(suite, workers, scale, verbose)
    n_sp, n_cmp, n_search, n_null, n_alt, n_risk = (R.sims(x) for x in PLAN[suite])
    out = {"format": FORMAT, "suite": suite, "namespace": W.NAMESPACE, "seed_blocks": W.SEEDS,
           "seed_block_used": R.block, "code_sha256": code_sha256(), "scale": scale,
           "versions": {"numpy": np.__version__, "scipy": __import__("scipy").__version__},
           "world_parameters": {"daily_vol": W.DAILY_VOL, "drift": W.DRIFT, "regime_drift": W.REGIME_DRIFT,
                                "regime_length": W.REGIME_LENGTH, "garch": [W.GARCH_A, W.GARCH_B],
                                "effect_lag": W.EFFECT_LAG}}
    want = lambda name: sections is None or name in sections
    t0 = time.time()
    if suite == "tune":
        designs = [list(d) for cands in SEQ_CANDIDATES.values() for d in cands]
        out["sequential"] = run_sequential(R, n_null, n_alt, designs)
        out["selected"] = select(out["sequential"]["cells"], n_null)
    else:
        choice = conf01a_choice.SEQ_CHOICE
        if choice is None and want("sequential"):
            raise SystemExit("lab.conf01a_choice.SEQ_CHOICE is not set: run the tuning suite and freeze its "
                             "selection first")
        if want("size_power"):
            out["size_power"] = run_size_power(R, n_sp)
        if want("comparators"):
            out["comparators"] = run_comparators(R, n_cmp)
        if want("search"):
            out["search"] = run_search(R, n_search)
        if want("sequential"):
            out["sequential"] = run_sequential(R, n_null, n_alt, [list(d) for d in choice.values()])
            out["sequential"]["choice"] = {k: list(v) for k, v in choice.items()}
        if want("risk"):
            out["risk"] = run_risk(R, n_risk)
    out["seconds"] = {**R.log, "total": round(time.time() - t0, 1)}
    if R.pool:
        R.pool.shutdown()
    return out


TUNING_RULE = (
    "Per design family of SEQ_CANDIDATES: among the candidate settings whose rejection rate is at most "
    "nominal + 2 * sqrt(nominal * (1 - nominal) / simulations) in every null world of SEQ_NULLS, take the one "
    "with the highest mean rejection rate over the alternatives SEQ_ALTS x SEQ_SHARPES; ties go to the earlier "
    "candidate. If no candidate qualifies, take the one with the smallest worst null rate and record that the "
    "family did not hold its level. Nothing else is tuned. World parameters and effect sizes are assumptions "
    "fixed in the code before any run; no result of the reporting suite changes any setting.")


def declaration():
    """Seeds, experiments and the tuning rule, written before any experiment is run."""
    return {"format": "btc-lab/conf01a-declaration/1", "task": "CONF-01A", "namespace": W.NAMESPACE,
            "streams": W._STREAM, "seed_blocks": {k: {"first": lo, "last": hi - 1} for k, (lo, hi) in W.SEEDS.items()},
            "block_use": {"test": "development of the code and permanent tests; never reported",
                          "tune": "the tuning suite and the dry run `check`", "report": "the reporting suite only"},
            "offsets": OFFSET, "simulations_per_cell": {k: dict(zip(
                ("size_power", "comparators", "search", "sequential_null", "sequential_alt", "risk"), v))
                for k, v in PLAN.items()},
            "grids": {"rows": ROWS, "horizons": HORIZONS, "rhos": RHOS, "betas": BETAS, "worlds": WORLDS,
                      "comparators": {"rows": COMP_ROWS, "horizons": COMP_HORIZONS, "rhos": COMP_RHOS,
                                      "betas": COMP_BETAS, "worlds": COMP_WORLDS},
                      "search": {**SEARCH, "splits": SEARCH_SPLITS, "priors": SEARCH_PRIORS, "betas": SEARCH_BETAS,
                                 "worlds": SEARCH_WORLDS, "rules": SEARCH_RULES},
                      "sequential": {**SEQ, "nulls": SEQ_NULLS, "sharpes": SEQ_SHARPES, "alternatives": SEQ_ALTS,
                                     "candidates": SEQ_CANDIDATES},
                      "risk": {"rows": RISK_ROWS, "horizons": RISK_HORIZONS, "ratios": RISK_RATIOS,
                               "accuracy": RISK_ACCURACY}},
            "tuning_rule": TUNING_RULE, "nominal": NOMINAL, "code_sha256": code_sha256(),
            "world_parameters": {"daily_vol": W.DAILY_VOL, "drift": W.DRIFT, "regime_drift": W.REGIME_DRIFT,
                                 "regime_length": W.REGIME_LENGTH, "garch": [W.GARCH_A, W.GARCH_B],
                                 "effect_lag": W.EFFECT_LAG}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--suite", choices=sorted(PLAN))
    ap.add_argument("--declare", action="store_true", help="write the seed and experiment declaration")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--sections", nargs="*", default=None)
    a = ap.parse_args(argv)
    path = Path(a.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    if a.declare:
        path.write_text(json.dumps(declaration(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"wrote {path}")
        return
    if not a.suite:
        ap.error("--suite or --declare is required")
    out = run(a.suite, a.workers, a.scale, a.sections)
    path.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {path} ({out['seconds']['total']:.0f} s)")


if __name__ == "__main__":
    main()
