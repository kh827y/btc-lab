"""RISK-01A experiments: size and power of score-difference tests against simple references.

    python -m lab.risk01a_sim --declare docs/lab/results/risk01a/declaration.json
    python -m lab.risk01a_sim --suite refs   --out docs/lab/results/risk01a/refs.json
    python -m lab.risk01a_sim --suite tune   --out docs/lab/results/risk01a/tuning.json
    python -m lab.risk01a_sim --suite report --out docs/lab/results/risk01a/report.json     # resumable

One simulation is one path of ORIGIN history bars followed by max(BARS) prospective bars. Every
reference is refitted causally along it, the frozen candidate pairs are scored on the
prospective bars, and each sample size is the first n prospective bars of the same path (cells
of different n share paths; every cell is still a valid marginal estimate).

Partial state is written to an ignored work directory after every chunk; a rerun of the same
command resumes there and reproduces the uninterrupted result bit for bit, because chunks are
merged in a fixed order. Synthetic only.
"""
import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

from . import risk01a as R
from . import risk01a_worlds as W

FORMAT = "btc-lab/risk01a-sim/1"
ORIGIN = 1000                    # history bars before the first prospective decision
REFIT = 365                      # bars between refits of GARCH and HAR
REFRESH = 56                     # bars between refreshes of empirical quantiles
PERTURB = 0.05                   # log-variance tilt per unit of feature in the symmetric pair
NMAX = max(R.BARS)
N_TOTAL = ORIGIN + NMAX
CHUNK = 20
FIELDS = ("eligible", "refused", "upper", "lower", "sum_t", "sum_t2")
MODES = ("sym_best", "nest_best", "sym_stress")
STRESS = {"point": "uncond", "grid": "emp"}          # the non-adaptive reference of the stress cells
DEFAULT_BEST = {"point": "c:ewma94", "grid": "fhs:ewma94"}
WORK = Path("data/risk-01a/work")
CHOICE = Path("docs/lab/results/risk01a/choice.json")

NULL_CELLS = [(k, k, {}) for k in W.NULL_KINDS]
ALT_CELLS = [("signal:k0.2", "signal", {"kappa": 0.2}),
             ("signal:k0.4", "signal", {"kappa": 0.4}),
             ("signal:k0.8", "signal", {"kappa": 0.8}),
             ("volstate:acc1", "volstate", {"ratio": 1.5, "accuracy": 1.0}),
             ("volstate:acc0.75", "volstate", {"ratio": 1.5, "accuracy": 0.75})]
CELLS = NULL_CELLS + ALT_CELLS                       # the index of a cell is its seed lane
CONF9_CELLS = [("ratio1:acc1", {"ratio": 1.0, "accuracy": 1.0}),
               ("ratio1.5:acc1", {"ratio": 1.5, "accuracy": 1.0}),
               ("ratio1.5:acc0.75", {"ratio": 1.5, "accuracy": 0.75})]
CONF9_LANE = 20
CONF9_MIN_WINDOWS = 12                               # as lab.conf01a_sim.risk_chunk
CONF9_STATS = ("log_variance", "decline_event")

# Seed of simulation i of lane L in a suite: base + spacing * L + i. Blocks are disjoint by
# construction: smoke stays below 1 000 000, refs and tune inside the tuning block, report above.
SUITES = {
    "smoke": {"block": "test", "base": 0, "spacing": 10_000, "null": 4, "alt": 4, "conf9": 40,
              "modes": MODES, "tests": "tune"},
    "refs": {"block": "tune", "base": 1_000_000, "spacing": 100_000, "null": 200, "alt": 200, "conf9": 0,
             "modes": (), "tests": None},
    "tune": {"block": "tune", "base": 10_000_000, "spacing": 100_000, "null": 600, "alt": 0, "conf9": 0,
             "modes": MODES[:2], "tests": "tune"},
    "report": {"block": "report", "base": 50_000_000, "spacing": 100_000, "null": 2100, "alt": 1000,
               "conf9": 2000, "modes": MODES, "tests": "choice"},
}


