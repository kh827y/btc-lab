"""Experiments of STAT-05: tuning and reporting runs beside the three comparators. Synthetic data only.

    python -m lab.stat05_run --suite tune   --out docs/lab/results/stat05/tuning.json
    python -m lab.stat05_run --suite report --out docs/lab/results/stat05/report.json      # resumable
    python -m lab.stat05_run --assess docs/lab/results/stat05/report.json

A suite is a list of sections (`PLAN`) and a list of tournament cells (`TOURNAMENT`). Every section
has its own block of seeds inside the range of its suite (docs/lab/results/stat05/SEEDS.md), so no
world of the reporting run was seen while anything was chosen. `--suite smoke` runs the same plan
with a handful of simulations on development seeds; it never touches a tuning or reporting seed.
Every finished unit (one world of one section, one pipeline of one tournament cell) is written to
`--work` and reused, so an interrupted run resumes where it stopped.

The worlds, the rule sets and the comparators are those of `lab.stat02_run`; they are imported, not
copied. Comparators: `b1` (frozen reference), `i1` (STAT-01 as integrated), `s2` (the batch test of
the frozen STAT-02 candidate) for single tests; `b1`, `i1`, `tier` for families; `baseline`,
`i1_candidate`, `lab.stat02:pipeline` in the tournament.

`--out` gets the full result. The measurement file of ICD-G for the primary method is written
beside it (`measurements.json`), and one for every other variant of this task (`measurements_<label>.json`).
`--assess` applies the criteria of the protocol to a result file and writes `assessment.json` beside it.
"""
import argparse
import json
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import engine as G
from . import evaluate as E
from . import inference as I
from . import policy as P
from . import sizemap as SZ
from . import stat02 as S
from . import stat02_run as R2
from . import stat05 as X
from . import stat05_engine as XE
from .canonical import sha256_hex
from .markets import families as MF
from .markets import process as MP

FORMAT = "btc-lab/stat05/1"
SCHEMA = "btc-lab/measurement/1"
SEEDS = {"smoke": 100_000, "tune": 1_000_000, "report": 50_000_000}        # first seed of a suite
BLOCK = {"smoke": 1_000, "tune": 10_000, "report": 10_000}                 # seeds reserved for one section
TOUR = {"smoke": (190_000, 100), "tune": (2_000_000, 2_500), "report": (51_000_000, 2_500)}
HERE = Path(__file__).resolve().parent
CODE_PATH = ("stat05.py", "stat05_engine.py", "stat05_run.py") + R2.CODE_PATH
NOMINAL = 0.05
FLIPS = R2.FLIPS                  # sign patterns of the comparators' family tests
MIN_ROWS = X.MIN_ROWS

# -- the methods of this task ------------------------------------------------------------------------
# label -> options of lab.stat05. PRIMARY is the method the adapter exposes; the others are measured
# beside it and never counted as it.
_OWN, _HOLD = X.MODES["own"], X.MODES["hold"]
VARIANTS = {
    "own": _OWN,                                              # the method: responsive columns are refused
    "hold": _HOLD,                                            # the fitted response is held fixed instead
    "own_corr": {**_OWN, "stat": "corr"},                     # the correlation instead of the per-bar statistic
    "own_causal": {**_OWN, "stat": "causal"},                 # the causal sum of STAT-01
    "own_nobreak": {**_OWN, "break": 0.0},                    # no constant of its own after a break
    "hold_slow": {**_HOLD, "slow": (0.96, 0.99, 0.997), "sides": "both", "project": True},
    "plain": {**_HOLD, "response": False},                    # no response model at all
}
PRIMARY = XE.MODE
CLAIM = XE.CLAIM
REFERENCES = ("b1", "i1", "s2")
FAMILY_REFERENCES = ("b1", "i1", "tier")
SIDES = ("two_sided", "upper", "lower")
FIELDS = ("seen", "eligible", "upper", "lower", "two_sided", "sum_t", "sum_t2", "sum_tau")
FAMILY_FIELDS = ("seen", "eligible", "any_false_05", "any_false_10", "any_true_05", "any_true_10",
                 "admitted_members", "draws")


def code_sha256():
    return sha256_hex("".join(f"{p}:{P._file_hash(HERE / p)}\n" for p in CODE_PATH).encode())


# -- rules and truth -----------------------------------------------------------------------------------
# Rules of the stress map that are measured. Exogenous columns at every persistence, raw and standardised,
# and one conditional rule; of the responsive and price-derived rules enough to record their refusal and
# to measure the alternative mode.
STRESS_RULES = ("x50_raw", "x90_raw", "x98_raw", "x995_raw", "x999_raw", "x90_z90", "x90_z90_in_state",
                "fb90_raw", "fb98_raw", "fb995_raw", "fb98_z90", "vol_raw", "value_low", "trend_z200")
