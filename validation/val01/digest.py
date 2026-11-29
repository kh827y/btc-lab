"""VAL-01 tabulation: turns the cells of a result file into failure records and a coverage table.

It computes no rate. Every number it prints is read from the result file; the only arithmetic
is the multiplicity-adjusted interval, which is a function of the stored counts.

    python validation/val01/digest.py validation/val01/result.json            # markdown tables
    python validation/val01/digest.py validation/val01/result.json --failures validation/val01/failure_worlds.json
"""
import argparse
import json
import math
import sys
from pathlib import Path

from scipy import stats

HERE = Path(__file__).resolve().parent
THRESHOLD = 1.5
MIN_SIMS = 2000
NOTES = json.loads((HERE / "notes.json").read_text(encoding="utf-8"))
# What the lab does with each statistic.
DECISION = {
    "two_sided_5": "trial verdict unadjusted_signal (two-sided 5%)",
    "favourable_5": "one-sided 5% in the favourable direction: reserve verdict 'replicated' "
                    "for a '+' candidate, and a '+' hypothesis in a family",
    "unfavourable_5": "one-sided 5% in the unfavourable direction: reserve verdict 'replicated' "
                      "for a '-' candidate, and a '-' hypothesis in a family",
    "any_at_0_05": "family test, some member adjusted p <= 0.05",
    "any_at_0_10": "family test, some member adjusted p <= 0.10 (the promotion threshold)",
    "promoted_e2": "Engine.decide promotes a member to grade E2: adjusted p <= 0.10 and no "
                   "blocking flag (few_episodes, suspect_leak)",
}


def own_sha256():
    """Hash of the tabulation code and its notes (same construction as run.code_sha256)."""
    import hashlib
    h = hashlib.sha256()
    for name in ("digest.py", "notes.json"):
        h.update(name.encode() + b"\0" + (HERE / name).read_bytes().replace(b"\r\n", b"\n")
                 + b"\0")
    return h.hexdigest()


def class_of(cell_id, cell, target):
    """Attack class of one statistic. Two classes are split out of their cells here: rare
    on-state rules, which ride along in the distribution cells, and per-decision families,
    whose defect is the purge gap and not the target they happen to use."""
    if cell_id.startswith(("M.step", "X.controls.family")):
        return "purge_gap"
    if "_rare" in target and cell["class"] != "price_derived":
        return "rare_on_states"
    return cell["class"]


def _wilson_lo(k, n, z):
    if n == 0:
        return 0.0
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half)


def metrics(result):
    """One row per (cell, target, statistic) that has a nominal level."""
    rows = []
    for cid, c in result["cells"].items():
        if c["stage"] != "report":
            continue
        def add(target, name, r, kind):
            if not isinstance(r, dict) or "nominal" not in r:
                return
            rows.append({"cell": cid, "class": class_of(cid, c, target), "target": target,
                         "statistic": name,
                         "kind": kind, **{k: r[k] for k in ("k", "n", "rate", "ci95", "nominal",
                                                            "verdict")}})
        for key, s in c.get("single", {}).items():
            for name in ("favourable_5", "unfavourable_5", "two_sided_5"):
                add(key, name, s.get(name), "single")
        for key, s in c.get("family", {}).items():
            for name in ("any_at_0_05", "any_at_0_10", "promoted_e2"):
                add(key, name, s.get(name), "family")
        for key, r in c.get("events", {}).items():
            add(key, "event", r, "event")
    z = stats.norm.ppf(1.0 - 0.025 / max(1, len(rows)))
    for r in rows:
        r["ratio_to_nominal"] = round(r["rate"] / r["nominal"], 2)
        r["bonferroni_lower"] = round(_wilson_lo(r["k"], r["n"], z), 4)
        r["survives_bonferroni"] = bool(r["bonferroni_lower"] > THRESHOLD * r["nominal"])
        r["reportable"] = bool(r["verdict"] == "FAIL" and r["n"] >= MIN_SIMS)
    return rows