def lane_seeds(suite, lane, count):
    s = SUITES[suite]
    first = s["base"] + s["spacing"] * lane
    lo, hi = W.SEEDS[s["block"]]
    if count > s["spacing"] or not (lo <= first and first + count <= hi):
        raise ValueError("seed lane leaves its declared block")
    return range(first, first + count)


def code_sha256():
    """Hash of the files that produce the numbers (CRLF-insensitive)."""
    from . import policy as P
    from .canonical import sha256_hex
    here = Path(__file__).resolve().parent
    names = ("risk01a.py", "risk01a_worlds.py", "risk01a_sim.py")
    return sha256_hex("".join(f"{n}:{P._file_hash(here / n)}\n" for n in names).encode())


def file_sha256(path):
    from . import policy as P
    return P._file_hash(path)


# -- one path --------------------------------------------------------------------------------------------
def variants_of(kind, modes):
    """(feature, mode) pairs of a world. The stress mode is run for the raw features only."""
    if kind in W.NULL_KINDS:
        return [(f, m) for f in W.NULL_FEATURES for m in modes
                if not (m == "sym_stress" and f.endswith(f"_z{W.Z_WINDOW}"))]
    return [(W.ALT_FEATURE[kind], "nest_best")] if "nest_best" in modes else []


def reference_name(best, mode, ts_name, hi, score):
    family = "point" if score in R.POINT_SCORES else "grid"
    if mode == "sym_stress":
        return STRESS[family]
    if best is None:
        return DEFAULT_BEST[family]
    return best[ts_name][hi]


def _prefix_means(x, ends):
    c = np.cumsum(x)
    return np.array([c[e - 1] / e for e in ends])


def _tally(acc, res, names, shape):
    """Add one path's test results to acc[..., test, field]; columns are laid out as `shape`."""
    for ti, name in enumerate(names):
        t, crit, code = res[name]
        ok = code == 0
        tz = np.where(ok, t, 0.0)
        acc[..., ti, 0] += ok.reshape(shape)
        acc[..., ti, 1] += (code == 1).reshape(shape)
        acc[..., ti, 2] += (ok & (t > crit)).reshape(shape)
        acc[..., ti, 3] += (ok & (t < -crit)).reshape(shape)
        acc[..., ti, 4] += tz.reshape(shape)
        acc[..., ti, 5] += (tz * tz).reshape(shape)


