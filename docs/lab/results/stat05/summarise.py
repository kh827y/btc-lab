"""Print compact tables from a STAT-05 result file (tuning or report). Nothing is simulated.

    python docs/lab/results/stat05/summarise.py RESULT.json [single|family|power|tournament] [filter]
"""
import json
import sys

from lab import evaluate as E


def pct(k, n):
    return f"{100 * k / n:4.1f}" if n else "  - "


def hi(k, n):
    return f"{100 * E.wilson(int(k), int(n))[1]:4.1f}" if n else "  - "


def single(report, want=""):
    for name, section in report["sections"].items():
        if section["kind"] != "single" or name == "power":
            continue
        # pooled over horizons: world | rule | rows | method/class -> counts
        pool = {}
        for cell in section["cells"].values():
            if not cell["true_null"]:
                continue
            for label, by in cell["methods"].items():
                for cls, g in by.items():
                    key = (cell["world"], cell["rule"], cell["bars"], label, cls)
                    p = pool.setdefault(key, [0, 0, 0, 0, 0.0, 0, 0.0])
                    p[0] += g["seen"]; p[1] += g["eligible"]; p[2] += g["upper"]; p[3] += g["lower"]
                    p[4] += g["sum_t"]; p[5] = max(p[5], max(g["upper"], g["lower"]) / max(g["eligible"], 1))
                    p[6] = max(p[6], abs(g["sum_t"]) / max(g["eligible"], 1), key=abs)
        print(f"## {name}  (null cells; horizons pooled; worst = largest one-sided rate / |mean t| of a single horizon)")
        last = None
        for key in sorted(pool):
            world, rule, rows, label, cls = key
            p = pool[key]
            if want and want not in f"{world}|{rule}|{label}":
                continue
            if p[1] == 0:
                continue
            head = f"{world:12s} {rule:17s} {rows:5d}"
            print(f"{head if head != last else ' ' * len(head)} {label:5s} {cls[:4]:4s} el {p[1]:5d}/{p[0]:5d} "
                  f"up {pct(p[2], p[1])} lo {pct(p[3], p[1])} mt {p[4] / p[1]:+.2f} worst {100 * p[5]:4.1f} {p[6]:.2f}")
            last = head


def power(report, want=""):
    section = report["sections"].get("power")
    if not section:
        return
    print("## power: unconditional one-sided 5% rejection of the planted direction (eligible and rejected / seen)")
    rows = {}
    for cell in section["cells"].values():
        for label, by in cell["methods"].items():
            seen = sum(g["seen"] for g in by.values())
            up = sum(g["upper"] for g in by.values())
            rows.setdefault((cell["world"], cell["rule"], cell["bars"], cell["horizon"]), {})[label] = (up, seen)
    for key in sorted(rows):
        if want and want not in "|".join(map(str, key)):
            continue
        b1 = rows[key].get("b1", (0, 0))
        text = " ".join(f"{label} {pct(*v)}" + (f" ({v[0] / b1[0]:.2f})" if label != "b1" and b1[0] else "")
                        for label, v in sorted(rows[key].items()))
        print(f"{key[0]:12s} {key[1]:7s} rows {key[2]:4d} h{key[3]:<2d} {text}")


def family(report, want=""):
    for name, section in report["sections"].items():
        if section["kind"] != "family":
            continue
        print(f"## {name}: searches with a false / true promotion at 5% and 10%; members = mean admitted")
        for key, cell in sorted(section["cells"].items()):
            if want and want not in key:
                continue
            for design, by in sorted(cell["designs"].items()):
                for side, g in by.items():
                    n = g["seen"]
                    print(f"{key[:40]:40s} {design:5s} {side[:5]:5s} n {n:4d} false {pct(g['any_false_05'], n)}/"
                          f"{pct(g['any_false_10'], n)} (hi {hi(g['any_false_05'], n)}/{hi(g['any_false_10'], n)}) "
                          f"true {pct(g['any_true_05'], n)}/{pct(g['any_true_10'], n)} "
                          f"members {g['admitted_members'] / max(n, 1):5.1f} draws {g['draws'] / max(n, 1):4.0f}")


def tournament(report, want=""):
    for cid, cell in report.get("tournament", {}).items():
        if want and want not in cid:
            continue
        print(f"## tournament {cid} seeds {cell['seeds']}")
        for name, s in cell["pipelines"].items():
            parts = []
            for level, v in s["levels"].items():
                parts.append(f"{level}: false {pct(*v['any_false'])} true {pct(*v['any_true'])}")
            print(f"{name[-28:]:28s} n {s['sims']:4d} tested {s['tested_mean']:5.1f} " + " | ".join(parts)
                  + f" [{s.get('elapsed_s')} s]")


if __name__ == "__main__":
    rep = json.load(open(sys.argv[1], encoding="utf-8"))
    what = sys.argv[2] if len(sys.argv) > 2 else "all"
    flt = sys.argv[3] if len(sys.argv) > 3 else ""
    for name, fn in (("single", single), ("power", power), ("family", family), ("tournament", tournament)):
        if what in ("all", name):
            fn(rep, flt)
