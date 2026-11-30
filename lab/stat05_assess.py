"""Decide the STAT-05 criteria from a result file of `lab.stat05_run`. Nothing is simulated.

    python -m lab.stat05_run --assess docs/lab/results/stat05/report.json

Writes `assessment.json` beside the result and prints one line per criterion. The rules are those of
docs/lab/results/stat05/PROTOCOL.md section 5; they are applied to counts in the result file and to
nothing else. The criteria are (b)-(g) of the STAT-05 assignment (PLAN-01, STAT-01 (b)-(f)).

A method is judged where it claims validity: the records of the classes in `claim` (assigned by
`lab.stat02.classify`). A record is

    refused      no simulation was eligible: the method declined, nothing is claimed
    incomplete   fewer than MIN_SIMS eligible simulations: not validated, never counted as passing
    pass / fail  MIN_SIMS or more eligible simulations, judged by the criterion

Simulations in which the classifier assigned another class form a record of their own and are judged
(or left incomplete) there; none is dropped. Every rate is given with its count, its number of
simulations and a two-sided 95% Wilson interval.
"""
import json
import sys
from pathlib import Path

from . import evaluate as E

MIN_SIMS = 2000          # eligible simulations (single) or searches (family) a criterion asks for
BOUND = 0.075            # largest upper Wilson bound of a nominal 5% rate: 1.5 x nominal
BOUND_10 = 0.15          # the same at a nominal 10%
MEAN_T = 0.1             # largest absolute mean null statistic
POWER_RATIO = 0.9        # least share of B1's power
CONTROL = 0.8            # the positive control must be found in more than this share of worlds
CLAIM = ("exogenous",)   # classes the method claims when the result names none
REFERENCES = ("b1", "i1", "s2")
FAMILY_REFERENCES = ("b1", "i1", "tier")
SIDES = ("two_sided", "upper", "lower")
TOURNAMENT = {"b1": "baseline", "i1": "i1_candidate", "s2": "lab.stat02:pipeline"}
SEED_BLOCKS = {"smoke": (0, 999_999), "tune": (1_000_000, 49_999_999), "report": (50_000_000, 999_999_999)}


def rate(k, n):
    """[rate, lower, upper, count, simulations] with the two-sided 95% Wilson interval."""
    if n <= 0:
        return None
    lo, hi = E.wilson(int(k), int(n))
    return [round(k / n, 5), round(lo, 5), round(hi, 5), int(k), int(n)]


def single_status(got):
    """Status of one record of single tests under criterion (b), and what decides it."""
    n = got["eligible"]
    if n == 0:
        return "refused", {}
    up, lo, mean = rate(got["upper"], n), rate(got["lower"], n), got["sum_t"] / n
    detail = {"upper": up, "lower": lo, "mean_t": round(mean, 4), "eligible": n, "seen": got["seen"]}
    if n < MIN_SIMS:
        return "incomplete", detail
    ok = up[2] <= BOUND and lo[2] <= BOUND and abs(mean) <= MEAN_T
    return ("pass" if ok else "fail"), detail


def single_records(report, label, null=True):
    """(key, cell, assigned class, counts) of every record of single tests of a method."""
    for name, section in report["sections"].items():
        if section["kind"] != "single":
            continue
        for key, cell in section["cells"].items():
            if cell["true_null"] != null:
                continue
            for cls, got in cell["methods"].get(label, {}).items():
                yield f"{name}:{key}", cell, cls, got


