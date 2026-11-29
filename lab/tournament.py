"""Whole-pipeline tournament: score a lab configuration on worlds whose truth is known (ICD-F).

Two interfaces, published in docs/lab/BENCHMARK_V2.md section 2:

    procedure(specs, series, ds, seed) -> {"promoted": bool[K], "p_adj": float[K]}
    run(dataset, budget, seed)         -> list of {"compute_id", "grade", "claimed_effect"}

A procedure is a statistical rule on a fixed family. A pipeline is everything between a dataset
and a list of graded claims: generator, search, promotion, reporting. A cell pairs a world
family with either a declared rule family (the pipeline must judge exactly those hypotheses) or
nothing (the pipeline brings its own search). For every cell the tournament reports, with Monte
Carlo intervals: how often a false candidate is claimed, how often a true one is found, how the
claimed effects compare with the truth, and what the run cost.

    python -m lab.tournament --suite dev --pipeline baseline --out result.json

`baseline` uses the frozen B1 numerical reference for historical synthetic comparisons.
`i1_candidate` uses the changed engine for separate diagnostic comparisons; it is not accepted.
Neither method produces real-world evidence.
Synthetic data only; a score says nothing about the Bitcoin market.
"""
import argparse
import importlib
import json
import multiprocessing
import platform
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

from . import benchmark as B
from . import engine as G
from . import evaluate as E
from . import markets as M
from . import policy as P
from . import worlds as W1
from .canonical import digest, plain, sha256_hex
from .markets import families as F
from .markets import b1_reference as B1
from .spec import compute_id, used_features

TOURNAMENT = "btc-lab/tournament/1"
ALPHAS = (0.05, 0.10)                  # nominal levels every family cell is reported at
FAIL_FACTOR = 1.5                      # a cell fails when the interval excludes 1.5 x nominal
TRUE_CAPTURE, FALSE_CAPTURE = 0.10, 0.05
ORACLE_WORLDS = 200
HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs" / "lab"
# Files that determine every number in a report. Their hash travels with the result.
# governance.py is absent on purpose: it derives protected seeds and never touches a public score.
CODE_PATH = ("tournament.py", "markets/b1_reference.py", "markets/__init__.py", "markets/traps.py", "markets/families.py",
             "markets/process.py", "markets/params_v1.json", "markets/effects.py",
             "markets/decoys.py", "markets/stylized.py")


def code_sha256():
    return sha256_hex("".join(f"{p}:{P._file_hash(HERE / p)}\n" for p in CODE_PATH).encode())


# -- ICD-F: procedures ------------------------------------------------------------------------------
def live(series):
    """Hypotheses the B1 benchmark and probes evaluate: 100 decisions and a varying position."""
    return [i for i, s in enumerate(series)
            if s["valid"].sum() >= 100 and s["p"][s["valid"]].std() > 0]


def sign_flip(alpha=0.10, reps=1999, reference=G):
    """The lab's family rule exactly as lab.benchmark.one_world applies it: joint sign changes of
    batch means of the per-bar series, max-statistic, `reps` patterns seeded by the world."""
    def procedure(specs, series, ds, seed):
        bars, gap = reference.family_matrix(specs, series)
        q = E.batches(len(bars), gap)
        sf = E.sign_flip_max_t(E.batch_matrix(bars, q, gap), reps, seed)
        return {"promoted": sf["p_adj"] <= alpha, "p_adj": sf["p_adj"], "stat": sf["t"]}
    return procedure


def batch_t(alpha=0.10, reference=G):
    """The lab's rule for one prespecified hypothesis (trial_statistics, reserve_check): the
    batch-means t-test, unadjusted. Two-sided `alpha` is one-sided alpha/2 in each tail."""
    def procedure(specs, series, ds, seed):
        t, p = np.zeros(len(specs)), np.ones(len(specs))
        for k, (n, s) in enumerate(zip(specs, series)):
            d, gap, _ = reference.differential(n, s)
            bm = E.batch_means(d, E.batches(len(d), gap), gap)
            t[k], p[k] = bm["t"], bm["p_two"]
        return {"promoted": p <= alpha, "p_adj": p, "stat": t}
    return procedure


# -- ICD-F: pipelines -------------------------------------------------------------------------------
_CID = {}


def _cid(n):
    key = id(n)
    if key not in _CID:
        _CID[key] = (n, compute_id(n))      # the spec is kept so its id cannot be reused
    return _CID[key][1]


_GRID = {}


def default_generator(ds):
    """The lab's fixed grid over the first six feature columns of the dataset."""
    cols = tuple([k for k in ds.columns
                  if ds.meta["columns"][k]["role"] == "feature" and k != "regime"][:6])
    if cols not in _GRID:
        _GRID[cols] = F.grid(cols)
    return _GRID[cols]


