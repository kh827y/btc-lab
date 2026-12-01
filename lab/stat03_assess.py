"""Assessment of a STAT-03 result file: the ICD-G measurement file and the criterion table.

    python -m lab.stat03_assess docs/lab/results/stat03/report.json

Writes `measurements.json`, `assessment.json` and `assessment.md` beside the result file. Nothing
is simulated; the same result file gives the same three files, byte for byte. The decision rule of
every criterion is the one of docs/lab/results/stat03/PROTOCOL.md section 5 and is applied here
and nowhere else. Synthetic worlds only: a rate in these files says nothing about a market.
"""
import argparse
import json
from pathlib import Path

from . import evaluate as E

SCHEMA = "btc-lab/measurement/1"
CANDIDATE = "s3"                      # label of the candidate in single and family records
COMPARATORS = ("b1", "i1", "s2", "s2flip")
FAMILY_COMPARATORS = ("b1", "i1", "tier")
MIN_SIMS = 2000                       # eligible simulations of a single measurement; searches of a family cell
BOUND_05, BOUND_10 = 0.075, 0.15      # 1.5 x nominal: upper end of the two-sided 95% Wilson interval
MEAN_T = 0.1                          # largest absolute mean null t
POWER_SHARE = 0.90                    # share of the power of B1 a cell must reach
POSITIVE_CONTROL = 0.80               # the planted cell must be found in more than this share of worlds
REFUSED, PARTIAL = 0.10, 0.50         # share of members admitted on average: below -> refused / partly refused
SINGLE_FIELDS = ("world", "true_null", "rule", "class_true", "class_assigned", "horizon", "bars", "tau", "seen",
                 "eligible", "dropped", "upper", "lower", "two_sided", "sum_t", "sum_t2")
FAMILY_FIELDS = ("world", "true_null", "family", "size", "horizon", "bars", "seen", "eligible", "any_false_05",
                 "any_false_10", "any_true_05", "any_true_10", "admitted_members", "class_mix")
# Supplementary section -> the section whose records it extends (PROTOCOL.md section 4): further
# simulations of the same world, rule, horizon and rows on seeds of their own.
SUPPLEMENT = {"path_more_stress": "path_stress", "path_more_lab": "path_lab", "path_more_endo": "path_endo",
              "path_more_market": "path_market", "path_more_asym": "path_asym"}
SUMMED = ("seen", "eligible", "upper", "lower", "two_sided", "sum_t", "sum_t2", "seconds", "paths")
PIPELINE = {"R2": "lab.stat03:pipeline", "R1_refused": "lab.stat03:pipeline_refuse"}
POSITIVE_CELL = "effect/linear@3"
PLANTED_COLUMN = "flow"               # the column of the BENCH-01 market that carries the planted effect


def upper(k, n):
    return E.wilson(int(k), int(n))[1] if n else 1.0


def rate(k, n):
    if not n:
        return None
    lo, hi = E.wilson(int(k), int(n))
    return [round(k / n, 5), round(lo, 5), round(hi, 5)]


# -- decision rules -----------------------------------------------------------------------------------
def single_status(r):
    """Criterion (b) for one single-test record: valid | failed | incomplete."""
    n = r["eligible"]
    if n < MIN_SIMS:
        return "incomplete"
    ok = upper(r["upper"], n) <= BOUND_05 and upper(r["lower"], n) <= BOUND_05 and abs(r["sum_t"] / n) <= MEAN_T
    return "valid" if ok else "failed"


def family_status(r):
    """Criterion (c) for one family record whose members are all true nulls.

    (status, coverage). status: holds | failed | too_few. coverage, from the mean share of members
    that took part: refused | partial | tested. A cell counts as calibrated only if it holds its
    level and is tested; one that holds because its members were refused is `refused`.
    """
    n = r["seen"]
    share = r["admitted_members"] / (n * r["size"]) if n and r["size"] else 0.0
    coverage = "refused" if share < REFUSED else "partial" if share < PARTIAL else "tested"
    if n < MIN_SIMS:
        return "too_few", coverage
    ok = upper(r["any_false_05"], n) <= BOUND_05 and upper(r["any_false_10"], n) <= BOUND_10
    return ("holds" if ok else "failed"), coverage