def criterion_b(report, label, claim):
    """One-sided size and mean null statistic of every true-null record of a method.

    Truth is rule-level: a record is a true null when the rule does not time returns in its world,
    whatever the method's own null hypothesis says about the column. `claimed` holds the records of
    the classes the method claims, `outside` every other record with an eligible simulation: a
    method that lets simulations through outside its claim is shown them.
    """
    out = {"claimed": {"pass": 0, "fail": 0, "incomplete": 0, "refused": 0},
           "outside": {"pass": 0, "fail": 0, "incomplete": 0, "refused": 0},
           "by_class_true": {}, "failures": [], "incomplete": [], "worst": {}}
    worst_tail, worst_mean = None, None
    for key, cell, cls, got in single_records(report, label):
        status, detail = single_status(got)
        group = "claimed" if cls in claim else "outside"
        out[group][status] += 1
        if group != "claimed":
            continue
        truth = out["by_class_true"].setdefault(str(cell["class_true"]), {"pass": 0, "fail": 0, "incomplete": 0,
                                                                         "refused": 0})
        truth[status] += 1
        if status == "fail":
            out["failures"].append(dict(detail, record=key, class_assigned=cls, class_true=cell["class_true"]))
        elif status == "incomplete":
            out["incomplete"].append({"record": key, "class_assigned": cls, "eligible": got["eligible"],
                                      "seen": got["seen"], "dropped": got["dropped"]})
        if status in ("pass", "fail"):
            tail = max(detail["upper"], detail["lower"], key=lambda r: r[0])
            if worst_tail is None or tail[0] > worst_tail[1][0]:
                worst_tail = (key, tail)
            if worst_mean is None or abs(detail["mean_t"]) > abs(worst_mean[1]):
                worst_mean = (key, detail["mean_t"])
    out["worst"] = {"tail": worst_tail, "mean_t": worst_mean}
    complete = out["claimed"]["pass"] + out["claimed"]["fail"]
    out["met"] = bool(complete and not out["claimed"]["fail"])
    out["statement"] = (f"{out['claimed']['pass']} of {complete} complete claimed records pass; "
                        f"{out['claimed']['incomplete']} incomplete and {out['claimed']['refused']} refused "
                        "records are not validated")
    return out


def family_cells(report):
    for name, section in report["sections"].items():
        if section["kind"] == "family":
            for key, cell in section["cells"].items():
                yield f"{name}:{key}", cell


def criterion_c(report, label):
    """Family any-false-promotion rate per search, each side on its own. The denominator is every
    search, also those in which no member was eligible: a search that tests nothing promotes nothing."""
    out = {"pass": 0, "fail": 0, "incomplete": 0, "cells": {}, "failures": []}
    for key, cell in family_cells(report):
        for side, got in cell["designs"].get(label, {}).items():
            n = got["seen"]
            r5, r10 = rate(got["any_false_05"], n), rate(got["any_false_10"], n)
            status = "incomplete" if n < MIN_SIMS else "pass" if r5[2] <= BOUND and r10[2] <= BOUND_10 else "fail"
            out[status] += 1
            entry = {"any_false_05": r5, "any_false_10": r10, "status": status,
                     "members_mean": round(got["admitted_members"] / max(n, 1), 2),
                     "searches_with_a_member": got["eligible"], "class_mix": got["class_mix"]}
            out["cells"][f"{key}|{side}"] = entry
            if status == "fail":
                out["failures"].append(dict(entry, cell=f"{key}|{side}"))
    out["met"] = bool(out["pass"] and not out["fail"])
    out["statement"] = (f"{out['pass']} of {out['pass'] + out['fail']} cells with {MIN_SIMS} searches pass; "
                        f"{out['incomplete']} cells have fewer searches and are reported with their rates only")
    return out


def _power(cell, label):
    by = cell["methods"].get(label, {})
    return sum(g["upper"] for g in by.values()), sum(g["seen"] for g in by.values())


