"""Cross-check harness: VAL-01's failure worlds and BENCH-01's trap and control cells, run on fresh
seeds of namespace 126 against any system of `adapters`.

A cell is one world configuration with the rules, families and reserve checks judged on it. The
VAL-01 cells are read from `validation/val01/cells.py` (imported, not copied) and reduced to the
targets that carry one of the 237 failure records; the BENCH-01 cells are the trap, control and
boundary cells of `lab.tournament.dev_cells`. Worlds come from the original generators with the
namespace switched to 126 for the duration of the call.

Simulations run in chunks. A chunk returns counts only, and the counts of finished chunks are kept
in an ignored work directory, so an interrupted run resumes where it stopped.
"""
import contextlib
import json
import multiprocessing
import re
import sys
import time
import types
from pathlib import Path

import numpy as np

from . import BASE_SHA, HERE, NAMESPACE, ROOT, TASK, VAL01
from . import adapters as A
from . import decide as D

import cells as C1  # noqa: E402  (validation/val01)
import harness as H1  # noqa: E402
import worlds as W1  # noqa: E402
from lab import engine as G  # noqa: E402
from lab import markets as M  # noqa: E402
from lab import tournament as T  # noqa: E402
from lab.markets import b1_reference as B1  # noqa: E402
from lab.markets import families as F  # noqa: E402
from lab.spec import maturity_rows  # noqa: E402

CHUNK = 50                   # simulations per task
FULL_FIRST = 40              # simulations per cell in which a fast system computes every statistic
CELL_BLOCK = 10_000          # seeds reserved for one cell
SEED0 = {"dev": 100_000, "report": 50_000_000}
WORK = ROOT / "data" / TASK / "work"
SIDE = {"+": 1, "-": -1, "any": 0}
B1_ONLY = ("posthoc", "pipeline", "plugin")      # VAL-01 measurements outside the inference layer
ONE_SIDED_ALPHA = A.POLICY["reserve"]["one_sided_alpha"]
CODE = ("__init__.py", "adapters.py", "decide.py", "xcheck.py")      # everything a cross-check number depends on


def code_sha256(names=CODE, here=HERE):
    return A.file_sha256([here / n for n in names])


@contextlib.contextmanager
def namespace(module, value=NAMESPACE):
    """Draw from another task's generator in this task's namespace; the module is left as found."""
    old = module.NAMESPACE
    module.NAMESPACE = value
    try:
        yield
    finally:
        module.NAMESPACE = old


@contextlib.contextmanager
def b1_shim():
    """Point VAL-01's own `Lab` at the frozen B1 reference, as its harness foresees."""
    shim = types.SimpleNamespace(compute=G.compute, causality_violation=G.causality_violation,
                                 trial_statistics=B1.trial_statistics, family_matrix=B1.family_matrix,
                                 differential=B1.differential)
    old = H1.G, C1.G
    H1.G = C1.G = shim
    try:
        yield
    finally:
        H1.G, C1.G = old


# -- cells --------------------------------------------------------------------------------------------
_REG = {}


def failures():
    return json.loads((VAL01 / "failure_worlds.json").read_text(encoding="utf-8"))["failures"]