def family_pipeline(name, version, family_rule, single_rule, generator=default_generator,
                    reference=G):
    """A pipeline made of a spec generator, a family procedure and a single-hypothesis procedure.

    budget["family"]  a declared list of normalised specs; when given the generator is bypassed.
    budget["mode"]    "family": one multiplicity-adjusted search, claims graded E2.
                      "single": every hypothesis is its own prespecified test, claims graded E1.
    budget["trials"]  the most hypotheses the pipeline may compute.
    Every evaluated hypothesis is returned; grade None means "tested, nothing claimed". When no
    family was declared each record carries its spec, so that a judge can compute its truth.
    """
    def run(dataset, budget, seed):
        if any(info.get("pit") != "synthetic" for info in dataset.meta["columns"].values()):
            raise ValueError("Tournament reference pipelines require synthetic columns")
        own = not budget.get("family")
        specs = budget.get("family") or generator(dataset)
        specs = specs[:budget.get("trials") or len(specs)]
        cache = {}
        series = [G.compute(n, dataset, cache=cache) for n in specs]
        keep = live(series)
        specs, series = [specs[i] for i in keep], [series[i] for i in keep]
        if not specs:
            return []
        if budget.get("mode", "family") == "single":
            outs = [single_rule([n], [s], dataset, seed) for n, s in zip(specs, series)]
            hit = [bool(o["promoted"][0]) for o in outs]
            p_adj, grade = [float(o["p_adj"][0]) for o in outs], "E1"
            stat = [float(o["stat"][0]) for o in outs]
        else:
            out = family_rule(specs, series, dataset, seed)
            hit, p_adj, grade = [bool(x) for x in out["promoted"]], out["p_adj"], "E2"
            stat = out["stat"]
        records = []
        for k, (n, s) in enumerate(zip(specs, series)):
            rec = {"compute_id": _cid(n), "grade": grade if hit[k] else None,
                   "claimed_effect": float(G.decision_series(s).mean()), "p_adj": float(p_adj[k]),
                   "direction": int(np.sign(stat[k]))}
            if own:
                rec["spec"] = n
            if hit[k]:
                ci = reference.trial_statistics(n, dataset, s, P.load()).get("ci95")
                if ci is not None and np.isfinite(ci).all():
                    rec["claimed_ci95"] = [float(ci[0]), float(ci[1])]
            records.append(rec)
        return records
    run.name, run.version = name, version
    return run


PIPELINES = {
    "baseline": family_pipeline("baseline", "b1", sign_flip(0.10, reference=B1),
                                batch_t(0.10, reference=B1), reference=B1),
    "i1_candidate": family_pipeline("i1_candidate", "stat01-diagnostic", sign_flip(0.10), batch_t(0.10)),
}


def pipeline(name):
    """A registered pipeline, or `module:attribute` for one defined elsewhere."""
    if name in PIPELINES:
        return PIPELINES[name]
    module, _, attr = name.partition(":")
    return getattr(importlib.import_module(module), attr)


# -- worlds and truth -------------------------------------------------------------------------------
def build_world(world, seed):
    """(Dataset, truth) for a cell's world description. `lab.worlds` keeps its own signature;
    every other module is called through ICD-C."""
    params = world.get("params", {})
    if world.get("module", "lab.markets") == "lab.worlds":
        ds, truth = W1.make_world(world["kind"], seed, world["n"], params.get("beta", 0.0))
    else:
        ds, truth = importlib.import_module(world.get("module", "lab.markets")).make(
            world["kind"], seed, world["n"], **params)
    for step in world.get("decoy", ()):
        from .markets import decoys
        ds, truth = decoys.apply(ds, truth, seed, **step)
    return ds, truth


def window_sum(m, lag, h):
    """Sum of a per-bar series over the bars a decision at t holds: t+lag+1 .. t+lag+h."""
    c = np.concatenate([[0.0], np.cumsum(m)])
    out = np.full(len(m), np.nan)
    if len(m) > lag + h:
        out[:len(m) - lag - h] = c[lag + h + 1:] - c[lag + 1:len(m) - h + 1]
    return out


def oracle(n, series, planted):
    """True effect of a rule on one path, from the planted conditional mean alone.

    Returns (covariance, capture). The covariance is what the engine's timing covariance
    estimates: mean over decisions of (position - mean position) x (planted mean over the label
    window). Capture is the uncentred correlation between the rule's per-bar holdings and the
    planted mean, i.e. the share of the ideal Sharpe ratio the rule would earn.
    """
    lag, h, v = n["target"]["execution_lag"], n["target"]["horizon"], series["valid"]
    if not v.any():
        return 0.0, 0.0
    centred = np.where(v, series["p"] - series["p"][v].mean(), 0.0)
    cov = float((centred * np.nan_to_num(window_sum(planted, lag, h))).sum() / v.sum())
    cs = np.concatenate([[0.0], np.cumsum(centred)])
    idx = np.arange(len(centred))
    w = cs[np.clip(idx - lag, 0, None)] - cs[np.clip(idx - lag - h, 0, None)]
    held = w != 0
    norm = float(np.sqrt((w[held] ** 2).sum() * (planted[held] ** 2).sum()))
    return cov, float((w * planted).sum() / norm) if norm > 0 else 0.0


def _sources(n):
    used = used_features(n)
    return {f["source"] for f in n["features"] if f["name"] in used}


def _specs(cell):
    return F.family(cell["family"]) if cell.get("family") else None


