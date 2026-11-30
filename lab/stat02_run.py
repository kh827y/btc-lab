"""Experiments of STAT-02: diagnosis, tuning and reporting runs. Synthetic data only.

    python -m lab.stat02_run --suite tune   --out docs/lab/results/stat02/tuning.json
    python -m lab.stat02_run --suite report --out docs/lab/results/stat02/report.json

A suite is a list of sections. Every section has its own block of 10 000 seeds inside the range
of the suite (`lab.stat02.SEEDS`: tuning from 121 000 000, reporting from 121 600 000), so no
world of the reporting run was seen while anything was chosen. The sections, their worlds, rules,
methods and simulation counts are fixed in `PLAN`; `--scale` shrinks the counts for smoke runs
and is recorded in the result. Finished sections are kept in `--work` and reused, so an
interrupted run resumes.

Every rate is reported three ways, because a method that admits less can look better than it is:
admission (eligible / usable), conditional rejection (rejections / eligible) and unconditional
rejection (rejections of eligible trials / usable).
"""
import argparse
import json
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

from . import engine as G
from . import evaluate as E
from . import inference as I
from . import markets as M
from .markets import families as MF
from . import policy as P
from . import sizemap as SZ
from . import stat02 as S
from . import stat02_worlds as W
from . import stress_worlds as SW
from . import worlds as W1
from .canonical import sha256_hex
from .spec import normalize

FORMAT = "btc-lab/stat02/1"
ROWS, HORIZONS, MIN_ROWS = SZ.ROWS, SZ.HORIZONS, SZ.MIN_ROWS
FLIPS = 999                       # sign patterns of a family test, as in lab.sizemap
BLOCK = 10_000                    # seeds reserved for one section
HERE = Path(__file__).resolve().parent
CODE_PATH = ("stat02.py", "stat02_run.py", "stat02_worlds.py", "inference.py", "evaluate.py", "engine.py",
             "sizemap.py", "stress_worlds.py", "worlds.py", "tournament.py", "markets/b1_reference.py",
             "markets/process.py", "markets/traps.py", "markets/families.py", "markets/effects.py")
_CRIT = {p: np.concatenate([[np.nan, np.nan], stats.t.ppf(p, np.arange(1, 400))]) for p in (0.95, 0.975)}
_CACHE = {}


def code_sha256():
    return sha256_hex("".join(f"{p}:{P._file_hash(HERE / p)}\n" for p in CODE_PATH).encode())


# -- rules --------------------------------------------------------------------------------------------
SKIP = ("forward_min_return", "controls_baseline", "linear_wf")
PRICE = ("trend_z200", "mom_ret90", "dip_rank365", "dip_ret30")


def _column_specs(columns, horizons=HORIZONS):
    out = []
    for h in horizons:
        for col in columns:
            for name, tr in ((f"{col}_raw", []), (f"{col}_z90", [{"op": "zscore", "w": 90}])):
                n = normalize(SZ._spec(f"{name} h{h}", [{"name": "x", "source": col, "transforms": tr}],
                                       {"kind": "feature", "feature": "x"}, SZ._threshold(">", 0.0), h, "stat02",
                                       [col]))
                n["extensions"] = {"rule": name, "class": col, "not_null": []}
                out.append(n)
    return out


def specset(name):
    """Normalised specs of a named rule set; `extensions` carries rule, class and non-null worlds."""
    if name not in _CACHE:
        if name == "stress":
            out = [n for n in SZ.stress_specs() if n["extensions"]["class"] not in SKIP]
        elif name == "price":
            out = [n for n in SZ.stress_specs() if n["extensions"]["rule"] in PRICE
                   and n["target"]["horizon"] in (7, 28, 90)]
        elif name == "power":
            out = SZ.power_specs()
        elif name == "weak":
            out = _column_specs([f"w{round(100 * d)}_{r}" for d in W.WEAK for r in W.RHO])
        elif name == "endo":
            out = _column_specs(["lag3", "lag10", "cum", "absr", "ma200", "x90"])
        elif name == "market":
            out = [dict(n) for n in MF.family("market_class")]
            for n in out:
                src = n["extensions"]["sources"][0]
                n["extensions"] = {**n["extensions"], "rule": n["title"].rsplit(" h", 1)[0], "class": src,
                                   "not_null": []}
        else:
            raise ValueError(name)
        _CACHE[name] = out
    return _CACHE[name]