def verdict(status, coverage):
    if status != "holds":
        return status
    return {"tested": "calibrated", "partial": "holds, partly refused", "refused": "refused"}[coverage]


# -- collections --------------------------------------------------------------------------------------
def pooled(a, b):
    """One single-test record from a record and its supplement: counts and sums added, the mean
    memory weighted by eligible simulations."""
    out = dict(a)
    for k in SUMMED:
        out[k] = a.get(k, 0) + b.get(k, 0)
    out["dropped"] = {k: a["dropped"].get(k, 0) + b["dropped"].get(k, 0)
                      for k in sorted(set(a["dropped"]) | set(b["dropped"]))}
    n = out["eligible"]
    out["tau"] = round(((a["tau"] or 0.0) * a["eligible"] + (b["tau"] or 0.0) * b["eligible"]) / n, 3) if n else None
    out["supplemented"] = True
    return out


def collect(result):
    """(single records, family records, tournament units) of a result file. A record of a
    supplementary section is added to the record of its parent section with the same world,
    rule, horizon, rows, method and assigned class, and never stands alone."""
    single, family, tour, extra = [], [], [], []
    for uid in sorted(result["units"]):
        u = result["units"][uid]
        for r in u.get("single", ()):
            (extra if u["section"] in SUPPLEMENT else single).append(dict(r, section=u["section"]))
        for r in u.get("family", ()):
            family.append(dict(r, section=u["section"]))
        if u["type"] == "tournament":
            tour.append(u)
    key = lambda r, section: (section, r["world"], r["rule"], r["horizon"], r["bars"], r["method"], r["class_assigned"])
    index = {key(r, r["section"]): i for i, r in enumerate(single)}
    for r in extra:
        k = key(r, SUPPLEMENT[r["section"]])
        if k in index:
            single[index[k]] = pooled(single[index[k]], r)
        else:                       # the parent unit is missing (partial file): kept under the parent's name
            index[k] = len(single)
            single.append(dict(r, section=SUPPLEMENT[r["section"]], supplemented=True))
    return single, family, tour


def measurements(result, single, family):
    """The ICD-G document of the candidate."""
    return {"schema": SCHEMA, "method": result["method"], "code_sha256": result["code_sha256"],
            "protocol_commit": result["protocol_commit"], "namespace": result["namespace"],
            "seed_block": result["seed_block"], "nominal": result["nominal"],
            "single": [{k: r[k] for k in SINGLE_FIELDS} for r in single if r["method"] == CANDIDATE],
            "family": [{k: r[k] for k in FAMILY_FIELDS} for r in family if r["method"] == CANDIDATE]}


def _tally(records, key):
    out = {}
    for r in records:
        a = out.setdefault(key(r), {"valid": 0, "failed": 0, "incomplete": 0, "worst_tail": 0.0, "worst_mean_t": 0.0,
                                    "simulations": 0, "eligible": 0})
        s = single_status(r)
        a[s] += 1
        a["simulations"] += r["seen"]
        a["eligible"] += r["eligible"]
        if s != "incomplete":
            n = r["eligible"]
            a["worst_tail"] = round(max(a["worst_tail"], r["upper"] / n, r["lower"] / n), 5)
            a["worst_mean_t"] = round(max(a["worst_mean_t"], abs(r["sum_t"] / n)), 4)
    return {str(k): out[k] for k in sorted(out, key=str)}


def criterion_b(single):
    out = {}
    for method in (CANDIDATE,) + COMPARATORS:
        nulls = [r for r in single if r["method"] == method and r["true_null"]]
        if not nulls:
            continue
        out[method] = {
            "by_class": _tally(nulls, lambda r: r["class_assigned"]),
            "by_world_and_class": _tally(nulls, lambda r: f"{r['world']} | {r['class_assigned']}"),
            "by_true_and_assigned_class": _tally(nulls, lambda r: f"{r['class_true']} -> {r['class_assigned']}"),
            "failed": [{"world": r["world"], "rule": r["rule"], "horizon": r["horizon"], "bars": r["bars"],
                        "class_true": r["class_true"], "class_assigned": r["class_assigned"], "tau": r["tau"],
                        "eligible": r["eligible"], "upper": rate(r["upper"], r["eligible"]),
                        "lower": rate(r["lower"], r["eligible"]), "mean_t": round(r["sum_t"] / r["eligible"], 4)}
                       for r in nulls if single_status(r) == "failed"]}
    return out


