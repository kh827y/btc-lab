"""Pooled power ratios to B1 by (world, rows) and by horizon from an assembled result."""
import json
import sys

rep = json.load(open(sys.argv[1]))
cells = rep["sections"]["power"]["cells"].values()
labels = sorted({m for c in cells for m in c["methods"]})


def tot(group):
    acc = {}
    for c in cells:
        if c["world"].endswith("@0"):
            continue
        key = group(c)
        for m in labels:
            by = c["methods"].get(m, {})
            a = acc.setdefault(key, {}).setdefault(m, [0, 0, 0])
            a[0] += sum(g["upper"] for g in by.values())
            a[1] += sum(g["seen"] for g in by.values())
            a[2] += sum(g["eligible"] for g in by.values())
    return acc


for name, group in (("world,rows", lambda c: (c["world"], c["bars"])), ("rows,horizon", lambda c: (c["bars"], c["horizon"])),
                    ("rows,rule", lambda c: (c["bars"], c["rule"]))):
    print("#", name)
    for key, by in sorted(tot(group).items()):
        b1 = by["b1"][0]
        print(key, f"b1 {100*b1/by['b1'][1]:.1f}% |",
              " ".join(f"{m} {by[m][0]/b1:.3f}({100*by[m][2]/by[m][1]:.0f})" for m in labels if m != "b1"))
