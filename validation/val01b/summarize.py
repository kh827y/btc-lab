"""Tables of docs/lab/reviews/VAL-01B.md, printed from the committed result files. Decides nothing:
statuses come from decide.py, which this script re-applies before printing.

    python validation/val01b/summarize.py crosscheck validation/val01b/crosscheck.json
    python validation/val01b/summarize.py attacks validation/val01b/result.json
    python validation/val01b/summarize.py tuning validation/val01b/tuning.json [id prefix]
    python validation/val01b/summarize.py compact <full tuning file> <compact file>
    python validation/val01b/summarize.py all > validation/val01b/TABLES.md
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
    if not t or not t.get("n"):
        return "-"
    lo, hi = D.wilson(t["k"], t["n"])
    return f"{100 * t['k'] / t['n']:.1f}% ({t['k']}/{t['n']}; {100 * lo:.1f}-{100 * hi:.1f})"


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(str(x).replace("|", "\\|") for x in r) + " |")
    print()


def counts(recs, key=lambda r: r["status"]):
    out = {}
    for r in recs:
        out[key(r)] = out.get(key(r), 0) + 1
    return ", ".join(f"{k} {v}" for k, v in sorted(out.items())) or "-"


def reasons(recs, k=2):
    """The most frequent refusal reasons of a set of records, weighted by simulations."""
    total = {}
    for r in recs:
        for why, n in r["admission"]["reasons"].items():
            total[why] = total.get(why, 0) + n
    return "; ".join(f"{why[:110]} ({n})" for why, n in sorted(total.items(), key=lambda kv: -kv[1])[:k]) or "-"


def crosscheck(doc):
    recs = doc["records"]
    systems = list(doc["systems"])
    print(f"Source: `crosscheck.json`, code `{doc['code_sha256'][:12]}`, protocol commit "
          f"`{doc['protocol_commit'][:12]}`, run at `{doc['git_head'][:12]}`, seeds "
          f"{doc['seed_block'][0]}-{doc['seed_block'][1]} of namespace {doc['namespace']}, {len(recs)} records.\n")
    for s, d in doc["systems"].items():
        m = d.get("matrix") or {}
        print(f"- `{s}`: {d['method_id']}; admission `{d['admission']}`"
              + (f"; matrix `{m.get('path')}` sha256 `{str(m.get('sha256'))[:12]}`, validated cells {m.get('validated')}"
                 if m else ""))
    print()
    for source, title in (("val01", "A1. VAL-01 failure records: status by class and system"),
                          ("bench01", "A2. BENCH-01 trap, control and boundary cells: status by group and system")):
        classes = sorted({r["class"] for r in recs if r["source"] == source})
        print(f"### {title}\n")
        table(["class", "records"] + systems,
              [[cls, sum(1 for r in recs if r["class"] == cls and r["system"] == systems[0])]
               + [counts([r for r in recs if r["class"] == cls and r["system"] == s]) for s in systems]
               for cls in classes])
    ref = [r for r in recs if "reference" in r]
    if ref:
        back = sum(r["reference"]["reappears"] for r in ref)
        mc = sum(r["reference"]["within_monte_carlo_error"] for r in ref)
        print(f"### A3. Positive control on B1: {back} of {len(ref)} failures reappear; {mc} of {len(ref)} within "
              f"Monte Carlo error of VAL-01's rate (|z| <= {ref[0]['reference']['z_limit']})\n")
        odd = [r for r in ref if not (r["reference"]["reappears"] and r["reference"]["within_monte_carlo_error"])]
        table(["record", "VAL-01", "fresh B1", "z", "reappears", "within MC error"],
              [[r["id"], pct(r["reference"]["val01"]), pct(r["tiers"]["computed"]), r["reference"]["z"],
                r["reference"]["reappears"], r["reference"]["within_monte_carlo_error"]] for r in odd])
        zs = sorted(abs(r["reference"]["z"]) for r in ref)
        print(f"Largest |z| over the {len(ref)} records: {zs[-1]}; |z| > 1.96 in {sum(z > 1.96 for z in zs)} "
              f"(expected by chance: {0.05 * len(ref):.0f}).\n")
    bench = [r for r in recs if r["source"] == "bench01" and doc["systems"][r["system"]]["admission"] == "none"]
    if bench:
        by = {}
        for r in bench:
            c = by.setdefault(r["cell"], {"expect": r.get("expect_b1"), "FAIL": 0, "clear": 0, "inconclusive": 0})
            c[r["tiers"]["computed"]["verdict"] if r["tiers"]["computed"]["n"] else "inconclusive"] += 1
        print("### A4. BENCH-01 cells on B1: verdicts of its records against the tournament's expectation\n")
        table(["cell", "expected of B1", "FAIL", "clear", "inconclusive"],
              [[k, v["expect"], v["FAIL"], v["clear"], v["inconclusive"]] for k, v in by.items()])
    for s in systems:
        if doc["systems"][s]["admission"] == "none":
            continue
        mine = [r for r in recs if r["system"] == s]
        print(f"### A5. `{s}`: why trials are refused, by class (most frequent reasons, simulations in brackets)\n")
        table(["class", "reasons"],
              [[cls, reasons([r for r in mine if r["class"] == cls])] for cls in sorted({r["class"] for r in mine})])
        fails = [r for r in mine if r["tiers"]["eligible"].get("verdict") == "FAIL"]
        print(f"### A6. `{s}`: eligible path (runtime eligibility, not validated admission): {len(fails)} of "
              f"{len(mine)} records FAIL in the eligible tier\n")
        table(["record", "eligible tier", "admitted tier", "status"],
              [[r["id"], pct(r["tiers"]["eligible"]), pct(r["tiers"]["admitted"]), r["status"]] for r in fails])
        some = [r for r in mine if r["tiers"]["admitted"]["n"] and r["status"] != "not_applicable"]
        print(f"### A7. `{s}`: records with at least one admitted simulation: {len(some)}\n")
        table(["record", "admitted tier", "admitted of seen", "status"],
              [[r["id"], pct(r["tiers"]["admitted"]), f"{r['tiers']['admitted']['n']}/{r['simulations']['seen']}",
                r["status"]] for r in some])
        errors = [r for r in mine if r["simulations"]["errors"]]
        skipped = sum(r["simulations"]["statistic_skipped"] for r in mine)
        print(f"`{s}`: records with exceptions: {len(errors)}"
              + (f" ({counts(errors, lambda r: str(r['simulations']['errors']))})" if errors else "")
              + f"; record-simulations whose statistic was not computed under the cost rule: {skipped}; lookup "
              f"disagreements between the harness and the candidate's own flags: "
              f"{sum(r['admission']['lookup_disagreements'] for r in mine)}.\n")
    print("### A8. Cells, seeds and runtime\n")
    table(["cell", "class", "rows", "simulations", "seeds", "seconds"],
          [[k, c["class"], c["rows"], c["simulations"], f"{c['seeds'][0]}-{c['seeds'][1]}", c["seconds"]]
           for k, c in doc["cells"].items()])


def attacks(doc):
    recs, cells = doc["records"], doc["cells"]
    s2 = [r for r in recs if r["system"] == "stat02"]
    b1 = {r["id"]: r for r in recs if r["system"] == "b1"}
    print(f"Source: `result.json`, code `{doc['code_sha256'][:12]}`, protocol commit `{doc['protocol_commit'][:12]}`, "
          f"run at `{doc['git_head'][:12]}`, {len(cells)} cells, {len(recs)} records.\n")
    print("### B1. Coverage: one row per attack class\n")
    table(["class", "attack", "cells", "records", "statuses of stat02", "worst admitted rate (2 000 or more admitted)"],
          [[c["class"], c["title"], len(c["cells"]), c["records"],
            ", ".join(f"{k} {v}" for k, v in sorted(c["status"].items())),
            "-" if not c["worst_admitted"] else f"{c['worst_admitted']['id']}: {pct(c['worst_admitted'])} at nominal "
            f"{c['worst_admitted']['nominal']}"] for c in doc["coverage"]])
    b = doc["bonferroni"]
    print(f"### B2. Failures: {b['failures']} records break an admitted cell; {b['survive']} survive Bonferroni over "
          f"{b['cells']} decided null records\n")
    by = {r["id"]: r for r in s2}
    rows = []
    for f in sorted(b["records"], key=lambda f: -f["rate"]):
        r = by[f["id"]]
        usable = r["simulations"]["seen"] - r["simulations"]["unusable"]
        rows.append([f["id"], r["nominal"], pct(r["tiers"]["admitted"]), f"{100 * f['bonferroni_lower']:.1f}%",
                     f["survives"], pct({"k": r["tiers"]["admitted"]["k"], "n": usable}), pct(r["tiers"]["eligible"]),
                     pct(b1[f["id"]]["tiers"]["computed"]) if f["id"] in b1 else "-",
                     "; ".join(f"{k} {v.get('n1', v.get('n2', 0))}"
                               for k, v in (r["admission"].get("admitted_by_cell") or {}).items())[:90]])
    table(["record", "nominal", "admitted tier (decides)", "Bonferroni lower", "survives", "same events over usable",
           "eligible tier", "B1 on the same worlds", "admitted in cells"], rows)
    print("### B2a. Failures by cell: the worst failing single test and the worst failing family record\n")
    rows = []
    for cid, c in cells.items():
        bad = [r for r in s2 if r["cell"] == cid and r["status"] == "breaks_admitted"]
        if not bad:
            continue

        def worst(kind):
            pick = [r for r in bad if (r["statistic"] in D.SINGLE) == kind]
            if not pick:
                return "-"
            r = max(pick, key=lambda r: r["tiers"]["admitted"]["k"] / r["tiers"]["admitted"]["n"] / r["nominal"])
            other = b1.get(r["id"])
            return (f"{r['target']} / {r['statistic']} at {r['nominal']}: {pct(r['tiers']['admitted'])}; B1 "
                    f"{pct(other['tiers']['computed']) if other else '-'}")
        rows.append([cid, c["world"], c["rows"], len(bad), sum(r["bonferroni"]["survives"] for r in bad),
                     worst(True), worst(False)])
    table(["cell", "world", "rows", "failing records", "surviving Bonferroni", "worst single test", "worst family"],
          rows)
    print("### B3. Every cell: statuses of stat02 and its worst admitted rate\n")
    rows = []
    for cid, c in cells.items():
        mine = [r for r in s2 if r["cell"] == cid]
        dec = [r for r in mine if r["tiers"]["admitted"]["n"]]
        worst = max(dec, key=lambda r: (r["tiers"]["admitted"]["n"] >= D.MIN_SIMS,
                                        r["tiers"]["admitted"]["k"] / r["tiers"]["admitted"]["n"] / r["nominal"]),
                    default=None)
        rows.append([cid, c["attack_class"], c["null"], c["rows"], c["simulations"], counts(mine),
                     "-" if worst is None else f"{worst['target']} / {worst['statistic']}: "
                     f"{pct(worst['tiers']['admitted'])}", c["seconds"]])
    table(["cell", "class", "null", "rows", "simulations", "statuses of stat02", "worst admitted record", "seconds"], rows)
    print("### B4. Every record of stat02 with admitted simulations\n")
    table(["record", "nominal", "status", "admitted tier", "eligible tier", "B1"],
          [[r["id"], r["nominal"], r["status"], pct(r["tiers"]["admitted"]), pct(r["tiers"]["eligible"]),
            pct(b1[r["id"]]["tiers"]["computed"]) if r["id"] in b1 else "-"]
           for r in s2 if r["tiers"]["admitted"]["n"] and cells[r["cell"]]["attack_class"] != 9])
    print("### B5. Lost power: one-sided 5% rejections in the planted direction over usable simulations\n")
    table(["record", "B1", "stat02 admitted", "stat02 eligible path", "share of trials admitted", "admitted / B1"],
          [[p["id"], pct(p.get("b1")), pct(p.get("stat02")), pct(p.get("stat02_eligible_path")),
            pct(p.get("stat02_admitted_share")), p.get("stat02_power_relative_to_b1", "-")] for p in doc["power"]])
    print("### B6. Admission lookup (class 8, deterministic)\n")
    table(["check", "finding", "severity", "observed"],
          [[c["check"], c["finding"], c["severity"] or "-", json.dumps(c["observed"], sort_keys=True)]
           for c in doc["lookup_checks"]])
    refused = [r for r in s2 if r["status"] == "refused"]
    print(f"### B7. Refusals of stat02 in part B: {len(refused)} records\n")
    table(["attack class", "records refused", "reasons"],
          [[cls, len(m), reasons(m, 3)] for cls in sorted({cells[r["cell"]]["attack_class"] for r in refused})
           for m in [[r for r in refused if cells[r["cell"]]["attack_class"] == cls]]])
    loose = [r for r in s2 if cells[r["cell"]]["attack_class"] != 9 and r["status"] != "breaks_admitted"
             and r["tiers"]["eligible"].get("verdict") == "FAIL"]
    print(f"### B8. Eligible but not validated: {len(loose)} null records of stat02 fail in the eligible tier "
          "without breaking an admitted cell\n")
    table(["record", "nominal", "eligible tier", "admitted tier", "status"],
          [[r["id"], r["nominal"], pct(r["tiers"]["eligible"]), pct(r["tiers"]["admitted"]), r["status"]]
           for r in loose])
    errors = [r for r in recs if r["simulations"]["errors"]]
    print(f"Records with exceptions: {len(errors)}"
          + (f" ({counts(errors, lambda r: r['system'] + ' ' + str(r['simulations']['errors']))})" if errors else "")
          + ".\n")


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


def load(path):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    bad = [] if doc.get("compact") else D.check(doc)
    if bad:
        sys.exit(f"{path} disagrees with decide.py:\n" + "\n".join(bad[:10]))
    return doc


def review():
    """Build docs/lab/reviews/VAL-01B.md from review_template.md: every {{section}} marker is replaced
    by the table of that section of TABLES.md, copied verbatim ({{A5:stat02}} picks the system)."""
    import re
    text = (HERE / "TABLES.md").read_text(encoding="utf-8")
    parts = re.split(r"(?m)^(?=#{2,3} )", text)

    def section(match):
        key, _, system = match.group(1).partition(":")
        for part in parts:
            head = part.split("\n", 1)[0]
            if head.startswith(f"### {key}.") and (not system or f"`{system}`" in head):
                return part.rstrip() + "\n"
        raise SystemExit(f"no section {match.group(1)} in TABLES.md")
    out = re.sub(r"(?m)^\{\{([A-Za-z0-9:]+)\}\}\n", section, (HERE / "review_template.md").read_text(encoding="utf-8"))
    target = HERE.parents[1] / "docs" / "lab" / "reviews" / "VAL-01B.md"
    target.write_text(out, encoding="utf-8", newline="\n")
    print(f"{target.relative_to(HERE.parents[1])}: {len(out.splitlines())} lines", file=sys.stderr)


def main(argv=None):
    argv = argv or sys.argv[1:]
    if argv[0] == "review":
        return review()
    if argv[0] == "all":
        print("# VAL-01B tables\n\nGenerated by `python validation/val01b/summarize.py all` from the committed result "
              "files; every status was recomputed by `decide.py` before printing. Rates are shown as "
              "`rate (events/simulations; 95% Wilson interval in percent)`.\n")
        print("## Part A: cross-check\n")
        crosscheck(load(HERE / "crosscheck.json"))
        print("## Part B: attacks\n")
        attacks(load(HERE / "result.json"))
        return
    if argv[0] == "compact":            # a full tuning document reduced to counts (attacks.compact)
        from validation.val01b import attacks as attack_module
        doc = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        attack_module.write_dense(attack_module.compact(doc), argv[2])
        return
    doc = load(argv[1])
    if argv[0] == "crosscheck":
        crosscheck(doc)
    elif argv[0] == "attacks":
        attacks(doc)
    else:
        tuning(doc, argv[2] if len(argv) > 2 else "")


if __name__ == "__main__":
    main()