def world(source, kind, seed, beta=0.0, n_total=4000):
    if source == "stat02":
        return W.make(kind, seed, n_total)
    if source == "market":
        return M.make("market", seed, n_total, **dict(kind))
    return SZ.dataset(source, kind, seed, beta, n_total)


def kind_name(source, kind):
    if source == "slow":
        return "slow_regime{}_drift{}_rho{}".format(*kind)
    if source == "market":
        return "market" + "".join(f"_{k}{v}" for k, v in kind)
    return kind


# -- single tests -------------------------------------------------------------------------------------
def _b1(tr, cls):
    r = I.fullsample_batch_t(tr)
    return r["t"], r["q"], True


def _cbt(tr, cls):
    r = I.causal_batch_t(tr)
    return r["t"], r["q"], True


def _wb(tr, cls):
    r = I.within_block(tr)
    return r["t"], r["q"], True


def _i1(tr, cls):
    r = I.causal_block(tr)
    return r["t"], r["q"], r["admitted"]


def _block(centring, design, guard=False):
    def fn(tr, cls):
        r = S.block_test(tr, cls, centring, design, guard=guard)
        return r["t"], r["q"], r["eligible"]
    return fn


# b1: frozen reference. cbt: causal centring, batches of B1. wb: within-batch centring.
# i1: STAT-01 as integrated. i1open: STAT-01 without the return-driven screen.
# s2: causal centring, direct batch design, no screen. s2g: s2 with the long-scale memory guard.
# s2dual: s2 with full-sample centring for quiet rules.
def _rule(corr):
    def fn(tr, cls):
        r = S.block_test(tr, cls, "causal", "direct", ("stress", I.STRESS, corr))
        return r["t"], r["q"], r["eligible"]
    return fn


# s2c20 / s2c05: s2 with batches half / twice as long (the robustness-power frontier).
METHODS = {"b1": _b1, "cbt": _cbt, "wb": _wb, "i1": _i1, "i1open": _block("causal", "i1"),
           "s2": _block("causal", "direct"), "s2g": _block("causal", "direct", True),
           "s2dual": _block("dual", "direct"),
           "s2c20": _rule(0.20), "s2c05": _rule(0.05)}
FIELDS = ("usable", "eligible", "sum_t", "sum_t2", "upper", "lower", "two_sided", "sum_q",
          "upper_any", "lower_any", "sum_t_any")
AUX = ("exogenous", "responsive", "price_path", "quiet", "sum_tau", "sum_s2", "sum_v", "n")
# The candidate statistic (s2) split by the class each trial was given: the matrix is looked up by class.
BY_CLASS = ("n", "eligible", "sum_t", "upper", "lower", "two_sided", "sum_tau", "sum_bars")