def registry():
    """{cell id: cell}. The order is fixed (VAL-01 cells by id, then BENCH-01 cells as declared): the
    position of a cell gives its seed block."""
    if _REG:
        return _REG
    if not C1.REG:
        C1.report()
    by = {}
    for r in failures():
        by.setdefault(r["id"].split("/")[0], []).append(r)
    for cid in sorted(by):
        c, recs = C1.REG[cid], by[cid]
        want = {kind: {r["target"] for r in recs if (r["statistic"] in table)}
                for kind, table in (("single", D.SINGLE), ("family", D.FAMILY))}
        events = {r["target"] for r in recs if r["statistic"] == "event"}
        _REG[cid] = {
            "id": cid, "source": "val01", "class": recs[0]["class"], "kind": c["world"], "rows": c["rows"],
            "params": c["params"], "sims": c["sims"], "records": recs, "val01": c,
            "single": {k: c["single"][k] for k in sorted(want["single"])},
            "family": {k: c["family"][k] for k in sorted(want["family"])},
            "reserve": [x for x in c.get("reserve", ()) if f"{x[0]}:replicated" in events]
            if c["custom"] == "reserve" else [],
            "explore_end": c.get("explore_end"), "custom": c["custom"] if c["custom"] in B1_ONLY else None}
    for c in T.dev_cells():
        if c["group"] not in ("trap", "control", "boundary"):
            continue
        w, specs = c["world"], F.family(c["family"])
        single = c["mode"] == "single"
        _REG["bench:" + c["id"]] = {
            "id": "bench:" + c["id"], "source": "bench01", "class": "bench_" + c["group"], "kind": w["kind"],
            "rows": w["n"], "params": w["params"], "sims": c["sims"], "records": None, "val01": None,
            "single": {n["title"]: n for n in specs} if single else {},
            "family": {} if single else {c["family"]: specs},
            "reserve": [], "explore_end": None, "custom": None, "expect": c["expect"]}
    for index, c in enumerate(_REG.values()):
        c["index"] = index
    return _REG


def seed0(cell, stage="report"):
    """First seed of a cell. A cell of another module (the attacks) declares its own blocks."""
    if "seed0" in cell:
        return cell["seed0"][stage]
    return SEED0[stage] + CELL_BLOCK * cell["index"]


def make_world(cell, seed):
    if "make" in cell:
        return cell["make"](seed)
    if cell["source"] == "val01":
        with namespace(W1):
            return W1.make(cell["kind"], seed, cell["rows"], **cell["params"])
    with namespace(M):
        return M.make(cell["kind"], seed, cell["rows"], **cell["params"])


def targets(cell):
    """Every (target, statistic, nominal, VAL-01 record or None) of a cell."""
    if cell["records"] is not None:
        return [(r["target"], r["statistic"], r["measured"]["nominal"], r) for r in cell["records"]]
    out = [(k, s, D.SINGLE[s][2], None) for k in cell["single"] for s in D.SINGLE]
    out += [(k, s, D.FAMILY[s][1], None) for k in cell["family"] for s in D.FAMILY]
    return out + [(k, "event", nominal, None) for k, nominal in cell.get("events", ())]


# -- counting -----------------------------------------------------------------------------------------
def inc(d, key, by=1):
    d[key] = d.get(key, 0) + by


def merge(a, b):
    """Add the counts of b into a (nested dicts of numbers)."""
    for k, v in b.items():
        if isinstance(v, dict):
            merge(a.setdefault(k, {}), v)
        else:
            a[k] = a.get(k, 0) + v
    return a


_NUM = re.compile(r"(?<![A-Za-z_|\d.])[-+]?\d+(?:\.\d+)?(?![A-Za-z_\d])")


def norm(reason):
    """A reason without its free-standing numbers, so that equal reasons count together (cell names
    such as `h28|bars2000|tau16` are kept)."""
    return "none given" if reason is None else _NUM.sub("#", str(reason))[:160]


def guarded(fn, *args):
    """A crash is a result, not a missing value (VAL-01's convention)."""
    try:
        return fn(*args)
    except Exception as e:                                  # noqa: BLE001
        return {"error": type(e).__name__}