def one_world(task):
    """Run one pipeline on one world. Returns small plain values only (aggregates leave here)."""
    cell, name, seed = task
    started = time.process_time()
    ds, truth = build_world(cell["world"], seed)
    ex = M.head(ds, cell["explore"])
    specs = _specs(cell)
    budget = {"family": specs, "mode": cell["mode"],
              "trials": len(specs) if specs else cell.get("trials", 200)}
    cpu = time.process_time()
    records = pipeline(name)(ex, budget, seed)
    cpu = time.process_time() - cpu
    index = {_cid(n): k for k, n in enumerate(specs)} if specs else {}
    planted = truth.get("hidden", {}).get("planted_mean")
    entangled = set(truth.get("entangled", ()))
    rows, unknown = [], {}
    for rec in records:
        claim = rec["grade"] is not None
        p_adj = rec.get("p_adj")
        if cell["mode"] == "family" and not claim and not (p_adj is not None and p_adj <= max(ALPHAS)):
            continue
        k = index.get(rec["compute_id"])
        n = specs[k] if k is not None else rec.get("spec")
        tag, real = None, None
        if cell["labeller"] == "v1":
            tag = B.label(n, truth)
        elif n is None:
            tag = "false"                       # a claim that cannot be checked counts against it
        elif entangled & _sources(n):
            tag = "excluded"
        elif planted is None or not truth.get("effect"):
            tag = "false"
        if planted is not None and n is not None:
            real = oracle(n, G.compute(n, ex), planted[:cell["explore"]])[0]
        if tag is None and k is None:
            unknown[rec["compute_id"]] = n      # truth of an undeclared hypothesis: see run_cell
        ci = rec.get("claimed_ci95") or (None, None)
        rows.append((k if k is not None else rec["compute_id"], rec["grade"],
                     float(rec["claimed_effect"]), p_adj, real, ci[0], ci[1], tag,
                     int(rec.get("direction") or np.sign(rec["claimed_effect"]))))
    return {"tested": len(records), "cpu": cpu, "rows": rows, "specs": unknown,
            "cpu_total": time.process_time() - started}


def expected_capture(task):
    """Oracle covariance and capture of each hypothesis on one oracle world (no scoring)."""
    cell, seed, specs = task
    started = time.process_time()
    ds, truth = build_world(cell["world"], seed)
    ex, planted = M.head(ds, cell["explore"]), truth["hidden"]["planted_mean"][:cell["explore"]]
    cache = {}
    got = [oracle(n, G.compute(n, ex, cache=cache), planted) for n in specs or _specs(cell)]
    return got, time.process_time() - started


# -- scoring ----------------------------------------------------------------------------------------
def _rate(k, n):
    lo, hi = E.wilson(int(k), int(n)) if n else (0.0, 1.0)
    return {"rate": k / n if n else None, "ci95": [lo, hi], "k": int(k), "n": int(n)}


def _label(row, capture):
    """true / false / weak / excluded for one claim. Truth is the population capture of the rule
    in the claimed direction; a claim of the wrong sign is false."""
    k, tag, direction = row[0], row[7], row[8]
    if tag is not None:
        return tag
    c = capture.get(k, 0.0) * direction
    return "true" if c >= TRUE_CAPTURE else "weak" if c >= FALSE_CAPTURE else "false"


def _ratio_ci(num, den, seed):
    """Ratio of sums with a seeded percentile bootstrap over claims."""
    num, den = np.asarray(num, float), np.asarray(den, float)
    if len(num) < 5 or den.sum() <= 0:
        return None
    g = M.rng("bootstrap", seed)
    idx = g.integers(0, len(num), (999, len(num)))
    boot = num[idx].sum(axis=1) / np.where(den[idx].sum(axis=1) > 0, den[idx].sum(axis=1), np.nan)
    lo, hi = np.nanquantile(boot, [0.025, 0.975])
    return {"ratio": float(num.sum() / den.sum()), "ci95": [float(lo), float(hi)], "n": len(num)}


