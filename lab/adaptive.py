"""Search over declared universes with valid selection accounting (SEARCH-01). Unprotected.

Three admissible ways to search a universe declared in lab.spaces, all built on the lab's
existing inference and calling only its frozen interface (engine.compute, engine.family_matrix,
evaluate.batches, batch_matrix, sign_flip_t, sign_flip_max_t):

1. full_space        the whole universe is computed; a search may visit it in any order;
2. procedure_level   a search that reads the data only through the t-statistics of what it
                     visits is re-run under every sign pattern;
3. validation_split  a search that cannot be re-run explores the first rows and submits a short
                     frozen list, tested as a fixed family on the later rows.

What each one may claim, what was measured and what was not are in docs/lab/ADAPTIVE_SEARCH.md.
Every number here comes from synthetic worlds; none is evidence about a market.
"""
import argparse
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from . import engine as G
from . import evaluate as E
from . import policy as P
from . import spaces as S
from . import worlds
from .access import Dataset
from .canonical import digest, plain, sha256_hex
from .spec import compute_id, maturity_rows

NAMESPACE = 106                    # random streams of this module: [106, stream, seed] (PLAN-01 6.1)
VERSION = 1
MODES = ("full_space", "procedure_level", "validation_split")
ALPHAS = (0.05, 0.10)
N_TOTAL, N_EXPLORE = 3200, 2500    # as lab.benchmark: rows generated, rows a search may use
PER_GROUP = 6
# Random stream of each panel kind. Frozen: a new kind takes the next free number.
_STREAM = {"panel_null": 0, "panel_sparse": 1, "panel_dense": 2, "panel_nested": 3,
           "panel_pair": 4, "panel_dense_mixed": 5}
# Effects that are monotone in single columns: a rule on one of them is true.
LINEAR = ("panel_sparse", "panel_dense", "panel_dense_mixed", "linear", "delayed")


# -- worlds: a panel of exogenous features in mechanism groups (ICD-C) ------------------------------
def make(kind, seed, n=N_TOTAL, beta=0.0, groups=4):
    """Return (Dataset, truth). Deterministic in (VERSION, kind, seed, n, beta, groups).

    Returns are those of lab.worlds `null_garch`: unpredictable, GARCH(1,1) volatility,
    Student-t(5) shocks. Features x000, x001, ... are independent AR(1) series with the
    persistences of lab.worlds, six per mechanism group, independent of returns and of
    volatility: the class of features for which the lab's inference has been measured. A world
    with more groups extends a smaller one with the same seed, so universes can be nested.

    Planted signals have unit variance and move the conditional mean two bars later, as in
    lab.worlds, so `beta` is the total daily signal-to-noise ratio in every kind:
      panel_sparse  x000 alone                              (one strong effect)
      panel_dense   (x000 + ... + x005) / sqrt(6)           (six weak effects in one group)
      panel_dense_mixed  the same with alternating signs    (weak effects that disagree in sign)
      panel_nested  sqrt(2) * x000 where x001 > 0           (a main effect and a condition)
      panel_pair    sign(x000) * sign(x001)                 (an interaction with no main effect)
    """
    rng = np.random.default_rng([NAMESPACE, _STREAM[kind], int(seed)])
    eps = rng.standard_t(5, n) / np.sqrt(5.0 / 3.0)
    f = np.column_stack([
        lfilter([np.sqrt(1 - r * r)], [1.0, -r], rng.standard_normal(n + 500))[500:]
        for r in (worlds.RHO[j % PER_GROUP] for j in range(groups * PER_GROUP))])
    a, b = 0.08, 0.90
    var = np.full(n, worlds.DAILY_VOL ** 2)
    for t in range(1, n):
        var[t] = worlds.DAILY_VOL ** 2 * (1 - a - b) + a * var[t - 1] * eps[t - 1] ** 2 \
            + b * var[t - 1]
    group, signs = f[:, :PER_GROUP], np.where(np.arange(PER_GROUP) % 2, -1.0, 1.0)
    signal = {"panel_null": None, "panel_sparse": f[:, 0],
              "panel_dense": group.sum(axis=1) / np.sqrt(PER_GROUP),
              "panel_dense_mixed": group @ signs / np.sqrt(PER_GROUP),
              "panel_nested": np.sqrt(2.0) * f[:, 0] * (f[:, 1] > 0),
              "panel_pair": np.sign(f[:, 0]) * np.sign(f[:, 1])}[kind]
    planted = signal is not None and beta != 0
    mean = np.zeros(n)
    if planted:
        mean[2:] = beta * worlds.DAILY_VOL * signal[:-2]
    cols = {"close": 100.0 * np.exp(np.cumsum(worlds.DRIFT + mean + np.sqrt(var) * eps))}
    cols.update({f"x{j:03d}": np.ascontiguousarray(f[:, j]) for j in range(f.shape[1])})
    meta = {k: {"availability_lag": 0, "pit": "synthetic",
                "role": "price" if k == "close" else "feature"} for k in cols}
    used = {"panel_sparse": 1, "panel_dense": PER_GROUP, "panel_dense_mixed": PER_GROUP}.get(kind, 2)
    ds = Dataset(f"{kind.replace('_', '-')}-{seed}", np.arange(n, dtype=np.int64), cols,
                 {"columns": meta, "frequency": "1D", "source": f"lab.adaptive/{VERSION}"})
    return ds, {"kind": kind, "beta": float(beta) if planted else 0.0,
                "effect": kind if planted else None,
                "sources": [f"x{j:03d}" for j in range(used)] if planted else []}


def panel_features(groups=4):
    return [{"source": f"x{j:03d}", "group": f"m{j // PER_GROUP:02d}"}
            for j in range(groups * PER_GROUP)]


def label(n, truth):
    """'true', 'false' or 'ambiguous' for one member of a lab.spaces universe.

    'false' is reserved for members that read no column the planted signal uses, which are
    provably unrelated to returns. 'true' is decided per effect; anything else is ambiguous
    and left out of both counts.
    """
    e, src = n["extensions"][S.TASK], truth["sources"]
    reads = set(e["signal"]) | ({e["condition"]} - {None})
    if not reads & set(src):
        return "false"
    single, effect = len(e["signal"]) == 1, truth["effect"]
    if effect in LINEAR:
        true = single and e["signal"][0] in src
    elif effect == "panel_nested":      # the rule on x000, unless restricted to where it is off
        true = single and e["signal"][0] == src[0] \
            and not (e["condition"] == src[1] and n["condition"]["op"] == "<")
    elif effect == "panel_pair":        # only rules that combine both columns
        true = reads == set(src) and (not single or e["condition"] is not None)
    else:
        raise ValueError(f"no truth labels for effect {effect!r}")
    return "true" if true else "ambiguous"


# -- the lab's inference on a whole universe (the only place that touches ICD-B) -------------------
def head(ds, rows):
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)