def criterion_d(report, label):
    """Power against B1: single tests, family search and the positive control.

    Single: one-sided 5% rejection of the planted direction, unconditional (eligible and rejected,
    over every simulation seen, whatever class was assigned), as a ratio to the same for B1.
    Family: searches that promote a true member at 10%, as a ratio to B1, for the two-sided and for
    the upper family. A method that refuses a trial is not credited for it.
    """
    single = {"cells": {}, "below": [], "pass": 0, "fail": 0}
    for key, cell in sorted(report["sections"].get("power", {}).get("cells", {}).items()):
        if cell["true_null"]:
            continue
        k, n = _power(cell, label)
        kb, nb = _power(cell, "b1")
        ratio = (k / n) / (kb / nb) if n and kb else None
        ok = ratio is not None and ratio >= POWER_RATIO
        single["pass" if ok else "fail"] += 1
        entry = {"method": rate(k, n), "b1": rate(kb, nb), "ratio": None if ratio is None else round(ratio, 4)}
        entry.update({ref: rate(*_power(cell, ref)) for ref in REFERENCES[1:]})
        single["cells"][key] = entry
        if not ok:
            single["below"].append(key)
    family = {"cells": {}, "below": [], "pass": 0, "fail": 0}
    for key, cell in family_cells(report):
        base = cell["designs"].get("b1", {})
        if not base or not base["two_sided"]["any_true_10"]:
            continue
        for side in ("two_sided", "upper"):
            got, ref = cell["designs"].get(label, {}).get(side), base[side]
            if got is None or not ref["any_true_10"]:
                continue
            ratio = (got["any_true_10"] / got["seen"]) / (ref["any_true_10"] / ref["seen"])
            ok = ratio >= POWER_RATIO
            family["pass" if ok else "fail"] += 1
            entry = {"method": rate(got["any_true_10"], got["seen"]), "b1": rate(ref["any_true_10"], ref["seen"]),
                     "ratio": round(ratio, 4)}
            entry.update({d: rate(cell["designs"][d][side]["any_true_10"], cell["designs"][d][side]["seen"])
                          for d in FAMILY_REFERENCES[1:] if d in cell["designs"]})
            family["cells"][f"{key}|{side}"] = entry
            if not ok:
                family["below"].append(f"{key}|{side}")
    control = {}
    cell = report.get("tournament", {}).get("effect/linear@3")
    if cell:
        for name, scores in cell["pipelines"].items():
            found = rate(*scores["levels"]["own"]["any_true"])
            control[name] = {"found_true": found, "any_false": rate(*scores["levels"]["own"]["any_false"]),
                             "met": bool(found[0] > CONTROL)}
    mode = report.get("mode", label)
    readings = {"one_sided_only": control.get(f"lab.stat05_engine:pipeline_{mode}_upper"),
                "two_sided_responsive_promoted": control.get("lab.stat05_engine:pipeline_hold")}
    met_single = bool(single["pass"] and not single["fail"])
    met_family = bool(family["pass"] and not family["fail"])
    return {"single": single, "family": family, "positive_control": control, "readings": readings,
            "met_single": met_single, "met_family": met_family,
            "met_positive_control": {k: (None if v is None else v["met"]) for k, v in readings.items()},
            "met": bool(met_single and met_family and readings["one_sided_only"] is not None
                        and readings["one_sided_only"]["met"]),
            "statement": (f"single: {single['pass']} of {single['pass'] + single['fail']} cells at or above "
                          f"{POWER_RATIO:g} of B1; family: {family['pass']} of {family['pass'] + family['fail']}")}


def criterion_f(report):
    """The seeds of the result lie inside the block of its suite and outside every other block."""
    lo, hi = SEED_BLOCKS[report["suite"]]
    used = [s["seeds"] for s in report["sections"].values()] + [c["seeds"] for c in report.get("tournament", {}).values()]
    inside = all(lo <= a <= b <= hi for a, b in used)
    ranges = sorted(tuple(r) for r in used)
    return {"met": bool(inside and report["namespace"] == 129), "block": [lo, hi], "namespace": report["namespace"],
            "ranges": [list(r) for r in ranges],
            "statement": f"{len(ranges)} seed ranges, all inside {lo}-{hi} of namespace {report['namespace']}: {inside}"}