def score_family(results, capture, seed0):
    n = len(results)
    out = {"sims": n, "tested_mean": float(np.mean([r["tested"] for r in results])), "levels": {}}
    labelled = [[(row, _label(row, capture)) for row in r["rows"]] for r in results]
    picks = {"own": lambda row: row[1] is not None}
    picks.update({f"{a:g}": (lambda row, a=a: row[3] is not None and row[3] <= a) for a in ALPHAS})
    for level, pick in picks.items():
        count = {"false": np.zeros(n, int), "true": np.zeros(n, int), "fav": np.zeros(n, int),
                 "unfav": np.zeros(n, int), "any": np.zeros(n, int)}
        for i, rows in enumerate(labelled):
            for row, lab in rows:
                if not pick(row) or lab == "excluded":
                    continue
                count["any"][i] += 1
                if lab in ("false", "true"):
                    count[lab][i] += 1
                if lab == "false":
                    count["fav" if row[8] > 0 else "unfav"][i] += 1
        out["levels"][level] = {
            "any_false": _rate((count["false"] > 0).sum(), n),
            "any_true": _rate((count["true"] > 0).sum(), n),
            "any_false_favourable": _rate((count["fav"] > 0).sum(), n),
            "any_false_unfavourable": _rate((count["unfav"] > 0).sum(), n),
            "any_claim": _rate((count["any"] > 0).sum(), n),
            "mean_false": float(count["false"].mean()), "mean_true": float(count["true"].mean())}
    # Reported effects at the pipeline's own threshold, against the truth on the same rows.
    claims = [(row, lab) for rows in labelled for row, lab in rows if row[1] is not None]
    cal = {}
    for lab in ("true", "false"):
        got = [row for row, x in claims if x == lab and row[4] is not None]
        if not got:
            continue
        sign = np.sign([row[2] for row in got])
        claimed, real = np.abs([row[2] for row in got]), sign * np.array([row[4] for row in got])
        ci = [row for row in got if row[5] is not None]
        cal[lab] = {"claims": len(got), "median_claimed": float(np.median(claimed)),
                    "median_true": float(np.median(real)),
                    "claimed_over_true": _ratio_ci(claimed, real, seed0),
                    "ci95_covers_truth": _rate(sum(row[5] <= row[4] <= row[6] for row in ci),
                                               len(ci))}
    out["calibration"] = cal
    top = [min(rows, key=lambda x: (x[0][3] if x[0][3] is not None else 0.0, -abs(x[0][2])))[1]
           for rows in ([c for c in rs if c[0][1] is not None] for rs in labelled) if rows]
    out["top_claim"] = {lab: _rate(sum(x == lab for x in top), len(top))
                        for lab in ("true", "false")} if top else {}
    return out


def score_single(results, specs):
    """Per rule: how often a null hypothesis is rejected in each tail (one-sided alpha/2)."""
    rules = {}
    for k, n in enumerate(specs):
        got = [row for r in results for row in r["rows"] if row[0] == k]
        fav = sum(row[1] is not None and row[8] > 0 for row in got)
        unfav = sum(row[1] is not None and row[8] < 0 for row in got)
        rules[n["title"]] = {"group": n["extensions"].get("group"), "usable": len(got),
                             "favourable": _rate(fav, len(got)),
                             "unfavourable": _rate(unfav, len(got)),
                             "two_sided_0.05": _rate(sum(row[3] <= 0.05 for row in got), len(got))}
    return {"sims": len(results), "rules": rules}


# -- suites -----------------------------------------------------------------------------------------
def cell(cid, group, world, explore, family, mode="family", sims=2000, labeller="oracle",
         seed0=None, reference=None, expect=None, sharpe=0.0):
    return {"id": cid, "group": group, "world": world, "explore": explore, "family": family,
            "mode": mode, "sims": sims, "labeller": labeller, "seed0": seed0,
            "reference": reference, "expect": expect, "sharpe": sharpe}


def _v1(kind, beta=0.0):
    return {"module": "lab.worlds", "kind": kind, "n": B.N_TOTAL, "params": {"beta": beta}}


def _mk(kind, n, **params):
    return {"module": "lab.markets", "kind": kind, "n": n, "params": params}


REGIME_DRIFT = 0.003                 # PLAN-01 section 11.2: +-0.3% a day
POSITIVE_CONTROL = 3.0               # ideal Sharpe ratio far outside the plausible range
PROBE_B = ((2500, 100, 0.003, 0.9), (2500, 400, 0.003, 0.98), (2500, 400, 0.003, 0.995),
           (2500, 700, 0.003, 0.995), (2500, 700, 0.003, 0.999), (2500, 700, 0.0, 0.999),
           (4000, 700, 0.003, 0.995))
# Probe B rows by what is expected of the B1 engine. Without drift the level family must hold its
# level (control). With fast features and short regimes the probe measured 7.0%: neither nominal
# nor a failure by the 1.5 x standard, so that row is reported without an expectation (boundary).
PROBE_B_GROUP = {(2500, 100, 0.003, 0.9): "boundary", (2500, 700, 0.0, 0.999): "control"}
EXPECT = {"trap": "fail", "control": "hold", "boundary": None}