def single_chunk(task):
    """Single tests of one rule set on a chunk of worlds: (acc[spec, rows, method, FIELDS],
    aux[spec, rows, AUX], by[spec, rows, class, BY_CLASS]) summed over the worlds. `*_any` counts
    ignore eligibility."""
    source, kind, seeds, beta, name, rows_list, n_total, methods = task
    specs = specset(name)
    acc = np.zeros((len(specs), len(rows_list), len(methods), len(FIELDS)))
    aux = np.zeros((len(specs), len(rows_list), len(AUX)))
    by = np.zeros((len(specs), len(rows_list), len(S.CLASSES), len(BY_CLASS)))
    for seed in seeds:
        ds, _ = world(source, kind, seed, beta, n_total)
        cache = {}
        full = [G.compute(n, ds, cache=cache) for n in specs]
        raw = [S.sources(n, ds) for n in specs]
        for j, rows in enumerate(rows_list):
            for i, n in enumerate(specs):
                s = SZ.head_series(n, full[i], rows)
                if s["valid"].sum() < MIN_ROWS:
                    continue
                tr = I.Trial(n, s)
                if not tr.usable or tr.rows < MIN_ROWS or not tr.additive:
                    continue
                cls = S.classify(n, s, [x[:rows] for x in raw[i]])
                e = I.causal_bars(tr)
                aux[i, j] += (cls["class"] == "exogenous", cls["class"] == "responsive",
                              cls["class"] == "price_path", cls["quiet"], tr.tau(), float(e.sum()) ** 2,
                              float(e @ e), 1.0)
                for m, label in enumerate(methods):
                    t, q, ok = METHODS[label](tr, cls)
                    if q < 2:
                        acc[i, j, m, 0] += 1
                        continue
                    up, lo = t > _CRIT[0.95][q], t < -_CRIT[0.95][q]
                    two = abs(t) > _CRIT[0.975][q]
                    acc[i, j, m] += (1.0, ok, ok * t, ok * t * t, ok * up, ok * lo, ok * two, ok * q, up, lo, t)
                    if label == "s2":
                        by[i, j, S.CLASSES.index(cls["class"])] += (
                            1.0, ok, ok * t, ok * up, ok * lo, ok * two, ok * tr.tau(), ok * (tr.hi - tr.lo))
    return acc, aux, by


def flip_chunk(task):
    """Recursive sign randomisation of price-path rules on a chunk of worlds.

    Methods: flip (p-values of each tail from `reps` recomputed paths; its t is the observed
    statistic standardised by the simulated null law), then cbt and b1 on the same trials.
    """
    source, kind, seeds, beta, name, rows_list, n_total, reps = task
    specs = specset(name)
    acc = np.zeros((len(specs), len(rows_list), 3, len(FIELDS)))
    for seed in seeds:
        ds, _ = world(source, kind, seed, beta, n_total)
        for j, rows in enumerate(rows_list):
            ex = SZ._head(ds, rows)
            T, usable = S.recursive_flip(specs, ex, reps, seed)
            out = S.flip_summary(T)
            cache = {}
            for i, n in enumerate(specs):
                if not usable[i]:
                    continue
                tr = I.Trial(n, G.compute(n, ex, cache=cache))
                if tr.rows < MIN_ROWS:
                    continue
                t, up, lo = out["t"][i], out["p_upper"][i] <= 0.05, out["p_lower"][i] <= 0.05
                acc[i, j, 0] += (1.0, 1.0, t, t * t, up, lo, out["p_two"][i] <= 0.05, tr.hi - tr.lo, up, lo, t)
                for m, fn in ((1, _cbt), (2, _b1)):
                    t, q, _ = fn(tr, None)
                    up, lo = t > _CRIT[0.95][q], t < -_CRIT[0.95][q]
                    acc[i, j, m] += (1.0, 1.0, t, t * t, up, lo, abs(t) > _CRIT[0.975][q], q, up, lo, t)
    return acc, None, None


# -- families -----------------------------------------------------------------------------------------
def _family_specs(family, kind=None):
    if family == "stressmap":
        return [n for n in specset("stress") if n["signal"]["kind"] == "feature"]
    if family == "columns":             # every rule of the world's own rule set (lab.stat02_worlds)
        return specset(kind)
    if family == "pricemix":            # price-path rules beside exogenous and responsive ones
        keep = PRICE + ("x90_z90", "x98_raw", "x50_z90", "fb98_z90", "vol_raw")
        return [n for n in specset("stress") if n["extensions"]["rule"] in keep
                and n["target"]["horizon"] in (7, 28)]
    return SZ.FAMILIES[family]()


