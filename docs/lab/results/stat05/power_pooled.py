"""Pooled power as a ratio to B1 from a result file of lab.stat05_run. Nothing is simulated.

    python docs/lab/results/stat05/power_pooled.py RESULT.json [SECTION]

One-sided 5% rejection of the planted direction, unconditional (eligible and rejected over seen),
pooled over the cells of a group, as a ratio to the same for B1; in brackets the share of eligible
simulations in percent. Then the number of single cells at or above 0.9 of B1.
"""
import json
import sys

rep = json.load(open(sys.argv[1], encoding="utf-8"))
cells = [c for c in rep["sections"][sys.argv[2] if len(sys.argv) > 2 else "power"]["cells"].values()
         if not c["true_null"]]
labels = sorted({m for c in cells for m in c["methods"]})


def count(c, m):
    by = c["methods"].get(m, {})
    return [sum(g[k] for g in by.values()) for k in ("upper", "seen", "eligible")]


def tot(group):
    acc = {}
    for c in cells:
        for m in labels:
            a = acc.setdefault(group(c), {}).setdefault(m, [0, 0, 0])
            for i, v in enumerate(count(c, m)):
                a[i] += v
    return acc


for name, group in (("world,rows", lambda c: (c["world"], c["bars"])), ("rows,horizon", lambda c: (c["bars"], c["horizon"])),
                    ("rows,rule", lambda c: (c["bars"], c["rule"]))):
    print("#", name)
    for key, by in sorted(tot(group).items()):
        b1 = by["b1"][0]
        print(key, f"b1 {100 * b1 / by['b1'][1]:.1f}% |",
              " ".join(f"{m} {by[m][0] / b1:.3f}({100 * by[m][2] / by[m][1]:.0f})" for m in labels if m != "b1"))
print("# cells at or above 0.9 of B1")
for m in labels:
    if m != "b1":
        good = sum(1 for c in cells if count(c, "b1")[0] and count(c, m)[0] / count(c, "b1")[0] >= 0.9)
        print(m, good, "of", len(cells))