def evaluate(p, plan):
    """Every statistic of one path: reference scores, loss differences and their tests."""
    r = p["r"]
    r2 = r * r
    ref = R.references(r, ORIGIN, REFIT, REFRESH)
    variants, tests, pb_tests, best = plan["variants"], plan["tests"], plan["pb_tests"], plan["best"]
    H, NB, V, NTS = len(R.HORIZONS), len(R.BARS), len(variants), len(R.TS)
    out = {"ref_point": np.zeros((len(R.PREFS), len(R.POINT_SCORES), H, NB)),
           "ref_grid": np.zeros((len(R.DREFS), len(R.TARGETS), len(R.GRID_SCORES), H, NB)),
           "garch_fallbacks": ref["info"]["garch_fallbacks"]}
    if V:
        out["stats"] = np.zeros((V, NTS, H, NB, len(tests), len(FIELDS)))
        out["pb"] = np.zeros((V, H, NB, len(pb_tests), len(FIELDS)))
        out["dbar"] = np.zeros((V, NTS, H, NB))
    for hi, h in enumerate(R.HORIZONS):
        P = NMAX - h
        rows = slice(ORIGIN, ORIGIN + P)
        ends = [n - h for n in R.BARS]
        y = {t: ref["Y"][t][hi, rows] for t in R.TARGETS}
        thr = {t: ref["thr"][t][hi] for t in R.TARGETS}
        err = {}
        for vi, v in enumerate(R.PREFS):
            err[v] = np.log(y["rv"]) - ref["U"][v][hi, rows]
            out["ref_point"][vi, 0, hi] = _prefix_means(err[v] ** 2, ends)
            out["ref_point"][vi, 1, hi] = _prefix_means(R.qlike(y["rv"], ref["FQ"][v][hi, rows]), ends)
        grid = {}
        for ti, t in enumerate(R.TARGETS):
            for di, d in enumerate(R.DREFS):
                grid[t, d] = R.grid_losses(t, ref["Q"][t][hi][d][:P], y[t], thr[t])
                for si, s in enumerate(R.GRID_SCORES):
                    out["ref_grid"][di, ti, si, hi] = _prefix_means(grid[t, d][s], ends)
        if not V:
            continue
        cols, fa_cols, fb_cols = [], [], []
        for feat, mode in variants:
            z = p["features"][feat]
            zt = z[rows]
            sym = mode != "nest_best"
            shifts, cache = {}, {}

            def nested_shift(v):
                if v not in shifts:
                    g, m = R.gamma_hat(ref["F"][v][hi], ref["Y"]["rv"][hi], z, ORIGIN, h)
                    shifts[v] = g * (zt - m)
                return shifts[v]

            for (t, s), ts_name in zip(R.TS, R.TS_NAMES):
                name = reference_name(best, mode, ts_name, hi, s)
                if s in R.POINT_SCORES:
                    shift = PERTURB * zt if sym else nested_shift(R.base_vref(name))
                    if s == "mse_log":
                        e = err[name]
                        d = 4.0 * shift * e if sym else e * e - (e - shift) ** 2
                    else:
                        f = ref["FQ"][name][hi, rows]
                        fa = f * np.exp(shift)
                        fb = f * np.exp(-shift) if sym else f
                        d = R.qlike(y["rv"], fb) - R.qlike(y["rv"], fa)
                        fa_cols.append(fa)
                        fb_cols.append(fb)
                else:
                    if (t, name) not in cache:
                        Q = ref["Q"][t][hi][name][:P]
                        pw = R.SCALE_POWER[t]
                        if sym:
                            la = R.grid_losses(t, Q, y[t], thr[t], np.exp(pw * PERTURB * zt))
                            lb = R.grid_losses(t, Q, y[t], thr[t], np.exp(-pw * PERTURB * zt))
                        else:
                            la = R.grid_losses(t, Q, y[t], thr[t], np.exp(pw * nested_shift(R.base_vref(name))))
                            lb = grid[t, name]
                        cache[t, name] = {k: lb[k] - la[k] for k in R.GRID_SCORES}
                    d = cache[t, name][s]
                cols.append(d)
        D = np.column_stack(cols)
        FA, FB = np.column_stack(fa_cols), np.column_stack(fb_cols)
        for ni, e in enumerate(ends):
            out["dbar"][:, :, hi, ni] = D[:e].mean(axis=0).reshape(V, NTS)
            _tally(out["stats"][:, :, hi, ni], R.score_tests(D[:e], h, tests), tests, (V, NTS))
            if pb_tests:
                per_bar = R.qlike_per_bar(r2, FA[:e], FB[:e], ORIGIN, ORIGIN + e, h)
                _tally(out["pb"][:, hi, ni], R.score_tests(per_bar, h, pb_tests), pb_tests, (V,))
    return out


SUMS = ("ref_point", "ref_grid", "dbar")              # stored as sum and sum of squares over paths


def empty_acc(kind, plan):
    V = len(plan["variants"])
    H, NB = len(R.HORIZONS), len(R.BARS)
    acc = {"sims": 0, "garch_fallbacks": 0,
           "ref_point": np.zeros((2, len(R.PREFS), len(R.POINT_SCORES), H, NB)),
           "ref_grid": np.zeros((2, len(R.DREFS), len(R.TARGETS), len(R.GRID_SCORES), H, NB))}
    if V:
        acc["stats"] = np.zeros((V, len(R.TS), H, NB, len(plan["tests"]), len(FIELDS)))
        acc["pb"] = np.zeros((V, H, NB, len(plan["pb_tests"]), len(FIELDS)))
        acc["dbar"] = np.zeros((2, V, len(R.TS), H, NB))
    return acc


def add_path(acc, res):
    acc["sims"] += 1
    acc["garch_fallbacks"] += res["garch_fallbacks"]
    for k in SUMS:
        if k in res:
            acc[k][0] += res[k]
            acc[k][1] += res[k] ** 2
    for k in ("stats", "pb"):
        if k in res:
            acc[k] += res[k]


def merge(acc, part):
    for k, v in part.items():
        acc[k] = acc[k] + v