def add_single(a, r, alpha=0.05):
    inc(a, "seen")
    if r is None:
        return inc(a, "unusable")
    if "error" in r:
        return inc(a.setdefault("errors", {}), r["error"])
    cls = r["cls"] or "-"
    inc(a.setdefault("classes", {}), cls)
    g = a.setdefault("g", {}).setdefault(cls, {})
    inc(g, "seen")
    if r["bars"] is not None:
        inc(g.setdefault("bars", {}), str(int(r["bars"])))
    if r["cell"]:
        inc(a.setdefault("cells", {}), r["cell"])
    if r["disagree"]:
        inc(a, "lookup_disagreements")
    if r["eligible"]:
        inc(a, "eligible_static")
    if any(r["validated"]) and r["computed"]:
        b = a.setdefault("by_cell", {}).setdefault(r["cell"] or "-", {})
        for use, n_key, keys in ((0, "n1", ("up", "lo")), (1, "n2", ("two",))):
            if r["validated"][use]:
                inc(b, n_key)
                for k in keys:
                    inc(b, k, int({"up": r["p_upper"], "lo": r["p_lower"], "two": r["p_two"]}[k] <= alpha))
    if not all(r["validated"]):
        inc(a.setdefault("reasons", {}), norm(r["reason"]))
    if not r["computed"]:
        inc(a, "skipped")
        return inc(g.setdefault("dropped", {}), "statistic not computed: " + norm(r["reason"]))
    hit = {"up": r["p_upper"] <= alpha, "lo": r["p_lower"] <= alpha, "two": r["p_two"] <= alpha}
    tiers = (("c", "computed", True), ("e", "eligible", r["eligible"]))
    for tag, name, ok in tiers:
        if ok:
            inc(a, name)
            for k, v in hit.items():
                inc(a, f"{tag}_{k}", int(v))
    if r["validated"][0]:
        inc(a, "adm1")
        inc(a, "a_up", int(hit["up"]))
        inc(a, "a_lo", int(hit["lo"]))
    if r["validated"][1]:
        inc(a, "adm2")
        inc(a, "a_two", int(hit["two"]))
    if r["eligible"]:
        inc(g, "eligible")
        inc(g, "upper", int(hit["up"]))
        inc(g, "lower", int(hit["lo"]))
        inc(g, "two_sided", int(hit["two"]))
        inc(g, "sum_t", r["t"])
        inc(g, "sum_t2", r["t"] * r["t"])
        if r["tau"] is not None:
            inc(g, "sum_tau", float(r["tau"]))
            inc(g, "n_tau")
    else:
        inc(g.setdefault("dropped", {}), norm(r["reason"]))


def add_family(a, r):
    inc(a, "seen")
    if r is None:
        return inc(a, "unusable")
    if "error" in r:
        return inc(a.setdefault("errors", {}), r["error"])
    merge(a.setdefault("reasons", {}), {norm(k): v for k, v in r["reasons"].items()})
    if not r["computed"]:
        return inc(a, "skipped")
    p, el, va = r["p"], r["eligible"], r["validated"]
    promoted = (p <= A.ALPHA) & ~r["blocked"]
    inc(a, "members", len(p))
    inc(a, "members_eligible", int(el.sum()))
    inc(a, "members_validated", int(va.sum()))
    for cls, ok in zip(r["classes"], el):
        if ok:
            inc(a.setdefault("class_mix", {}), cls or "-")
    for tag, name, mask, ok in (("c", "computed", el, True), ("e", "eligible", el, bool(el.any())),
                                ("a", "admitted", va, bool(va.any()))):
        if ok:
            inc(a, name)
            inc(a, tag + "05", int(bool((p[mask] <= 0.05).any())))
            inc(a, tag + "10", int(bool((p[mask] <= 0.10).any())))
            inc(a, tag + "pro", int(bool((promoted & mask).any())))
    if va.any():
        inc(a, "admitted_members", int(va.sum()))


def reserve(system, sim, n, explore_end, direction, full):
    """Engine.reserve_check on the rows after the exploration zone: (precondition met, answer)."""
    series = dict(sim.series(n))
    series["valid"] = series["valid"] & (np.arange(len(sim.ds.t)) >= explore_end + maturity_rows(n))
    rows = int(series["valid"].sum())
    windows = rows * n["data"]["step"] // n["target"]["horizon"]
    if windows < A.POLICY["reserve"]["min_nonoverlapping_windows"] \
            or float(series["p"][series["valid"]].std()) == 0.0:
        return None                                         # the engine answers "inconclusive"
    r = system.one_sided(sim, n, series, full)
    r["hit"] = (r["p_upper"] if direction > 0 else r["p_lower"]) <= ONE_SIDED_ALPHA
    return r


