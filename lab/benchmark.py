"""Benchmark: measure research procedures on worlds whose truth is known. Protected core.

A "procedure" maps the results of one fixed search (lab.search.grid on exploration rows) to a
set of promoted configurations. For each world family the benchmark estimates, with Monte
Carlo intervals, how often a procedure promotes something false, how often it finds the
planted effect, and what the restricted reserve then says about the winner.

The same harness compares anything that produces promotions: generators, search algorithms,
statistical rules, promotion policies. Protected runs use seeds derived from a key that
optimisers never hold and return aggregates only.
"""
import copy
import json
import re
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import stats

from . import comparators as C
from . import engine as G
from . import evaluate as E
from . import policy as P
from . import search, worlds
from .access import Dataset
from .canonical import canonical, digest
from .spec import lookback_rows, maturity_rows, normalize, overlap_rows

N_TOTAL, N_EXPLORE = 3200, 2500
ALPHA = 0.05
# sign_flip is the lab's promotion rule; the others are comparators measured side by side.
PROCEDURES = ("naive_iid", "naive_hac", "holm_hac", "by_hac", "bootstrap_max_t", "shift_null",
              "sign_flip_per_decision", "wild_per_bar", "holm_batch", "sign_flip",
              "sign_flip_at_0.10")
NULLS = ("null_iid", "null_garch", "null_ar", "null_persistent", "null_feedback", "null_drift")
EFFECTS = ("linear", "threshold", "ushape", "interaction", "regime", "delayed", "break", "missing")
# Which grid variants carry a real effect in each world; anything else on the planted source is
# false, except variants listed as ambiguous, which are left out of both counts.
_LEVEL = {"z90", "z30", "tail", "lag10", "regime"}
TRUE = {"linear": _LEVEL, "break": _LEVEL, "missing": _LEVEL, "regime": _LEVEL, "delayed": _LEVEL,
        "threshold": {"z90", "z30", "tail", "regime", "lag10"}, "ushape": {"absz"},
        "interaction": {"pair"}}
AMBIGUOUS = {"threshold": {"absz"}, "ushape": {"tail"}}
_SPECS = {}
# The search of run(): its arguments default to these, the configuration of benchmark_dev.json.
HORIZONS = (7, 28)
FAMILIES = ("grid", "windows")
MIN_ROWS = 100                 # valid exploration rows below which a world does not test a rule
RESERVE_LABELS = 8             # non-overlapping labels below which a reserve check is inconclusive
# Long windows of the "windows" family, in the order tiers are added. A tier's short window is a
# third of its long one, so with long windows in 60..179 no rule is produced twice.
WINDOWS = (90, 60, 120, 70, 110, 80, 100, 130, 140, 150, 160, 170)
WINDOWS_VERSION = "grid-windows-v1"
_DEFAULT = (N_EXPLORE, N_TOTAL, HORIZONS, "grid", None)


def _generator(family):
    return search.GRID_VERSION if family == "grid" else f"{WINDOWS_VERSION}+{search.GRID_VERSION}"


