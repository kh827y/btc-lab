"""Admissibility matrix and criteria assessment of a STAT-02 reporting run. Reads results only.

    python -m lab.stat02_matrix docs/lab/results/stat02/report.json \
        --out docs/lab/results/stat02/admissibility.json --assess docs/lab/results/stat02/assessment.json

The matrix is what `lab.stat02.admission` looks a trial up in. A cell is named by what the engine
can observe (class of the rule, horizon, bars of the series, memory of the weights) and never by
the world that produced the data: its status is the worst over every simulated world and rule
that falls into it. A cell is `validated` only if every one of those measurements has at least
2 000 eligible simulations and meets the criterion, and enough different worlds contributed.
Everything else (failed, incomplete, absent) is not admitted.

Two uses are judged separately:

one_sided   criterion (b) of STAT-01: the upper end of the two-sided 95% Wilson interval of each
            one-sided 5% rejection rate at most 7.5%, and an absolute mean null t of at most 0.1.
two_sided   the upper end of the Wilson interval of the two-sided 5% rejection rate at most 7.5%.
            This is a criterion of STAT-02 for two-sided use only; it does not replace (b).

The matrix is built from the reporting run it is published with. A cell can pass by luck, so a
validated cell is a claim to be confirmed on seeds this task never saw (the coordinator's).
"""
import argparse
import json
import sys
from pathlib import Path

from . import evaluate as E
from . import stat02 as S

FORMAT = "btc-lab/stat02-admissibility/1"
MIN_SIMS = 2000
BOUND = 0.075
MEAN_T = 0.1
MIN_WORLDS = {"exogenous": 4, "responsive": 4, "price_path": 3}
SINGLE = ("map", "map_weak", "map_market")
FLIP = ("flip", "flip_endo", "flip_lab", "flip_market")
RANK = {"validated": 0, "incomplete": 1, "failed": 2}


# Classes of `map_market` on columns the market generator computes from the price path
# (lab.markets.process.PRICE_DRIVEN). When the expected return follows a regime, BENCH-01 marks
# them `entangled`: a rule on them is true there, not a null.
ENTANGLED = ("lev", "val", "rvol", "close")


def true_null(world, cell):
    """Whether a simulated cell is a null. The run file marks every `map_market` rule a null;
    in the market world with regime drift the entangled columns are not (found while the
    reporting run was in progress, recorded as a deviation in the handoff)."""
    if world.startswith("market_regime") and cell["class"] in ENTANGLED:
        return False
    return bool(cell["true_null"])


def upper(k, n):
    return E.wilson(int(k), int(n))[1] if n else 1.0


def judge(n, up, lo, two, sum_t, min_sims=MIN_SIMS):
    """(one_sided, two_sided) status of one measurement with n eligible simulations."""
    if n < min_sims:
        return "incomplete", "incomplete"
    one = upper(up, n) <= BOUND and upper(lo, n) <= BOUND and abs(sum_t / n) <= MEAN_T
    return ("validated" if one else "failed"), ("validated" if upper(two, n) <= BOUND else "failed")


def measurements(report, min_sims=MIN_SIMS):
    """Every (world, rule, horizon, rows, class) of the candidate with eligible simulations:
    the matrix cell it falls into and how it did."""
    out = []
    for name in SINGLE:
        for key, c in report["sections"].get(name, {}).get("cells", {}).items():
            world, rule, h, rows = key.split("|")
            if not true_null(world, c):
                continue
            for cls, v in c.get("by_class", {}).items():
                n = v[1]
                if n <= 0 or cls == "price_path":      # a price-path rule is judged by the recursive test below
                    continue
                one, two = judge(n, v[3], v[4], v[5], v[2], min_sims)
                out.append({"cell": S.cell_key(cls, int(h[1:]), v[7] / n, v[6] / n), "world": world, "rule": rule,
                            "horizon": int(h[1:]), "rows": int(rows[4:]), "class": cls, "method": "block_test",
                            "seen": v[0], "eligible": n, "upper": v[3] / n, "lower": v[4] / n,
                            "two_sided_rate": v[5] / n, "mean_t": v[2] / n, "one_sided": one, "two_sided": two})
    for name in FLIP:
        for key, c in report["sections"].get(name, {}).get("cells", {}).items():
            v = c["methods"].get("flip")
            if not v or not c["true_null"] or v[1] <= 0:
                continue
            world, rule, h, rows = key.split("|")
            n = v[1]
            one, two = judge(n, v[4], v[5], v[6], v[2], min_sims)
            out.append({"cell": S.cell_key("price_path", int(h[1:]), v[7] / n), "world": world, "rule": rule,
                        "horizon": int(h[1:]), "rows": int(rows[4:]), "class": "price_path",
                        "method": "recursive_flip", "seen": v[0], "eligible": n, "upper": v[4] / n,
                        "lower": v[5] / n, "two_sided_rate": v[6] / n, "mean_t": v[2] / n, "one_sided": one,
                        "two_sided": two})
    return out