WEAK_COLUMNS = ("w5_98", "w10_98", "w20_98", "w40_98", "w20_90", "w40_995")
# Class of a rule by the truth of its world: what the generator did, not what a screen sees.
TRUE_CLASS = {
    "exogenous_level": "exogenous", "exogenous_z90": "exogenous", "conditional": "exogenous",
    "planted_linear": "exogenous", "feedback_level": "responsive", "feedback_z90": "responsive",
    "volatility_latent": "responsive", "price_trend": "price_path", "price_momentum": "price_path",
    "price_dip": "price_path", "price_value_ratio": "price_path", "volatility_realised": "price_path",
    "lag3": "responsive", "lag10": "responsive", "cum": "responsive", "absr": "responsive",
    "ma200": "price_path", "x90": "exogenous", "flow": "responsive", "lev": "responsive", "val": "price_path",
    "rvol": "price_path", "close": "price_path", "regime": "price_path", "slow": "exogenous",
    "macro": "exogenous", "late": "exogenous", "brk": "exogenous", "event": "exogenous",
}
_CACHE = {}


def specset(name):
    """A rule set of `lab.stat02_run.specset`, thinned where the full set costs more than it tells."""
    if name not in _CACHE:
        if name == "stress":
            out = [n for n in R2.specset("stress") if n["extensions"]["rule"] in STRESS_RULES]
        elif name == "weak":
            out = [n for n in R2.specset("weak") if n["extensions"]["class"] in WEAK_COLUMNS]
        else:
            out = R2.specset(name)
        _CACHE[name] = out
    return _CACHE[name]


def true_class(n):
    key = n["extensions"]["class"]
    return TRUE_CLASS.get(key, "responsive" if key.startswith("w") else None)


def true_null(n, source, kind, beta):
    """Rule-level truth: is the rule a true null in this world?"""
    ext = n["extensions"]
    if source == "market":
        return not (dict(kind).get("regime_drift") and ext["class"] in MP.PRICE_DRIVEN)
    if source == "lab":
        return not beta
    return kind not in ext["not_null"]


def world(source, kind, seed, beta=0.0, n_total=4000):
    """A world of `lab.stat02_run.world` for seed `seed` of namespace 129."""
    return R2.world(source, kind, X.world_seed(seed), beta, n_total)


# -- single tests --------------------------------------------------------------------------------------
def _reference(label, tr, cls):
    """(eligible, drop code, t, upper, lower, two-sided) of a comparator on a usable trial."""
    if label == "s2" and cls["class"] == "price_path":
        return False, "price path: the recursive test of STAT-02 is not re-run here", 0.0, False, False, False
    t, q, ok = R2.METHODS[label](tr, cls)
    if q < 2:
        return False, "fewer than two batches", 0.0, False, False, False
    if not ok:
        return False, "not admitted by the method", 0.0, False, False, False
    return (True, None, t, t > R2._CRIT[0.95][q], t < -R2._CRIT[0.95][q], abs(t) > R2._CRIT[0.975][q])


def single_chunk(task):
    """Single tests of one rule set on a chunk of worlds.

    Returns {(spec, rows index, label, assigned class): [FIELDS..., {drop code: count}]}. Every
    simulation is counted once per method, in the record of the class the screen assigned to it.
    """
    source, kind, seeds, beta, name, rows_list, n_total, labels, reps = task
    specs = specset(name)
    out = {}

    def add(i, j, label, cls, tau, eligible, code=None, t=0.0, up=False, lo=False, two=False):
        rec = out.setdefault((i, j, label, cls), [0, 0, 0, 0, 0, 0.0, 0.0, 0.0, {}])
        rec[0] += 1
        rec[7] += float(tau)
        if eligible:
            rec[1] += 1
            rec[2] += int(bool(up))
            rec[3] += int(bool(lo))
            rec[4] += int(bool(two))
            rec[5] += float(t)
            rec[6] += float(t) * float(t)
        else:
            rec[8][code] = rec[8].get(code, 0) + 1

    for seed in seeds:
        ds, _ = world(source, kind, seed, beta, n_total)
        eta = X.signs(reps, n_total, seed)
        for j, rows in enumerate(rows_list):
            ex = SZ._head(ds, rows)
            cache = {}
            series = [G.compute(n, ex, cache=cache) for n in specs]
            classes, taus = [], []
            for i, (n, s) in enumerate(zip(specs, series)):
                cls = XE.classify(n, s, S.sources(n, ex))
                tr = I.Trial(n, s)
                usable = bool(s["valid"].sum() >= MIN_ROWS and tr.usable and tr.rows >= MIN_ROWS and tr.additive)
                tau = float(tr.tau()) if usable else 0.0
                classes.append(cls["class"])
                taus.append(tau)
                for label in REFERENCES:
                    if not usable:
                        add(i, j, label, cls["class"], tau, False, "unusable")
                    else:
                        ok, code, t, up, lo, two = _reference(label, tr, cls)
                        add(i, j, label, cls["class"], tau, ok, code, t, up, lo, two)
            for label in labels:
                got = X.test_many(specs, ex, series, eta[:, :rows], None, VARIANTS[label], classes)
                for i, r in enumerate(got):
                    add(i, j, label, classes[i], taus[i], r["eligible"], r["code"], r["t"],
                        r["p_upper"] <= NOMINAL, r["p_lower"] <= NOMINAL, r["p_two"] <= NOMINAL)
    return out


