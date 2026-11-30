"""Descriptive tables of a STAT-03 result file that the assessment does not print.

    python -m lab.stat03_report docs/lab/results/stat03/report.json

Writes `report_tables.md` beside the result file (`<stem>_tables.md` for another file). Nothing
is simulated and nothing is decided here: every criterion is decided by `lab.stat03_assess`, whose
status of a record (`single_status`, `family_status`) is used unchanged. The tables answer the
questions of the assignment that need another grouping of the same records: detection of a
response by lag, strength and sample size; what happens to a rule whose response was not
detected; price-path rules by world; why a measurement stayed incomplete. Synthetic worlds only.
"""
import argparse
import json
from pathlib import Path

from . import stat03_assess as A


def _pct(k, n):
    if not n:
        return "–"
    lo, hi = A.E.wilson(int(k), int(n))
    return f"{100 * k / n:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}] ({int(k)}/{int(n)})"


def _panel_truth():
    from . import stat03_worlds as W3
    return {kind: W3.make(kind, 0, 400)[1]["columns"] for kind in ("resp", "respa")}


def detection(single):
    """Share of simulations classed responsive, by world, rows and column of the response panel
    (rules of one column and transform pooled over horizons), for both classifiers."""
    truth = _panel_truth()
    acc = {}
    for r in single:
        if r["section"] != "map_resp" or r["method"] not in ("s3", "s2"):
            continue
        column = "gate" if "gate" in r["rule"] else r["rule"].rsplit("_", 1)[0]
        form = "mask" if "gate" in r["rule"] else r["rule"].rsplit("_", 1)[1]
        a = acc.setdefault((r["world"], column, form, r["bars"], r["method"]), [0, 0])
        a[0] += r["seen"]
        a[1] += r["seen"] * (r["class_assigned"] == "responsive")
    out = ["| World | Column | Response | Lag | Strength | Form | Rows | This classifier | STAT-02 classifier |",
           "|---|---|---|---|---|---|---|---|---|"]
    for world, column, form, bars in sorted({k[:4] for k in acc}, key=lambda k: (k[0], k[3], k[1], k[2])):
        t = truth[world][column]
        new, old = acc.get((world, column, form, bars, "s3"), [0, 0]), acc.get((world, column, form, bars, "s2"), [0, 0])
        out.append(f"| {world} | {column} | {t['how'] or 'none (exogenous)'} | {'' if t['lag'] is None else t['lag']} | "
                   f"{'' if t['strength'] is None else t['strength']} | {form} | {bars} | {_pct(new[1], new[0])} | "
                   f"{_pct(old[1], old[0])} |")
    return out


def false_responsive(single):
    """Share of simulations in which a rule on a truly exogenous column was classed responsive."""
    acc = {}
    for r in single:
        if r["method"] in ("s3", "s2") and r["section"].startswith("map") and r["class_true"] == "exogenous":
            a = acc.setdefault((r["section"], r["world"], r["bars"], r["method"]), [0, 0])
            a[0] += r["seen"]
            a[1] += r["seen"] * (r["class_assigned"] == "responsive")
    out = ["| Section | World | Rows | This classifier | STAT-02 classifier |", "|---|---|---|---|---|"]
    for key in sorted({k[:3] for k in acc}):
        new, old = acc.get(key + ("s3",), [0, 0]), acc.get(key + ("s2",), [0, 0])
        out.append(f"| {key[0]} | {key[1]} | {key[2]} | {_pct(new[1], new[0])} | {_pct(old[1], old[0])} |")
    return out


def _tally(records):
    t = {"valid": 0, "failed": 0, "incomplete": 0, "tail": 0.0, "mean": 0.0, "n": 0}
    for r in records:
        s = A.single_status(r)
        t[s] += 1
        if s != "incomplete":
            n = r["eligible"]
            t["tail"] = max(t["tail"], r["upper"] / n, r["lower"] / n)
            t["mean"] = max(t["mean"], abs(r["sum_t"] / n))
            t["n"] += 1
    return t


def _row(label, t):
    done = f"{100 * t['tail']:.1f}% | {t['mean']:.2f}" if t["n"] else "– | –"
    return f"| {label} | {t['valid']} | {t['failed']} | {t['incomplete']} | {done} |"


def by_truth(single, method="s3"):
    """Criterion (b) of one method by (true class, assigned class) and section."""
    groups = {}
    for r in single:
        if r["method"] == method and r["true_null"] and not r["section"].startswith("path"):
            groups.setdefault((str(r["class_true"]), r["class_assigned"], r["section"]), []).append(r)
    out = ["| True class -> assigned class, section | Valid | Failed | Incomplete | Worst tail (complete) | Worst abs. mean t |",
           "|---|---|---|---|---|---|"]
    for key in sorted(groups):
        out.append(_row(f"{key[0]} -> {key[1]}, `{key[2]}`", _tally(groups[key])))
    return out


def price_paths(single):
    """Criterion (b) of price-path records by world and method."""
    groups = {}
    for r in single:
        if r["section"].startswith("path") and r["true_null"] and r["method"] in ("s3", "s2flip", "s2", "i1", "b1"):
            groups.setdefault((r["world"], r["method"]), []).append(r)
    out = ["| World, method | Valid | Failed | Incomplete | Worst tail (complete) | Worst abs. mean t |", "|---|---|---|---|---|---|"]
    for key in sorted(groups):
        out.append(_row(f"{key[0]}, `{key[1]}`", _tally(groups[key])))
    return out