def add_reserve(a, r):
    inc(a, "seen")
    if r is not None and "error" in r:
        return inc(a.setdefault("errors", {}), r["error"])
    if r is None:                                           # judged, and not replicated
        inc(a, "computed")
        return inc(a, "c", 0)
    if not r["computed"]:
        inc(a, "skipped")
        return inc(a.setdefault("reasons", {}), norm(r["reason"]))
    for tag, name, ok in (("c", "computed", True), ("e", "eligible", r["eligible"]),
                          ("a", "admitted", r["validated"][0])):
        if ok:
            inc(a, name)
            inc(a, tag, int(r["hit"]))
    if not r["validated"][0]:
        inc(a.setdefault("reasons", {}), norm(r["reason"]))
    inc(a.setdefault("classes", {}), r["cls"] or "-")


# -- running ------------------------------------------------------------------------------------------
_SYSTEMS = {}


def system(name, matrix=None, lookup=None):
    key = (name, str(matrix), str(lookup))
    if key not in _SYSTEMS:
        _SYSTEMS[key] = A.load(name, matrix, lookup)
    return _SYSTEMS[key]


def run_chunk(task):
    """Counts of `count` worlds of one cell for the named systems: (cell, start, {system: counts})."""
    cid, wanted, first_seed, start, count = task
    c = registry()[cid]
    systems = [system(*w) for w in wanted]
    agg = {s.name: {} for s in systems}
    sides = {k: [SIDE[n["hypothesis"]["expected_sign"]] for n in specs] for k, specs in c["family"].items()}
    for i in range(start, start + count):
        ds, truth = make_world(c, first_seed + i)
        sim, full = A.Sim(ds), i < c.get("full_first", FULL_FIRST)
        for s in systems:
            a = agg[s.name]
            for key, n in c["single"].items():
                add_single(a.setdefault("s:" + key, {}), guarded(s.single, sim, n, full))
            for key, specs in c["family"].items():
                add_family(a.setdefault("f:" + key, {}), guarded(s.family, sim, specs, sides[key], A.FLIPS, 0, full))
            for key, n, direction in c["reserve"]:
                add_reserve(a.setdefault(f"e:{key}:replicated", {}),
                            guarded(reserve, s, sim, n, c["explore_end"], direction, full))
            if "hook" in c:                                 # a measurement of the cell's own (events of a cell)
                c["hook"](c, sim, s, a, full, truth)
            if c["custom"] and s.name == "b1":
                with b1_shim():
                    got = guarded(C1.CUSTOM[c["custom"]], c["val01"], ds, truth, first_seed + i)
                for k, v in got.items():
                    e = a.setdefault("e:" + k[2:] if k.startswith("e:") else "x:" + k, {})
                    inc(e, "seen")
                    if k == "error":
                        inc(e.setdefault("errors", {}), v)
                    elif v is not None:
                        inc(e, "computed")
                        inc(e, "c", int(bool(v)))
    return cid, start, agg


def _partial(tag, cid):
    return WORK / tag / (re.sub(r"[^A-Za-z0-9_.-]", "_", cid) + ".json")