def single_cells(specs, rows_list, parts, source, kind, beta, tag):
    """Cells `world|rule|h|rows` -> truth and, per method and assigned class, exact counts."""
    cells = {}
    for part in parts:
        for (i, j, label, cls), rec in part.items():
            n = specs[i]
            key = f"{tag}|{n['extensions']['rule']}|h{n['target']['horizon']}|rows{rows_list[j]}"
            cell = cells.setdefault(key, {"world": tag, "rule": n["extensions"]["rule"],
                                          "horizon": n["target"]["horizon"], "bars": rows_list[j],
                                          "true_null": true_null(n, source, kind, beta),
                                          "class_true": true_class(n), "methods": {}})
            got = cell["methods"].setdefault(label, {}).setdefault(cls, dict.fromkeys(FIELDS, 0) | {"dropped": {}})
            for f, v in zip(FIELDS, rec[:8]):
                got[f] += v
            for code, count in rec[8].items():
                got["dropped"][code] = got["dropped"].get(code, 0) + count
    for cell in cells.values():
        for by_class in cell["methods"].values():
            for got in by_class.values():
                for f in ("sum_t", "sum_t2", "sum_tau"):
                    got[f] = round(float(got[f]), 6)
    return cells


# -- families ------------------------------------------------------------------------------------------
def family_specs(family, kind=None):
    """A family of `lab.stat02_run`, or a declared family of the market world (`lab.markets.families`)."""
    return MF.family(family) if family.startswith("market_") else R2._family_specs(family, kind)


def family_labels(specs, truth, source, kind, family):
    """"false" / "true" / other per member. In a market world without a planted effect every member of
    a family this task runs is a true null: with drift regimes only the exogenous family is run."""
    if source == "market":
        return np.array(["false"] * len(specs))
    return R2._labels(specs, truth, source, kind, family)


def _side_vector(side, k):
    return None if side == "two_sided" else np.full(k, 1.0 if side == "upper" else -1.0)


def family_chunk(task):
    """One declared family on a chunk of worlds: {(design, side): [FAMILY_FIELDS..., {class: members}]}.

    any_false: searches in which a true-null member is rejected; any_true: the same for members the
    world makes true. A member is counted only when the design lets it take part.
    """
    source, kind, seeds, beta, family, rows, n_total, labels, reps = task
    specs = family_specs(family, kind)
    out = {}

    def add(design, side, p, used, false, true, classes, draws=0):
        rec = out.setdefault((design, side), [0, 0, 0, 0, 0, 0, 0, 0, {}])
        pf = p[false & used].min() if (false & used).any() else 1.0
        pt = p[true & used].min() if (true & used).any() else 1.0
        rec[0] += 1
        rec[1] += int(used.any())
        rec[2] += int(pf <= 0.05)
        rec[3] += int(pf <= 0.10)
        rec[4] += int(pt <= 0.05)
        rec[5] += int(pt <= 0.10)
        rec[6] += int(used.sum())
        rec[7] += int(draws)
        for c in np.asarray(classes)[used]:
            rec[8][str(c)] = rec[8].get(str(c), 0) + 1

    for seed in seeds:
        ds, truth = world(source, kind, seed, beta, n_total)
        ex = SZ._head(ds, rows)
        cache = {}
        series = [G.compute(n, ex, cache=cache) for n in specs]
        live = [i for i, s in enumerate(series) if s["valid"].sum() >= MIN_ROWS and s["p"][s["valid"]].std() > 0]
        sp, se = [specs[i] for i in live], [series[i] for i in live]
        if not sp:
            continue
        trials = [I.Trial(n, s) for n, s in zip(sp, se)]
        labelled = family_labels(sp, truth, source, kind, family)
        false, true = labelled == "false", labelled == "true"
        full = [S.classify(n, s, S.sources(n, ex)) for n, s in zip(sp, se)]
        classes = [c["class"] for c in full]
        flip_seed = X.world_seed(seed)
        legacy = I.legacy_family(sp, se, trials)
        legacy = E.batch_matrix(legacy, E.batches(len(legacy)))
        blocks, info = I.family_blocks(sp, se, trials=trials)
        blocks = E.batch_matrix(blocks, E.batches(len(blocks)))
        for side in SIDES:
            v = _side_vector(side, len(sp))
            add("b1", side, E.sign_flip_max_t(legacy, FLIPS, flip_seed, v)["p_adj"], np.ones(len(sp), dtype=bool),
                false, true, classes)
            add("i1", side, E.sign_flip_max_t(blocks, FLIPS, flip_seed, v)["p_adj"], info["admitted"], false, true,
                classes)
            res = S.family_test(sp, se, ex, FLIPS, flip_seed, v, trials=trials, classes=full)
            add("tier", side, res["p_adj"], res["admitted"], false, true, classes)
        sides = np.array([np.zeros(len(sp)), np.ones(len(sp)), -np.ones(len(sp))])
        for label in labels:
            res = X.family(sp, se, ex, reps, seed, sides, options=VARIANTS[label], stop=0.10, classes=classes)
            for v, side in enumerate(SIDES):
                add(label, side, res["p_adj"][v], res["eligible"], false, true, classes, res["draws"])
    return out