def detection(single):
    """Share of simulations in which a rule was classed responsive, by world and rule, for the
    candidate's classifier and for that of STAT-02. Counted over every simulation seen."""
    out = {}
    for method, name in ((CANDIDATE, "stat03"), ("s2", "stat02")):
        acc = {}
        for r in single:
            if r["method"] == method and r["section"].startswith("map"):
                a = acc.setdefault((r["world"], r["rule"], r["class_true"]), [0, 0])
                a[0] += r["seen"]
                a[1] += r["seen"] * (r["class_assigned"] == "responsive")
        for (world, rule, truth), (n, k) in acc.items():
            out.setdefault(f"{world} | {rule}", {"class_true": truth})[name] = rate(k, n) + [int(k), int(n)]
    return {k: out[k] for k in sorted(out)}


def criterion_c(family):
    out = {"cells": [], "summary": {}}
    for method in (CANDIDATE,) + FAMILY_COMPARATORS:
        tally = {}
        for r in family:
            if r["method"] != method or not r["true_null"]:
                continue
            status, coverage = family_status(r)
            v = verdict(status, coverage)
            tally[v] = tally.get(v, 0) + 1
            out["cells"].append({"world": r["world"], "family": r["family"], "bars": r["bars"], "method": method,
                                 "section": r["section"], "searches": r["seen"], "size": r["size"],
                                 "any_false_05": rate(r["any_false_05"], r["seen"]),
                                 "any_false_10": rate(r["any_false_10"], r["seen"]),
                                 "admitted_mean": round(r["admitted_members"] / r["seen"], 2) if r["seen"] else None,
                                 "searches_with_a_member": r["eligible"], "class_mix": r["class_mix"],
                                 "status": status, "coverage": coverage, "verdict": v})
        out["summary"][method] = dict(sorted(tally.items()))
    return out


def probes(single, family):
    """Criterion (c), second sentence: every cell of probes A and B is valid or refused."""
    a = [{"rule": r["rule"], "horizon": r["horizon"], "bars": r["bars"], "seen": r["seen"], "eligible": r["eligible"],
          "dropped": r["dropped"], "upper": rate(r["upper"], r["eligible"]), "lower": rate(r["lower"], r["eligible"]),
          "mean_t": round(r["sum_t"] / r["eligible"], 4) if r["eligible"] else None, "status": single_status(r)}
         for r in single if r["method"] == CANDIDATE and r["section"] == "path_lab"]
    b = []
    for r in family:
        if r["method"] == CANDIDATE and (r["section"].startswith("family_slow") or "/B/" in r["world"]):
            status, coverage = family_status(r)
            b.append({"world": r["world"], "family": r["family"], "bars": r["bars"], "searches": r["seen"],
                      "any_false_05": rate(r["any_false_05"], r["seen"]),
                      "any_false_10": rate(r["any_false_10"], r["seen"]),
                      "admitted_mean": round(r["admitted_members"] / r["seen"], 2) if r["seen"] else None,
                      "size": r["size"], "verdict": verdict(status, coverage)})
    return {"A": a, "B": b}


def _share(own, base):
    """Power of a method against that of B1 in one cell: the ratio (None where B1 never rejects)
    and whether the cell reaches POWER_SHARE of B1."""
    return {"ratio": round(own / base, 4) if base > 0 else None, "met": bool(own >= POWER_SHARE * base)}