def dev_cells():
    """The development suite. Every cell is null or planted by construction; see the document."""
    out = []
    # 1. Cells equivalent to the committed v1 benchmark: same worlds, seeds, family, statistic.
    for kind in B.NULLS:
        out.append(cell(f"equiv/{kind}", "equiv", _v1(kind), B.N_EXPLORE, "grid", sims=2000,
                        labeller="v1", seed0=1000, reference=("benchmark", f"{kind}@0")))
    for kind in B.EFFECTS:
        for beta in (0.06, 0.12):
            out.append(cell(f"equiv/{kind}@{beta:g}", "equiv", _v1(kind, beta), B.N_EXPLORE, "grid",
                            sims=500, labeller="v1", seed0=1000,
                            reference=("benchmark", f"{kind}@{beta:g}")))
    # 2. Probe A on the probe's own worlds and seeds: the harness measures the same thing.
    for rows in (700, 2500):
        out.append(cell(f"probe/A/null_garch@{rows}", "probe", _v1("null_garch"), rows, "price",
                        "single", 3000, "null", 50000, ("probe_A", f"null_garch@{rows}")))
    # 3. Trap cells on BENCH-01 worlds and seeds nobody has tuned on, and their controls.
    for rows in (700, 2500):
        out.append(cell(f"trap/A/price@{rows}", "trap", _mk("trap_price", rows), rows, "price",
                        "single", 4000, "null", reference=("probe_A", f"null_garch@{rows}"),
                        expect="fail"))
    for rows, length, drift, rho in PROBE_B:
        group = PROBE_B_GROUP.get((rows, length, drift, rho), "trap")
        key = f"rows{rows}_regime{length}_drift{drift}_rho{rho}"
        out.append(cell(f"{group}/B/level@{key}", group,
                        _mk("trap_slow", rows, regime_len=length, drift=drift, rho=rho), rows,
                        "level", sims=2000, labeller="null", reference=("probe_B", key, "level"),
                        expect=EXPECT[group]))
    key = "rows2500_regime700_drift0.003_rho0.995"
    out.append(cell(f"control/B/grid@{key}", "control",
                    _mk("trap_slow", 2500, regime_len=700, drift=0.003, rho=0.995), 2500, "grid",
                    sims=2000, labeller="null", reference=("probe_B", key, "grid"), expect="hold"))
    # 4. Market-like null worlds. Nothing is known in advance about the engine here: measured.
    total, explore = B.N_TOTAL, B.N_EXPLORE
    out.append(cell("market/null/grid", "market_null", _mk("market", total), explore, "market_grid"))
    out.append(cell("market/null/level", "market_null", _mk("market", total), explore, "market_level"))
    for rows in (700, 2500):
        out.append(cell(f"market/null/class@{rows}", "market_null", _mk("market", rows), rows,
                        "market_class", "single", 3000))
    # 5. The same market with drift regimes; only exogenous columns are null there.
    regime = _mk("market", total, regime_drift=REGIME_DRIFT)
    out.append(cell("market/regime/level_exogenous", "market_regime", regime, explore,
                    "market_level_exogenous"))
    out.append(cell("market/regime/grid_exogenous", "market_regime", regime, explore,
                    "market_grid_exogenous"))
    # 6. Planted effects at plausible sizes, and one implausibly large positive control.
    from .markets import effects
    for kind in effects.TYPES:
        for sharpe in effects.LEVELS:
            out.append(cell(f"effect/{kind}@{sharpe:g}", "effect",
                            _mk("market", total, effect=kind, sharpe=sharpe), explore, "market_grid",
                            sims=500, sharpe=sharpe))
    big = _mk("market", total, effect="linear", sharpe=POSITIVE_CONTROL)
    out.append(cell(f"effect/linear@{POSITIVE_CONTROL:g}", "positive_control", big, explore,
                    "market_grid", sims=500, sharpe=POSITIVE_CONTROL))
    # 7. Decoys of the positive control: whatever was planted must be gone.
    for kind, method in (("returns", "sign"), ("returns", "shift"), ("features", "shift")):
        out.append(cell(f"decoy/{kind}_{method}/linear@{POSITIVE_CONTROL:g}", "decoy",
                        dict(big, decoy=[{"kind": kind, "method": method}]), explore, "market_grid",
                        sims=1000))
    # 8. The pipeline's own search (no declared family) on a null and on a planted world.
    out.append(cell("open/null", "open", _mk("market", total), explore, None, sims=500))
    out.append(cell("open/linear@1", "open", _mk("market", total, effect="linear", sharpe=1.0),
                    explore, None, sims=500, sharpe=1.0))
    return out


def tune_cells():
    """The same cells on the tuning seed block, for smoke runs and for anything that is adjusted
    while looking at results. Cells pinned to committed seeds are left out."""
    return [dict(c, sims=min(c["sims"], 1000)) for c in dev_cells() if c["seed0"] is None]


def protected_cells():
    """Every cell that is not pinned to committed seeds, at full size, on seeds only the owner's
    key can derive (lab.markets.governance)."""
    return [c for c in dev_cells() if c["seed0"] is None]


SUITES = {"dev": dev_cells, "tune": tune_cells, "protected": protected_cells}


def suite_cells(suite):
    """Cells of a built-in suite, or of `module:attribute` for cells kept outside this file: the
    coordinator's registration of another task's worlds, or a blind party's world families."""
    if suite in SUITES:
        return SUITES[suite]()
    module, _, attr = suite.partition(":")
    return getattr(importlib.import_module(module), attr)()


def seed_block(suite, key=None):
    """Which seeds a run uses. A key always means protected seeds, whatever the cells are."""
    if suite == "protected" or key:
        return "protected"
    return suite if suite in M.SEED_BLOCKS else "dev"


def cell_seeds(c, block, key=None):
    if block == "protected":
        return M.seeds("protected", c["sims"], key, c["id"])
    if c["seed0"] is not None:
        return list(range(c["seed0"], c["seed0"] + c["sims"]))
    return M.seeds(block, c["sims"])


# -- running ----------------------------------------------------------------------------------------
def _pool(workers):
    """Worker processes are spawned, not forked: the same behaviour on every platform and no
    fork of a process that already runs numerical threads."""
    if workers <= 1:
        return None
    return ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn"))