def null_statistics(specs, ds, reps=1999, seed=0, start=0):
    """Batch means and t-statistics of every member under joint sign changes of the batches.

    Returns {"Bm": (batches, K), "T": (patterns, K) with the observed sample in row 0, ...}.
    A member without enough data keeps a zero column: t = 0 under every pattern, never
    selected, still counted in K. With `start`, physically slice the validation input before
    computing features, eligibility, centring and response diagnostics. A further label
    maturity is purged and the original sampling phase is retained. No discovery-period
    values can affect the validation statistic; this stricter design needs recalibration.
    """
    if not 0 <= start < len(ds.t):
        raise ValueError("start must be a row inside the dataset")
    if start:
        ds = Dataset(ds.id, ds.t[start:], {k: v[start:] for k, v in ds.columns.items()}, ds.meta)
    cache, series, live = {}, [], []
    rows = np.arange(len(ds.t))
    for i, n in enumerate(specs):
        # compute uses the row index modulo step; retain the original calendar phase.
        local = {**n, "data": {**n["data"], "step": 1}} if start else n
        s = G.compute(local, ds, cache=cache)
        if start:
            scope = (rows >= maturity_rows(n)) & ((rows + start) % n["data"]["step"] == 0)
            s["eligible"] = s["eligible"] & scope
            s["valid"] = s["valid"] & scope
        if s["valid"].sum() >= n["evaluation"]["min_obs"] and s["p"][s["valid"]].std() > 0:
            live.append(i)
        series.append(s)
    if not live:
        raise ValueError("no member of the universe has enough data")
    D, gap = G.family_matrix([specs[i] for i in live], [series[i] for i in live])
    q = E.batches(len(D), gap)
    Bm = np.zeros((q, len(specs)))
    Bm[:, live] = E.batch_matrix(D, q, gap)
    return {"Bm": Bm, "T": E.sign_flip_t(Bm, reps, seed), "batches": q, "purge_gap": gap,
            "rows": len(D), "live": len(live),
            "inference": "per_bar_tranche_series" if all(series[i]["additive"] for i in live)
            else "per_decision_purged"}


def tail(null, x):
    """Randomisation p-values P(null >= x) over the patterns, the observed one included."""
    return (len(null) - np.searchsorted(np.sort(null), x, side="left")) / len(null)


# -- mode 1: full-space accounting ---------------------------------------------------------------
def full_space(A):
    """Adjusted p-values over the whole declared universe (single-step max-statistic).

    A is (patterns, K), larger = more extreme, row 0 observed. Valid whatever order a search
    visits the members in, because nothing about the search enters the calculation. Equal to
    evaluate.sign_flip_max_t(...)["p_adj"] for A = |T|.
    """
    return tail(A.max(axis=1), A[0])


def fixed_family(A, members):
    """Adjusted p-values over a subset fixed before any outcome (1 for the other members)."""
    p = np.ones(A.shape[1])
    p[members] = tail(A[:, members].max(axis=1), A[0, members])
    return p


# -- mode 2: procedure-level calibration -----------------------------------------------------------
# A procedure is a deterministic function of A that returns what the search computes under each
# sign pattern: a boolean (patterns, K) matrix. It may read a member's statistic only once it has
# visited that member ("statistic-closed"); the tests check this for every procedure below. Under
# the null the batch means keep their joint distribution when their signs change together, so
# the search re-run on sign-changed data is a draw from the null distribution of the search.
def procedure_level(A, visited):
    """Adjusted p-values for the members the observed search visited (1 for the others).

    The reference distribution is the best statistic the same search finds under each sign
    pattern, so the test of the global null is exact for any procedure, however greedy. Control
    of false promotions when some members are real is measured, not proven.
    """
    best = np.where(visited, A, -np.inf).max(axis=1)
    return np.where(visited[0], tail(best, A[0]), 1.0)


def visited_only(A, visited):
    """The invalid shortcut, kept as a comparator: adjust over what the observed search visited
    as if that set had been fixed in advance."""
    return fixed_family(A, np.flatnonzero(visited[0]))


def _pulled(arms, pulls, k):
    """Members visited when arm a has had its first pulls[., a] members computed."""
    out = np.zeros((len(pulls), k), dtype=bool)
    out[:, arms] = np.arange(arms.shape[1])[None, None, :] < pulls[:, :, None]
    return out


def staged(A, arms, schedule):
    """Successive elimination over equal arms (lab.spaces.arms). An arm is scored by its best
    member so far. schedule: [(members computed per surviving arm, arms kept afterwards), ...]."""
    best = np.maximum.accumulate(A[:, arms], axis=2)          # best of an arm's first j+1 members
    alive = np.ones(best.shape[:2], dtype=bool)
    pulls = np.zeros(best.shape[:2], dtype=int)
    for members, keep in schedule:
        pulls[alive] = members
        score = np.where(alive, best[:, :, members - 1], -np.inf)
        alive = np.zeros_like(alive)
        np.put_along_axis(alive, np.argsort(-score, axis=1, kind="stable")[:, :keep], True, axis=1)
    return _pulled(arms, pulls, A.shape[1])


def two_stage(arms, keep=2):
    """Schedule of BENCHMARK.md 3.4: every arm's base member, then all of the best `keep` arms."""
    return [(1, keep), (arms.shape[1], keep)]


def halving(arms, eta=3, first=1):
    """Schedule of successive halving: `first` members of every arm, keep one arm in `eta`,
    give the survivors `eta` times more, until whole arms are computed."""
    out, members, alive = [], first, len(arms)
    while True:
        alive = max(1, math.ceil(alive / eta))
        out.append((min(members, arms.shape[1]), alive))
        if members >= arms.shape[1]:
            return out
        members *= eta


def bandit(A, arms, budget, c=1.0):
    """Optimistic allocation of `budget` member computations. Every arm starts with its base
    member; each further pull goes to the arm with the largest index
    best member so far + c * sqrt(log(pulls made) / pulls of the arm)."""
    best = np.maximum.accumulate(A[:, arms], axis=2)
    pulls = np.ones(best.shape[:2], dtype=int)
    rows = np.arange(len(A))
    for made in range(len(arms), min(budget, arms.size)):
        index = np.take_along_axis(best, pulls[:, :, None] - 1, axis=2)[:, :, 0] \
            + c * np.sqrt(math.log(made) / pulls)
        index[pulls >= arms.shape[1]] = -np.inf
        pulls[rows, index.argmax(axis=1)] += 1
    return _pulled(arms, pulls, A.shape[1])


def greedy_forward(A, lab, level, child, beam=2):
    """Greedy forward selection over source sets (lab.spaces.hierarchy).

    Every rule that reads one column is computed. The `beam` best columns are kept, and a rule
    that reads a further column is computed only if it extends a kept set; and so on. A set is
    scored by its best member.
    """
    order = np.argsort(lab, kind="stable")
    score = np.maximum.reduceat(A[:, order], np.searchsorted(lab[order], np.arange(len(level))),
                                axis=1)
    opened = np.tile(level == 1, (len(A), 1))
    for lv in range(1, int(level.max())):
        s = np.where(opened & (level == lv), score, -np.inf)
        top = np.argsort(-s, axis=1, kind="stable")[:, :beam]
        kept = np.zeros_like(opened)
        np.put_along_axis(kept, top, np.take_along_axis(s, top, axis=1) > -np.inf, axis=1)
        opened |= (kept.astype(int) @ child.T.astype(int)) > 0
    return opened[:, lab]