FAMILY_DESIGNS = {
    "b1": None, "i1": None,
    "tier": {},                                                   # the recommended design
    "tier_c10": {"rule": I.RULE, "energy": False},                # batches of a single test, no energy rule
    "tier_energy_c10": {"rule": I.RULE},
    "tier_guard": {"guard": True}, "tier_m15": {"margin": 1.5}, "tier_m2": {"margin": 2.0},
    "tier_dual": {"centring": "dual"}, "common": {"common": True},
    "tier_screen": {"exclude": ("responsive", "price_path")},
    "common_screen": {"common": True, "exclude": ("responsive", "price_path")},
    "b1batch": {"rule": ("kappa", 0.0), "energy": False},         # causal centring with the batches of B1
    "tier_flip": {"recursive": 199},
}
FAMILY_FIELDS = ("sims", "false05", "false10", "true05", "true10", "members", "true_members",
                 "false_members")


def _labels(specs, truth, source, kind, family):
    if family in ("stressmap", "pricemix", "columns"):
        name = kind if isinstance(kind, str) else "slow"
        return np.array(["nonnull" if name in n["extensions"]["not_null"] else "false" for n in specs])
    return np.array([SZ._label(n, truth) for n in specs])


def family_chunk(task):
    """One declared family on a chunk of worlds: acc[design, FAMILY_FIELDS] summed over worlds.

    false05/false10: worlds in which some true-null member is rejected at 5% / 10%; true05/true10:
    the same for members the world makes true. Members counts are admitted members.
    """
    source, kind, seeds, beta, family, rows, n_total, designs = task
    specs = _family_specs(family, kind)
    acc = np.zeros((len(designs), len(FAMILY_FIELDS)))
    for seed in seeds:
        ds, truth = world(source, kind, seed, beta, n_total)
        ex = SZ._head(ds, rows)
        cache = {}
        series = [G.compute(n, ex, cache=cache) for n in specs]
        live = [i for i, s in enumerate(series) if s["valid"].sum() >= MIN_ROWS and s["p"][s["valid"]].std() > 0]
        sp, se = [specs[i] for i in live], [series[i] for i in live]
        trials = [I.Trial(n, s) for n, s in zip(sp, se)]
        labels = _labels(sp, truth, source, kind, family)
        false, true = labels == "false", labels == "true"
        classes = [S.classify(n, s, S.sources(n, ex)) for n, s in zip(sp, se)]
        for d, design in enumerate(designs):
            if design == "b1":
                D = I.legacy_family(sp, se, trials)
                p = E.sign_flip_max_t(E.batch_matrix(D, E.batches(len(D))), FLIPS, seed)["p_adj"]
                used = np.ones(len(sp), dtype=bool)
            elif design == "i1":
                D, info = I.family_blocks(sp, se, trials=trials)
                p = E.sign_flip_max_t(E.batch_matrix(D, E.batches(len(D))), FLIPS, seed)["p_adj"]
                used = info["admitted"]
            else:
                res = S.family_test(sp, se, ex, FLIPS, seed, trials=trials, classes=classes,
                                    **FAMILY_DESIGNS[design])
                p, used = res["p_adj"], res["admitted"]
            pf = p[false & used].min() if (false & used).any() else 1.0
            pt = p[true & used].min() if (true & used).any() else 1.0
            acc[d] += (1.0, pf <= 0.05, pf <= 0.10, pt <= 0.05, pt <= 0.10, used.sum(), (used & true).sum(),
                       (used & false).sum())
    return acc


# -- aggregation --------------------------------------------------------------------------------------
def rate(k, n):
    if n <= 0:
        return None
    lo, hi = E.wilson(int(k), int(n))
    return [round(k / n, 5), round(lo, 5), round(hi, 5)]