def family_cells(parts, tag, family, rows, source, beta):
    cell = {"world": tag, "family": family, "bars": rows, "true_null": not (source == "lab" and beta),
            "size": len(family_specs(family, None if family != "columns" else tag)), "designs": {}}
    for part in parts:
        for (design, side), rec in part.items():
            got = cell["designs"].setdefault(design, {}).setdefault(side, dict.fromkeys(FAMILY_FIELDS, 0)
                                                                    | {"class_mix": {}})
            for f, v in zip(FAMILY_FIELDS, rec[:8]):
                got[f] += int(v)
            for c, count in rec[8].items():
                got["class_mix"][c] = got["class_mix"].get(c, 0) + int(count)
    return cell


# -- plan ----------------------------------------------------------------------------------------------
STRESS_NULLS = R2.STRESS_NULLS
MARKET = R2.MARKET
# Probe B (PLAN-01): slow features against a slow drift regime; (regime length, drift, feature persistence).
SLOW, SLOWEST = SZ.PROBE_B[2][1:], SZ.PROBE_B[4][1:]       # (400, 0.003, 0.995) and (700, 0.003, 0.999)
ONE, BOTH = ("own",), ("own", "hold")
# (index, name, kind, settings, simulations in (smoke, tune, report)). The index fixes the seeds of a
# section: first seed of the suite + index * its block. `tune` and `report` settings override.
# Indices 0-9 belong to the first tuning plan (tuning_v1.json, code of commit 324fb8f) and are not reused.
PLAN = [
    (10, "map", "single", {"source": "stress", "kinds": STRESS_NULLS, "specset": "stress", "rows": (700, 2500),
                           "labels": ONE, "tune": {"kinds": ("garch", "drift400", "drift1400")}}, (3, 200, 2200)),
    (11, "map_weak", "single", {"source": "stat02", "kinds": ("weak", "endo"), "specset": None,
                                "rows": (700, 2500), "labels": ONE}, (3, 200, 2200)),
    (12, "map_market", "single", {"source": "market", "kinds": MARKET, "specset": "market", "rows": (700, 2500),
                                  "labels": ONE, "n_total": 2500}, (3, 200, 2200)),
    (13, "power", "single", {"source": "lab", "kinds": ("linear",), "betas": (0.0, 0.06, 0.12), "specset": "power",
                             "rows": SZ.ROWS, "labels": ONE, "tune": {"betas": (0.06, 0.12)}}, (3, 400, 2000)),
    # The alternative that holds the fitted response fixed, where it works and where it fails.
    (14, "map_hold", "single", {"source": "stress", "kinds": ("garch", "drift400"), "specset": "stress",
                                "rows": (700, 2500), "labels": ("hold",)}, (3, 200, 1000)),
    (15, "map_hold_market", "single", {"source": "market", "kinds": MARKET[:1], "specset": "market",
                                       "rows": (700, 2500), "labels": ("hold",), "n_total": 2500}, (3, 200, 1000)),
    # Tuning only: alternatives of the statistic and of the column model.
    (16, "map_alt", "single", {"source": "stress", "kinds": ("garch", "drift400"), "specset": "stress",
                               "rows": (700, 2500), "labels": ("own_corr", "own_causal", "hold_slow")}, (2, 200, 0)),
    (17, "power_alt", "single", {"source": "lab", "kinds": ("linear",), "betas": (0.06, 0.12), "specset": "power",
                                 "rows": (700, 2500), "labels": ("own_corr", "own_causal")}, (2, 400, 0)),
    (20, "family_null", "family", {"source": "lab", "kinds": ("null_garch", "null_feedback", "null_drift"),
                                   "family": "grid", "rows": 2500, "n_total": 2500, "labels": ONE,
                                   "tune": {"kinds": ("null_garch", "null_drift")}}, (2, 150, 2000)),
    (21, "family_power", "family", {"source": "lab", "kinds": ("linear", "delayed"), "betas": (0.12,),
                                    "family": "grid", "rows": 2500, "n_total": 2500, "labels": ONE,
                                    "tune": {"kinds": ("linear",)}}, (2, 100, 500)),
    (22, "family_map", "family", {"source": "stress", "kinds": ("garch", "drift400"), "family": "stressmap",
                                  "rows": 2500, "labels": ONE}, (2, 150, 2000)),
    (23, "family_resp", "family", {"source": "stat02", "kinds": ("weak", "endo"), "family": "columns", "rows": 2500,
                                   "labels": ONE, "tune": {"kinds": ("weak",)}}, (2, 150, 2000)),
    (24, "family_slow", "family", {"source": "slow", "kinds": (SLOW, SLOWEST), "family": "level", "rows": 2500,
                                   "labels": ONE, "tune": {"kinds": (SLOW,)}}, (2, 150, 2000)),
    (25, "family_market", "family", {"source": "market", "kinds": MARKET[:1], "family": "market_grid", "rows": 2500,
                                     "n_total": 2500, "labels": ONE}, (2, 150, 2000)),
    (26, "family_market_drift", "family", {"source": "market", "kinds": MARKET[1:], "family": "market_grid_exogenous",
                                           "rows": 2500, "n_total": 2500, "labels": ONE}, (2, 0, 2000)),
    # The alternative mode in families: responsive members without and with a hidden drift.
    (27, "family_hold", "family", {"source": "lab", "kinds": ("null_feedback",), "family": "grid", "rows": 2500,
                                   "n_total": 2500, "labels": ("hold",)}, (2, 150, 1000)),
    (28, "family_hold_drift", "family", {"source": "stress", "kinds": ("drift400",), "family": "stressmap",
                                         "rows": 2500, "labels": ("hold",)}, (2, 150, 1000)),
]