def criterion_d(single, family, tour):
    cells = {}
    for r in single:
        if r["section"] == "power" and not r["true_null"]:
            a = cells.setdefault((r["world"], r["rule"], r["horizon"], r["bars"]), {}).setdefault(r["method"], [0, 0])
            a[0] += r["seen"]
            a[1] += r["upper"]
    single_out = {}
    for method in (CANDIDATE, "i1", "s2"):
        rows = []
        for key in sorted(cells):
            base, own = cells[key].get("b1"), cells[key].get(method)
            if not base or not own or not base[0] or not own[0]:
                continue
            rows.append({"world": key[0], "rule": key[1], "horizon": key[2], "bars": key[3],
                         "b1": rate(base[1], base[0]), "method": rate(own[1], own[0]),
                         **_share(own[1] / own[0], base[1] / base[0])})
        single_out[method] = {"cells": len(rows), "at_least_90": sum(r["met"] for r in rows),
                              "by_bars": {str(b): [sum(r["met"] for r in rows if r["bars"] == b),
                                                   sum(r["bars"] == b for r in rows),
                                                   min((r["ratio"] for r in rows if r["bars"] == b
                                                        and r["ratio"] is not None), default=None)]
                                          for b in sorted({r["bars"] for r in rows})},
                              "rows": rows}
    fam = {}
    for r in family:
        if r["section"] == "family_power":
            fam.setdefault((r["world"], r["bars"]), {})[r["method"]] = r
    family_out = {}
    for method in (CANDIDATE, "s3_refuse", "i1", "tier"):
        rows = []
        for key in sorted(fam):
            base, own = fam[key].get("b1"), fam[key].get(method)
            if not base or not own or not base["seen"] or not own["seen"]:
                continue
            rows.append({"world": key[0], "bars": key[1], "b1": rate(base["any_true_10"], base["seen"]),
                         "method": rate(own["any_true_10"], own["seen"]),
                         **_share(own["any_true_10"] / own["seen"], base["any_true_10"] / base["seen"]),
                         "admitted_mean": round(own["admitted_members"] / own["seen"], 2)})
        family_out[method] = {"cells": len(rows), "at_least_90": sum(r["met"] for r in rows), "rows": rows}
    table = {}
    for u in tour:
        own = u.get("own") or {}
        table.setdefault(u["world"], {})[u["pipeline"]] = {
            "worlds": u["sims"], "found_true": rate(*own["any_true"]) if "any_true" in own else None,
            "false_claim": rate(*own["any_false"]) if "any_false" in own else None,
            "any_false_05": rate(*u["scores"]["levels"]["0.05"]["any_false"]),
            "any_false_10": rate(*u["scores"]["levels"]["0.1"]["any_false"]),
            "pipeline_cpu_s": u.get("pipeline_cpu_s")}
    positive = {}
    for reading, name in PIPELINE.items():
        got = table.get(POSITIVE_CELL, {}).get(name)
        if got and got["found_true"]:
            positive[reading] = {"pipeline": name, "found_true": got["found_true"], "worlds": got["worlds"],
                                 "met": got["found_true"][0] > POSITIVE_CONTROL}
    for name in ("baseline", "i1_candidate", "lab.stat02:pipeline"):
        got = table.get(POSITIVE_CELL, {}).get(name)
        if got and got["found_true"]:
            positive[name] = {"found_true": got["found_true"], "worlds": got["worlds"]}
    planted = [r for r in single if r["method"] == CANDIDATE and r["section"] == "map_market"
               and r["world"] == "market" and r["rule"].startswith(PLANTED_COLUMN + " ") and r["bars"] == 2500]
    positive["one_sided_cells_of_the_planted_column"] = [
        {"rule": r["rule"], "horizon": r["horizon"], "bars": r["bars"], "class_assigned": r["class_assigned"],
         "eligible": r["eligible"], "status": single_status(r)} for r in planted]
    return {"single": single_out, "family": family_out, "tournament": {k: table[k] for k in sorted(table)},
            "positive_control": positive}