def sim_chunk(task):
    key, kind, params, seeds, plan = task
    acc = empty_acc(kind, plan)
    for seed in seeds:
        add_path(acc, evaluate(W.path(kind, seed, N_TOTAL, **params), plan))
    return "cells", key, acc


# -- CONF-01A result 9, measured again ---------------------------------------------------------------------
def conf9_chunk(task):
    """The comparison behind CONF-01A's result 9 on this task's seeds and its own code: on
    non-overlapping h-bar windows, a one-sided Welch test (Satterthwaite degrees of freedom)
    that the window is riskier after a high-volatility signal. `log_variance`: log mean squared
    return of the window. `decline_event`: the log price falls by one h-bar standard deviation
    (at the planning volatility) inside the window."""
    key, params, seeds = task
    acc = {"sims": 0, "stats": np.zeros((len(R.HORIZONS), len(R.BARS), len(CONF9_STATS), len(FIELDS)))}
    crit_p = R.NOMINAL
    for seed in seeds:
        p = W.path("volstate", seed, NMAX + 1, **params)
        r, sig = p["r"], p["features"]["x_state"]
        acc["sims"] += 1
        for hi, h in enumerate(R.HORIZONS):
            for ni, n in enumerate(R.BARS):
                k = (n - 1) // h
                cell = acc["stats"][hi, ni]
                if k < CONF9_MIN_WINDOWS:
                    cell[:, 1] += 1
                    continue
                win = r[1:1 + k * h].reshape(k, h)
                on = sig[0:k * h:h] > 0
                series = (np.log((win * win).mean(axis=1)),
                          (np.cumsum(win, axis=1).min(axis=1) <= -W.DAILY_VOL * math.sqrt(h)).astype(float))
                for si, x in enumerate(series):
                    a, b = x[on], x[~on]
                    if len(a) < 3 or len(b) < 3 or a.std() == 0 or b.std() == 0:
                        continue                      # counted as neither eligible nor refused: numerical
                    t, pv = stats.ttest_ind(a, b, equal_var=False, alternative="greater")
                    if not math.isfinite(t):
                        continue
                    cell[si, 0] += 1
                    cell[si, 2] += pv < crit_p
                    cell[si, 3] += 1.0 - pv < crit_p
                    cell[si, 4] += t
                    cell[si, 5] += t * t
    return "conf9", key, acc


def run_task(task):
    return conf9_chunk(task[1:]) if task[0] == "conf9" else sim_chunk(task[1:])


# -- plan, runner and output -------------------------------------------------------------------------------
def load_choice(path=CHOICE):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def make_plan(suite, choice=None):
    """What a suite computes. `refs` scores references only; `tune` uses the references chosen
    from `refs`; `report` also uses the tests chosen from `tune`."""
    s = SUITES[suite]
    plan = {"suite": suite, "modes": tuple(s["modes"]), "best": {}, "tests": (), "pb_tests": ()}
    if s["tests"] == "tune":
        plan["tests"], plan["pb_tests"] = R.TUNE_TESTS, R.PB_TUNE_TESTS
    elif s["tests"] == "choice":
        plan["tests"], plan["pb_tests"] = tuple(choice["tests"]), tuple(choice["pb_tests"])
    if choice and "best" in choice:
        plan["best"] = choice["best"]
    return plan


def cell_plan(plan, key, kind):
    return {"variants": variants_of(kind, plan["modes"]), "tests": plan["tests"],
            "pb_tests": plan["pb_tests"], "best": plan["best"].get(key)}


def build_tasks(suite, plan, scale=1.0):
    s = SUITES[suite]
    tasks = []
    for lane, (key, kind, params) in enumerate(CELLS):
        count = int(round(s["null" if kind in W.NULL_KINDS else "alt"] * scale))
        seeds = list(lane_seeds(suite, lane, count))
        for i in range(0, count, CHUNK):
            tasks.append(("sim", key, kind, params, seeds[i:i + CHUNK], cell_plan(plan, key, kind)))
    for j, (key, params) in enumerate(CONF9_CELLS):
        count = int(round(s["conf9"] * scale))
        seeds = list(lane_seeds(suite, CONF9_LANE + j, count))
        for i in range(0, count, 10 * CHUNK):
            tasks.append(("conf9", key, params, seeds[i:i + 10 * CHUNK]))
    return tasks