def _chunks(first, count, size):
    return [list(range(a, min(a + size, first + count))) for a in range(first, first + count, size)]


def _settings(cfg, suite):
    return {**{k: v for k, v in cfg.items() if k not in ("tune", "report", "smoke")}, **cfg.get(suite, {})}


def units(suite, scale=1.0, sections=None):
    """Every unit of the plan of a suite: one world (and effect size) of one section, with its seeds."""
    out = []
    for index, name, kind, cfg, sims in PLAN:
        if sections is not None and name not in sections:
            continue
        cfg = _settings(cfg, suite)
        count = sims[("smoke", "tune", "report").index(suite)]
        count = int(count * scale) if suite != "smoke" else count
        if count <= 0:
            continue
        first = SEEDS[suite] + BLOCK[suite] * index
        for world_kind in cfg["kinds"]:
            for beta in cfg.get("betas", (0.0,)):
                label = R2.kind_name(cfg["source"], world_kind)
                tag = label if len(cfg.get("betas", (0.0,))) == 1 else f"{label}@{beta:g}"
                out.append({"id": f"{name}/{tag}", "section": name, "kind": kind, "cfg": cfg, "world": world_kind,
                            "beta": beta, "tag": tag, "first": first, "sims": count})
    return out


class Unfinished(Exception):
    """The time budget of this invocation is used up; the next invocation resumes from the work files."""


def _merge(acc, part):
    """Add the records of one chunk to the running totals: numbers add, the trailing dict of counts merges."""
    for key, rec in part.items():
        have = acc.get(key)
        if have is None:
            acc[key] = list(rec[:-1]) + [dict(rec[-1])]
            continue
        for k in range(len(rec) - 1):
            have[k] += rec[k]
        for name, count in rec[-1].items():
            have[-1][name] = have[-1].get(name, 0) + count
    return acc


def _write(path, obj):
    """Atomic write: a killed run never leaves half a file."""
    tmp = path.with_name(path.name + ".part")
    tmp.write_text(json.dumps(obj), "utf-8")
    tmp.replace(path)