def run(cell_ids, wanted, workers=2, stage="report", sims=None, tag=None, log=None, meta=None):
    """Run cells for systems `wanted` = [(name, matrix, lookup)]. Returns {cell: {"n", "seed0",
    "seconds", "meta", "systems": {name: counts}}}. Finished chunks are read back from the work
    directory when the code, the seeds and the identity of the system are unchanged; `meta` (the
    commit a cell was first run at) is kept from the first run."""
    reg, sha = registry(), code_sha256()
    log = log or (lambda m: print(m, file=sys.stderr, flush=True))
    tag = tag or f"xcheck-{stage}"
    ident = {system(*w).name: json.dumps(system(*w).describe(), sort_keys=True, default=str) for w in wanted}
    state, tasks = {}, []
    for cid in cell_ids:
        c = reg[cid]
        n = int(sims or c["sims"])
        key = {"code_sha256": c.get("code_sha256", sha), "stage": stage, "seed0": seed0(c, stage), "n": n,
               "chunk": CHUNK, "full_first": c.get("full_first", FULL_FIRST)}
        st = {"key": key, "n": n, "ident": {}, "chunks": {}, "seconds": 0.0, "meta": {}}
        path = _partial(tag, cid)
        if path.is_file():
            old = json.loads(path.read_text(encoding="utf-8"))
            if old.get("key") == key:
                st["seconds"] = old.get("seconds", 0.0)
                for name, text in old.get("ident", {}).items():
                    if ident.get(name, text) == text:        # another system's chunks are kept as they are
                        st["ident"][name] = text
                        st["meta"][name] = old.get("meta", {}).get(name, {})
                for start, by in old.get("chunks", {}).items():
                    keep = {name: agg for name, agg in by.items() if name in st["ident"]}
                    if keep:
                        st["chunks"][start] = keep
        st["ident"].update(ident)
        for name in ident:                                   # the commit at which a system first met this cell
            st["meta"].setdefault(name, meta or {})
        state[cid] = st
        for start in range(0, n, CHUNK):
            done = st["chunks"].get(str(start), {})
            missing = [w for w in wanted if system(*w).name not in done]
            if missing:
                tasks.append((cid, missing, key["seed0"], start, min(CHUNK, n - start)))
    reused = sum(len(st["chunks"]) for st in state.values())
    log(f"{len(tasks)} chunks to run, {reused} chunks found in {WORK / tag}")
    if tasks:
        t0, last, left = time.time(), time.time(), {}
        for t in tasks:
            left[t[0]] = left.get(t[0], 0) + 1
        with multiprocessing.get_context("fork").Pool(workers) as pool:
            for k, (cid, start, agg) in enumerate(pool.imap_unordered(run_chunk, tasks), 1):
                st = state[cid]
                st["chunks"].setdefault(str(start), {}).update(agg)
                now = time.time()
                st["seconds"] = round(st["seconds"] + (now - last), 1)     # wall time between results
                last = now
                left[cid] -= 1
                path = _partial(tag, cid)
                path.parent.mkdir(parents=True, exist_ok=True)
                tmp = path.with_suffix(".json.part")
                tmp.write_text(json.dumps(st, default=float), encoding="utf-8")
                tmp.replace(path)
                if not left[cid] or k == len(tasks):
                    log(f"{cid}: done ({k}/{len(tasks)} chunks, {now - t0:.0f} s)")
    out = {}
    for cid in cell_ids:
        st, total = state[cid], {}
        for start in range(0, st["n"], CHUNK):
            for name, agg in st["chunks"][str(start)].items():
                merge(total.setdefault(name, {}), agg)
        out[cid] = {"n": st["n"], "seed0": st["key"]["seed0"], "seconds": st["seconds"], "meta": st["meta"],
                    "systems": {system(*w).name: total[system(*w).name] for w in wanted}}
    return out


# -- records ------------------------------------------------------------------------------------------
def tier_counts(a, statistic):
    """{tier: (events, simulations)} of one target for one statistic."""
    if statistic in D.SINGLE:
        f, use, _ = D.SINGLE[statistic]
        adm = "adm1" if use == "one_sided" else "adm2"
        return {"computed": (a.get("c_" + f, 0), a.get("computed", 0)),
                "eligible": (a.get("e_" + f, 0), a.get("eligible", 0)),
                "admitted": (a.get("a_" + f, 0), a.get(adm, 0))}
    f = D.FAMILY[statistic][0] if statistic in D.FAMILY else ""
    return {"computed": (a.get("c" + f, 0), a.get("computed", 0)),
            "eligible": (a.get("e" + f, 0), a.get("eligible", 0)),
            "admitted": (a.get("a" + f, 0), a.get("admitted", 0))}