def pooled(report, min_sims=MIN_SIMS):
    """Measurements pooled per (cell, world): one judgement for all rules of a world in a cell.

    NOT the rule the reporting protocol declared, and not what `admissibility.json` holds. The
    declared rule judges every (world, rule, horizon, rows, class) on its own, so a handful of
    simulations in which the screen gave a rule the other class is an `incomplete` measurement
    and blocks its cell. Pooling removes that artefact at a price: the rules of one world share
    its returns, so the pooled count overstates the number of independent simulations and the
    interval is too narrow. Offered for the coordinator's run on fresh seeds, to be declared
    there before it is used.
    """
    sums = {}
    for m in measurements(report, 0):
        if m["cell"] is None:
            continue
        a = sums.setdefault((m["cell"], m["world"]), dict(m, rule="pooled", eligible=0, seen=0, _u=0.0, _l=0.0,
                                                           _t=0.0, _m=0.0))
        n = m["eligible"]
        a["eligible"] += n
        a["seen"] += m["seen"]
        a["_u"] += m["upper"] * n
        a["_l"] += m["lower"] * n
        a["_t"] += m["two_sided_rate"] * n
        a["_m"] += m["mean_t"] * n
    out = []
    for a in sums.values():
        n = a["eligible"]
        one, two = judge(n, round(a["_u"]), round(a["_l"]), round(a["_t"]), a["_m"], min_sims)
        out.append({**{k: v for k, v in a.items() if not k.startswith("_")}, "upper": a["_u"] / n,
                    "lower": a["_l"] / n, "two_sided_rate": a["_t"] / n, "mean_t": a["_m"] / n,
                    "one_sided": one, "two_sided": two})
    return out


def build(report, min_sims=MIN_SIMS, measured=None):
    """The matrix: cell -> status per use, with the worst numbers behind it."""
    cells = {}
    for m in (measurements(report, min_sims) if measured is None else measured):
        if m["cell"] is None:
            continue
        c = cells.setdefault(m["cell"], {"class": m["class"], "method": m["method"], "worlds": set(),
                                         "measurements": 0, "eligible_min": None, "worst_tail": 0.0,
                                         "max_abs_mean_t": 0.0, "worst_two_sided": 0.0,
                                         "one_sided": "validated", "two_sided": "validated"})
        c["worlds"].add(m["world"])
        c["measurements"] += 1
        c["eligible_min"] = m["eligible"] if c["eligible_min"] is None else min(c["eligible_min"], m["eligible"])
        c["worst_tail"] = max(c["worst_tail"], m["upper"], m["lower"])
        c["max_abs_mean_t"] = max(c["max_abs_mean_t"], abs(m["mean_t"]))
        c["worst_two_sided"] = max(c["worst_two_sided"], m["two_sided_rate"])
        for use in S.USES:
            if RANK[m[use]] > RANK[c[use]]:
                c[use] = m[use]
    for c in cells.values():
        c["worlds"] = sorted(c["worlds"])
        if len(c["worlds"]) < MIN_WORLDS[c["class"]]:
            for use in S.USES:
                if c[use] == "validated":
                    c[use] = "incomplete"            # too few different worlds to stand for a hidden one
        for k in ("worst_tail", "max_abs_mean_t", "worst_two_sided"):
            c[k] = round(c[k], 5)
    return {"format": FORMAT, "criterion": {"min_sims": min_sims, "bound": BOUND, "mean_t": MEAN_T,
                                            "min_worlds": MIN_WORLDS, "uses": list(S.USES)},
            "grid": {"horizon": list(S.H_GRID), "bars": list(S.BARS_GRID), "tau": list(S.TAU_GRID)},
            "source": {"suite": report["suite"], "code_sha256": report["code_sha256"],
                       "seed_range": report["seed_range"], "scale": report["scale"]},
            "cells": dict(sorted(cells.items()))}


# -- assessment of the acceptance criteria ------------------------------------------------------------
def _counts(statuses):
    return {s: sum(x == s for x in statuses) for s in ("validated", "failed", "incomplete")}


def _method_cells(report, method, min_sims):
    """Criterion (b) per simulated cell for a method that carries its own admission (b1, i1, s2)."""
    out = []
    for name in SINGLE:
        for key, c in report["sections"].get(name, {}).get("cells", {}).items():
            v = c["methods"].get(method)
            if not v or not true_null(key.split("|")[0], c):
                continue
            if v[1] <= 0:
                out.append((key, c["class"], "not_eligible"))
            else:
                out.append((key, c["class"], judge(v[1], v[4], v[5], v[6], v[2], min_sims)[0]))
    return out


def family_pass(v):
    n = v["sims"]
    return bool(upper(v["false05"], n) <= 0.075 and upper(v["false10"], n) <= 0.15)


