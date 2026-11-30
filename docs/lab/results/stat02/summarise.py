"""Tables of a STAT-02 result file (`python -m lab.stat02_run`). Reads the file; nothing is simulated.

    python docs/lab/results/stat02/summarise.py docs/lab/results/stat02/report.json [section ...]

Criterion (b) of STAT-01 for a single-test cell: at least `--min` eligible simulations, the upper
end of the two-sided 95% Wilson interval of each one-sided 5% rejection rate at most 7.5%, and an
absolute mean t of at most 0.1. A family cell passes when the Wilson upper bound of its any-false
rate is at most 7.5% at a nominal 5% and at most 15% at 10%.

Three rates are kept apart everywhere: admission = eligible / usable, conditional = rejections /
eligible, unconditional = rejections of eligible trials / usable.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from lab import evaluate as E          # noqa: E402
from lab.stat02_matrix import true_null  # noqa: E402

GROUPS = (("unpredictable", ("indep", "garch", "weak", "endo", "market")),
          ("autocorrelated", ("ar",)),
          ("drift 100-400", ("drift100", "drift400")),
          ("drift 700-1400", ("drift700", "drift1400", "market_regime_drift0.003")))
BOUND = 0.075


def upper(k, n):
    return E.wilson(int(k), int(n))[1] if n else 1.0


def status(v, min_sims):
    """validated / failed / incomplete / not_eligible for one method of one cell."""
    usable, eligible, sum_t, _, up, lo = v[:6]
    if eligible == 0:
        return "not_eligible"
    if eligible < min_sims:
        return "incomplete"
    ok = upper(up, eligible) <= BOUND and upper(lo, eligible) <= BOUND and abs(sum_t / eligible) <= 0.1
    return "validated" if ok else "failed"


def group_of(kind):
    return next((g for g, kinds in GROUPS if kind in kinds), kind)


def size_table(cells, methods, min_sims, by="class"):
    """Per class and world group: validated / failed / incomplete / not eligible, worst tail, max |mean t|."""
    agg = {}
    for key, c in cells.items():
        kind = key.split("|")[0]
        if not true_null(kind, c):
            continue
        for m in methods:
            v = c["methods"].get(m)
            if not v:
                continue
            a = agg.setdefault((c[by] if by in c else key.split("|")[1], group_of(kind), m),
                               {"validated": 0, "failed": 0, "incomplete": 0, "not_eligible": 0, "tail": 0.0,
                                "mean": 0.0})
            st = status(v, min_sims)
            a[st] += 1
            if st in ("validated", "failed"):
                a["tail"] = max(a["tail"], v[4] / v[1], v[5] / v[1])
                a["mean"] = max(a["mean"], abs(v[2] / v[1]))
    lines = ["| class | worlds | " + " | ".join(methods) + " |", "|---|---|" + "---|" * len(methods)]
    for cls, grp in sorted({(k[0], k[1]) for k in agg}):
        row = []
        for m in methods:
            a = agg.get((cls, grp, m))
            row.append("-" if not a else
                       f"{a['validated']}/{a['failed']}/{a['incomplete']}/{a['not_eligible']}"
                       + (f"; {100 * a['tail']:.1f}%, {a['mean']:.2f}" if a["validated"] + a["failed"] else ""))
        lines.append(f"| {cls} | {grp} | " + " | ".join(row) + " |")
    total = {m: [0, 0, 0, 0] for m in methods}
    for (cls, grp, m), a in agg.items():
        for i, s in enumerate(("validated", "failed", "incomplete", "not_eligible")):
            total[m][i] += a[s]
    lines.append("| **all** | | " + " | ".join("/".join(str(x) for x in total[m]) for m in methods) + " |")
    return "\n".join(lines)


def power_table(cells, methods, ref="b1"):
    """Unconditional and conditional one-sided 5% power and admission, with the ratio to the reference."""
    lines = ["| cell | " + " | ".join(f"{m} uncond / cond / adm" for m in methods) + " |",
             "|---|" + "---|" * len(methods)]
    below = {m: [0, 0] for m in methods}
    for key in sorted(cells, key=lambda k: (k.split("|")[0], k.split("|")[1], int(k.split("|")[2][1:]),
                                            int(k.split("|")[3][4:]))):
        c = cells[key]["methods"]
        if ref not in c or key.split("|")[0].endswith("@0"):
            continue
        base = c[ref][4] / c[ref][0]
        row = []
        for m in methods:
            v = c.get(m)
            if not v:
                row.append("-")
                continue
            un, cond, adm = v[4] / v[0], (v[4] / v[1] if v[1] else float("nan")), v[1] / v[0]
            ratio = un / base if base > 0 else float("nan")
            if m != ref and base > 0:
                below[m][0] += ratio < 0.9
                below[m][1] += 1
            row.append(f"{100 * un:.1f} / {100 * cond:.1f} / {100 * adm:.0f}" + (f" ({ratio:.2f})" if m != ref else ""))
        lines.append(f"| {key} | " + " | ".join(row) + " |")
    lines.append("| **cells below 90% of " + ref + "** | " + " | ".join(
        "-" if m == ref else f"{below[m][0]} of {below[m][1]}" for m in methods) + " |")
    return "\n".join(lines)


def family_table(cells, designs=None):
    designs = [d for d in next(iter(cells.values())) if not designs or d in designs]
    lines = ["| cell | " + " | ".join(designs) + " |", "|---|" + "---|" * len(designs)]
    for key in sorted(cells):
        row = []
        for d in designs:
            v = cells[key][d]
            n = v["sims"]
            f5, f10 = upper(v["false05"], n), upper(v["false10"], n)
            flag = "" if f5 <= 0.075 and f10 <= 0.15 else " **F**"
            row.append(f"{100 * v['false05'] / n:.1f} / {100 * v['false10'] / n:.1f}{flag}; true "
                       f"{100 * v['true05'] / n:.1f} / {100 * v['true10'] / n:.1f}; m {v['members'] / n:.0f}")
        lines.append(f"| {key} | " + " | ".join(row) + " |")
    return "\n".join(lines)


def tournament_table(cells):
    """Per tournament cell and pipeline: true claim at the own level; any false claim at 5% / 10%."""
    lines = ["| cell | seeds | pipeline | worlds | any true (own level) | any false at 5% | at 10% |",
             "|---|---|---|---|---|---|---|"]
    for cid, entry in cells.items():
        for name, s in entry["pipelines"].items():
            own, f5, f10 = s["levels"]["own"]["any_true"], s["levels"]["0.05"]["any_false"], \
                s["levels"]["0.1"]["any_false"]
            lo, hi = E.wilson(own[0], own[1])
            flag = ""
            if entry["group"] not in ("effect", "positive_control", "open"):
                flag = "" if upper(f5[0], f5[1]) <= 0.075 and upper(f10[0], f10[1]) <= 0.15 else " **F**"
            lines.append(f"| {cid} | {entry['seeds'][0]}-{entry['seeds'][1]} | {name.replace('lab.stat02:', '')} | "
                         f"{own[1]} | {100 * own[0] / own[1]:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}] | "
                         f"{100 * f5[0] / f5[1]:.1f}% | {100 * f10[0] / f10[1]:.1f}%{flag} |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("file")
    ap.add_argument("sections", nargs="*")
    ap.add_argument("--min", type=int, default=2000)
    ap.add_argument("--methods", nargs="*")
    ap.add_argument("--by", default="class")
    a = ap.parse_args(argv)
    report = json.loads(Path(a.file).read_text("utf-8"))
    for name, sec in report["sections"].items():
        if a.sections and name not in a.sections:
            continue
        cells = sec["cells"]
        first = next(iter(cells.values()))
        print(f"\n### {name} ({sec['sims']} simulations, seeds {sec['seeds'][0]}-{sec['seeds'][1]})\n")
        if "methods" not in first:
            print("any-false at 5% / 10% (F: a Wilson upper bound above 7.5% / 15%); any-true at 5% / 10%; "
                  "admitted members\n")
            print(family_table(cells, a.methods))
            continue
        methods = a.methods or list(first["methods"])
        if name.startswith("power") or name == "flip_power":
            print(power_table(cells, methods))
        else:
            print("validated / failed / incomplete / not eligible; worst one-sided rate and largest abs mean t "
                  "of the judged cells\n")
            print(size_table(cells, methods, a.min, a.by))
    if report.get("tournament") and (not a.sections or "tournament" in a.sections):
        print("\n### tournament (F: a Wilson upper bound of the any-false rate above 7.5% / 15% in a null cell)\n")
        print(tournament_table(report["tournament"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