def criterion_g(report, label, claim, protocol):
    """The estimand is in the protocol, and the rule-level check is among the cells of the result.

    The check asks for true-null records, judged by rule-level truth, in worlds where the method's
    own null hypothesis and the rule-level null part: returns with a hidden predictable component
    (drift regimes, autocorrelation), and columns whose response to returns the screen does not see
    (assigned class and true class differ).
    """
    drift, hidden = [], []
    for key, cell, cls, got in single_records(report, label):
        if cls not in claim:
            continue
        status = single_status(got)[0]
        world = cell["world"]
        if world.startswith("drift") or world == "ar" or "regime_drift" in world:
            drift.append((key, status))
        if cell["class_true"] not in (None, cls):
            hidden.append((key, status))
    count = lambda rows: {s: sum(1 for _, x in rows if x == s) for s in ("pass", "fail", "incomplete", "refused")}
    text = Path(protocol).read_text("utf-8") if protocol and Path(protocol).is_file() else ""
    stated = all(word in text for word in ("Estimand", "H0", "What is random"))
    return {"met": bool(stated and drift and hidden), "estimand_in_protocol": stated,
            "predictable_returns": count(drift), "hidden_response": count(hidden),
            "statement": f"estimand in protocol: {stated}; rule-level records: {len(drift)} with predictable "
                         f"returns, {len(hidden)} with a response the screen does not see"}


def comparison(report, labels, claim):
    """Side by side: criterion (b) counts of every method on the same records, by assigned class."""
    out = {}
    for label in labels:
        by = {}
        for _, _, cls, got in single_records(report, label):
            row = by.setdefault(cls, {"pass": 0, "fail": 0, "incomplete": 0, "refused": 0, "eligible": 0, "seen": 0})
            row[single_status(got)[0]] += 1
            row["eligible"] += got["eligible"]
            row["seen"] += got["seen"]
        out[label] = by
    return out


def assess(report, protocol=None):
    label = report["primary"]
    claim = tuple(report.get("claim") or CLAIM)
    others = [k for k in report["variants"] if k != label]
    out = {"format": "btc-lab/stat05-assessment/1", "result_suite": report["suite"], "method": report["method"],
           "code_sha256": report["code_sha256"], "protocol_commit": report.get("protocol_commit", ""),
           "primary": label, "claim": list(claim), "complete": bool(report.get("complete", True)),
           "rules": {"MIN_SIMS": MIN_SIMS, "BOUND": BOUND, "BOUND_10": BOUND_10, "MEAN_T": MEAN_T,
                     "POWER_RATIO": POWER_RATIO, "CONTROL": CONTROL},
           "b": criterion_b(report, label, claim), "c": criterion_c(report, label), "d": criterion_d(report, label),
           "e": {"met": None, "statement": "decided by tests.test_lab_stat05 (missing price bar), not by this file"},
           "f": criterion_f(report), "g": criterion_g(report, label, claim, protocol),
           "comparison": comparison(report, (label,) + tuple(others) + REFERENCES, claim),
           "other_variants": {k: {"b": criterion_b(report, k, ("exogenous", "responsive", "price_path")),
                                  "c": criterion_c(report, k)} for k in others}}
    out["reference_family"] = {d: criterion_c(report, d) for d in FAMILY_REFERENCES}
    out["reference_b"] = {d: criterion_b(report, d, claim) for d in REFERENCES}
    return out


def main(path, protocol=None):
    path = Path(path)
    report = json.loads(path.read_text("utf-8"))
    protocol = protocol or path.with_name("PROTOCOL.md")
    out = assess(report, protocol)
    target = path.with_name("assessment.json" if report["suite"] == "report" else f"assessment_{report['suite']}.json")
    target.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    for key in "bcdfg":
        met = out[key]["met"]
        print(f"({key}) {'met' if met else 'NOT MET'}: {out[key]['statement']}")
    print(f"(e) {out['e']['statement']}")
    control = out["d"]["met_positive_control"]
    print(f"    positive control: one-sided only {control['one_sided_only']}, "
          f"two-sided with responsive members {control['two_sided_responsive_promoted']}")
    print(f"written {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