def tabulate(result):
    rows = metrics(result)
    failures = []
    for r in sorted((r for r in rows if r["reportable"]), key=lambda r: -r["ratio_to_nominal"]):
        c, note = result["cells"][r["cell"]], NOTES.get(r["class"], {})
        failures.append({
            "id": f"{r['cell']}/{r['target']}/{r['statistic']}", "class": r["class"],
            "generator": "validation.val01.worlds.make", "kind": c["world"],
            "parameters": c["params"], "rows": c["rows"], "seeds": c["seeds"],
            "random_stream": [102, "stream of kind", "seed", "component"],
            "target": r["target"], "statistic": r["statistic"],
            "lab_decision": DECISION.get(r["statistic"], c.get("note", "")),
            "measured": {k: r[k] for k in ("k", "n", "rate", "ci95", "nominal",
                                           "ratio_to_nominal", "bonferroni_lower",
                                           "survives_bonferroni")},
            "null": note.get("null", ""), "mechanism": note.get("mechanism", ""),
            "plausibility_for_bitcoin": note.get("plausibility", ""),
            "reproduce": f"python validation/val01/run.py --cells {r['cell']}"})
    coverage = {}
    for r in rows:
        cov = coverage.setdefault(r["class"], {
            "title": NOTES.get(r["class"], {}).get("title", r["class"]), "cells": set(),
            "statistics": 0, "FAIL": 0, "FAIL_below_2000_sims": 0, "inconclusive": 0, "clear": 0,
            "largest_ratio_to_nominal": 0.0, "largest_at": None})
        cov["cells"].add(r["cell"])
        cov["statistics"] += 1
        if r["verdict"] == "FAIL" and not r["reportable"]:
            cov["FAIL_below_2000_sims"] += 1
        else:
            cov[r["verdict"]] += 1
        if r["ratio_to_nominal"] > cov["largest_ratio_to_nominal"]:
            cov["largest_ratio_to_nominal"] = r["ratio_to_nominal"]
            cov["largest_at"] = f"{r['cell']}/{r['target']}/{r['statistic']}"
    for cov in coverage.values():
        cov["cells"] = sorted(cov["cells"])
    return {"statistics_with_a_nominal_level": len(rows),
            "bonferroni_z": round(float(stats.norm.ppf(1.0 - 0.025 / max(1, len(rows)))), 3),
            "failures": failures, "coverage": coverage,
            "failures_surviving_bonferroni": sum(f["measured"]["survives_bonferroni"]
                                                 for f in failures)}


def _pc(r):
    return f"{100 * r['rate']:.1f}% [{100 * r['ci95'][0]:.1f}, {100 * r['ci95'][1]:.1f}]"


def markdown(result, cells=None, statistics=None, verdicts=None):
    out = ["| Cell | Target | Statistic | Rate [95% interval] | n | Nominal | Verdict |",
           "|---|---|---|---|---|---|---|"]
    for r in metrics(result):
        if cells and not any(r["cell"].startswith(p) for p in cells):
            continue
        if statistics and r["statistic"] not in statistics:
            continue
        if verdicts and r["verdict"] not in verdicts:
            continue
        out.append(f"| `{r['cell']}` | {r['target']} | {r['statistic']} | {_pc(r)} | {r['n']} | "
                   f"{100 * r['nominal']:.0f}% | {r['verdict']} |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("result")
    ap.add_argument("--cells", help="comma-separated id prefixes")
    ap.add_argument("--statistics", help="comma-separated statistic names")
    ap.add_argument("--verdicts", help="comma-separated verdicts: FAIL, inconclusive, clear")
    ap.add_argument("--failures", help="write the failure-world records to this file")
    ap.add_argument("--coverage", action="store_true", help="print the coverage table")
    ap.add_argument("--update", action="store_true",
                    help="rewrite the tabulated keys of the result file in place (no simulation)")
    a = ap.parse_args()
    result = json.loads(Path(a.result).read_text(encoding="utf-8"))
    if a.update:
        result.update(tabulate(result))
        result["digest_sha256"] = own_sha256()
        Path(a.result).write_text(json.dumps(result, indent=1, sort_keys=True, default=float)
                                  + "\n", encoding="utf-8", newline="\n")
        print(f"{len(result['failures'])} failure statistics, "
              f"{result['failures_surviving_bonferroni']} survive Bonferroni", file=sys.stderr)
        return
    split = lambda s: s.split(",") if s else None                     # noqa: E731
    if a.failures:
        tab = tabulate(result)
        body = {"val01": "btc-lab/val01-failure-worlds/1", "from": Path(a.result).name,
                "code_sha256": result["code_sha256"], "base_sha": result["base_sha"],
                "failures": tab["failures"]}
        Path(a.failures).write_text(json.dumps(body, indent=1, sort_keys=True) + "\n",
                                    encoding="utf-8", newline="\n")
        print(f"{len(tab['failures'])} failure records written", file=sys.stderr)
    elif a.coverage:
        tab = tabulate(result)
        print("| Class | Cells | Statistics | FAIL | Inconclusive | Clear | Largest rate / nominal |")
        print("|---|---|---|---|---|---|---|")
        for k, c in sorted(tab["coverage"].items()):
            extra = f" (+{c['FAIL_below_2000_sims']} below 2 000 sims)" \
                if c["FAIL_below_2000_sims"] else ""
            print(f"| {c['title']} (`{k}`) | {len(c['cells'])} | {c['statistics']} | "
                  f"{c['FAIL']}{extra} | {c['inconclusive']} | {c['clear']} | "
                  f"{c['largest_ratio_to_nominal']} |")
    else:
        print(markdown(result, split(a.cells), split(a.statistics), split(a.verdicts)))


if __name__ == "__main__":
    main()