def top_k(A, k):
    """Not a search but a declaration made after a full look: the best k members. This is the
    post-hoc "fixed" family of PLAN-01 probe C, written as a visited set."""
    out = np.zeros(A.shape, dtype=bool)
    np.put_along_axis(out, np.argpartition(-A, k - 1, axis=1)[:, :k], True, axis=1)
    return out


# Parameters of the declared procedures, fixed before any reporting simulation. `by` names the
# partition into arms (lab.spaces.labels); the bandit's budget is what two_stage computes.
PROCEDURES = {
    "two_stage": {"by": ["signal", "horizon"], "keep": 2},
    "successive_halving": {"by": ["signal", "horizon"], "eta": 3, "first": 1},
    "bandit": {"by": ["signal", "horizon"], "c": 1.0},
    "greedy_forward": {"beam": 2},
}


def run_procedure(name, params, A, specs):
    """What a declared procedure visits under each pattern, from its name and parameters."""
    if name == "greedy_forward":
        return greedy_forward(A, *S.hierarchy(specs), beam=params["beam"])
    if name not in PROCEDURES:
        raise ValueError(f"unknown procedure {name!r}")
    arms = S.arms(specs, tuple(params["by"]))[0]
    if name == "bandit":
        budget = params.get("budget", len(arms) + PROCEDURES["two_stage"]["keep"]
                            * (arms.shape[1] - 1))
        return bandit(A, arms, budget, params["c"])
    schedule = two_stage(arms, params["keep"]) if name == "two_stage" \
        else halving(arms, params["eta"], params["first"])
    return staged(A, arms, schedule)


# -- mode 3: internal validation split -------------------------------------------------------------
# For a search that cannot be re-run (a person, a language model). It may do anything with the
# first rows; what it submits is a short list of members with directions, frozen before the later
# rows are read. Under unpredictable returns the later per-bar terms have mean zero given
# everything earlier, so the list is a fixed family there however it was found.
def discover(specs, ds, fraction):
    """What the search may look at: (cut row, t-statistics on the rows before it). The later
    rows are cut off before anything is computed."""
    cut = int(len(ds.t) * fraction)
    return cut, null_statistics(specs, head(ds, cut), 0)["T"][0]


def shortlist(t, m, concept=None):
    """Stand-in for an arbitrary search at its most selective: the m largest |t| on the
    discovery rows, at most one per concept, with the sign each showed there.
    Returns (member indices, sides)."""
    picks, seen = [], set()
    for i in np.argsort(-np.abs(t), kind="stable"):
        if len(picks) == m or t[i] == 0:
            break
        if concept is None or concept[i] not in seen:
            picks.append(int(i))
            seen.add(None if concept is None else concept[i])
    return picks, [int(np.sign(t[i])) for i in picks]


def validate(specs, ds, cut, picks, sides, reps=1999, seed=0):
    """Test a frozen list as a fixed family on decisions made after row `cut` (plus one label
    maturity). sides: +1 or -1 for the direction frozen with a member, 0 for two-sided.
    Returns the inference details with "p_adj" and "t" in the order of `picks`."""
    st = null_statistics([specs[i] for i in picks], ds, 0, seed, start=cut)
    return {**st, **E.sign_flip_max_t(st["Bm"], reps, seed, sides)}


# Split fraction and list length, chosen on tuning seeds by `python -m lab.adaptive --tune`
# (docs/lab/results/search01/tuning.json) before any reporting simulation was run.
SPLIT = {"fraction": 0.5, "list": 3}
RESUBMISSIONS = 3


# -- pooled statistics: many weak effects instead of one strong one ---------------------------------
def pooled(T, groups=None, signed=False):
    """Sum-type statistics under the same sign patterns: (patterns, groups), or (patterns, 1)
    for the whole universe. Default: sum of squared t, which needs no direction. `signed`:
    |sum of t|, which is only meaningful when the members are oriented alike."""
    X = T if signed else T * T
    if groups is None:
        return np.abs(X.sum(axis=1, keepdims=True))
    order = np.argsort(groups, kind="stable")
    starts = np.searchsorted(groups[order], np.arange(groups.max() + 1))
    return np.abs(np.add.reduceat(X[:, order], starts, axis=1))


def min_p(stat):
    """Adjusted p-values for statistics on different scales, one column each: single-step min-p
    over the same patterns (Westfall and Young, 1993). With randomly drawn patterns this is the
    usual one-layer approximation, not an exact test; its size is measured."""
    p = np.column_stack([tail(c, c) for c in stat.T])
    return tail(-p.min(axis=1), -p[0])


# -- records (ICD-D): bodies of `procedure_declared` and `procedure_calibrated` ----------------------
CLAIMS = {
    "full_space": "family-wise error over every member of the declared universe, whatever the "
                  "search visited; strong control under joint sign symmetry of the batch means "
                  "of the true nulls",
    "procedure_level": "global null over the members the declared procedure can reach; "
                       "family-wise control under partial effects is measured, not proven",
    "validation_split": "family-wise error over the frozen list, on validation rows only; no "
                        "assumption about how the list was found on the discovery rows",
}


def code_fingerprint():
    """Hashes that bind a result to the code that produced it (line endings normalised)."""
    own = {f"{name}_sha256": sha256_hex(Path(__file__).with_name(f"{name}.py").read_bytes()
                                        .replace(b"\r\n", b"\n")) for name in ("adaptive", "spaces")}
    return {**own, "compute_fingerprint": P.compute_fingerprint()}


def declaration(universe, mode, alpha, procedure=None, params=None, reps=1999, split=None):
    """Body of a `procedure_declared` record: everything fixed before any outcome exists."""
    if mode not in MODES or not 0 < alpha < 1:
        raise ValueError(f"mode must be one of {MODES} and alpha in (0, 1)")
    if (mode == "procedure_level") != (procedure is not None) \
            or (mode == "validation_split") != (split is not None):
        raise ValueError("procedure_level needs a procedure; validation_split needs a split")
    return plain({
        "record": "btc-lab/procedure/1", "universe": S.describe(universe), "mode": mode,
        "statistic": "max_abs_t", "alpha": alpha,
        "procedure": procedure and {"name": procedure, "params": params or {}}, "split": split,
        "resampling": {"method": "sign_flip_batch_means", "patterns": reps},
        "claim": CLAIMS[mode], "code": code_fingerprint()})