def single_cells(specs, rows_list, methods, acc, aux, kind, by=None):
    """Cells `kind|rule|h|rows` -> per method counts. Counts are exact; rates are derived later."""
    out = {}
    for i, n in enumerate(specs):
        ext = n["extensions"]
        for j, rows in enumerate(rows_list):
            a = aux[i, j] if aux is not None else None
            cell = {"class": ext["class"], "true_null": kind not in ext["not_null"], "methods": {}}
            if a is not None and a[7] > 0:
                cell.update(seen={c: int(a[k]) for k, c in enumerate(S.CLASSES)}, quiet=int(a[3]),
                            weight_memory_mean=round(a[4] / a[7], 2),
                            dependence=round(a[5] / a[6], 4) if a[6] > 0 else None)
            for m, label in enumerate(methods):
                v = acc[i, j, m]
                if v[0] > 0:
                    cell["methods"][label] = [int(v[0]), int(v[1]), round(float(v[2]), 4), round(float(v[3]), 4),
                                              int(v[4]), int(v[5]), int(v[6]), int(v[7]), int(v[8]), int(v[9]),
                                              round(float(v[10]), 4)]
            if by is not None and by[i, j].any():
                cell["by_class"] = {c: [int(x) for x in by[i, j, k][:2]] + [round(float(by[i, j, k][2]), 4)]
                                    + [int(x) for x in by[i, j, k][3:6]] + [round(float(x), 1) for x in by[i, j, k][6:]]
                                    for k, c in enumerate(S.CLASSES) if by[i, j, k][0] > 0}
            if cell["methods"]:
                out[f"{kind}|{ext['rule']}|h{n['target']['horizon']}|rows{rows}"] = cell
    return out


# -- plan ---------------------------------------------------------------------------------------------
STRESS_NULLS = tuple(SW.NULLS)
PROBE_B = SZ.PROBE_B
MARKET = ((), (("regime_drift", 0.003),))
# section -> (kind of section, settings, simulations in tune, simulations in report)
PLAN = [
    ("map", "single", {"source": "stress", "kinds": STRESS_NULLS, "specset": "stress", "rows": ROWS,
                       "methods": tuple(METHODS)}, 600, 3000),
    ("map_weak", "single", {"source": "stat02", "kinds": ("weak", "endo"), "specset": None, "rows": ROWS,
                            "methods": tuple(METHODS)}, 600, 3000),
    ("map_market", "single", {"source": "market", "kinds": MARKET, "specset": "market", "rows": (700, 2500),
                              "methods": tuple(METHODS), "n_total": 2500}, 600, 3000),
    ("power", "single", {"source": "lab", "kinds": ("linear",), "betas": (0.0, 0.06, 0.12), "specset": "power",
                         "rows": ROWS, "methods": tuple(METHODS)}, 1000, 2000),
    ("flip", "flip", {"source": "stress", "kinds": ("indep", "garch"), "specset": "price", "rows": (700, 2500),
                      "reps": 99}, 400, 2000),
    ("flip_endo", "flip", {"source": "stat02", "kinds": ("endo",), "specset": "price", "rows": (700, 2500),
                           "reps": 99}, 400, 2000),
    ("flip_lab", "flip", {"source": "lab", "kinds": ("null_garch",), "specset": "price", "rows": (700, 2500),
                          "reps": 99}, 400, 2000),
    ("flip_market", "flip", {"source": "market", "kinds": MARKET[:1], "specset": "price", "rows": (700, 2500),
                             "reps": 99, "n_total": 2500}, 400, 2000),
    ("flip_power", "flip", {"source": "stress", "kinds": ("ar", "drift400"), "specset": "price",
                            "rows": (700, 2500), "reps": 99}, 300, 300),
    ("family_null", "family", {"source": "lab", "kinds": tuple(SZ.B.NULLS), "family": "grid", "rows": 2500,
                               "n_total": 2500}, 600, 2000),
    ("family_power", "family", {"source": "lab", "kinds": tuple(SZ.B.EFFECTS), "betas": (0.06, 0.12),
                                "family": "grid", "rows": 2500, "n_total": 2500}, 300, 500),
    ("family_slow_level", "family", {"source": "slow", "kinds": tuple(x[1:] for x in PROBE_B), "family": "level",
                                     "rows_of": tuple(x[0] for x in PROBE_B)}, 600, 2000),
    ("family_slow_grid", "family", {"source": "slow", "kinds": tuple(x[1:] for x in PROBE_B), "family": "grid",
                                    "rows_of": tuple(x[0] for x in PROBE_B)}, 600, 2000),
    ("family_map", "family", {"source": "stress", "kinds": STRESS_NULLS, "family": "stressmap",
                              "rows_list": (700, 2500)}, 300, 2000),
    ("family_flip", "family", {"source": "stress", "kinds": ("indep", "garch"), "family": "pricemix",
                               "rows": 2500, "designs": ("b1", "i1", "tier", "tier_flip")}, 300, 1000),
    ("family_resp", "family", {"source": "stat02", "kinds": ("weak", "endo"), "family": "columns",
                               "rows_list": (700, 2500)}, 300, 2000),
]
DESIGNS = {"tune": ("b1", "i1", "tier", "tier_c10", "tier_energy_c10", "tier_screen", "common", "b1batch"),
           "report": ("b1", "i1", "tier")}