def cost(single, family):
    """Seconds per test and recomputations of the rule per test, by section type and method."""
    acc = {}
    for r in single:
        kind = "price path" if r["section"].startswith("path") else "batch"
        a = acc.setdefault((kind, r["method"]), [0, 0.0, 0.0])
        a[0] += r["seen"]
        a[1] += r.get("seconds", 0.0)
        a[2] += r.get("paths", 0.0)
    out = {f"single | {k[0]} | {k[1]}": {"tests": v[0], "seconds_per_test": round(v[1] / v[0], 6) if v[0] else None,
                                         "recomputations_per_test": round(v[2] / v[0], 1) if v[0] else None}
           for k, v in sorted(acc.items())}
    acc = {}
    for r in family:
        a = acc.setdefault((r["family"], r["method"]), [0, 0.0, 0])
        a[0] += r["seen"]
        a[1] += r.get("seconds", 0.0)
        a[2] = r["size"]
    out.update({f"family | {k[0]} | {k[1]}": {"searches": v[0], "members": v[2],
                                              "seconds_per_search": round(v[1] / v[0], 5) if v[0] else None}
                for k, v in sorted(acc.items())})
    return out


def assess(result):
    single, family, tour = collect(result)
    b, c, d = criterion_b(single), criterion_c(family), criterion_d(single, family, tour)
    own = b.get(CANDIDATE, {"by_class": {}})
    nulls = [r for r in single if r["method"] == CANDIDATE and r["true_null"]]
    summary = {
        "b_valid_failed_incomplete": {k: [v["valid"], v["failed"], v["incomplete"]] for k, v in own["by_class"].items()},
        # met for the method as a whole only if every measurement of a true null is complete and valid
        "b_met": bool(nulls) and all(single_status(r) == "valid" for r in nulls),
        "b_claimed": sum(single_status(r) == "valid" for r in nulls),
        "c_summary": c["summary"].get(CANDIDATE, {}),
        "c_met": bool(c["summary"].get(CANDIDATE)) and set(c["summary"][CANDIDATE]) <= {"calibrated", "refused",
                                                                                 "holds, partly refused"},
        "d_single": [d["single"][CANDIDATE]["at_least_90"], d["single"][CANDIDATE]["cells"]],
        "d_family": [d["family"][CANDIDATE]["at_least_90"], d["family"][CANDIDATE]["cells"]],
        "d_met": d["single"][CANDIDATE]["cells"] > 0
        and d["single"][CANDIDATE]["at_least_90"] == d["single"][CANDIDATE]["cells"]
        and d["family"][CANDIDATE]["at_least_90"] == d["family"][CANDIDATE]["cells"],
        "positive_control": {k: v.get("met") for k, v in d["positive_control"].items() if isinstance(v, dict)
                             and "met" in v},
    }
    return {"format": "btc-lab/stat03-assessment/1", "suite": result["suite"], "scale": result["scale"],
            "complete_run": result.get("complete"), "method": result["method"], "code_sha256": result["code_sha256"],
            "protocol_commit": result["protocol_commit"], "seed_block": result["seed_block"],
            "rules": {"min_sims": MIN_SIMS, "bound_05": BOUND_05, "bound_10": BOUND_10, "mean_t": MEAN_T,
                      "power_share": POWER_SHARE, "positive_control": POSITIVE_CONTROL, "refused_share": REFUSED,
                      "partial_share": PARTIAL},
            "summary": summary, "criterion_b": b, "detection": detection(single), "criterion_c": c,
            "probes": probes(single, family), "criterion_d": d, "cost": cost(single, family),
            "seeds": {uid: u["seeds"] for uid, u in sorted(result["units"].items())},
            "invocations": result.get("invocations", [])}


# -- tables -------------------------------------------------------------------------------------------
def _pct(x):
    return "–" if x is None else f"{100 * x[0]:.1f}% [{100 * x[1]:.1f}, {100 * x[2]:.1f}]"