def assess(report, min_sims=MIN_SIMS):
    """Numbers behind every acceptance criterion, per method. Nothing is rounded into a verdict here
    that the tables do not show."""
    out = {"min_sims": min_sims}
    ms = measurements(report, min_sims)
    by = {}
    for m in ms:
        a = by.setdefault(m["class"], {"one_sided": [], "two_sided": [], "worst_tail": 0.0, "max_abs_mean_t": 0.0})
        a["one_sided"].append(m["one_sided"])
        a["two_sided"].append(m["two_sided"])
        if m["eligible"] >= min_sims:
            a["worst_tail"] = max(a["worst_tail"], m["upper"], m["lower"])
            a["max_abs_mean_t"] = max(a["max_abs_mean_t"], abs(m["mean_t"]))
    out["candidate_by_class"] = {k: {"one_sided": _counts(v["one_sided"]), "two_sided": _counts(v["two_sided"]),
                                     "worst_tail": round(v["worst_tail"], 4),
                                     "max_abs_mean_t": round(v["max_abs_mean_t"], 3)} for k, v in by.items()}
    out["methods"] = {}
    for method in ("b1", "i1", "s2", "cbt", "wb"):
        rows = _method_cells(report, method, min_sims)
        if rows:
            st = [r[2] for r in rows]
            out["methods"][method] = dict(_counts(st), not_eligible=sum(x == "not_eligible" for x in st))
    matrix = build(report, min_sims)["cells"]
    out["matrix"] = {use: _counts([c[use] for c in matrix.values()]) for use in S.USES}
    out["matrix_by_class"] = {cls: {use: _counts([c[use] for c in matrix.values() if c["class"] == cls])
                                    for use in S.USES} for cls in S.CLASSES}
    # families
    fam = {}
    for name, sec in report["sections"].items():
        if not name.startswith("family"):
            continue
        for key, cell in sec["cells"].items():
            null = name not in ("family_power",)
            for design, v in cell.items():
                a = fam.setdefault(design, {"null_cells": 0, "null_failed": [], "power": []})
                if null:
                    a["null_cells"] += 1
                    if not family_pass(v):
                        a["null_failed"].append(f"{name}:{key} {100 * v['false05'] / v['sims']:.1f}/"
                                                f"{100 * v['false10'] / v['sims']:.1f}")
                else:
                    a["power"].append((key, v["true10"] / v["sims"], v["false10"] / v["sims"]))
    out["families"] = {d: {"null_cells": a["null_cells"], "null_failed": a["null_failed"]} for d, a in fam.items()}
    if "b1" in fam and fam["b1"]["power"]:
        ref = {k: p for k, p, _ in fam["b1"]["power"]}
        out["family_power_below_90"] = {
            d: [f"{k} {p:.3f} vs {ref[k]:.3f}" for k, p, _ in a["power"] if ref.get(k, 0) > 0 and p < 0.9 * ref[k]]
            for d, a in fam.items() if d != "b1"}
        out["family_power_cells"] = sum(v > 0 for v in ref.values())
    # single power
    power = report["sections"].get("power", {}).get("cells", {})
    below = {}
    cells = 0
    for key, c in power.items():
        if key.split("|")[0].endswith("@0"):
            continue
        base = c["methods"]["b1"][4] / c["methods"]["b1"][0]
        cells += 1
        for m, v in c["methods"].items():
            if m != "b1" and (v[4] / v[0]) < 0.9 * base:
                below.setdefault(m, []).append(f"{key} {v[4] / v[0]:.3f} vs {base:.3f}")
    out["single_power_cells"] = cells
    out["single_power_below_90"] = below
    # tournament
    tour = {}
    for cid, entry in report.get("tournament", {}).items():
        for name, s in entry["pipelines"].items():
            own, lv5 = s["levels"]["own"], s["levels"]["0.05"]
            row = {"any_true_own": own["any_true"], "any_false_own": own["any_false"],
                   "any_false_0.05": lv5["any_false"], "any_false_0.1": s["levels"]["0.1"]["any_false"]}
            if entry["group"] not in ("effect", "positive_control", "open"):
                n = lv5["any_false"][1]
                row["family_pass"] = bool(upper(lv5["any_false"][0], n) <= 0.075
                                          and upper(s["levels"]["0.1"]["any_false"][0], n) <= 0.15)
            tour.setdefault(cid, {})[name] = row
    out["tournament"] = tour
    pc = tour.get("effect/linear@3", {})
    out["positive_control"] = {name: {"rate": r["any_true_own"][0] / r["any_true_own"][1],
                                      "ci95": [round(x, 4) for x in E.wilson(*r["any_true_own"])],
                                      "k": r["any_true_own"][0], "n": r["any_true_own"][1]} for name, r in pc.items()}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat02_matrix", description=__doc__.split("\n")[0])
    ap.add_argument("report")
    ap.add_argument("--out", help="write the matrix here")
    ap.add_argument("--assess", help="write the assessment of the acceptance criteria here")
    ap.add_argument("--min", type=int, default=MIN_SIMS)
    a = ap.parse_args(argv)
    report = json.loads(Path(a.report).read_text("utf-8"))
    matrix = build(report, a.min)
    if a.out:
        Path(a.out).write_text(json.dumps(matrix, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    result = assess(report, a.min)
    if a.assess:
        Path(a.assess).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                                  newline="\n")
    print(json.dumps({"cells": len(matrix["cells"]), "matrix": result["matrix"],
                      "positive_control": result["positive_control"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
