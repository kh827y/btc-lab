"""Tables of docs/lab/reviews/VAL-01B.md, printed from the committed result files. Decides nothing:
statuses come from decide.py, which this script re-applies before printing.

    python validation/val01b/summarize.py crosscheck validation/val01b/crosscheck.json
    python validation/val01b/summarize.py attacks validation/val01b/result.json
    python validation/val01b/summarize.py tuning validation/val01b/tuning.json [id prefix]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if sys.path and Path(sys.path[0] or ".").resolve() == HERE:
    del sys.path[0]
if str(HERE.parents[1]) not in sys.path:
    sys.path.insert(0, str(HERE.parents[1]))

from validation.val01b import decide as D  # noqa: E402


def pct(t):
    if not t["n"]:
        return "-"
    return f"{100 * t['k'] / t['n']:.1f}% ({t['k']}/{t['n']}; {100 * t['ci95'][0]:.1f}-{100 * t['ci95'][1]:.1f})"


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print()


def crosscheck(doc):
    recs = doc["records"]
    systems = list(doc["systems"])
    print(f"code {doc['code_sha256'][:12]}, protocol commit {doc['protocol_commit'][:12]}, "
          f"seeds {doc['seed_block']}, {len(recs)} records\n")
    for source, title in (("val01", "VAL-01 failure records by class"), ("bench01", "BENCH-01 trap and control cells")):
        classes = sorted({r["class"] for r in recs if r["source"] == source})
        rows = []
        for cls in classes:
            row = [cls, sum(1 for r in recs if r["class"] == cls and r["system"] == systems[0])]
            for s in systems:
                counts = {}
                for r in recs:
                    if r["class"] == cls and r["system"] == s:
                        counts[r["status"]] = counts.get(r["status"], 0) + 1
                row.append(", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
            rows.append(row)
        print(f"### {title}\n")
        table(["class", "records"] + systems, rows)
    ref = [r for r in recs if "reference" in r]
    if ref:
        back = sum(r["reference"]["reappears"] for r in ref)
        mc = sum(r["reference"]["within_monte_carlo_error"] for r in ref)
        print(f"### Positive control: {back} of {len(ref)} failures reappear on B1; {mc} of {len(ref)} within "
              f"Monte Carlo error of VAL-01's rate\n")
        odd = [r for r in ref if not (r["reference"]["reappears"] and r["reference"]["within_monte_carlo_error"])]
        table(["record", "VAL-01", "fresh B1", "z", "reappears", "within MC"],
              [[r["id"], pct(r["reference"]["val01"]), pct(r["tiers"]["computed"]), r["reference"]["z"],
                r["reference"]["reappears"], r["reference"]["within_monte_carlo_error"]] for r in odd])
    for s in systems:
        if doc["systems"][s]["admission"] == "none":
            continue
        mine = [r for r in recs if r["system"] == s]
        fails = [r for r in mine if r["tiers"]["eligible"].get("verdict") == "FAIL"]
        print(f"### {s}: eligible path (runtime eligibility, not validated admission): {len(fails)} of {len(mine)} "
              "records FAIL\n")
        table(["record", "eligible tier", "admitted tier", "status"],
              [[r["id"], pct(r["tiers"]["eligible"]), pct(r["tiers"]["admitted"]), r["status"]] for r in fails])
        some = [r for r in mine if r["tiers"]["admitted"]["n"] and r["status"] != "not_applicable"]
        print(f"### {s}: records with at least one admitted simulation: {len(some)}\n")
        table(["record", "admitted tier", "admitted share", "status"],
              [[r["id"], pct(r["tiers"]["admitted"]),
                f"{r['tiers']['admitted']['n']}/{r['simulations']['seen']}", r["status"]] for r in some])
    bench = [r for r in recs if r["source"] == "bench01" and doc["systems"][r["system"]]["admission"] == "none"]
    if bench:
        by = {}
        for r in bench:
            c = by.setdefault(r["cell"], {"expect": r.get("expect_b1"), "FAIL": 0, "clear": 0, "inconclusive": 0, "n": 0})
            c[r["tiers"]["computed"]["verdict"] if r["tiers"]["computed"]["n"] else "inconclusive"] += 1
            c["n"] += 1
        print("### BENCH-01 cells on B1: verdicts of the computed tier against the tournament's expectation\n")
        table(["cell", "expected", "FAIL", "clear", "inconclusive"],
              [[k, v["expect"], v["FAIL"], v["clear"], v["inconclusive"]] for k, v in by.items()])


def attacks(doc):
    print(f"code {doc['code_sha256'][:12]}, protocol commit {doc['protocol_commit'][:12]}, {len(doc['records'])} records\n")
    print("### Coverage\n")
    table(["class", "attack", "cells", "records", "statuses of stat02", "worst admitted rate"],
          [[c["class"], c["title"], len(c["cells"]), c["records"],
            ", ".join(f"{k} {v}" for k, v in sorted(c["status"].items())),
            "-" if not c["worst_admitted"] else f"{c['worst_admitted']['id']}: {pct(c['worst_admitted'])} at nominal "
            f"{c['worst_admitted']['nominal']}"] for c in doc["coverage"]])
    b = doc["bonferroni"]
    print(f"### Failures: {b['failures']} records break an admitted cell; {b['survive']} survive Bonferroni over "
          f"{b['cells']} decided null records\n")
    table(["record", "admitted tier", "Bonferroni lower bound", "survives"],
          [[r["id"], pct(r), r["bonferroni_lower"], r["survives"]] for r in b["records"]])
    print("### Lost power (rejections in the planted direction over usable simulations)\n")
    table(["record", "B1", "stat02 admitted", "stat02 eligible path", "stat02 admitted share", "relative to B1"],
          [[p["id"], pct(p.get("b1", {"n": 0})), pct(p.get("stat02", {"n": 0})),
            pct(p.get("stat02_eligible_path", {"n": 0})), pct(p.get("stat02_admitted_share", {"n": 0})),
            p.get("stat02_power_relative_to_b1", "-")] for p in doc["power"]])
    print("### Admission lookup\n")
    table(["check", "finding", "severity", "observed"],
          [[c["check"], c["finding"], c["severity"] or "-", json.dumps(c["observed"])[:400]] for c in doc["lookup_checks"]])


def tuning(doc, prefix=""):
    """Compact view of the tuning scan: one line per stat02 record with admitted simulations."""
    rows = []
    for r in doc["records"]:
        if r["system"] != "stat02" or not r["id"].startswith(prefix):
            continue
        t, seen = r["tiers"], r["simulations"]["seen"]
        if not t["admitted"]["n"]:
            continue
        rows.append((t["admitted"]["k"] / t["admitted"]["n"] / r["nominal"], r["id"], t["admitted"]["k"],
                     t["admitted"]["n"], seen, t["eligible"]["k"], t["eligible"]["n"]))
    for ratio, rid, k, n, seen, ek, en in sorted(rows, reverse=True):
        print(f"{ratio:5.2f}x {rid[:92]:92s} adm {k}/{n} of {seen}  elig {ek}/{en}")


def main(argv=None):
    argv = argv or sys.argv[1:]
    doc = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    if argv[0] == "compact":            # a full tuning document reduced to counts (attacks.compact)
        from validation.val01b import attacks as attack_module
        attack_module.write_dense(attack_module.compact(doc), argv[2])
        return
    bad = [] if doc.get("compact") else D.check(doc)
    if bad:
        sys.exit("the file disagrees with decide.py:\n" + "\n".join(bad[:10]))
    if argv[0] == "crosscheck":
        crosscheck(doc)
    elif argv[0] == "attacks":
        attacks(doc)
    else:
        tuning(doc, argv[2] if len(argv) > 2 else "")


if __name__ == "__main__":
    main()