def run_unit(u, suite, pool, partial, deadline=None, group=4):
    """All cells of one unit (one world of one section).

    The chunks of worlds are run a few at a time. After every group the totals so far are written
    to `partial`, and a later invocation continues after the last finished group: a run that is
    stopped loses at most one group. Raises Unfinished when `deadline` passes.
    """
    cfg, first, sims = u["cfg"], u["first"], u["sims"]
    labels = cfg["labels"]
    mapper = (lambda fn, tasks: list(pool.map(fn, tasks))) if pool else (lambda fn, tasks: [fn(t) for t in tasks])
    if u["kind"] == "single":
        name = cfg["specset"] or u["world"]
        n_total = cfg.get("n_total", max(cfg["rows"]))
        fn, tasks = single_chunk, [(cfg["source"], u["world"], c, u["beta"], name, cfg["rows"], n_total, labels,
                                    cfg.get("reps", X.REPS)) for c in _chunks(first, sims, 10)]
    else:
        rows = cfg["rows"]
        fn, tasks = family_chunk, [(cfg["source"], u["world"], c, u["beta"], cfg["family"], rows,
                                    cfg.get("n_total", rows), labels, cfg.get("reps", X.FAMILY_REPS))
                                   for c in _chunks(first, sims, 5)]
    done, acc, spent = 0, {}, 0.0
    if partial.is_file():
        saved = json.loads(partial.read_text("utf-8"))
        done, spent = saved["done"], saved["elapsed_s"]
        acc = {tuple(key): rec for key, rec in saved["acc"]}
    while done < len(tasks):
        if deadline is not None and time.time() > deadline:
            raise Unfinished(u["id"])
        t0 = time.time()
        for part in mapper(fn, tasks[done:done + group]):
            _merge(acc, part)
        done, spent = min(done + group, len(tasks)), spent + time.time() - t0
        _write(partial, {"done": done, "of": len(tasks), "elapsed_s": round(spent, 1),
                         "acc": [[list(key), rec] for key, rec in acc.items()]})
    if u["kind"] == "single":
        cells = single_cells(specset(name), cfg["rows"], [acc], cfg["source"], u["world"], u["beta"], u["tag"])
    else:
        cells = {f"{u['tag']}|{cfg['family']}|rows{rows}": family_cells([acc], u["tag"], cfg["family"], rows,
                                                                       cfg["source"], u["beta"])}
    return {"seeds": [first, first + sims - 1], "sims": sims, "kind": u["kind"], "cells": cells,
            "elapsed_s": round(spent, 1)}


def run(suite, workers=2, scale=1.0, work="data/stat05/work", sections=None, log=None, deadline=None):
    """The sections of a suite. With `deadline` the run stops between two groups of chunks once the
    time is up and returns what is finished, marked `complete: False`; nothing is lost."""
    started = time.time()
    code = code_sha256()
    todo = units(suite, scale, sections)
    used = {label for u in todo for label in u["cfg"]["labels"]} | {PRIMARY}
    first = [u["first"] for u in todo] or [SEEDS[suite]]
    head = {"format": FORMAT, "suite": suite, "scale": scale, "code_sha256": code, "method": XE.METHOD_ID,
            "namespace": X.NAMESPACE, "world_seed_base": X.WORLD_BASE, "nominal": NOMINAL,
            "seed_range": [min(first), max(first) + BLOCK[suite] - 1], "seed_block": BLOCK[suite],
            "primary": PRIMARY, "mode": XE.MODE, "claim": list(CLAIM),
            "variants": {k: VARIANTS[k] for k in sorted(used)},
            "options": {k: (list(v) if isinstance(v, tuple) else v) for k, v in X.OPTIONS.items()},
            "constants": {"REPS": X.REPS, "FAMILY_REPS": X.FAMILY_REPS, "BLOCK": X.BLOCK, "LIVE_SHARE": X.LIVE_SHARE,
                          "MIN_ROWS": X.MIN_ROWS, "MIN_LIVE": X.MIN_LIVE, "FLIPS": FLIPS},
            "fields": FIELDS, "family_fields": FAMILY_FIELDS, "sides": SIDES}
    work = Path(work) / suite
    work.mkdir(parents=True, exist_ok=True)
    pool = ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn")) if workers > 1 else None
    out, timing, complete = {}, {}, True
    try:
        for u in todo:
            stem = sha256_hex(json.dumps([u["id"], u["sims"], u["first"], code]).encode())[:20]
            saved = work / (stem + ".json")
            if saved.is_file():
                got = json.loads(saved.read_text("utf-8"))
            else:
                try:
                    got = run_unit(u, suite, pool, work / (stem + ".partial.json"), deadline, 2 * max(workers, 1))
                except Unfinished:
                    complete = False
                    break
                _write(saved, got)
            section = out.setdefault(u["section"], {"seeds": got["seeds"], "sims": got["sims"], "kind": got["kind"],
                                                    "cells": {}, "elapsed_s": 0.0})
            section["cells"].update(got["cells"])
            section["elapsed_s"] = round(section["elapsed_s"] + got["elapsed_s"], 1)
            timing[u["id"]] = got["elapsed_s"]
            if log:
                log(f"{u['id']}: {u['sims']} simulations, {got['elapsed_s']} s")
    finally:
        if pool:
            pool.shutdown()
    return dict(head, sections=out, timing=timing, complete=complete, units=[len(timing), len(todo)],
                elapsed_s=round(sum(timing.values()), 1), invocation_s=round(time.time() - started, 1))