def _family(name, horizons, size):
    """Raw specs of a named family at these horizons.

    grid     lab.search.grid: 51 configurations per horizon.
    windows  `size` configurations in whole tiers of the grid, one per long window of WINDOWS.
             A tier is the grid with its 90-row window replaced by w and its 30-row window by
             w // 3, so every rule keeps the variant and sources that give it a truth label.
    """
    tier = len(search.grid("BENCH", "world", horizons=horizons))
    if not tier:
        raise ValueError("empty family: at least one horizon is required")
    if name == "grid":
        if size not in (None, tier):
            raise ValueError(f"the grid family has {tier} configurations at these horizons, "
                             f"not {size!r}")
        return search.grid("BENCH", "world", horizons=horizons)
    if name != "windows":
        raise ValueError(f"unknown family {name!r}: expected one of {FAMILIES}")
    if type(size) is not int or size < 1:
        raise ValueError(f"empty family: the windows family needs a positive size, not {size!r}")
    if size % tier or size // tier > len(WINDOWS):
        raise ValueError(f"the windows family comes in whole tiers of {tier} configurations at "
                         f"these horizons, up to {tier * len(WINDOWS)}; {size} is not one")
    out = []
    for w in WINDOWS[:size // tier]:
        new = {"90": str(w), "30": str(w // 3)}
        rename = lambda text: re.sub(r"(z|rank)(90|30)", lambda m: m[1] + new[m[2]], text)
        for s in copy.deepcopy(search.grid("BENCH", "world", horizons=horizons)):
            for f in s["features"]:
                for t in f["transforms"]:
                    if "w" in t:
                        t["w"] = int(new[str(t["w"])])
            s["title"] = rename(s["title"])
            s["hypothesis"]["statement"] = rename(s["hypothesis"]["statement"])
            s["provenance"]["generator"] = _generator(name)
            s["extensions"]["window"] = w
            out.append(s)
    return out


def grid_specs(horizons=HORIZONS, family="grid", size=None):
    """Normalised specs of a named family, built once per process. Default: the lab's grid."""
    args = (family, tuple(horizons), size)
    key = "grid" if args == ("grid", HORIZONS, None) else args
    if key not in _SPECS:
        _SPECS[key] = [normalize(s) for s in _family(*args)]
    return _SPECS[key]


def _single(horizons):
    """Title of the one prespecified test: the persistent feature at the longest horizon."""
    return f"f3 z90>0 h{max(horizons)}"


def label(n, truth):
    ext = n["extensions"]
    if not truth["sources"] or sorted(ext["sources"]) != sorted(truth["sources"]):
        return "false"
    if ext["variant"] in TRUE[truth["effect"]]:
        return "true"
    return "ambiguous" if ext["variant"] in AMBIGUOUS.get(truth["effect"], ()) else "false"


def _head(ds, rows):
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)


# -- comparator: circular-shift null ------------------------------------------------------------
def masked_corr(P_, M, Y):
    """Correlation of each position column with each target column over that column's rows."""
    cnt = np.maximum(M.sum(axis=0), 1.0)
    pc = P_ * M - M * ((P_ * M).sum(axis=0) / cnt)
    sd_p = np.sqrt((pc * pc).sum(axis=0) / cnt)
    cov = pc.T @ Y / cnt[:, None]
    mean_y = M.T @ Y / cnt[:, None]
    var_y = np.maximum(M.T @ (Y * Y) / cnt[:, None] - mean_y ** 2, 0.0)
    denom = sd_p[:, None] * np.sqrt(var_y)
    return np.where(denom > 1e-300, cov / np.where(denom > 1e-300, denom, 1.0), 0.0)


def shift_null(specs, series, ds, surrogates, seed):
    """Adjusted p-values from circularly shifting returns against the fixed positions.

    Keeps the serial dependence of returns and of every feature and destroys their alignment,
    including the alignment between a feature and volatility. That last point makes it
    anti-conservative for volatility-linked features; it is measured here, not used.
    """
    price = ds.columns[specs[0]["target"]["source"]]
    r = np.diff(np.log(price))
    gap = max(2 * max(maturity_rows(n) for n in specs), max(lookback_rows(n) for n in specs), 30)
    shifts = np.random.default_rng(seed).choice(np.arange(gap, len(r) - gap), surrogates, False)
    R = np.column_stack([r] + [np.roll(r, int(s)) for s in shifts])
    LP = np.vstack([np.zeros((1, R.shape[1])), np.cumsum(R, axis=0)])
    stat = np.zeros((len(specs), R.shape[1]))
    groups = {}
    for j, n in enumerate(specs):
        groups.setdefault(canonical(n["target"]), []).append(j)
    for key, members in groups.items():
        Y = np.nan_to_num(G.target(np.exp(LP), json.loads(key)))
        Pm = np.column_stack([np.nan_to_num(series[j]["p"]) for j in members])
        M = np.column_stack([series[j]["valid"].astype(float) for j in members])
        stat[members] = masked_corr(Pm, M, Y)
    scale = stat[:, 1:].std(axis=1, ddof=1)
    z = np.abs(stat) / np.where(scale > 1e-300, scale, np.inf)[:, None]
    null_max = z[:, 1:].max(axis=0)
    return (1.0 + (null_max[None, :] >= z[:, :1]).sum(axis=1)) / (surrogates + 1.0)


# -- one simulated world --------------------------------------------------------------------------
def reserve_outcome(n, ds, direction, alpha, explore=N_EXPLORE):
    """What a reserve check would say for spec n on rows after the exploration boundary."""
    s = G.compute(n, ds)
    s["valid"] = s["valid"] & (np.arange(len(ds.t)) >= explore + maturity_rows(n))
    rows = int(s["valid"].sum())
    if rows * n["data"]["step"] // n["target"]["horizon"] < RESERVE_LABELS \
            or s["p"][s["valid"]].std() == 0:
        return "inconclusive", 0.0
    d, gap, _ = G.differential(n, s)
    bm = E.batch_means(d, E.batches(len(d), gap), gap)
    p_one = float(stats.t.sf(direction * bm["t"], bm["q"] - 1))
    return ("replicated" if p_one <= alpha else "contradicted" if p_one >= 1 - alpha
            else "inconclusive"), float(G.decision_series(s).mean())


def decision_matrix(series):
    """Per-decision series with overlapping labels on a common calendar: comparator input."""
    rows = np.flatnonzero(np.any([s["valid"] for s in series], axis=0))
    D = np.zeros((len(rows), len(series)))
    for k, s in enumerate(series):
        full = np.zeros(len(s["valid"]))
        full[s["valid"]] = G.decision_series(s)
        D[:, k] = full[rows]
    return D


def one_world(task):
    """Run every procedure on one simulated world. Returns small plain numbers only.

    A sixth task field, built by run(), replaces the default rows, horizons and family.
    """
    kind, seed, beta, reps, surrogates = task[:5]
    explore, total, horizons, family, size = task[5] if len(task) > 5 else _DEFAULT
    specs = grid_specs(horizons, family, size)
    ds, truth = worlds.make_world(kind, seed, total, beta)
    ex = _head(ds, explore)
    cache = {}
    series = [G.compute(n, ex, cache=cache) for n in specs]
    live = [i for i, s in enumerate(series)
            if s["valid"].sum() >= MIN_ROWS and s["p"][s["valid"]].std() > 0]
    specs, series = [specs[i] for i in live], [series[i] for i in live]
    D = decision_matrix(series)
    rows, q = len(D), max(overlap_rows(n) for n in specs)
    mean = D.mean(axis=0)
    p_iid = 2 * stats.norm.sf(np.abs(mean / (D.std(axis=0, ddof=1) / np.sqrt(rows))))
    p_hac = 2 * stats.norm.sf(np.abs(mean / C.nw_se(D, C.auto_lags(rows, q))))
    bars, gap = G.family_matrix(specs, series)          # the lab's per-bar tranche series
    nb = E.batches(len(bars), gap)
    sf = E.sign_flip_max_t(E.batch_matrix(bars, nb, gap), 1999, seed)
    p_batch = 2 * stats.t.sf(np.abs(sf["t"]), nb - 1)
    promoted = {"naive_iid": p_iid < ALPHA, "naive_hac": p_hac < ALPHA,
                "holm_hac": E.adjust(p_hac, "holm") < ALPHA,
                "by_hac": E.adjust(p_hac, "fdr_by") < ALPHA,
                "bootstrap_max_t": C.bootstrap_max_t(D, C.default_block(rows, q), reps,
                                                     seed)["p_adj"] <= ALPHA,
                "shift_null": shift_null(specs, series, ex, surrogates, seed) <= ALPHA,
                # The same sign-flip test on overlapping per-decision series, purged by the overlap.
                "sign_flip_per_decision": E.sign_flip_max_t(
                    E.batch_matrix(D, E.batches(rows, q), q), 1999, seed)["p_adj"] <= ALPHA,
                "wild_per_bar": C.wild_max_t(bars, 999, seed) <= ALPHA,
                "holm_batch": E.adjust(p_batch, "holm") < ALPHA,
                "sign_flip": sf["p_adj"] <= ALPHA, "sign_flip_at_0.10": sf["p_adj"] <= 0.10}
    labels = np.array([label(n, truth) for n in specs])
    out = {"kind": kind, "beta": beta}
    for name, hit in promoted.items():
        out[name] = (int((hit & (labels == "false")).sum()), int((hit & (labels == "true")).sum()))
    # One prespecified test, worst case for dependence: persistent feature, longest labels
    # (28 bars by default). A world that cannot test it is an error, never a silent zero.
    single = _single(horizons)
    k = next((i for i, n in enumerate(specs) if n["title"] == single), None)
    if k is None:
        raise ValueError(f"{single!r} has fewer than {MIN_ROWS} valid rows in the first "
                         f"{explore} rows of world {kind}/{seed}")
    out["single"] = (int(p_iid[k] < ALPHA), int(p_hac[k] < ALPHA), int(p_batch[k] < ALPHA))
    # The in-sample winner under the lab's rule, and what protected rows say about it.
    w = int(np.argmin(sf["p_adj"] - 1e-9 * np.abs(sf["t"])))
    own = float(G.decision_series(series[w]).mean())
    outcome, res = reserve_outcome(specs[w], ds, 1.0 if own > 0 else -1.0, ALPHA, explore)
    out["winner"] = (str(labels[w]), bool(sf["p_adj"][w] <= 0.10), outcome,
                     float(abs(sf["t"][w])), own, float(res))
    return out


def _rate(k, n):
    lo, hi = E.wilson(k, n)
    return {"rate": k / n, "ci95": [lo, hi], "k": int(k), "n": int(n)}


def summarise(rows):
    """Aggregate one (kind, beta) cell of the benchmark."""
    n = len(rows)
    cell = {"sims": n, "procedures": {}}
    for name in PROCEDURES:
        false, true = np.array([r[name][0] for r in rows]), np.array([r[name][1] for r in rows])
        cell["procedures"][name] = {"any_false": _rate(int((false > 0).sum()), n),
                                    "any_true": _rate(int((true > 0).sum()), n),
                                    "mean_false": float(false.mean())}
    single = np.array([r["single"] for r in rows])
    cell["single_test_size"] = {name: _rate(int(single[:, i].sum()), n)
                                for i, name in enumerate(("iid", "hac_normal", "batch_means_t"))}
    win = [r["winner"] for r in rows]
    groups = {"all_winners": win, "promoted_true": [x for x in win if x[1] and x[0] == "true"],
              "promoted_false": [x for x in win if x[1] and x[0] == "false"]}
    cell["reserve"] = {}
    for name, g in groups.items():
        if g:
            cell["reserve"][name] = {
                "n": len(g), **{o: _rate(sum(x[2] == o for x in g), len(g))
                                for o in ("replicated", "contradicted", "inconclusive")},
                "median_explore_estimate": float(np.median([abs(x[4]) for x in g])),
                "median_reserve_estimate": float(np.median([np.sign(x[4]) * x[5] for x in g]))}
    cell["winner_abs_t_median"] = float(np.median([x[3] for x in win]))
    return cell


def _map(fn, tasks, workers, chunk):
    if workers > 1:
        with ProcessPoolExecutor(workers) as pool:
            return list(pool.map(fn, tasks, chunksize=chunk))
    return [fn(t) for t in tasks]


def _configure(rows_explore, rows_reserve, horizons, family, family_size, surrogates):
    """Check the arguments of run() that fix the search; return (task field, description).

    Raises ValueError, so that an impossible configuration fails before a world is generated.
    """
    for name, value in (("rows_explore", rows_explore), ("rows_reserve", rows_reserve)):
        if type(value) is not int or value < 1:
            raise ValueError(f"{name} must be a positive integer, not {value!r}")
    horizons = tuple(horizons)
    if any(type(h) is not int or h < 1 for h in horizons) or len(set(horizons)) < len(horizons):
        raise ValueError(f"horizons must be distinct positive integers, not {horizons!r}")
    if family not in FAMILIES:
        raise ValueError(f"unknown family {family!r}: expected one of {FAMILIES}")
    if family_size is not None and type(family_size) is not int:
        raise ValueError(f"family_size must be an integer, not {family_size!r}")
    specs = grid_specs(horizons, family, family_size)
    size = None if family == "grid" else family_size
    # Exploration: every rule must be able to reach MIN_ROWS valid decisions, and the
    # circular-shift comparator draws `surrogates` distinct shifts between two gaps (shift_null).
    reach = lambda n: lookback_rows(n) + maturity_rows(n)
    worst = max(specs, key=reach)
    if rows_explore < reach(worst) + MIN_ROWS:
        raise ValueError(
            f"rows_explore={rows_explore} is too short for {worst['title']!r}: its window needs "
            f"{lookback_rows(worst)} rows, its label {maturity_rows(worst)} more to mature, and "
            f"a rule is tested on at least {MIN_ROWS} decisions ({reach(worst) + MIN_ROWS} rows)")
    gap = max(2 * max(maturity_rows(n) for n in specs), max(lookback_rows(n) for n in specs), 30)
    if rows_explore < 2 * gap + surrogates + 1:
        raise ValueError(
            f"rows_explore={rows_explore} is too short for {surrogates} circular shifts at least "
            f"{gap} rows from either end ({2 * gap + surrogates + 1} rows)")
    # Reserve: a decision counts after a purge of one maturity and once its own label matured.
    labels = {}
    for n in specs:
        h, rows = n["target"]["horizon"], rows_reserve - 2 * maturity_rows(n)
        if rows < 1:
            raise ValueError(
                f"horizon {h} cannot mature in rows_reserve={rows_reserve}: the purge after "
                f"exploration and the label take {maturity_rows(n)} rows each "
                f"({2 * maturity_rows(n) + 1} rows for one decision)")
        count = rows * n["data"]["step"] // h
        labels[h] = min(labels.get(h, count), count)
    described = {"rows_explore": rows_explore, "rows_reserve": rows_reserve,
                 "horizons": list(horizons), "family": family, "family_size": len(specs),
                 "generator": _generator(family), "family_sha256": digest(specs),
                 "single_test": _single(horizons),
                 "reserve_labels": {str(h): labels[h] for h in horizons},
                 "reserve_labels_needed": RESERVE_LABELS}
    if family == "windows":
        described["windows"] = list(dict.fromkeys(n["extensions"]["window"] for n in specs))
    return (rows_explore, rows_explore + rows_reserve, horizons, family, size), described


def run(suite="dev", sims=200, null_sims=None, kinds=None, betas=(0.06, 0.12), reps=399,
        surrogates=199, key=None, workers=1, rows_explore=N_EXPLORE,
        rows_reserve=N_TOTAL - N_EXPLORE, horizons=HORIZONS, family="grid", family_size=None):
    """Run the benchmark and return a report with Monte Carlo intervals for every rate.

    The last five arguments fix the search: the rows a search may use, the reserve rows after
    them, the label horizons and the family (`grid`, or `windows` with a size: see _family).
    Their defaults are the configuration of docs/lab/benchmark_dev.json and leave its report
    unchanged. Any other configuration is checked before a world is generated and described in
    the report under "configuration", so two configurations cannot be mistaken for each other.
    """
    started = time.time()
    setup, described = _configure(rows_explore, rows_reserve, horizons, family, family_size,
                                  surrogates)
    kinds = kinds or NULLS + EFFECTS
    tasks, cells = [], []
    for kind in kinds:
        for beta in ((0.0,) if kind in NULLS else betas):
            count = (null_sims or sims) if kind in NULLS else sims
            cells.append((kind, beta))
            tasks += [(kind, s, beta, reps, surrogates, setup)
                      for s in worlds.seeds(suite, count, key)]
    results = _map(one_world, tasks, workers, 8)
    report = {"benchmark": "btc-lab/benchmark/1", "suite": suite, "alpha": ALPHA,
              "rows_explore": rows_explore, "rows_reserve": rows_reserve,
              "family_size": described["family_size"], "bootstrap_reps": reps,
              "surrogates": surrogates, "worlds_version": worlds.VERSION,
              "generator": described["generator"],
              "compute_fingerprint": P.compute_fingerprint(), "cells": {}}
    if setup != _DEFAULT:
        report["configuration"] = described
    for kind, beta in cells:
        rows = [r for r in results if r["kind"] == kind and r["beta"] == beta]
        report["cells"][f"{kind}@{beta:g}"] = summarise(rows)
    report["elapsed_s"] = round(time.time() - started, 1)
    return report


# -- adaptive search: why adjusting over the visited configurations is not enough -----------------
def _adaptive_space():
    if "adaptive" not in _SPECS:
        specs = []
        for h in (7, 28):
            for f in ("f0", "f1", "f2", "f3", "f4", "f5"):
                for w in (20, 30, 45, 60, 90, 120):
                    for thr in (-0.5, 0.0, 0.5):
                        for lag in (0, 5):
                            s = search.grid("ADAPT", "world", (f,), (h,))[0]
                            s["features"][0]["transforms"] = [{"op": "zscore", "w": w}] + (
                                [{"op": "lag", "k": lag}] if lag else [])
                            s["position"]["value"] = thr
                            s["extensions"] = {"group": len(specs) // 36,
                                               "first": w == 90 and thr == 0.0 and lag == 0}
                            specs.append(normalize(s))
        _SPECS["adaptive"] = specs
    return _SPECS["adaptive"]


def adaptive_world(task):
    """Two-stage search on a null world: test 12 base rules, then refine the best two groups.

    Three analyses of the same search, all with the sign-flip max-statistic, differing only in
    the set of configurations they account for:
      enumerated  the 82 configurations this run happened to visit, treated as if fixed;
      procedure   the adaptive search itself re-run under every sign pattern;
      full        all 432 configurations the search could have visited.
    Returns whether each rejects the global null at 5% and at 10%.
    """
    kind, seed = task
    specs = _adaptive_space()
    ds, _ = worlds.make_world(kind, seed, N_TOTAL, 0.0)
    ex = _head(ds, N_EXPLORE)
    cache = {}
    D, gap = G.family_matrix(specs, [G.compute(n, ex, cache=cache) for n in specs])
    T = np.abs(E.sign_flip_t(E.batch_matrix(D, E.batches(len(D), gap), gap), 1999, seed))
    first = np.array([n["extensions"]["first"] for n in specs])
    group = np.array([n["extensions"]["group"] for n in specs])
    top = np.argsort(-T[:, first], axis=1)[:, :2]        # per sign pattern: best two base rules
    visited = first[None, :] | (group[None, :] == top[:, :1]) | (group[None, :] == top[:, 1:2])
    stat_proc = np.where(visited, T, 0.0).max(axis=1)
    seen = visited[0]
    p = (np.mean(T[:, seen].max(axis=1) >= T[0, seen].max()),
         np.mean(stat_proc >= stat_proc[0]), np.mean(T.max(axis=1) >= T[0].max()))
    return [int(x <= a) for a in (0.05, 0.10) for x in p] + [int(seen.sum())]


def adaptive_experiment(sims=200, kind="null_garch", workers=1, suite="dev", key=None):
    rows = np.array(_map(adaptive_world, [(kind, s) for s in worlds.seeds(suite, sims, key)],
                         workers, 4))
    names = ("enumerated_visited_only", "procedure_level", "full_space")
    return {"experiment": "adaptive-two-stage/1", "world": kind, "sims": sims,
            "space": len(_adaptive_space()), "visited": int(rows[:, 6].mean()),
            "false_rejection": {f"alpha_{a}": {name: _rate(int(rows[:, 3 * j + i].sum()), sims)
                                               for i, name in enumerate(names)}
                                for j, a in enumerate(("0.05", "0.10"))}}


# -- diagnostic: does centring returns by their sample mean distort the family test? --------------
def centring_world(task):
    """Family sign-flip p-value on one null world, computed twice: with returns centred by their
    sample mean, as lab.engine.differential does, and by the true drift, which only a simulation
    knows. Returns the two p-values. For null worlds without missing data or regime drift."""
    kind, seed = task
    specs = grid_specs()
    ex = _head(worlds.make_world(kind, seed, N_TOTAL, 0.0)[0], N_EXPLORE)
    cache = {}
    own, true = (np.zeros((len(ex.t), len(specs))) for _ in range(2))
    for k, n in enumerate(specs):
        s = G.compute(n, ex, cache=cache)
        rows = np.flatnonzero(s["valid"])
        lo, hi = rows[0] + n["target"]["execution_lag"] + 1, rows[-1] + maturity_rows(n) + 1
        r, w = s["r"][lo:hi], G.tranche_weights(n, s)[lo:hi]
        own[lo:hi, k], true[lo:hi, k] = w * (r - r.mean()), w * (r - worlds.DRIFT)
    rows = np.flatnonzero(np.abs(own).sum(axis=1) > 0)
    a, b = rows[0], rows[-1] + 1
    q = E.batches(b - a)
    return [E.sign_flip_max_t(E.batch_matrix(m[a:b], q), 1999, seed)["p_global"]
            for m in (own, true)]


def centring_report(kind, seeds, pvalues):
    """Rejection counts under the two centrings. The p-values are multiples of 1/2000 and are
    hashed as integers, so a rerun can be compared with a saved report exactly."""
    counts = np.rint(np.asarray(pvalues, dtype=float) * 2000).astype(int)
    names = ("sample_mean", "true_drift")
    return {"experiment": "centring/1", "world": kind, "sims": len(seeds),
            "first_seed": int(seeds[0]), "last_seed": int(seeds[-1]), "rows_explore": N_EXPLORE,
            "family_size": len(grid_specs()), "patterns": 2000,
            "compute_fingerprint": P.compute_fingerprint(),
            "pvalue_counts_sha256": digest(counts.tolist()),
            "false_rejection": {f"alpha_{a}": {
                name: _rate(int((counts[:, i] <= round(2000 * float(a))).sum()), len(seeds))
                for i, name in enumerate(names)} for a in ("0.01", "0.05", "0.10")}}


def centring_experiment(sims=2000, kind="null_iid", skip=0, workers=1):
    seeds = worlds.seeds("dev", skip + sims)[skip:]
    return centring_report(kind, seeds,
                           _map(centring_world, [(kind, s) for s in seeds], workers, 8))