# The reporting run measures the references, the two diagnostics and the candidate; the other
# alternatives were measured on tuning seeds only.
REPORT_METHODS = ("b1", "cbt", "wb", "i1", "s2")


def _chunks(first, count, size):
    return [list(range(a, min(a + size, first + count))) for a in range(first, first + count, size)]


def run_section(index, name, kind, cfg, sims, suite, pool, designs=None):
    """All cells of one section. Seeds: BLOCK * index above the first seed of the suite."""
    first = S.SEEDS[suite] + BLOCK * index
    mapper = (lambda fn, tasks: list(pool.map(fn, tasks))) if pool else (lambda fn, tasks: [fn(t) for t in tasks])
    out = {"seeds": [first, first + sims - 1], "sims": sims, "cells": {}}
    betas = cfg.get("betas", (0.0,))
    for k, world_kind in enumerate(cfg["kinds"]):
        label = kind_name(cfg["source"], world_kind)
        for beta in betas:
            tag = label if len(betas) == 1 else f"{label}@{beta:g}"
            if kind in ("single", "flip"):
                name_set = cfg["specset"] or world_kind
                n_total = cfg.get("n_total", max(cfg["rows"]))
                size = 25 if kind == "single" else 5
                use_methods = REPORT_METHODS if suite == "report" and kind == "single" else cfg.get("methods")
                tasks = [(cfg["source"], world_kind, c, beta, name_set, cfg["rows"], n_total,
                          use_methods if kind == "single" else cfg["reps"]) for c in _chunks(first, sims, size)]
                got = mapper(single_chunk if kind == "single" else flip_chunk, tasks)
                acc = sum(g[0] for g in got)
                aux = sum(g[1] for g in got) if kind == "single" else None
                by = sum(g[2] for g in got) if kind == "single" else None
                methods = use_methods if kind == "single" else ("flip", "cbt", "b1")
                out["cells"].update(single_cells(specset(name_set), cfg["rows"], methods, acc, aux, tag, by))
            else:
                use = cfg.get("designs") or designs
                rows_list = cfg.get("rows_list") or (cfg["rows_of"][k] if "rows_of" in cfg else cfg["rows"],)
                for rows in rows_list:
                    n_total = cfg.get("n_total", rows)
                    tasks = [(cfg["source"], world_kind, c, beta, cfg["family"], rows, n_total, use)
                             for c in _chunks(first, sims, 10)]
                    acc = sum(mapper(family_chunk, tasks))
                    out["cells"][f"{tag}|{cfg['family']}|rows{rows}"] = {
                        d: {f: (int(v) if f in FAMILY_FIELDS[:5] else round(float(v), 2))
                            for f, v in zip(FAMILY_FIELDS, acc[i])} for i, d in enumerate(use)}
    return out


