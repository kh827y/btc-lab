"""Compact view of null single-test records: one line per (world, rule, rows, method), horizons pooled,
assigned class exogenous only unless a class is named. Reads an assembled result file."""
import json
import sys

rep = json.load(open(sys.argv[1]))
want_world = sys.argv[2].split(",")
labels = sys.argv[3].split(",")
cls_want = sys.argv[4] if len(sys.argv) > 4 else "exogenous"
rows_want = int(sys.argv[5]) if len(sys.argv) > 5 else 0
pool = {}
for section in rep["sections"].values():
    if section["kind"] != "single":
        continue
    for cell in section["cells"].values():
        if cell["world"] not in want_world or not cell["true_null"]:
            continue
        if rows_want and cell["bars"] != rows_want:
            continue
        for label in labels:
            g = cell["methods"].get(label, {}).get(cls_want)
            if not g:
                continue
            p = pool.setdefault((cell["world"], cell["rule"], cell["bars"]), {}).setdefault(label, [0, 0, 0, 0, 0.0, 0.0])
            p[0] += g["seen"]; p[1] += g["eligible"]; p[2] += g["upper"]; p[3] += g["lower"]; p[4] += g["sum_t"]
            if g["eligible"] >= 200:
                p[5] = max(p[5], g["upper"] / g["eligible"], g["lower"] / g["eligible"])
for key in sorted(pool):
    parts = []
    for label in labels:
        p = pool[key].get(label)
        if not p or not p[1]:
            parts.append(f"{label} -")
            continue
        parts.append(f"{label} {p[1]}/{p[0]} {100*p[2]/p[1]:.1f}/{100*p[3]/p[1]:.1f} {p[4]/p[1]:+.2f} w{100*p[5]:.0f}")
    print(f"{key[0][:9]:9s} {key[1][:12]:12s} {key[2]:4d} | " + " | ".join(parts))