def top(d, k=3):
    return dict(sorted((d or {}).items(), key=lambda kv: (-kv[1], kv[0]))[:k])


def records(results, wanted, stage="report", command="--cross-check"):
    """One record per (target, statistic, system): tiers, the status of the committed rule, admission
    detail, the seeds and the command that reproduces the cell."""
    reg, out = registry(), []
    n_ref = sum(1 for c in reg.values() if c["records"] for _ in c["records"])
    z_ref = float(D.stats.norm.ppf(1.0 - 0.05 / (2.0 * n_ref)))
    for cid, res in results.items():
        c = reg[cid]
        for target, statistic, nominal, val01 in targets(c):
            prefix = "s:" if statistic in D.SINGLE else "f:" if statistic in D.FAMILY else "e:"
            for w in wanted:
                s = system(*w)
                a = res["systems"][s.name].get(prefix + target, {})
                counts = tier_counts(a, statistic)
                if s.admission == "none":                    # the reference admits whatever it judges
                    counts["eligible"] = counts["admitted"] = counts["computed"]
                tiers = {t: D.rate(k, n, nominal) for t, (k, n) in counts.items()}
                k, n = counts["admitted"]
                rec = {"id": f"{cid}/{target}/{statistic}", "source": c["source"], "class": c["class"],
                       "cell": cid, "target": target, "statistic": statistic, "system": s.name,
                       "status": D.status(c["class"], s.admission, k, n, nominal),
                       "nominal": nominal, "bound": D.THRESHOLD * nominal, "tiers": tiers,
                       "simulations": {"seen": a.get("seen", 0), "unusable": a.get("unusable", 0),
                                       "statistic_skipped": a.get("skipped", 0), "errors": a.get("errors", {})},
                       "admission": {"mode": s.admission, "classes": a.get("classes") or a.get("class_mix") or {},
                                     "cells": top(a.get("cells"), 4), "reasons": top(a.get("reasons")),
                                     "lookup_disagreements": a.get("lookup_disagreements", 0)},
                       "rows": c["rows"], "seeds": [res["seed0"], res["seed0"] + res["n"] - 1],
                       "reproduce": f"python validation/val01b/run.py {command} --system {w[0]} --cells {cid}"
                                    + (f" --matrix {w[1]}" if w[1] else "") + ("" if stage == "report" else " --dev")}
                if a.get("by_cell"):
                    rec["admission"]["admitted_by_cell"] = a["by_cell"]
                if a.get("seen") and a.get("unusable") == a["seen"]:
                    rec["admission"]["reasons"] = {"engine: insufficient_data, no statistic is recorded": a["seen"]}
                if c["class"] in D.NOT_APPLICABLE:
                    rec["open"] = D.NOT_APPLICABLE[c["class"]]
                if statistic in D.FAMILY and a.get("computed"):
                    rec["admission"]["members_per_family"] = {
                        k2: round(a.get(k2, 0) / a["computed"], 2)
                        for k2 in ("members", "members_eligible", "members_validated")}
                if s.admission == "eligibility":
                    rec["admission"]["note"] = ("no validated admission exists for this system; the eligible "
                                                "tier is its runtime eligibility")
                if s.admission == "none" and val01 is not None:
                    m, (k1, n1) = val01["measured"], counts["computed"]
                    z = D.two_proportions(k1, n1, m["k"], m["n"])
                    rec["reference"] = {"val01": {"k": m["k"], "n": m["n"], "rate": m["rate"], "ci95": m["ci95"]},
                                        "z": round(z, 2), "z_limit": round(z_ref, 2),
                                        "within_monte_carlo_error": bool(abs(z) <= z_ref),
                                        "reappears": tiers["computed"]["verdict"] == "FAIL"}
                if c["source"] == "bench01":
                    rec["expect_b1"] = c.get("expect")
                out.append(rec)
    return out