def seed_ranges(suite, scale=1.0):
    s = SUITES[suite]
    out = {}
    for lane, (key, kind, _) in enumerate(CELLS):
        count = int(round(s["null" if kind in W.NULL_KINDS else "alt"] * scale))
        if count:
            sr = lane_seeds(suite, lane, count)
            out[key] = [sr[0], sr[-1]]
    for j, (key, _) in enumerate(CONF9_CELLS):
        count = int(round(s["conf9"] * scale))
        if count:
            sr = lane_seeds(suite, CONF9_LANE + j, count)
            out[f"conf9/{key}"] = [sr[0], sr[-1]]
    return out


def _flatten(state):
    flat = {}
    for group in ("cells", "conf9"):
        for key, acc in state[group].items():
            for name, v in acc.items():
                flat[f"{group}|{key}|{name}"] = np.asarray(v)
    return flat


def _unflatten(npz):
    state = {"cells": {}, "conf9": {}}
    for full in npz.files:
        if full == "meta":
            continue
        group, key, name = full.split("|")
        v = npz[full]
        state[group].setdefault(key, {})[name] = int(v) if v.ndim == 0 else v
    return state


def save_partial(path, state, meta):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp.npz")
    np.savez(tmp, meta=np.array(json.dumps(meta)), **_flatten(state))
    os.replace(tmp, path)


def _ints(a):
    return np.rint(a).astype(np.int64).tolist()


def _stats_record(a):
    """acc[..., test, field] -> {field: nested list over the leading axes and the test axis}."""
    rec = {f: _ints(a[..., i]) for i, f in enumerate(FIELDS[:4])}
    rec["sum_t"] = np.round(a[..., 4], 3).tolist()
    rec["sum_t2"] = np.round(a[..., 5], 1).tolist()
    return rec


