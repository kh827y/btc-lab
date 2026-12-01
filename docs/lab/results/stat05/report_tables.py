"""Markdown tables of a STAT-05 result file for REPORT.md. Nothing is simulated and nothing is decided
here: statuses come from `lab.stat05_assess`, whose rules are those of PROTOCOL.md section 5.

    python docs/lab/results/stat05/report_tables.py RESULT.json [null|outside|hold|family|power|control ...]

Run from the repository root (the root is put on the path). Rates are in percent; `hi` is the upper
end of the two-sided 95% Wilson interval.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from lab import stat05_assess as A  # noqa: E402

METHODS = (("own", "STAT-05"), ("b1", "B1"), ("i1", "I1"), ("s2", "STAT-02"))
DESIGNS = (("own", "STAT-05"), ("b1", "B1"), ("i1", "I1"), ("tier", "STAT-02 tier"))


def pc(k, n):
    return "–" if not n else f"{100 * k / n:.1f}"


def hi(k, n):
    return "–" if not n else f"{100 * A.rate(k, n)[2]:.1f}"


def null_table(report, labels, classes, sections):
    """True-null single tests by (section, world, rows, assigned class): records by status, pooled
    one-sided rates over eligible simulations, the largest Wilson upper bound of a complete record and
    the largest absolute mean t of a complete record."""
    pool = {}
    for label, _ in labels:
        for key, cell, cls, got in A.single_records(report, label):
            section = key.split(":")[0]
            if cls not in classes or section not in sections:
                continue
            status, detail = A.single_status(got)
            p = pool.setdefault((section, cell["world"], cell["bars"], cls), {}).setdefault(
                label, {"pass": 0, "fail": 0, "incomplete": 0, "refused": 0, "e": 0, "u": 0, "l": 0, "hi": 0.0, "m": 0.0})
            p[status] += 1
            p["e"] += got["eligible"]
            p["u"] += got["upper"]
            p["l"] += got["lower"]
            if status in ("pass", "fail"):
                p["hi"] = max(p["hi"], detail["upper"][2], detail["lower"][2])
                p["m"] = max(p["m"], abs(detail["mean_t"]))
    print("| Section | World | Rows | Class | " + " | ".join(
        f"{name}: pass/fail/incomplete/refused | pooled upper/lower % | worst hi % | worst abs mean t" for _, name in labels) + " |")
    print("|---|---|---|---|" + "---|---|---|---|" * len(labels))
    for key in sorted(pool):
        cells = []
        for label, _ in labels:
            p = pool[key].get(label)
            if not p:
                cells += ["–"] * 4
                continue
            done = p["pass"] + p["fail"]
            cells += [f"{p['pass']}/{p['fail']}/{p['incomplete']}/{p['refused']}", f"{pc(p['u'], p['e'])} / {pc(p['l'], p['e'])}",
                      f"{100 * p['hi']:.1f}" if done else "–", f"{p['m']:.2f}" if done else "–"]
        print(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | " + " | ".join(cells) + " |")


def family_table(report, designs, sections=None):
    """Any false promotion of a family at 5% and 10%: count/searches (Wilson upper bound)."""
    print("| Cell | Side | " + " | ".join(f"{name} 5% | {name} 10%" for _, name in designs) + " |")
    print("|---|---|" + "---|---|" * len(designs))
    for key, cell in A.family_cells(report):
        if sections and key.split(":")[0] not in sections:
            continue
        for side in ("upper", "lower", "two_sided"):
            out = []
            for d, _ in designs:
                g = cell["designs"].get(d, {}).get(side)
                out += ["–", "–"] if not g else [f"{g[f'any_false_{a}']}/{g['seen']} ({hi(g[f'any_false_{a}'], g['seen'])})"
                                                for a in ("05", "10")]
            print(f"| {key} | {side} | " + " | ".join(out) + " |")


def power_table(report):
    """One-sided 5% rejection of the planted direction, unconditional, pooled by signal and rows."""
    pool, cells = {}, {m: [0, 0] for m, _ in METHODS}
    for key, cell in report["sections"]["power"]["cells"].items():
        if cell["true_null"]:
            continue
        kb, nb = A._power(cell, "b1")
        for m, _ in METHODS:
            k, n = A._power(cell, m)
            p = pool.setdefault((cell["world"], cell["bars"]), {}).setdefault(m, [0, 0])
            p[0] += k
            p[1] += n
            cells[m][1] += 1
            cells[m][0] += bool(n and kb and (k / n) / (kb / nb) >= A.POWER_RATIO)
    print("| World | Rows | B1 % | " + " | ".join(f"{name} / B1" for m, name in METHODS if m != "b1") + " |")
    print("|---|---|---|" + "---|" * (len(METHODS) - 1))
    for key in sorted(pool):
        b = pool[key]["b1"]
        print(f"| {key[0]} | {key[1]} | {pc(*b)} | " + " | ".join(
            f"{(pool[key][m][0] / pool[key][m][1]) / (b[0] / b[1]):.3f}" for m, _ in METHODS if m != "b1") + " |")
    print("\nCells at or above 0.9 of B1: " + ", ".join(f"{name} {cells[m][0]} of {cells[m][1]}" for m, name in METHODS if m != "b1"))
    print("\n| Family cell | Side | " + " | ".join(f"{name}: true member promoted at 10%" for _, name in DESIGNS) + " |")
    print("|---|---|" + "---|" * len(DESIGNS))
    for key, cell in A.family_cells(report):
        if not cell["designs"].get("b1", {}).get("two_sided", {}).get("any_true_10"):
            continue
        for side in ("upper", "two_sided"):
            print(f"| {key} | {side} | " + " | ".join(
                "–" if d not in cell["designs"] else f"{cell['designs'][d][side]['any_true_10']}/{cell['designs'][d][side]['seen']}"
                for d, _ in DESIGNS) + " |")


def control_table(report):
    """Tournament positive control: worlds with a true claim and with a false claim at the pipeline's level."""
    print("| Pipeline | Worlds | True claim: count, % (95% interval) | False claim: count, % (hi) |")
    print("|---|---|---|---|")
    for cid, cell in report.get("tournament", {}).items():
        for name, s in cell["pipelines"].items():
            t, f = A.rate(*s["levels"]["own"]["any_true"]), A.rate(*s["levels"]["own"]["any_false"])
            print(f"| {name} | {s['sims']} | {t[3]}, {100 * t[0]:.1f} ({100 * t[1]:.1f} – {100 * t[2]:.1f}) | "
                  f"{f[3]}, {100 * f[0]:.1f} ({100 * f[2]:.1f}) |")


if __name__ == "__main__":
    rep = json.loads(Path(sys.argv[1]).read_text("utf-8"))
    want = sys.argv[2:] or ["null", "outside", "hold", "family", "power", "control"]
    main_sections = ("map", "map_weak", "map_market", "power")
    for part in want:
        print(f"\n### {part}\n")
        if part == "null":
            null_table(rep, METHODS, ("exogenous",), main_sections)
        elif part == "outside":
            null_table(rep, METHODS[1:], ("responsive", "price_path"), main_sections)
        elif part == "hold":
            null_table(rep, (("hold", "hold"),) + METHODS[1:], ("exogenous", "responsive"), ("map_hold", "map_hold_market"))
        elif part == "family":
            family_table(rep, DESIGNS + (("hold", "hold"),))
        elif part == "power":
            power_table(rep)
        elif part == "control":
            control_table(rep)