def price_records(single):
    """Every price-path record of the candidate in a null world."""
    out = ["| World | Rule | h | Rows | Seen | Eligible | Dropped | Upper tail | Lower tail | Mean t | Status |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = [r for r in single if r["section"].startswith("path") and r["true_null"] and r["method"] == "s3"]
    for r in sorted(rows, key=lambda r: (r["world"], r["rule"], r["bars"], r["horizon"])):
        n = r["eligible"]
        out.append(f"| {r['world']} | {r['rule']} | {r['horizon']} | {r['bars']} | {r['seen']} | {n} | {r['dropped']} | "
                   f"{_pct(r['upper'], n)} | {_pct(r['lower'], n)} | {'–' if not n else format(r['sum_t'] / n, '+.3f')} | "
                   f"{A.single_status(r)} |")
    return out


def incomplete(single, method="s3"):
    """Why records of true nulls are incomplete: the class of the rule was split between records,
    or the method refused too many simulations."""
    cells = {}
    for r in single:
        if r["method"] == method and r["true_null"]:
            cells.setdefault((r["section"], r["world"], r["rule"], r["horizon"], r["bars"]), []).append(r)
    acc = {}
    for key, records in cells.items():
        seen = sum(r["seen"] for r in records)
        for r in records:
            if A.single_status(r) != "incomplete":
                continue
            share = r["seen"] / seen if seen else 0.0
            why = ("class split: the record holds less than 80% of the simulations of its rule" if share < 0.8 else
                   "eligibility: the record holds the rule and too few simulations were eligible")
            a = acc.setdefault((key[0], r["class_assigned"], why), [0, 0, 0])
            a[0] += 1
            a[1] += r["seen"]
            a[2] += r["eligible"]
    out = ["| Section | Assigned class | Reason | Records | Simulations seen | Eligible |", "|---|---|---|---|---|---|"]
    for key in sorted(acc):
        out.append(f"| {key[0]} | {key[1]} | {key[2]} | {acc[key][0]} | {acc[key][1]} | {acc[key][2]} |")
    return out


def dropped(single, method="s3"):
    acc = {}
    for r in single:
        if r["method"] == method:
            kind = "price path" if r["section"].startswith("path") else "batch"
            a = acc.setdefault(kind, {"seen": 0, "eligible": 0})
            a["seen"] += r["seen"]
            a["eligible"] += r["eligible"]
            for reason, k in r["dropped"].items():
                a[reason] = a.get(reason, 0) + k
    out = ["| Test | Simulations seen | Eligible | Dropped, by reason |", "|---|---|---|---|"]
    for kind, a in sorted(acc.items()):
        rest = ", ".join(f"{k}: {v}" for k, v in sorted(a.items()) if k not in ("seen", "eligible"))
        out.append(f"| {kind} | {a['seen']} | {a['eligible']} | {rest} |")
    return out


def family_pairs(family):
    """Every null family cell: the candidate beside the frozen STAT-02 test on the same searches."""
    cells = {}
    for r in family:
        if r["true_null"] and r["method"] in ("s3", "tier"):
            cells.setdefault((r["section"], r["world"], r["family"], r["bars"]), {})[r["method"]] = r
    out = ["| Section | World | Family | Rows | Searches | s3: any false 5% | 10% | members | verdict | tier: any false 5% | 10% | "
           "members | verdict |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for key in sorted(cells):
        parts = []
        for m in ("s3", "tier"):
            r = cells[key].get(m)
            if not r:
                parts.append("– | – | – | –")
                continue
            n = r["seen"]
            parts.append(f"{_pct(r['any_false_05'], n)} | {_pct(r['any_false_10'], n)} | "
                         f"{r['admitted_members'] / n:.1f} of {r['size']} | {A.verdict(*A.family_status(r))}")
        n = next(iter(cells[key].values()))["seen"]
        out.append(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {n} | " + " | ".join(parts) + " |")
    return out


def tables(result):
    single, family, _ = A.collect(result)
    parts = [f"# STAT-03 descriptive tables: suite `{result['suite']}`, scale {result['scale']:g}", "",
             "Built by `python -m lab.stat03_report` from the result file; nothing here is typed by hand and "
             "nothing here decides a criterion (`assessment.md` does). Synthetic worlds only.", "",
             f"Method `{result['method']}`, code `{result['code_sha256'][:16]}…`, protocol commit "
             f"`{result['protocol_commit']}`, run complete: {result.get('complete')}.", ""]
    for title, body in (
            ("1. Detection of a response by the classifier (response panel, truth recorded)", detection(single)),
            ("2. Exogenous columns classed responsive", false_responsive(single)),
            ("3. Criterion (b) of the candidate by true and assigned class (rules that read a column)", by_truth(single)),
            ("4. The same for the frozen STAT-02 candidate, under its own classifier", by_truth(single, "s2")),
            ("5. Price-path rules by world and method", price_paths(single)),
            ("6. Every price-path record of the candidate", price_records(single)),
            ("7. Why records of the candidate are incomplete", incomplete(single)),
            ("8. Simulations seen, eligible and dropped (candidate)", dropped(single)),
            ("9. Null family cells: candidate and frozen STAT-02 test on the same searches", family_pairs(family))):
        parts += [f"## {title}", ""] + body + [""]
    return "\n".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat03_report", description=__doc__.split("\n")[0])
    ap.add_argument("result")
    a = ap.parse_args(argv)
    path = Path(a.result)
    stem = "report" if path.stem == "report" else path.stem
    target = path.parent / f"{stem}_tables.md"
    target.write_text(tables(json.loads(path.read_text("utf-8"))), encoding="utf-8", newline="\n")
    print(json.dumps({"written": target.name}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