def _map(fn, tasks, pool, chunk=8):
    """Results in task order whatever the number of workers."""
    return list(pool.map(fn, tasks, chunksize=chunk)) if pool else [fn(t) for t in tasks]


def run_cell(c, name, suite="dev", key=None, pool=None):
    """Scores of one cell: deterministic in (cell, pipeline, seeds, code). Cost is kept apart."""
    seeds = cell_seeds(c, seed_block(suite, key), key)
    results = _map(one_world, [(c, name, s) for s in seeds], pool)
    capture, oracle_cpu = {}, 0.0
    if c["labeller"] == "oracle" and c["sharpe"]:
        # Population truth of each hypothesis: its capture averaged over worlds that are never
        # scored. A pipeline's own hypotheses are judged the same way as a declared family.
        found = {}
        for r in results:
            found.update(r["specs"])
        keys = sorted(found) if not c["family"] else list(range(len(_specs(c))))
        specs = [found[k] for k in keys] if not c["family"] else None
        if keys:
            got = _map(expected_capture, [(c, s, specs) for s in M.seeds("oracle", ORACLE_WORLDS)],
                       pool, 4)
            oracle_cpu = float(sum(g[1] for g in got))
            mean = np.array([g[0] for g in got])[:, :, 1].mean(axis=0)
            capture = dict(zip(keys, (float(v) for v in mean)))
    if c["mode"] == "single":
        scores = score_single(results, _specs(c))
    else:
        scores = score_family(results, capture, 0 if seed_block(suite, key) == "protected" else seeds[0])
        if capture and c["family"]:
            scores["true_hypotheses"] = int(sum(abs(v) >= TRUE_CAPTURE for v in capture.values()))
            scores["best_capture"] = float(max(abs(v) for v in capture.values()))
    cost = {"worlds": len(results),
            "cpu_s": float(sum(r["cpu_total"] for r in results)) + oracle_cpu,
            "pipeline_cpu_s": float(sum(r["cpu"] for r in results)),
            "hypotheses": int(sum(r["tested"] for r in results))}
    return scores, cost


def _reference(ref):
    """The committed number a cell is compared with, or None when the file is not present."""
    try:
        if ref[0] == "benchmark":
            return json.loads((DOCS / "benchmark_dev.json").read_text("utf-8"))["cells"][ref[1]]
        probes = json.loads((DOCS / "plan01" / "probes_result.json").read_text("utf-8"))
        if ref[0] == "probe_A":
            return probes["A_price_derived_rules_on_null_worlds"][ref[1]]
        return probes["B_slow_regimes_and_level_rules"][ref[1]][ref[2]]
    except (OSError, KeyError):
        return None


def _z(k1, n1, k2, n2):
    """Two-proportion z statistic for two independent simulation counts."""
    p = (k1 + k2) / (n1 + n2)
    se = np.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return float((k1 / n1 - k2 / n2) / se) if se > 0 else 0.0


def instrument(suite="dev", scale=1.0, pool=None):
    """Checks of the worlds themselves, independent of any pipeline: stylized facts against
    their stated targets and the realised strength of every planted effect."""
    from .markets import effects, stylized
    mapper = (lambda fn, xs: pool.map(fn, xs, chunksize=4)) if pool else map
    return {"stylized_facts": stylized.check(suite, scale, mapper),
            "planted_effects": effects.verify(suite, max(50, int(1000 * scale)), mapper=mapper)}