def calibrate(declared, universe, ds, seed=0, frozen=None):
    """Run a declared search on one dataset: the body of a `procedure_calibrated` record.

    For a validation split, `frozen` is the list the search submits after looking only at
    head(ds, cut): [(member index, side), ...] with side +1, -1 or 0.
    """
    if declared.get("code") != code_fingerprint():
        raise ValueError("declared procedure code is stale; declare before computing new outcomes")
    specs = S.members(universe)
    if S.describe(universe, specs) != declared["universe"]:
        raise ValueError("the universe is not the one that was declared")
    reps, p, t = declared["resampling"]["patterns"], np.ones(len(specs)), np.zeros(len(specs))
    if declared["mode"] == "validation_split":
        picks = [int(i) for i, _ in frozen or ()]
        if not 0 < len(set(picks)) == len(picks) <= declared["split"]["list"]:
            raise ValueError("a frozen list of distinct members, no longer than declared, required")
        st = validate(specs, ds, int(len(ds.t) * declared["split"]["fraction"]), picks,
                      [int(s) for _, s in frozen], reps, seed)
        p[picks], t[picks], computed, patterns = st["p_adj"], st["t"], [len(picks)] * 2, st["patterns"]
    else:
        st = null_statistics(specs, ds, reps, seed)
        A, t, patterns = np.abs(st["T"]), st["T"][0], len(st["T"])
        if declared["mode"] == "full_space":
            p, computed = full_space(A), [len(specs)] * 2
        else:
            visited = run_procedure(declared["procedure"]["name"],
                                    declared["procedure"]["params"], A, specs)
            # Calibration needs every member the search reaches under any pattern.
            p, computed = procedure_level(A, visited), [visited[0].sum(), visited.any(axis=0).sum()]
    hits = np.flatnonzero(p <= declared["alpha"])
    return plain({
        "record": "btc-lab/calibration/1", "declaration_sha256": digest(declared),
        "dataset_sha256": ds.content_sha256, "seed": seed, "patterns": patterns,
        **{k: st[k] for k in ("batches", "purge_gap", "rows", "live", "inference")},
        "computed": int(computed[0]), "computed_for_calibration": int(computed[1]),
        "p_global": float(p.min()),
        "rejected": [{"index": int(i), "compute_id": compute_id(specs[i]),
                      "title": specs[i]["title"], "t": float(t[i]),
                      "p_adj": float(p[i])} for i in hits[np.argsort(p[hits], kind="stable")]]})


# -- measurement on synthetic worlds ---------------------------------------------------------------
# Seeds. Methods are chosen on TUNE seeds and their rates reported on REPORT seeds; the two ranges
# are disjoint from each other and from every seed lab.benchmark and the PLAN-01 probes use.
SEEDS = {"tune": 106_000_000, "report": 106_500_000}
REPS = 1999
UNION_AT = (20, 100, 500, 2000)    # numbers of sign patterns at which calibration cost is read
BETAS = (0.06, 0.12)               # as BENCHMARK.md: large effects; plausible ones are in `mde`
_TARGET = {"source": "close", "kind": "forward_log_return", "execution_lag": 1}
_CACHE = {}


def _z(w, lag=0):
    return [{"op": "zscore", "w": w}] + ([{"op": "lag", "k": lag}] if lag else [])


def _gt(*values):
    return [{"kind": "threshold", "op": ">", "value": v} for v in values]


def universe(name):
    """The universes of the report, base value first on every axis.

    toy432     the space of BENCHMARK.md 3.4 on the six features of lab.worlds
    panel<g>   g mechanism groups of six panel features, 48 threshold rules each (panel4: 1152)
    pairs<k>   k panel features: single rules, every rule conditioned on another feature being
               high or low, and every pairwise product (pairs12: 684)
    """
    if name == "toy432":
        blocks = [{"name": "single", "features": [{"source": f"f{i}", "group": "all"}
                                                  for i in range(6)],
                   "transforms": [_z(w, k) for w in (90, 20, 30, 45, 60, 120) for k in (0, 5)],
                   "positions": _gt(0.0, -0.5, 0.5), "horizons": [7, 28]}]
    elif name.startswith("panel"):
        blocks = [{"name": "single", "features": panel_features(int(name[5:])),
                   "transforms": [_z(w, k) for w in (90, 30, 60, 120) for k in (0, 5)],
                   "positions": _gt(0.0, -0.5, 0.5), "horizons": [7, 28]}]
    elif name.startswith("pairs"):
        feats = panel_features(4)[:int(name[5:])]
        base = {"transforms": [_z(90)], "horizons": [7, 28]}
        blocks = [{"name": "single", "features": feats, **base}]
        blocks += [{"name": f"if-{f['source']}", "features": [f], **base, "conditions": [
            {"source": g["source"], "transforms": _z(90), "op": op, "value": 0.0}
            for g in feats if g is not f for op in (">", "<")]} for f in feats]
        blocks.append({"name": "product", "signal": "product", "features": feats, **base})
    else:
        raise ValueError(name)
    return {"space": S.SPACE, "id": name, "dataset": "world" if name == "toy432" else "panel",
            "target": _TARGET, "blocks": blocks}


def _members(name):
    if name not in _CACHE:
        _CACHE[name] = S.members(universe(name))
    return _CACHE[name]