def run(suite, workers=2, scale=1.0, work="data/stat02/work", sections=None, log=None):
    started = time.time()
    head = {"format": FORMAT, "suite": suite, "scale": scale, "code_sha256": code_sha256(),
            "seed_range": [S.SEEDS[suite], S.SEEDS[suite] + BLOCK * len(PLAN) - 1], "seed_block": BLOCK,
            "nominal": 0.05, "fields": FIELDS, "family_fields": FAMILY_FIELDS, "by_class_fields": BY_CLASS,
            "sign_flips": FLIPS,
            "design": {"Q_MIN": S.Q_MIN, "Q_FAMILY": S.Q_FAMILY, "LADDER": S.LADDER, "MARGIN": S.MARGIN,
                       "ENERGY": S.ENERGY, "FAMILY_CORR": S.FAMILY_CORR, "QUIET": S.QUIET,
                       "RULE": list(I.RULE), "RESPONSE_CORR": I.RESPONSE_CORR, "RESPONSE_LAGS": I.RESPONSE_LAGS}}
    work = Path(work) / suite
    work.mkdir(parents=True, exist_ok=True)
    pool = ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn")) if workers > 1 else None
    out, timing = {}, {}
    try:
        for index, (name, kind, cfg, tune, report) in enumerate(PLAN):
            if sections and name not in sections:
                continue
            sims = max(20, int((tune if suite == "tune" else report) * scale))
            saved = work / f"{name}-{sims}-{head['code_sha256'][:12]}.json"
            if saved.is_file():
                out[name] = json.loads(saved.read_text("utf-8"))
            else:
                t0 = time.time()
                out[name] = run_section(index, name, kind, cfg, sims, suite, pool, DESIGNS[suite])
                out[name]["elapsed_s"] = round(time.time() - t0, 1)
                saved.write_text(json.dumps(out[name]), "utf-8")
            timing[name] = out[name].get("elapsed_s")
            if log:
                log(f"{name}: {sims} simulations, {timing[name]} s")
    finally:
        if pool:
            pool.shutdown()
    return dict(head, sections=out, timing=timing, elapsed_s=round(time.time() - started, 1))


# -- tournament cells (market-like worlds, scored by lab.tournament) ----------------------------------
CORE = ("baseline", "i1_candidate", "lab.stat02:pipeline")
CAUSES = CORE + ("lab.stat02:pipeline_b1batch", "lab.stat02:pipeline_c10", "lab.stat02:pipeline_common",
                 "lab.stat02:pipeline_screen", "lab.stat02:pipeline_common_screen", "lab.stat02:pipeline_dual")
TOUR_FIRST = 200_000              # tournament seeds start this far above the first seed of the suite
TOUR_STEP = 2_500
# (cell id prefix, simulations in tune, in report, pipelines)
TOURNAMENT = [
    ("effect/linear@3", 200, 500, CAUSES),
    ("effect/linear@1", 200, 500, CORE), ("effect/linear@0.5", 200, 500, CORE),
    ("effect/linear@0.2", 0, 500, CORE), ("effect/threshold@1", 0, 500, CORE),
    ("effect/single_regime@1", 0, 500, CORE), ("effect/conditional@1", 0, 500, CORE),
    ("market/null/grid", 500, 2000, CORE), ("market/null/level", 500, 2000, CORE),
    ("market/regime/level_exogenous", 500, 2000, CORE), ("market/regime/grid_exogenous", 500, 2000, CORE),
    ("boundary/B/", 300, 2000, CORE), ("trap/B/", 300, 2000, CORE), ("control/B/", 300, 2000, CORE),
    ("decoy/", 200, 500, CORE),
]