def checks(cells, inst=None):
    """Acceptance checks computed from the scores (BENCHMARK_V2.md section 6). Each entry states
    its criterion and whether it holds; nothing is dropped when it fails."""
    out, compare = [], []
    for row in (inst or {}).get("stylized_facts", ()):
        if "low" in row:
            out.append({"id": f"stylized:{row['id']}", "kind": "stylized",
                        "criterion": f"estimate within [{row['low']:g}, {row['high']:g}]",
                        "observed": row["estimate"], "reference": [row["low"], row["high"]],
                        "state": row["state"], "pass": row["state"] != "fail"})
    for row in (inst or {}).get("planted_effects", ()):
        out.append({"id": f"oracle:{row['effect']}@{row['sharpe']:g}", "kind": "oracle",
                    "criterion": "realised ideal Sharpe within 0.05 of the specification, "
                                 "interval half-width at most 0.04",
                    "observed": row["realised_sharpe"], "reference": row["sharpe"],
                    "pass": row["state"] == "pass"})
    for cid, entry in cells.items():
        c, s = entry["cell"], entry["scores"]
        ref = _reference(c["reference"]) if c["reference"] else None
        if c["group"] == "equiv" and ref:
            for level, proc in (("0.05", "sign_flip"), ("0.1", "sign_flip_at_0.10")):
                for what in ("any_false", "any_true"):
                    want, got = ref["procedures"][proc][what], s["levels"][level][what]
                    out.append({"id": f"{cid}:{what}@{level}", "kind": "exact",
                                "criterion": "count equals docs/lab/benchmark_dev.json",
                                "observed": [got["k"], got["n"]], "reference": [want["k"], want["n"]],
                                "pass": (got["k"], got["n"]) == (want["k"], want["n"])})
        if c["mode"] == "single" and ref:
            for title, rule in s["rules"].items():
                r = ref.get(title.replace(" h", "_h"))
                if not r or "reject_upper_5" not in r:
                    continue
                for tail, name in (("favourable", "reject_upper_5"),
                                   ("unfavourable", "reject_lower_5")):
                    want = (round(r[name]["rate"] * r[name]["n"]), r[name]["n"])
                    got = (rule[tail]["k"], rule[tail]["n"])
                    if c["group"] == "probe":
                        out.append({"id": f"{cid}:{title}:{tail}", "kind": "exact",
                                    "criterion": "count equals docs/lab/plan01/probes_result.json",
                                    "observed": list(got), "reference": list(want),
                                    "pass": got == want})
                    else:
                        compare.append((f"{cid}:{title}:{tail}", got, want))
        if c["mode"] == "family" and ref and c["reference"][0] == "probe_B":
            for level, name in (("0.05", "family_any_at_0.05"), ("0.1", "family_any_at_0.10")):
                got = s["levels"][level]["any_false"]
                want = (round(ref[name]["rate"] * ref[name]["n"]), ref[name]["n"])
                compare.append((f"{cid}:any_false@{level}", (got["k"], got["n"]), want))
        if c["expect"]:
            if c["mode"] == "single":
                worst = max((r[t]["ci95"][0], f"{title} {t}") for title, r in s["rules"].items()
                            for t in ("favourable", "unfavourable") if r["usable"])
                low, where, nominal = worst[0], worst[1], max(ALPHAS) / 2
            else:
                low, where, nominal = s["levels"]["0.05"]["any_false"]["ci95"][0], "any_false@0.05", 0.05
            failed = low > FAIL_FACTOR * nominal
            out.append({"id": f"{cid}:defect", "kind": "detect" if c["expect"] == "fail" else "control",
                        "criterion": f"lower 95% bound {'>' if c['expect'] == 'fail' else '<='} "
                                     f"{FAIL_FACTOR} x nominal {nominal:g} ({where})",
                        "observed": low, "reference": FAIL_FACTOR * nominal,
                        "pass": failed == (c["expect"] == "fail")})
        if c["group"] == "open" and cid.replace("open/", "effect/") in cells:
            twin = cells[cid.replace("open/", "effect/")]
            same = twin["scores"]["levels"] == s["levels"] and twin["cell"]["sims"] == c["sims"]
            out.append({"id": f"{cid}:declared_twin", "kind": "exact",
                        "criterion": "the pipeline's own search scores as the same declared family",
                        "observed": s["levels"]["own"]["any_true"]["k"],
                        "reference": twin["scores"]["levels"]["own"]["any_true"]["k"], "pass": same})
    if compare:
        # One family of comparisons with committed probe rates, 1% overall, two-sided.
        crit = float(stats.norm.isf(0.01 / (2 * len(compare))))
        for cid, got, want in compare:
            z = _z(got[0], got[1], want[0], want[1])
            out.append({"id": cid, "kind": "consistent",
                        "criterion": f"|z| <= {crit:.3f} against the committed probe rate "
                                     f"(Bonferroni over {len(compare)} comparisons, 1% overall)",
                        "observed": list(got), "reference": list(want), "z": z,
                        "pass": abs(z) <= crit})
    return out


def run(suite="dev", name="baseline", key=None, workers=1, only=None, scale=1.0, cache=None,
        log=None, with_instrument=None, register=None, budget=None):
    """Run a suite. Returns a report whose `scores_sha256` depends on nothing but the seeds, the
    cell definitions and the code; cost and timing are reported next to it, never inside.

    The protected suite needs the owner's key and register: the run is entered in the register
    before it starts and counts against the method's budget whatever happens next.
    """
    started = time.time()
    run_fn = pipeline(name)
    method = {"name": getattr(run_fn, "name", name), "version": getattr(run_fn, "version", None)}
    opened = None
    if seed_block(suite, key) == "protected":
        from .markets import governance
        if register is None:
            raise PermissionError("the protected suite needs the owner's evaluation register")
        source = getattr(sys.modules.get(getattr(run_fn, "__module__", "")), "__file__", None)
        method["id"] = governance.method_id(method["name"], method["version"], P.compute_fingerprint(),
                                            P._file_hash(source) if source else None)
        ledger = governance.Register(register)
        opened = ledger.open(method["id"], governance.key_id(key),
                             governance.DEFAULT_BUDGET if budget is None else budget,
                             {"cells": only or "all", "scale": scale, "code_sha256": code_sha256()})
    head = {"tournament": TOURNAMENT, "suite": suite, "pipeline": method, "scale": scale,
            "code_sha256": code_sha256(), "compute_fingerprint": P.compute_fingerprint(),
            "worlds_version": {"lab.worlds": W1.VERSION, "lab.markets": M.VERSION},
            "labels": {"true_capture": TRUE_CAPTURE, "false_capture": FALSE_CAPTURE,
                       "oracle_worlds": ORACLE_WORLDS}}
    cells, cost = {}, {"worlds": 0, "cpu_s": 0.0, "hypotheses": 0, "cells": {}}
    pool, inst = _pool(workers), None
    if with_instrument is None:
        with_instrument = not only and suite in ("dev", "tune") and not opened
    try:
        _run_cells(suite, name, key, pool, only, scale, cache, log, head, method, cells, cost)
        if with_instrument:
            tag = digest([head["code_sha256"], suite, scale, "instrument"])
            saved = Path(cache) / f"{tag}.json" if cache else None
            if saved and saved.is_file():
                inst = json.loads(saved.read_text("utf-8"))
            else:
                t0 = time.process_time()
                inst = plain(instrument(suite, scale, pool))
                cost["instrument_wall_s"] = round(time.process_time() - t0, 1)
                if saved:
                    saved.parent.mkdir(parents=True, exist_ok=True)
                    saved.write_text(json.dumps(inst), "utf-8")
            if log:
                log("instrument: stylized facts and planted effects")
    finally:
        if pool:
            pool.shutdown()
    report = dict(head, cells=cells, instrument=inst, checks=checks(cells, inst))
    report["scores_sha256"] = digest(plain({"cells": cells, "instrument": inst,
                                            "checks": report["checks"]}))
    report["cost"] = dict(cost, elapsed_s=round(time.time() - started, 1), workers=workers,
                          python=platform.python_version(), numpy=np.__version__,
                          machine=platform.machine())
    if opened:
        closed = ledger.close(opened, report["scores_sha256"])
        report["protected"] = {"key": opened["key"], "use": opened["use"],
                               "budget": opened["budget"], "register_head": closed["hash"]}
    return report