def _sig(a, digits=7):
    a = np.asarray(a, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        mag = np.where(a != 0, np.floor(np.log10(np.abs(a))), 0.0)
    scale = 10.0 ** (digits - 1 - mag)
    return (np.round(a * scale) / scale).tolist()


def document(suite, plan, state, meta, scale):
    doc = {"format": FORMAT, "suite": suite, "complete": meta["done"] == meta["tasks"],
           "code_sha256": meta["code_sha256"], "choice_sha256": meta.get("choice_sha256"),
           "namespace": W.NAMESPACE, "nominal": R.NOMINAL, "scale": scale,
           "constants": {"origin": ORIGIN, "refit": REFIT, "refresh": REFRESH, "perturb": PERTURB,
                         "min_batches": R.MIN_BATCHES, "levels": R.LEVELS.tolist(), "qlevel": R.QLEVEL,
                         "event_level": R.EVENT_LEVEL},
           "grid": {"horizons": list(R.HORIZONS), "bars": list(R.BARS), "ts": list(R.TS_NAMES),
                    "tests": list(plan["tests"]), "pb_tests": list(plan["pb_tests"]),
                    "modes": list(plan["modes"]), "vrefs": list(R.VREFS), "prefs": list(R.PREFS),
                    "drefs": list(R.DREFS),
                    "point_scores": list(R.POINT_SCORES), "grid_scores": list(R.GRID_SCORES),
                    "targets": list(R.TARGETS), "fields": list(FIELDS), "conf9_stats": list(CONF9_STATS)},
           "axes": {"stats": ["variant", "ts", "horizon", "bars", "test"],
                    "pb": ["variant", "horizon", "bars", "pb_test"],
                    "dbar": ["sum|sumsq", "variant", "ts", "horizon", "bars"],
                    "ref_point": ["sum|sumsq", "pref", "point_score", "horizon", "bars"],
                    "ref_grid": ["sum|sumsq", "dref", "target", "grid_score", "horizon", "bars"],
                    "conf9": ["horizon", "bars", "conf9_stat"]},
           "seed_ranges": seed_ranges(suite, scale),
           "runtime": {"seconds": round(meta["seconds"], 1), "sessions": meta["sessions"],
                       "workers": meta["workers"], "tasks": meta["tasks"], "done": meta["done"]},
           "cells": {}, "conf9": {}}
    for key, kind, params in CELLS:
        acc = state["cells"].get(key)
        if not acc:
            continue
        rec = {"kind": kind, "params": params, "null": kind in W.NULL_KINDS, "sims": int(acc["sims"]),
               "garch_fallbacks": int(acc["garch_fallbacks"]),
               "variants": [list(v) for v in variants_of(kind, plan["modes"])],
               "ref_point": _sig(acc["ref_point"]), "ref_grid": _sig(acc["ref_grid"])}
        if "stats" in acc:
            rec["stats"] = _stats_record(acc["stats"])
            rec["pb"] = _stats_record(acc["pb"])
            rec["dbar"] = _sig(acc["dbar"])
        doc["cells"][key] = rec
    for key, params in CONF9_CELLS:
        acc = state["conf9"].get(key)
        if acc:
            doc["conf9"][key] = {"params": params, "sims": int(acc["sims"]), "stats": _stats_record(acc["stats"])}
    return doc


def run(suite, out, workers=2, scale=1.0, choice_path=None, restart=False, verbose=True):
    """Run a suite. `tune` and `report` need the choice file; `smoke` may be given one."""
    if suite in ("tune", "report") and not choice_path:
        choice_path = CHOICE
    choice = load_choice(choice_path) if choice_path and suite != "refs" else None
    plan = make_plan(suite, choice)
    tasks = build_tasks(suite, plan, scale)
    code = code_sha256()
    partial = WORK / f"{suite}.partial.npz"
    meta = {"suite": suite, "code_sha256": code, "tasks": len(tasks), "done": 0, "seconds": 0.0,
            "sessions": 0, "workers": workers, "scale": scale,
            "choice_sha256": file_sha256(choice_path) if choice else None}
    state = {"cells": {}, "conf9": {}}
    if partial.exists() and not restart:
        with np.load(partial) as npz:
            old = json.loads(str(npz["meta"]))
            same = all(old.get(k) == meta[k] for k in ("suite", "code_sha256", "tasks", "scale", "choice_sha256"))
            if not same:
                raise SystemExit(f"{partial} was written by other code or settings; rerun with --restart "
                                 "after keeping that file if it is evidence")
            state, meta = _unflatten(npz), {**meta, **{k: old[k] for k in ("done", "seconds", "sessions")}}
    meta["sessions"] += 1
    start, base, last = time.time(), meta["seconds"], time.time()
    todo = tasks[meta["done"]:]
    if verbose:
        print(f"{suite}: {len(tasks)} tasks, {meta['done']} done, {workers} workers", flush=True)
    pool = ProcessPoolExecutor(workers) if workers > 1 else None
    try:
        results = pool.map(run_task, todo, chunksize=1) if pool else map(run_task, todo)
        for group, key, part in results:
            if key in state[group]:
                merge(state[group][key], part)
            else:
                state[group][key] = part
            meta["done"] += 1
            meta["seconds"] = base + time.time() - start
            if time.time() - last > 45 or meta["done"] == len(tasks):
                save_partial(partial, state, meta)
                last = time.time()
                if verbose:
                    print(f"  {meta['done']}/{len(tasks)} tasks, {meta['seconds']:.0f} s", flush=True)
    finally:
        if pool:
            pool.shutdown(wait=False, cancel_futures=True)
    doc = document(suite, plan, state, meta, scale)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    tmp.write_text(json.dumps(doc, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, out)
    return doc


def declaration():
    """Seed blocks, grids, constants and selection rules, fixed before any tuning or reporting draw."""
    lanes = {key: lane for lane, (key, _, _) in enumerate(CELLS)}
    lanes.update({f"conf9/{key}": CONF9_LANE + j for j, (key, _) in enumerate(CONF9_CELLS)})
    return {
        "format": "btc-lab/risk01a-declaration/1", "namespace": W.NAMESPACE, "code_sha256": code_sha256(),
        "streams": W._STREAM,
        "seed_rule": "seed = base + spacing * lane + i, numpy.random.default_rng([128, stream, seed])",
        "blocks": {"test": list(W.SEEDS["test"]), "tune": list(W.SEEDS["tune"]), "report": [W.SEEDS["report"][0], None]},
        "block_use": {
            "test": "unit tests, development pilots, the smoke suite and the fixed table of random-walk "
                    "quantiles (stream table, seed 0); never reported",
            "tune": "suite refs (choice of the best simple reference per world) and suite tune (choice of "
                    "one test per family); nothing else",
            "report": "suite report only, run once after the protocol commit"},
        "suites": {k: {**{f: v[f] for f in ("block", "base", "spacing", "null", "alt", "conf9")},
                       "ranges": seed_ranges(k)} for k, v in SUITES.items()},
        "lanes": lanes,
        "reserved": "tuning seeds 20 000 000-49 999 999 and reporting seeds 60 000 000 and above are "
                    "unused and stay available for a later protocol",
        "grids": {"horizons": list(R.HORIZONS), "bars": list(R.BARS), "ts": list(R.TS_NAMES),
                  "null_worlds": list(W.NULL_KINDS), "null_features": list(W.NULL_FEATURES),
                  "stationary_features": list(W.STATIONARY_FEATURES),
                  "alt_cells": [[k, kind, params] for k, kind, params in ALT_CELLS],
                  "conf9_cells": [[k, params] for k, params in CONF9_CELLS],
                  "modes": list(MODES), "prefs": list(R.PREFS), "drefs": list(R.DREFS),
                  "tune_tests": list(R.TUNE_TESTS), "pb_tune_tests": list(R.PB_TUNE_TESTS),
                  "families": {k: list(v) for k, v in R.FAMILIES.items()},
                  "pb_families": {k: list(v) for k, v in R.PB_FAMILIES.items()},
                  "always": list(R.ALWAYS), "pb_always": list(R.PB_ALWAYS)},
        "constants": {"origin": ORIGIN, "refit": REFIT, "refresh": REFRESH, "perturb": PERTURB,
                      "chunk": CHUNK, "min_batches": R.MIN_BATCHES, "nominal": R.NOMINAL,
                      "world_defaults": W.DEFAULTS, "world_kinds": W.KINDS, "burn": W.BURN},
        "selection_rules": {
            "best_reference": "per world cell, target/score and horizon: the reference with the lowest mean "
                              "score over the paths of suite refs at 2 500 prospective bars; point scores "
                              "choose among prefs, distribution scores among drefs; ties go to the first listed",
            "tests": "per family, on suite tune: an entry is one null cell (world x feature x mode) at one "
                     "(target/score, horizon, bars). It passes when the member is computed in at least 90% of "
                     "the paths and the cell rule holds (sym_best: both one-sided rates with a Wilson upper "
                     "bound <= 0.075 and |mean t| <= 0.1; nest_best: the upper rate only); a refused entry does "
                     "not pass. The member with the largest share of passing entries is chosen; members within "
                     "0.02 of the largest share are tied and the first listed (the most powerful by "
                     "construction) wins. Tests outside a family are always reported.",
        },
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--suite", choices=sorted(SUITES))
    ap.add_argument("--out")
    ap.add_argument("--declare", metavar="PATH")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--scale", type=float, default=1.0, help="fraction of the declared simulations (development only)")
    ap.add_argument("--choice", help=f"choice file (default for tune and report: {CHOICE})")
    ap.add_argument("--restart", action="store_true", help="ignore a partial state instead of resuming")
    a = ap.parse_args(argv)
    if a.declare:
        Path(a.declare).parent.mkdir(parents=True, exist_ok=True)
        Path(a.declare).write_text(json.dumps(declaration(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"declaration written to {a.declare}")
        return 0
    if not a.suite or not a.out:
        ap.error("--suite and --out are required")
    if a.suite in ("tune", "report") and a.scale != 1.0:
        ap.error("tuning and reporting suites run at their declared size")
    doc = run(a.suite, a.out, a.workers, a.scale, a.choice, a.restart)
    r = doc["runtime"]
    print(f"{a.suite}: {r['done']}/{r['tasks']} tasks in {r['seconds']:.0f} s over {r['sessions']} session(s) -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