def _compact(scores):
    out = {"sims": scores["sims"], "tested_mean": round(scores["tested_mean"], 2), "levels": {}}
    for level, v in scores["levels"].items():
        out["levels"][level] = {k: [v[k]["k"], v[k]["n"]] for k in ("any_false", "any_true", "any_claim")}
        out["levels"][level].update(mean_false=round(v["mean_false"], 4), mean_true=round(v["mean_true"], 4))
    for k in ("true_hypotheses", "best_capture"):
        if k in scores:
            out[k] = scores[k]
    top = scores.get("top_claim", {}).get("true")
    if top:
        out["top_claim_true"] = [top["k"], top["n"]]
    cal = scores.get("calibration", {}).get("true")
    if cal and cal.get("claimed_over_true"):
        out["claimed_over_true"] = round(cal["claimed_over_true"]["ratio"], 3)
    return out


def run_tournament(suite, workers=2, scale=1.0, work="data/stat02/work", log=None, only=None):
    """Selected family cells of the tournament on STAT-02 seeds, for every pipeline of the cell.

    The same worlds serve every pipeline of a cell, so differences between pipelines are paired.
    """
    from . import tournament as T
    work = Path(work) / suite
    work.mkdir(parents=True, exist_ok=True)
    cells = [c for c in T.dev_cells() if c["mode"] == "family"]
    out, pool, index = {}, T._pool(workers), 0
    try:
        for prefix, tune, report, pipelines in TOURNAMENT:
            for c in [c for c in cells if c["id"].startswith(prefix)]:
                seed0 = S.SEEDS[suite] + TOUR_FIRST + TOUR_STEP * index
                index += 1
                sims = int((tune if suite == "tune" else report) * scale)
                if sims <= 0 or (only and not any(c["id"].startswith(x) for x in only)):
                    continue
                cell = dict(c, sims=max(20, sims), seed0=seed0, reference=None)
                entry = {"seeds": [seed0, seed0 + cell["sims"] - 1], "group": c["group"], "pipelines": {}}
                for name in pipelines:
                    saved = work / ("tour-" + sha256_hex(json.dumps(
                        [c["id"], name, cell["sims"], seed0, code_sha256()]).encode())[:20] + ".json")
                    if saved.is_file():
                        entry["pipelines"][name] = json.loads(saved.read_text("utf-8"))
                    else:
                        t0 = time.time()
                        scores, _ = T.run_cell(cell, name, "dev", None, pool)
                        entry["pipelines"][name] = dict(_compact(scores), elapsed_s=round(time.time() - t0, 1))
                        saved.write_text(json.dumps(entry["pipelines"][name]), "utf-8")
                out[c["id"]] = entry
                if log:
                    log(f"tournament {c['id']}: {cell['sims']} worlds")
    finally:
        if pool:
            pool.shutdown()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat02_run", description=__doc__.split("\n")[0])
    ap.add_argument("--suite", choices=tuple(S.SEEDS), default="tune")
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--work", default="data/stat02/work")
    ap.add_argument("--sections", nargs="*", help="sections of PLAN, and `tournament`")
    ap.add_argument("--cells", nargs="*", help="tournament cells whose id starts with one of these")
    a = ap.parse_args(argv)
    log = lambda m: print(m, file=sys.stderr, flush=True)
    report = run(a.suite, a.workers, a.scale, a.work, a.sections, log)
    if not a.sections or "tournament" in a.sections:
        t0 = time.time()
        report["tournament"] = run_tournament(a.suite, a.workers, a.scale, a.work, log, a.cells)
        report["timing"]["tournament"] = round(time.time() - t0, 1)
        report["tournament_seeds"] = {"first": S.SEEDS[a.suite] + TOUR_FIRST, "step": TOUR_STEP}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"suite": a.suite, "sections": sorted(report["sections"]), "elapsed_s": report["elapsed_s"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