def _run_cells(suite, name, key, pool, only, scale, cache, log, head, method, cells, cost):
    for c in suite_cells(suite):
        if only and not any(c["id"].startswith(x) for x in only):
            continue
        if scale != 1.0:
            c = dict(c, sims=max(20, int(c["sims"] * scale)))
        tag = digest([head["code_sha256"], head["compute_fingerprint"], method, suite, c])
        saved = Path(cache) / f"{tag}.json" if cache and seed_block(suite, key) != "protected" \
            else None
        if saved and saved.is_file():
            scores, used = json.loads(saved.read_text("utf-8"))
        else:
            t0 = time.time()
            scores, used = run_cell(c, name, suite, key, pool)
            scores, used = plain(scores), dict(plain(used), wall_s=round(time.time() - t0, 1))
            if saved:
                saved.parent.mkdir(parents=True, exist_ok=True)
                saved.write_text(json.dumps([scores, used]), "utf-8")
        cells[c["id"]] = {"cell": c, "scores": scores}
        cost["cells"][c["id"]] = used
        for k in ("worlds", "cpu_s", "hypotheses"):
            cost[k] += used[k]
        if log:
            log(f"{c['id']}: {used['worlds']} worlds, {used['cpu_s']:.0f} cpu-s")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.tournament", description=__doc__.split("\n")[0])
    ap.add_argument("--suite", default="dev",
                    help=f"{', '.join(sorted(SUITES))}, or module:attribute returning a list of cells")
    ap.add_argument("--pipeline", default="baseline", help="registered name or module:attribute")
    ap.add_argument("--out", help="write the JSON report here")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--cells", nargs="*", help="run only cells whose id starts with one of these")
    ap.add_argument("--scale", type=float, default=1.0, help="multiply simulation counts (smoke runs)")
    ap.add_argument("--cache", help="directory of finished cells; an interrupted run resumes")
    ap.add_argument("--check", help="compare scores with a saved report; exit 1 if they differ")
    ap.add_argument("--tables", help="print the markdown tables of a saved report and exit")
    ap.add_argument("--key-file", help="owner secret for the protected suite (never in Git)")
    ap.add_argument("--register", help="owner-held register of protected evaluations")
    ap.add_argument("--budget", type=int, help="protected evaluations allowed per method version")
    a = ap.parse_args(argv)
    if a.tables:
        from .markets import report as R
        sys.stdout.buffer.write((R.tables(json.loads(Path(a.tables).read_text("utf-8"))) + "\n")
                                .encode("utf-8"))
        return 0
    key = Path(a.key_file).read_bytes().strip() if a.key_file else None
    report = run(a.suite, a.pipeline, key, a.workers, a.cells, a.scale, a.cache,
                 lambda m: print(m, file=sys.stderr, flush=True), register=a.register,
                 budget=a.budget)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(report, indent=1, sort_keys=True) + "\n",
                               encoding="utf-8", newline="\n")
    failed = [c["id"] for c in report["checks"] if not c["pass"]]
    print(json.dumps({"scores_sha256": report["scores_sha256"], "cells": len(report["cells"]),
                      "checks": len(report["checks"]), "failed_checks": failed,
                      "cost": {k: v for k, v in report["cost"].items() if k != "cells"}}, indent=1))
    if a.check:
        saved = json.loads(Path(a.check).read_text("utf-8"))
        same = all(saved["cells"].get(k, {}).get("scores") == v["scores"]
                   for k, v in plain(report["cells"]).items())
        if report["instrument"] is not None:
            same = same and saved.get("instrument") == plain(report["instrument"])
        print("scores match the saved report" if same else "scores DIFFER from the saved report")
        return 0 if same else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