# -- tournament cells (market-like worlds, scored by lab.tournament) ----------------------------------
OURS = tuple(f"lab.stat05_engine:pipeline_{mode}{tail}" for mode in X.MODES for tail in ("", "_upper"))
CORE = ("baseline", "i1_candidate", "lab.stat02:pipeline") + OURS
# (cell id, simulations in (smoke, tune, report), pipelines). A new cell takes the next index.
TOURNAMENT = [
    ("effect/linear@3", (2, 100, 500), CORE),          # the positive control of BENCH-01
]
TOUR_SLICE = 250                  # worlds of a tournament cell that are run and saved together


def _add_scores(total, part):
    """Counts of two slices of one tournament cell add; means are weighted by worlds."""
    if total is None:
        return {k: v for k, v in part.items() if k != "claimed_over_true"}
    n, m = total["sims"], part["sims"]
    out = dict(total, sims=n + m, elapsed_s=round(total["elapsed_s"] + part["elapsed_s"], 1),
               tested_mean=round((total["tested_mean"] * n + part["tested_mean"] * m) / (n + m), 2), levels={})
    for level, a in total["levels"].items():
        b = part["levels"][level]
        out["levels"][level] = {k: [a[k][0] + b[k][0], a[k][1] + b[k][1]] for k in ("any_false", "any_true", "any_claim")}
        for k in ("mean_false", "mean_true"):
            out["levels"][level][k] = round((a[k] * n + b[k] * m) / (n + m), 4)
    if "top_claim_true" in total or "top_claim_true" in part:
        a, b = total.get("top_claim_true", [0, 0]), part.get("top_claim_true", [0, 0])
        out["top_claim_true"] = [a[0] + b[0], a[1] + b[1]]
    return out


def run_tournament(suite, workers=2, scale=1.0, work="data/stat05/work", log=None, only=None, deadline=None):
    """Tournament cells on the seeds of this task, for every pipeline of the cell: (cells, complete).

    The same worlds serve every pipeline of a cell, so differences between pipelines are paired.
    Truth of the effect cells is the oracle of lab.tournament (never scored worlds). A cell is run
    in slices of TOUR_SLICE worlds that are saved one by one; with `deadline` the run stops between
    two slices once the time is up.
    """
    from . import tournament as T
    work = Path(work) / suite
    work.mkdir(parents=True, exist_ok=True)
    cells = {c["id"]: c for c in T.dev_cells() if c["mode"] == "family"}
    first, step = TOUR[suite]
    out, pool, code = {}, T._pool(workers), code_sha256()
    try:
        for index, (cid, sims, pipelines) in enumerate(TOURNAMENT):
            count = sims[("smoke", "tune", "report").index(suite)]
            count = int(count * scale) if suite != "smoke" else count
            if count <= 0 or (only and not any(cid.startswith(x) for x in only)):
                continue
            seed0 = first + step * index
            entry = {"seeds": [seed0, seed0 + count - 1], "group": cells[cid]["group"], "pipelines": {}}
            for name in pipelines:
                total = None
                for a in range(0, count, TOUR_SLICE):
                    b = min(a + TOUR_SLICE, count)
                    saved = work / ("tour-" + sha256_hex(json.dumps([cid, name, a, b, seed0, code]).encode())[:20]
                                    + ".json")
                    if saved.is_file():
                        part = json.loads(saved.read_text("utf-8"))
                    else:
                        if deadline is not None and time.time() > deadline:
                            raise Unfinished(cid)
                        t0 = time.time()
                        cell = dict(cells[cid], sims=b - a, seed0=X.world_seed(seed0 + a), reference=None)
                        scores, _ = T.run_cell(cell, name, "dev", None, pool)
                        part = dict(R2._compact(scores), elapsed_s=round(time.time() - t0, 1))
                        _write(saved, part)
                    total = _add_scores(total, part)
                entry["pipelines"][name] = total
                if log:
                    log(f"tournament {cid} / {name}: {count} worlds, {total['elapsed_s']} s")
            out[cid] = entry
    except Unfinished:
        return out, False
    finally:
        if pool:
            pool.shutdown()
    return out, True


