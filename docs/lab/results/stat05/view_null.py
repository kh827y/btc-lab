"""Compact view of the true-null single-test records of one section: one line per (world, rule, rows),
horizons pooled, for one assigned class. `w` is the largest one-sided rate of a single horizon (in
percent) among horizons with at least 100 eligible simulations. Nothing is simulated.

    python docs/lab/results/stat05/view_null.py RESULT.json SECTION LABELS [CLASS] [ROWS]
"""
import json
import sys

rep = json.load(open(sys.argv[1], encoding="utf-8"))
section = rep["sections"][sys.argv[2]]
labels = sys.argv[3].split(",")
cls_want = sys.argv[4] if len(sys.argv) > 4 else "exogenous"
rows_want = int(sys.argv[5]) if len(sys.argv) > 5 else 0
pool = {}
for cell in section["cells"].values():
    if not cell["true_null"] or (rows_want and cell["bars"] != rows_want):
        continue
    for label in labels:
        g = cell["methods"].get(label, {}).get(cls_want)
        if not g:
            continue
        p = pool.setdefault((cell["world"], cell["rule"], cell["bars"]), {}).setdefault(label, [0, 0, 0, 0, 0.0, 0.0])
        p[0] += g["seen"]
        p[1] += g["eligible"]
        p[2] += g["upper"]
        p[3] += g["lower"]
        p[4] += g["sum_t"]
        if g["eligible"] >= 100:
            p[5] = max(p[5], g["upper"] / g["eligible"], g["lower"] / g["eligible"])
for key in sorted(pool):
    parts = []
    for label in labels:
        p = pool[key].get(label)
        if not p or not p[1]:
            parts.append(f"{label} 0/{p[0] if p else 0}")
            continue
        parts.append(f"{label} {p[1]}/{p[0]} {100 * p[2] / p[1]:.1f}/{100 * p[3] / p[1]:.1f} {p[4] / p[1]:+.2f} w{100 * p[5]:.0f}")
    print(f"{key[0][:12]:12s} {key[1][:13]:13s} {key[2]:4d} | " + " | ".join(parts))