def summary(recs):
    by = {}
    for r in recs:
        s = by.setdefault(r["system"], {"status": {}, "by_class": {}, "eligible_path_fails": 0})
        inc(s["status"], r["status"])
        inc(s["by_class"].setdefault(r["class"], {}), r["status"])
        if r["admission"]["mode"] != "none" and r["tiers"]["eligible"].get("verdict") == "FAIL":
            s["eligible_path_fails"] += 1
        if "reference" in r:
            ref = s.setdefault("reference", {"records": 0, "reappears": 0, "within_monte_carlo_error": 0})
            ref["records"] += 1
            ref["reappears"] += int(r["reference"]["reappears"])
            ref["within_monte_carlo_error"] += int(r["reference"]["within_monte_carlo_error"])
    return by


def measurements(results, name, method_id, protocol_commit, seed_block):
    """ICD-G document of the null measurements of one system (COMMON.md section 5)."""
    reg, single, family = registry(), [], []
    for cid, res in results.items():
        c, agg = reg[cid], res["systems"].get(name, {})
        for key, n in c["single"].items():
            for cls, g in sorted(agg.get("s:" + key, {}).get("g", {}).items()):
                bars = max(g.get("bars", {"0": 0}).items(), key=lambda kv: kv[1])[0]
                single.append({"world": cid, "true_null": True, "rule": key, "class_true": true_class(c, n),
                               "class_assigned": cls, "horizon": n["target"]["horizon"], "bars": int(bars),
                               "tau": round(g["sum_tau"] / g["n_tau"], 3) if g.get("n_tau") else None,
                               "seen": g.get("seen", 0), "eligible": g.get("eligible", 0),
                               "dropped": g.get("dropped", {}), "upper": g.get("upper", 0),
                               "lower": g.get("lower", 0), "two_sided": g.get("two_sided", 0),
                               "sum_t": g.get("sum_t", 0.0), "sum_t2": g.get("sum_t2", 0.0)})
        for key, specs in c["family"].items():
            a = agg.get("f:" + key, {})
            family.append({"world": cid, "true_null": True, "family": key, "size": len(specs),
                           "horizon": max(n["target"]["horizon"] for n in specs), "bars": c["rows"],
                           "seen": a.get("seen", 0), "eligible": a.get("eligible", 0),
                           "any_false_05": a.get("e05", 0), "any_false_10": a.get("e10", 0),
                           "any_true_05": 0, "any_true_10": 0,
                           "admitted_members": a.get("members_eligible", 0), "class_mix": a.get("class_mix", {})})
    return {"schema": "btc-lab/measurement/1", "method": method_id, "code_sha256": code_sha256(),
            "protocol_commit": protocol_commit, "namespace": NAMESPACE, "seed_block": list(seed_block),
            "nominal": 0.05, "single": single, "family": family}


def true_class(cell, n):
    """Class of a rule by construction of its world, where the world says it; None where unknown."""
    truth = cell.get("truth_class")
    src = sorted({f["source"] for f in n["features"]})
    if truth:
        got = {truth.get(s) for s in src}
        return got.pop() if len(got) == 1 else ("responsive" if "price_path" in got or "responsive" in got else None)
    if all(s == "close" for s in src):
        return "price_path"
    if cell["source"] == "val01":
        fb = cell["params"].get("feedback") or (0.0,) * 6
        if any(s.startswith("f") and s[1:].isdigit() and fb[int(s[1:])] for s in src) or "close" in src:
            return "responsive"
        if cell["params"].get("vol_link") and "f5" in src:
            return None
    return "exogenous"