# -- ICD-G ---------------------------------------------------------------------------------------------
def measurements(report, label, protocol_commit=""):
    """The measurement file of ICD-G for one method of a result (`label`: a variant or a comparator)."""
    single, family = [], []
    for section in report["sections"].values():
        for cell in section["cells"].values():
            if section["kind"] == "single":
                for cls, got in sorted(cell["methods"].get(label, {}).items()):
                    single.append({"world": cell["world"], "true_null": cell["true_null"], "rule": cell["rule"],
                                   "class_true": cell["class_true"], "class_assigned": cls,
                                   "horizon": cell["horizon"], "bars": cell["bars"],
                                   "tau": round(got["sum_tau"] / got["seen"], 3) if got["seen"] else None,
                                   "seen": got["seen"], "eligible": got["eligible"], "dropped": got["dropped"],
                                   "upper": got["upper"], "lower": got["lower"], "two_sided": got["two_sided"],
                                   "sum_t": got["sum_t"], "sum_t2": got["sum_t2"]})
            else:
                for side, got in cell["designs"].get(label, {}).items():
                    family.append({"world": cell["world"], "true_null": cell["true_null"],
                                   "family": f"{cell['family']}/{side}", "size": cell["size"], "horizon": 0,
                                   "bars": cell["bars"], "seen": got["seen"], "eligible": got["eligible"],
                                   "any_false_05": got["any_false_05"], "any_false_10": got["any_false_10"],
                                   "any_true_05": got["any_true_05"], "any_true_10": got["any_true_10"],
                                   "admitted_members": got["admitted_members"], "class_mix": got["class_mix"]})
    ours = label in report["variants"]
    last = [s["seeds"][1] for s in report["sections"].values()]
    last += [c["seeds"][1] for c in report.get("tournament", {}).values()]
    return {"schema": SCHEMA, "method": f"{report['method']}:{label}" if ours else label,
            "code_sha256": report["code_sha256"], "protocol_commit": protocol_commit,
            "namespace": report["namespace"], "seed_block": [report["seed_range"][0], max(last, default=0)],
            "nominal": report["nominal"], "single": single, "family": family}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat05_run", description=__doc__.split("\n")[0])
    ap.add_argument("--suite", choices=tuple(SEEDS), default="smoke")
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--work", default="data/stat05/work")
    ap.add_argument("--sections", nargs="*", help="sections of PLAN, and `tournament`")
    ap.add_argument("--cells", nargs="*", help="tournament cells whose id starts with one of these")
    ap.add_argument("--protocol-commit", default="", help="commit that froze the protocol (ICD-G)")
    ap.add_argument("--budget", type=float, help="seconds after which this invocation stops between two "
                                                 "saved steps (exit code 3); the next invocation resumes")
    ap.add_argument("--assess", metavar="RESULT", help="apply the criteria of the protocol to a result file")
    a = ap.parse_args(argv)
    if a.assess:
        from . import stat05_assess as A
        return A.main(a.assess)
    log = lambda m: print(m, file=sys.stderr, flush=True)
    deadline = time.time() + a.budget if a.budget else None
    wanted = None if not a.sections else [s for s in a.sections if s != "tournament"]
    report = run(a.suite, a.workers, a.scale, a.work, wanted, log, deadline)
    if report["complete"] and (not a.sections or "tournament" in a.sections):
        report["tournament"], report["complete"] = run_tournament(a.suite, a.workers, a.scale, a.work, log,
                                                                   a.cells, deadline)
        report["timing"]["tournament"] = round(sum(p["elapsed_s"] for c in report["tournament"].values()
                                                   for p in c["pipelines"].values()), 1)
        report["elapsed_s"] = round(report["elapsed_s"] + report["timing"]["tournament"], 1)
        report["tournament_seeds"] = {"first": TOUR[a.suite][0], "step": TOUR[a.suite][1]}
    dump = lambda path, obj: path.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n",
                                             encoding="utf-8", newline="\n")
    report["protocol_commit"] = a.protocol_commit
    if not report["complete"]:
        if a.out:
            # What is finished so far, marked incomplete, beside the place of the result. The result
            # itself is written only by the invocation that completes the plan.
            out = Path(a.out)
            out.parent.mkdir(parents=True, exist_ok=True)
            dump(out.with_name(out.stem + ".partial.json"), report)
        print(json.dumps({"suite": a.suite, "complete": False, "units": report["units"],
                          "tournament_cells": len(report.get("tournament", {}))}))
        return 3
    if a.out:
        out = Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        dump(out, report)
        for label in report["variants"]:
            name = "measurements.json" if label == report["primary"] else f"measurements_{label}.json"
            if a.suite == "report":
                dump(out.with_name(name), measurements(report, label, a.protocol_commit))
    print(json.dumps({"suite": a.suite, "complete": True, "sections": sorted(report["sections"]),
                      "elapsed_s": report["elapsed_s"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