def _world(name, kind, seed, beta):
    if kind in worlds.KINDS:
        return worlds.make_world(kind, seed, N_TOTAL, beta)
    groups = int(name[5:]) if name.startswith("panel") else -(-int(name[5:]) // PER_GROUP)
    return make(kind, seed, N_TOTAL, beta, groups)


def _structure(name):
    """Partitions of a universe that the procedures use (cached per process)."""
    key = ("structure", name)
    if key not in _CACHE:
        specs = _members(name)
        arms = None if name.startswith("pairs") \
            else S.arms(specs, tuple(PROCEDURES["two_stage"]["by"]))[0]
        _CACHE[key] = {"hierarchy": S.hierarchy(specs), "arms": arms,
                       "group": S.labels(specs, ("groups",))[0],
                       "concept": S.labels(specs, ("signal",))[0]}
    return _CACHE[key]


def _searches(name, A):
    """(procedure, visited, fixed grid) for every procedure a universe supports. The fixed grid
    has as many members as the search computes, chosen without looking at any outcome."""
    st, par = _structure(name), PROCEDURES
    arms, (lab, level, child) = st["arms"], st["hierarchy"]
    if arms is None:                # level 1 in full, then an even spread over the deeper members
        visited = greedy_forward(A, lab, level, child, par["greedy_forward"]["beam"])
        roots, deep = np.flatnonzero(level[lab] == 1), np.flatnonzero(level[lab] > 1)
        spread = deep[np.sort(S.pull_order(len(deep))[:visited[0].sum() - len(roots)])]
        return [("greedy_forward", visited, np.concatenate([roots, spread]))]
    budget = len(arms) + par["two_stage"]["keep"] * (arms.shape[1] - 1)
    found = [("two_stage", staged(A, arms, two_stage(arms, par["two_stage"]["keep"]))),
             ("successive_halving", staged(A, arms, halving(
                 arms, par["successive_halving"]["eta"], par["successive_halving"]["first"]))),
             ("bandit", bandit(A, arms, budget, par["bandit"]["c"]))]
    # Round robin over the arms in pull order: uniform instead of adaptive allocation.
    return [(proc, visited, arms.T.ravel()[:visited[0].sum()]) for proc, visited in found]


def _outcome(p, lab):
    """Per level: anything promoted, something true promoted, something false promoted."""
    return [int(((p <= a) & m).any()) for a in ALPHAS
            for m in (True, lab == "true", lab == "false")]


def _parts(lab, part):
    """Truth of a claim about a part of the universe: true if it holds a true member, false if
    every member is false."""
    return np.array(["true" if (lab[part == g] == "true").any() else
                     "false" if (lab[part == g] == "false").all() else "ambiguous"
                     for g in range(part.max() + 1)])


def _wins(p, q, lab):
    """Per level: does p promote a true member where q does not, and the reverse. Both analyses
    see the same world, so their difference is judged on these discordant searches."""
    found = [[((x <= a) & (lab == "true")).any() for x in (p, q)] for a in ALPHAS]
    return [int(v) for x, y in found for v in (x and not y, y and not x)]


def search_world(task):
    """Every analysis of one simulated search. Returns small plain numbers only."""
    name, kind, beta, seed = task
    specs, st = _members(name), _structure(name)
    ds, truth = _world(name, kind, seed, beta)
    ex = head(ds, N_EXPLORE)
    T = null_statistics(specs, ex, REPS, seed)["T"]
    A, k = np.abs(T), len(specs)
    lab = np.array([label(n, truth) for n in specs])
    full = full_space(A)
    out = {"full_space": _outcome(full, lab) + [k]}
    for proc, visited, grid in _searches(name, A):
        n, calibrated, fixed = int(visited[0].sum()), procedure_level(A, visited), fixed_family(A, grid)
        out[f"{proc}/procedure_level"] = _outcome(calibrated, lab) + [n]
        out[f"{proc}/visited_only"] = _outcome(visited_only(A, visited), lab) + [n]
        out[f"{proc}/fixed_grid"] = _outcome(fixed, lab) + [len(grid)]
        out[f"{proc}/procedure_level_vs_fixed_grid"] = _wins(calibrated, fixed, lab)
        out[f"{proc}/procedure_level_vs_full_space"] = _wins(calibrated, full, lab)
        # Members reached under the first R patterns: what calibrating with R resamples computes.
        out[f"{proc}/union"] = [int(visited[:r].any(axis=0).sum()) for r in UNION_AT]
    out["post_hoc_top5/visited_only"] = _outcome(visited_only(A, top_k(A, 5)), lab) + [k]

    # Validation split: the first list, then two more after each failure, on the same later rows.
    cut, t = discover(specs, ex, SPLIT["fraction"])
    picks, sides = shortlist(t, SPLIT["list"] * RESUBMISSIONS, st["hierarchy"][0])
    first, every = np.ones(k), np.ones(k)
    for j in range(0, len(picks), SPLIT["list"]):
        chunk = picks[j:j + SPLIT["list"]]
        every[chunk] = validate(specs, ex, cut, chunk, sides[j:j + SPLIT["list"]], REPS, seed)["p_adj"]
        if j == 0:
            first[chunk] = every[chunk]
    out["validation_split"] = _outcome(first, lab) + [k]
    out["validation_split_vs_full_space"] = _wins(first, full, lab)
    out["validation_split/resubmit_same_level"] = _outcome(every, lab) + [k]
    out["validation_split/resubmit_shared_level"] = _outcome(
        np.minimum(1.0, RESUBMISSIONS * every), lab) + [k]
    # A proposer that already knows the later rows (a model trained on that history, a published
    # finding from the same sample): the list is the best of the whole sample, then "validated"
    # on rows it was chosen with. Not a valid use of the split; measured to show what it costs.
    informed, signs = shortlist(T[0], SPLIT["list"], st["hierarchy"][0])
    known = np.ones(k)
    known[informed] = validate(specs, ex, cut, informed, signs, REPS, seed)["p_adj"]
    out["validation_split/informed_list"] = _outcome(known, lab) + [k]

    if name.startswith("panel"):    # pooled statistics: claims about parts, not members
        whole = np.zeros(k, dtype=int)
        for key, part, signed in (("all_sum_sq", whole, False), ("group_sum_sq", st["group"], False),
                                  ("group_sum", st["group"], True),
                                  ("concept_sum_sq", st["concept"], False)):
            out[f"pooled/{key}"] = _outcome(min_p(pooled(T, part, signed)), _parts(lab, part)) + [k]
    return out


def _rate(k, n):
    lo, hi = E.wilson(int(k), int(n))
    return {"rate": k / n, "ci95": [lo, hi], "k": int(k), "n": int(n)}


def _map(fn, tasks, workers, chunk=4):
    if workers > 1:
        with ProcessPoolExecutor(workers) as pool:
            return list(pool.map(fn, tasks, chunksize=chunk))
    return [fn(t) for t in tasks]


def _summarise(rows):
    """Rates of one cell with Wilson intervals; `computed` is member computations per search.
    Paired entries give the difference in the rate of promoting a true member, first analysis
    minus second, with a normal interval from the discordant searches."""
    out, n = {}, len(rows)
    for name in rows[0]:
        x = np.array([r[name] for r in rows])
        if name.endswith("/union"):
            out[name] = {f"patterns_{r}": float(x[:, i].mean()) for i, r in enumerate(UNION_AT)}
        elif "_vs_" in name:
            out[name] = {}
            for i, a in enumerate(ALPHAS):
                b, c = int(x[:, 2 * i].sum()), int(x[:, 2 * i + 1].sum())
                half = 1.96 * math.sqrt(max(b + c - (b - c) ** 2 / n, 0.0)) / n
                out[name][f"alpha_{a:.2f}"] = {
                    "first_only": b, "second_only": c, "n": n, "difference": (b - c) / n,
                    "ci95": [(b - c) / n - half, (b - c) / n + half]}
        else:
            out[name] = {"computed": float(x[:, 6].mean()), **{
                f"alpha_{a:.2f}": {key: _rate(x[:, 3 * i + j].sum(), n)
                                   for j, key in enumerate(("any", "any_true", "any_false"))}
                for i, a in enumerate(ALPHAS)}}
    return out


CELLS = {
    "size": [("toy432", "null_iid", 0.0), ("toy432", "null_garch", 0.0),
             ("panel4", "panel_null", 0.0), ("pairs12", "panel_null", 0.0)],
    "power": [(u, k, b) for u, kinds in (("toy432", ("linear", "delayed")),
                                         ("panel4", ("panel_sparse", "panel_dense",
                                                     "panel_dense_mixed")),
                                         ("pairs12", ("panel_nested", "panel_pair")))
              for k in kinds for b in BETAS],
}
SIMS = {"size": 4000, "power": 1000}
TUNE_GRID = {"fraction": (0.4, 0.5, 0.6, 0.7), "list": (1, 3, 5, 10)}


def tune_world(task):
    """Validation split on one world for every split fraction and list length: was a true
    member promoted, per level?"""
    name, kind, beta, seed = task
    specs = _members(name)
    ds, truth = _world(name, kind, seed, beta)
    ex = head(ds, N_EXPLORE)
    lab = np.array([label(n, truth) for n in specs])
    out = []
    for fraction in TUNE_GRID["fraction"]:
        cut, t = discover(specs, ex, fraction)
        for m in TUNE_GRID["list"]:
            picks, sides = shortlist(t, m, _structure(name)["hierarchy"][0])
            p = validate(specs, ex, cut, picks, sides, REPS, seed)["p_adj"]
            out.append([int(((p <= a) & (lab[picks] == "true")).any()) for a in ALPHAS])
    return out


def tune(scale=1.0, workers=1):
    """Choose the split fraction and list length on tuning seeds only. Rule, fixed in advance:
    the highest mean rate, over the power cells, of promoting a true member at 10%; ties go to
    the shorter list, then to the fraction nearer one half."""
    sims = max(20, int(300 * scale))
    seeds = range(SEEDS["tune"], SEEDS["tune"] + sims)
    grid = [(f, m) for f in TUNE_GRID["fraction"] for m in TUNE_GRID["list"]]
    cells, code = {}, code_fingerprint()
    for name, kind, beta in CELLS["power"]:
        x = np.array(_map(tune_world, [(name, kind, beta, s) for s in seeds], workers))
        cells[f"{name}/{kind}@{beta:g}"] = {
            f"{f:g}/{m}": _rate(x[:, i, 1].sum(), sims) for i, (f, m) in enumerate(grid)}
    mean = {f"{f:g}/{m}": float(np.mean([c[f"{f:g}/{m}"]["rate"] for c in cells.values()]))
            for f, m in grid}
    f, m = min(grid, key=lambda g: (-mean[f"{g[0]:g}/{g[1]}"], g[1], abs(g[0] - 0.5)))
    return {"tuning": "btc-lab/search01-tuning/1", "suite": "tune", "sims": sims,
            "first_seed": seeds[0], "alpha": 0.10, "grid": TUNE_GRID, "cells": cells,
            "mean_true_promotion": mean, "selected": {"fraction": f, "list": m},
            "code": code}


def run_cells(section, suite, scale, workers):
    """One section of the report: every analysis on every cell, same worlds for all analyses."""
    sims = max(20, int(SIMS[section] * scale))
    out = {}
    for name, kind, beta in CELLS[section]:
        seeds = range(SEEDS[suite], SEEDS[suite] + sims)
        rows = _map(search_world, [(name, kind, beta, s) for s in seeds], workers)
        out[f"{name}/{kind}@{beta:g}"] = {
            "universe": name, "size": len(_members(name)), "world": kind, "beta": beta,
            "sims": sims, "first_seed": seeds[0], "analyses": _summarise(rows)}
    return out


# -- guidance: universe size against detectable effect, and what computing a universe costs --------
# One large universe on the sparse world; every smaller universe is its first features and the
# first variants of each, so all sizes are read from the same searches.
MDE = {"groups": 16, "features": (1, 6, 24, 96), "variants": (1, 6, 48),
       "betas": (0.03, 0.06, 0.09, 0.12, 0.15, 0.18, 0.21, 0.24)}
SIMS.update(mde_null=4000, mde_power=250)


def mde_world(task):
    """Nested universes on one world. For each: the critical values of the maximum under the
    sign patterns, then per level whether anything is promoted and whether a true member is.
    Also returns the batch count and the t of the reference rule (x000, first variant)."""
    beta, seed = task
    specs = _members(f"panel{MDE['groups']}")
    ds, _ = make("panel_sparse", seed, N_TOTAL, beta, MDE["groups"])
    st = null_statistics(specs, head(ds, N_EXPLORE), REPS, seed)
    A = np.abs(st["T"])
    feature, variant = np.divmod(np.arange(len(specs)), len(specs) // (MDE["groups"] * PER_GROUP))
    out = []
    for m in MDE["features"]:
        for v in MDE["variants"]:
            cols = np.flatnonzero((feature < m) & (variant < v))
            null = A[:, cols].max(axis=1)
            p = (tail(null, A[0, cols].max()), tail(null, A[0, cols[feature[cols] == 0]].max()))
            out.append([float(np.quantile(null, 1 - a)) for a in ALPHAS]
                       + [int(x <= a) for x in p for a in ALPHAS])
    return out, st["batches"], float(st["T"][0, 0])


def run_mde(section, suite, scale, workers):
    sims = max(20, int(SIMS[section] * scale))
    seeds = range(SEEDS[suite], SEEDS[suite] + sims)
    out = {"universe": f"panel{MDE['groups']}", "world": "panel_sparse", "sims": sims,
           "first_seed": seeds[0], "betas": {}}
    for beta in (0.0,) if section == "mde_null" else MDE["betas"]:
        rows = _map(mde_world, [(beta, s) for s in seeds], workers, 2)
        x, t = np.array([r[0] for r in rows]), np.array([r[2] for r in rows])
        cell = {"reference_t_mean": float(t.mean()), "reference_t_sd": float(t.std(ddof=1)),
                "universes": {}}
        for i, (m, v) in enumerate((m, v) for m in MDE["features"] for v in MDE["variants"]):
            cell["universes"][f"{m}x{v}"] = {
                "features": m, "variants": v, "size": m * v,
                **{f"alpha_{a:.2f}": {"critical_t": float(x[:, i, j].mean()),
                                      "any": _rate(x[:, i, 2 + j].sum(), sims),
                                      "any_true": _rate(x[:, i, 4 + j].sum(), sims)}
                   for j, a in enumerate(ALPHAS)}}
        out["batches"] = int(rows[0][1])
        out["betas"][f"{beta:g}"] = cell
    return out


def mde_table(null, power, target=0.8):
    """Universe size against the smallest effect found with probability `target`.

    Simulated: the planted beta at which a true member is promoted in `target` of the
    searches, by linear interpolation between the simulated betas (None beyond the largest).
    Formula, for triage without outcomes: the non-centrality at which a t-statistic with
    batches - 1 degrees of freedom exceeds the universe's critical value with probability
    `target`, divided by the t per unit beta of the reference rule. Sharpe is beta * sqrt(365),
    the annual Sharpe ratio of a position proportional to the true signal (PLAN-01 probe E).
    """
    from scipy import optimize, stats
    df = null["batches"] - 1
    betas = sorted(float(b) for b in power["betas"])
    per_beta = float(np.mean([power["betas"][f"{b:g}"]["reference_t_mean"] / b for b in betas]))
    rows = []
    for key, u in null["betas"]["0"]["universes"].items():
        row = {k: u[k] for k in ("features", "variants", "size")}
        for a in ALPHAS:
            name = f"alpha_{a:.2f}"
            crit = u[name]["critical_t"]
            xs = [0.0] + betas
            ys = [u[name]["any_true"]["rate"]] + [
                power["betas"][f"{b:g}"]["universes"][key][name]["any_true"]["rate"] for b in betas]
            i = next((i for i, y in enumerate(ys) if y >= target), None)
            simulated = None if i is None else xs[i] if i == 0 else \
                xs[i - 1] + (target - ys[i - 1]) * (xs[i] - xs[i - 1]) / (ys[i] - ys[i - 1])
            # Mass below -crit is negligible at these sizes, so the upper tail alone is solved for.
            delta = optimize.brentq(lambda d: stats.nct.sf(crit, df, d) - target, 0.0, 15.0)
            row[name] = {
                "critical_t": crit, "false_rejection": u[name]["any"],
                "effective_tests": float(math.log(1 - a) / math.log1p(-2 * stats.t.sf(crit, df))),
                "power": dict(zip((f"{b:g}" for b in betas), ys[1:])),
                "mde_beta_simulated": simulated, "mde_beta_formula": float(delta / per_beta),
                "mde_sharpe_simulated": None if simulated is None else simulated * math.sqrt(365)}
        rows.append(row)
    return {"target_power": target, "batches": null["batches"], "reference_t_per_beta": per_beta,
            "sims_null": null["sims"], "sims_power": power["sims"], "universes": rows}


def cost(repeats=3):
    """Seconds to declare and to compute whole universes on this machine, one process, best of
    `repeats`. Machine dependent, so excluded from `result_sha256`."""
    def best(fn):
        times = []
        for _ in range(repeats):
            started = time.perf_counter()
            fn()
            times.append(time.perf_counter() - started)
        return min(times)

    out = {}
    for name in ("toy432", "panel4", f"panel{MDE['groups']}"):
        spec, specs = universe(name), _members(name)
        kind = "null_garch" if name == "toy432" else "panel_null"
        ds = head(_world(name, kind, SEEDS["tune"], 0.0)[0], N_EXPLORE)
        enumerate_s = best(lambda: S.members(spec))
        statistics_s = best(lambda: null_statistics(specs, ds, 0, 0))
        resampled_s = best(lambda: null_statistics(specs, ds, REPS, 0))
        out[name] = {"size": len(specs), "declare_and_enumerate_s": enumerate_s,
                     "statistics_s": statistics_s, "statistics_with_patterns_s": resampled_s,
                     "trials_per_second": len(specs) / resampled_s}
    try:
        import resource
        out["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    except ImportError:                                     # not available on Windows
        out["peak_rss_mb"] = None
    return out


def _kind(name):
    """Kind of an analysis: the three modes, the comparators and the pooled statistics."""
    return "pooled" if name.startswith("pooled/") else name if name in MODES else name.rsplit("/", 1)[-1]


def acceptance(sections):
    """PLAN-01 acceptance for SEARCH-01, read mechanically off the null worlds.

    (a) each mode: the upper end of the 95% Wilson interval of its false-rejection rate is at
        most 1.5 x nominal in every null cell, at both levels;
    (b) the visited-only shortcut: the lower end is above nominal on the same searches.
    Other analyses are listed with the same two flags and no verdict.
    """
    rows = []
    for cell, c in sections.get("size", {}).items():
        for name, a in c["analyses"].items():
            if not name.endswith("/union") and "_vs_" not in name:
                rows += [(cell, name, alpha, a[f"alpha_{alpha:.2f}"]["any"]) for alpha in ALPHAS]
    null = sections.get("mde_null")
    if null:
        for key, u in null["betas"]["0"]["universes"].items():
            rows += [(f"{null['universe']}[{key}]/{null['world']}@0", "full_space", alpha,
                      u[f"alpha_{alpha:.2f}"]["any"]) for alpha in ALPHAS]
    groups = {}
    for cell, name, alpha, r in rows:
        groups.setdefault(_kind(name), []).append({
            "cell": cell, "analysis": name, "alpha": alpha, "rate": r["rate"], "ci95": r["ci95"],
            "n": r["n"], "holds": r["ci95"][1] <= 1.5 * alpha, "exceeds_nominal": r["ci95"][0] > alpha})

    def verdict(entries, flag):
        worst = max(entries, key=lambda e: e["ci95"][1] / e["alpha"]) if flag == "holds" \
            else min(entries, key=lambda e: e["ci95"][0] / e["alpha"])
        return {"all": all(e[flag] for e in entries), "cells": len(entries),
                "searches_min": min(e["n"] for e in entries), "extreme": worst}

    out = {"criterion_a": {m: verdict(groups[m], "holds") for m in MODES if m in groups},
           "criterion_b": {"visited_only": verdict(groups["visited_only"], "exceeds_nominal")}
           if "visited_only" in groups else {},
           "other": {m: {"holds": verdict(e, "holds")["all"],
                         "exceeds_nominal": verdict(e, "exceeds_nominal")["all"]}
                     for m, e in groups.items() if m not in MODES and m != "visited_only"}}
    out["rows"] = [e for entries in groups.values() for e in entries]
    return out


SECTIONS = ("size", "power", "mde_null", "mde_power", "cost")


def report(suite="report", scale=1.0, workers=1, only=None, previous=None):
    """The measurements behind docs/lab/ADAPTIVE_SEARCH.md. Everything except `cost` and
    `elapsed_s` is deterministic; `result_sha256` covers the deterministic sections."""
    head_ = {"report": "btc-lab/search01/1", "suite": suite, "scale": scale, "reps": REPS,
             "rows_explore": N_EXPLORE, "code": code_fingerprint(),
             "parameters": {"procedures": PROCEDURES, "split": SPLIT,
                            "resubmissions": RESUBMISSIONS, "betas": list(BETAS),
                            "mde": {k: v if isinstance(v, int) else list(v) for k, v in MDE.items()}},
             "versions": {"python": sys.version.split()[0], "numpy": np.__version__}}
    out = {**head_, "sections": {}, "elapsed_s": {}}
    if previous and all(previous.get(k) == v for k, v in plain(head_).items()):
        out["sections"], out["elapsed_s"] = previous["sections"], previous["elapsed_s"]
    for section in only or SECTIONS:
        if section not in out["sections"]:
            started = time.time()
            out["sections"][section] = cost() if section == "cost" \
                else run_mde(section, suite, scale, workers) if section.startswith("mde") \
                else run_cells(section, suite, scale, workers)
            out["elapsed_s"][section] = round(time.time() - started, 1)
    done = out["sections"]
    out["summary"] = {"acceptance": acceptance(done)}
    if "mde_null" in done and "mde_power" in done:
        out["summary"]["mde"] = mde_table(done["mde_null"], done["mde_power"])
    out = plain(out)
    out["result_sha256"] = digest({k: v for k, v in out["sections"].items() if k != "cost"})
    return out


# -- presentation: markdown tables of a saved report -------------------------------------------------
def tables(saved):
    """Markdown for docs/lab/ADAPTIVE_SEARCH.md. Rates are percentages with 95% Wilson
    intervals for the Monte Carlo error."""
    from .report import _cell, _table
    sec, text = saved["sections"], []
    for title, section, field in (
            ("False rejection on null worlds", "size", "any"),
            ("A true member (or part) promoted", "power", "any_true"),
            ("A false member (or part) promoted, effect present", "power", "any_false")):
        cells = sec.get(section, {})
        if not cells:
            continue
        names = list(dict.fromkeys(n for c in cells.values() for n in c["analyses"]
                                   if not n.endswith("/union") and "_vs_" not in n))
        for alpha in ALPHAS:
            rows = [[f"`{n}`"] + [_cell(c["analyses"][n][f"alpha_{alpha:.2f}"][field])
                                  if n in c["analyses"] else "–" for c in cells.values()]
                    for n in names]
            sims = sorted({c["sims"] for c in cells.values()})
            text.append(f"**{title}, nominal {alpha:.0%}** ({sims} searches per cell)\n\n"
                        + _table(["Analysis"] + [f"`{k}`" for k in cells], rows))
    if "power" in sec:
        cells = sec["power"]
        names = list(dict.fromkeys(n for c in cells.values() for n in c["analyses"] if "_vs_" in n))
        diff = lambda d: (f"{100 * d['difference']:+.1f} "
                          f"[{100 * d['ci95'][0]:+.1f}, {100 * d['ci95'][1]:+.1f}]")
        for alpha in ALPHAS:
            rows = [[f"`{n}`"] + [diff(c["analyses"][n][f"alpha_{alpha:.2f}"])
                                  if n in c["analyses"] else "–" for c in cells.values()]
                    for n in names]
            text.append(f"**Difference in promoting a true member on the same searches, nominal "
                        f"{alpha:.0%}** (percentage points, first minus second, 95% interval)\n\n"
                        + _table(["Comparison"] + [f"`{k}`" for k in cells], rows))
    if "size" in sec:
        rows = [[f"`{cell}`", f"`{n[:-6]}`",
                 f"{c['analyses'][n[:-6] + '/procedure_level']['computed']:.0f}"]
                + [f"{c['analyses'][n][f'patterns_{r}']:.0f}" for r in UNION_AT] + [c["size"]]
                for cell, c in sec["size"].items() for n in c["analyses"] if n.endswith("/union")]
        text.append("**Members a calibrated search computes** (mean over null searches)\n\n" + _table(
            ["Cell", "Procedure", "Observed search"] + [f"{r} patterns" for r in UNION_AT]
            + ["Universe"], rows))
    mde = saved.get("summary", {}).get("mde")
    if mde:
        num = lambda x, d=3: "–" if x is None else f"{x:.{d}f}"
        for alpha in ALPHAS:
            name = f"alpha_{alpha:.2f}"
            rows = [[u["features"], u["variants"], u["size"], num(u[name]["critical_t"], 2),
                     num(u[name]["effective_tests"], 0), _cell(u[name]["false_rejection"]),
                     num(u[name]["mde_beta_simulated"]), num(u[name]["mde_beta_formula"]),
                     num(u[name]["mde_sharpe_simulated"], 2)] for u in mde["universes"]]
            text.append(
                f"**Universe size against detectable effect, nominal {alpha:.0%}** "
                f"({mde['sims_null']} null searches; {mde['sims_power']} per effect size; "
                f"{mde['target_power']:.0%} power)\n\n" + _table(
                    ["Features", "Variants each", "Members", "Critical abs t", "Effective tests",
                     "False rejection", "Detectable beta (simulated)", "Detectable beta (formula)",
                     "Annual Sharpe of the true signal"], rows))
    if "cost" in sec:
        rows = [[f"`{k}`", v["size"], f"{v['declare_and_enumerate_s']:.3f}",
                 f"{v['statistics_s']:.3f}", f"{v['statistics_with_patterns_s']:.3f}",
                 f"{v['trials_per_second']:.0f}"] for k, v in sec["cost"].items() if isinstance(v, dict)]
        text.append("**Cost of computing a whole universe** (one process, this machine)\n\n" + _table(
            ["Universe", "Members", "Declare and enumerate, s", "Statistics, s",
             f"Statistics with {REPS} patterns, s", "Members per second"], rows))
    acc = saved.get("summary", {}).get("acceptance", {})
    rows = [[f"({k[-1]}) `{m}`", "yes" if v["all"] else "**no**", v["cells"], v["searches_min"],
             f"`{v['extreme']['analysis']}` on `{v['extreme']['cell']}` at {v['extreme']['alpha']:.0%}: "
             + _cell({"k": round(v["extreme"]["rate"] * v["extreme"]["n"]), "n": v["extreme"]["n"]})]
            for k in ("criterion_a", "criterion_b") for m, v in acc.get(k, {}).items()]
    if rows:
        text.append("**Acceptance on null worlds** ((a) upper bound at most 1.5 × nominal in every "
                    "cell; (b) lower bound above nominal in every cell)\n\n" + _table(
                        ["Criterion", "Met in every cell", "Cells × levels", "Fewest searches",
                         "Extreme cell"], rows))
    return "\n\n".join(text)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.adaptive", description=__doc__.split("\n")[0])
    ap.add_argument("--report", action="store_true", help="run the measurements")
    ap.add_argument("--tune", action="store_true",
                    help="choose the validation split on tuning seeds (never on reporting seeds)")
    ap.add_argument("--tables", metavar="REPORT", help="print markdown tables of a saved report")
    ap.add_argument("--out", help="write the JSON here")
    ap.add_argument("--suite", choices=tuple(SEEDS), default="report")
    ap.add_argument("--scale", type=float, default=1.0, help="fraction of the simulation counts")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--only", nargs="*", choices=SECTIONS, help="sections to run (default: all)")
    ap.add_argument("--resume", action="store_true",
                    help="keep sections of --out that the same code already produced")
    a = ap.parse_args(argv)
    if a.tables:
        saved = json.loads(Path(a.tables).read_text(encoding="utf-8"))
        sys.stdout.buffer.write((tables(saved) + "\n").encode("utf-8"))
        return 0
    if a.report == a.tune:
        ap.error("pass exactly one of --report, --tune and --tables")
    path = Path(a.out) if a.out else None
    result = json.loads(path.read_text(encoding="utf-8")) \
        if a.resume and path and path.exists() else None
    # One section at a time, saved after each, so an interrupted run keeps what it finished.
    for step in [None] if a.tune else [[s] for s in a.only or SECTIONS]:
        result = tune(a.scale, a.workers) if a.tune \
            else report(a.suite, a.scale, a.workers, step, result)
        text = json.dumps(result, indent=1, sort_keys=True) + "\n"
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
    if not path:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