def markdown(a):
    s = a["summary"]
    out = [f"# STAT-03 assessment: suite `{a['suite']}`, scale {a['scale']:g}", "",
           "Built by `python -m lab.stat03_assess` from the result file; nothing here is typed by hand.",
           "Synthetic worlds only. A rate measured here is not a statement about a market.", "",
           f"Method `{a['method']}`, code `{a['code_sha256'][:16]}…`, protocol commit `{a['protocol_commit']}`, "
           f"seeds {a['seed_block']}, run complete: {a['complete_run']}.", "",
           "## Criteria", "", "| Criterion | Result | Met |", "|---|---|---|"]
    parts = "; ".join(f"{k}: {v[0]} valid, {v[1]} failed, {v[2]} incomplete"
                      for k, v in s["b_valid_failed_incomplete"].items())
    out.append(f"| (b) single tests: every measurement of a true null complete and valid | {parts} | "
               f"{'met' if s['b_met'] else 'not met'} for the method as a whole; {s['b_claimed']} measurements are "
               "valid and claimed, failed and incomplete ones are not claimed |")
    out.append(f"| (c) families on null worlds and null/trap cells | {s['c_summary']} | "
               f"{'met' if s['c_met'] else 'not met'} |")
    out.append(f"| (d) power at least 90% of B1, single | {s['d_single'][0]} of {s['d_single'][1]} cells | "
               f"{'met' if s['d_single'][0] == s['d_single'][1] and s['d_single'][1] else 'not met'} |")
    out.append(f"| (d) power at least 90% of B1, family | {s['d_family'][0]} of {s['d_family'][1]} cells | "
               f"{'met' if s['d_family'][0] == s['d_family'][1] and s['d_family'][1] else 'not met'} |")
    for reading, v in a["criterion_d"]["positive_control"].items():
        if isinstance(v, dict) and "met" in v:
            out.append(f"| (d) positive control, reading {reading} (`{v['pipeline']}`) | {_pct(v['found_true'])} of "
                       f"{v['worlds']} worlds | {'met' if v['met'] else 'not met'} |")
    out += ["", "## (b) Single tests of the candidate, by assigned class", "",
            "| Class | Valid | Failed | Incomplete | Worst tail (complete) | Worst abs. mean t |", "|---|---|---|---|---|---|"]
    for k, v in a["criterion_b"].get(CANDIDATE, {"by_class": {}})["by_class"].items():
        out.append(f"| {k} | {v['valid']} | {v['failed']} | {v['incomplete']} | {100 * v['worst_tail']:.1f}% | "
                   f"{v['worst_mean_t']:.2f} |")
    out += ["", "By true class and assigned class:", "", "| True -> assigned | Valid | Failed | Incomplete |",
            "|---|---|---|---|"]
    for k, v in a["criterion_b"].get(CANDIDATE, {}).get("by_true_and_assigned_class", {}).items():
        out.append(f"| {k} | {v['valid']} | {v['failed']} | {v['incomplete']} |")
    out += ["", "By world and assigned class:", "",
            "| World, class | Valid | Failed | Incomplete | Worst tail | Worst abs. mean t |", "|---|---|---|---|---|---|"]
    for k, v in a["criterion_b"].get(CANDIDATE, {}).get("by_world_and_class", {}).items():
        out.append(f"| {k} | {v['valid']} | {v['failed']} | {v['incomplete']} | {100 * v['worst_tail']:.1f}% | "
                   f"{v['worst_mean_t']:.2f} |")
    out += ["", "Failed measurements of the candidate:", "",
            "| World | Rule | h | Bars | True -> assigned | Memory | Eligible | Upper tail | Lower tail | Mean t |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for r in a["criterion_b"].get(CANDIDATE, {}).get("failed", []):
        out.append(f"| {r['world']} | {r['rule']} | {r['horizon']} | {r['bars']} | {r['class_true']} -> "
                   f"{r['class_assigned']} | {r['tau']} | {r['eligible']} | {_pct(r['upper'])} | {_pct(r['lower'])} | "
                   f"{r['mean_t']:+.3f} |")
    out += ["", "## Comparators on the same worlds (their own tables)", "",
            "| Method | Class | Valid | Failed | Incomplete | Worst tail | Worst abs. mean t |", "|---|---|---|---|---|---|---|"]
    for m in COMPARATORS:
        for k, v in a["criterion_b"].get(m, {"by_class": {}})["by_class"].items():
            out.append(f"| {m} | {k} | {v['valid']} | {v['failed']} | {v['incomplete']} | {100 * v['worst_tail']:.1f}% | "
                       f"{v['worst_mean_t']:.2f} |")
    out += ["", "## (c) Family cells in which every member is a true null", "",
            "| Method | " + " | ".join(("calibrated", "holds, partly refused", "refused", "failed", "too_few")) + " |",
            "|---|---|---|---|---|---|"]
    for m, v in a["criterion_c"]["summary"].items():
        out.append(f"| {m} | " + " | ".join(str(v.get(k, 0)) for k in ("calibrated", "holds, partly refused", "refused",
                                                                      "failed", "too_few")) + " |")
    out += ["", "| World | Family | Bars | Searches | Any false 5% | Any false 10% | Members admitted (mean of size) | "
            "Class mix | Verdict |", "|---|---|---|---|---|---|---|---|---|"]
    for r in a["criterion_c"]["cells"]:
        if r["method"] == CANDIDATE:
            out.append(f"| {r['world']} | {r['family']} | {r['bars']} | {r['searches']} | {_pct(r['any_false_05'])} | "
                       f"{_pct(r['any_false_10'])} | {r['admitted_mean']} of {r['size']} | {r['class_mix']} | "
                       f"{r['verdict']} |")
    out += ["", "## Probes A and B", "", "| Probe A rule | h | Bars | Seen | Eligible | Dropped | Upper | Lower | Mean t | "
            "Status |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in a["probes"]["A"]:
        out.append(f"| {r['rule']} | {r['horizon']} | {r['bars']} | {r['seen']} | {r['eligible']} | {r['dropped']} | "
                   f"{_pct(r['upper'])} | {_pct(r['lower'])} | {r['mean_t']} | {r['status']} |")
    out += ["", "| Probe B cell | Family | Bars | Searches | Any false 5% | Any false 10% | Admitted | Verdict |",
            "|---|---|---|---|---|---|---|---|"]
    for r in a["probes"]["B"]:
        out.append(f"| {r['world']} | {r['family']} | {r['bars']} | {r['searches']} | {_pct(r['any_false_05'])} | "
                   f"{_pct(r['any_false_10'])} | {r['admitted_mean']} of {r['size']} | {r['verdict']} |")
    out += ["", "## (d) Power", "", "| Method | Cells at or above 90% of B1 | By bars: cells at or above, cells, lowest ratio |",
            "|---|---|---|"]
    for m, v in a["criterion_d"]["single"].items():
        out.append(f"| single, {m} | {v['at_least_90']} of {v['cells']} | {v['by_bars']} |")
    for m, v in a["criterion_d"]["family"].items():
        out.append(f"| family, {m} | {v['at_least_90']} of {v['cells']} | |")
    out += ["", "| Tournament cell | Pipeline | Worlds | Found a true rule | False claim | Any false 5% | Any false 10% |",
            "|---|---|---|---|---|---|---|"]
    for cell, pipes in a["criterion_d"]["tournament"].items():
        for name, v in pipes.items():
            out.append(f"| {cell} | {name} | {v['worlds']} | {_pct(v['found_true'])} | {_pct(v['false_claim'])} | "
                       f"{_pct(v['any_false_05'])} | {_pct(v['any_false_10'])} |")
    out += ["", "## Cost", "", "| Test | Tests or searches | Seconds each | Recomputations of the rule |", "|---|---|---|---|"]
    for k, v in a["cost"].items():
        out.append(f"| {k} | {v.get('tests', v.get('searches'))} | "
                   f"{v.get('seconds_per_test', v.get('seconds_per_search'))} | {v.get('recomputations_per_test', '')} |")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat03_assess", description=__doc__.split("\n")[0])
    ap.add_argument("result")
    ap.add_argument("--out", help="directory of the three files (default: beside the result file)")
    a = ap.parse_args(argv)
    path = Path(a.result)
    result = json.loads(path.read_text("utf-8"))
    target = Path(a.out) if a.out else path.parent
    target.mkdir(parents=True, exist_ok=True)
    stem = "" if path.stem == "report" else path.stem + "_"
    single, family, _ = collect(result)
    files = {f"{stem}measurements.json": measurements(result, single, family), f"{stem}assessment.json": assess(result)}
    for name, doc in files.items():
        (target / name).write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (target / f"{stem}assessment.md").write_text(markdown(files[f"{stem}assessment.json"]), encoding="utf-8",
                                                 newline="\n")
    print(json.dumps({"written": sorted(files) + [f"{stem}assessment.md"],
                      "summary": files[f"{stem}assessment.json"]["summary"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
