"""List the cells of a dumped script that fail the tuning reading of criterion (b) for a method.

    python fails.py <dump> <method> [other methods to print beside it]
"""
import json
import sys

import common as C
from common import R2

name, method = sys.argv[1], sys.argv[2]
beside = sys.argv[3].split(",") if len(sys.argv) > 3 else []
records = json.loads((C.WORK / f"{name}.json").read_text("utf-8"))
cells = {}
for r in records:
    cells.setdefault((r["world"], r["rule"], r["horizon"], r["bars"], r["class_assigned"]), {})[r["method"]] = r


def line(r):
    n = r["eligible"]
    return f"{n:5d} {100 * r['upper'] / n:4.1f} {100 * r['lower'] / n:4.1f} {r['sum_t'] / n:+.2f}" if n else " " * 21


print(f"{'world':10s} {'rule':12s} {'h':>2s} {'rows':>4s} {'cls':4s}|" + "|".join(f"{m:>5s} n  up  lo  mean" for m in [method] + beside))
for key in sorted(cells):
    r = cells[key].get(method)
    if r is None or r["eligible"] < 1800 or not r["true_null"]:
        continue
    n = r["eligible"]
    ok = (R2.rate(r["upper"], n)[2] <= 0.075 and R2.rate(r["lower"], n)[2] <= 0.075 and abs(r["sum_t"] / n) <= 0.1)
    if not ok:
        print(f"{key[0][:10]:10s} {key[1][:12]:12s} {key[2]:2d} {key[3]:4d} {key[4][:4]:4s}|"
              + "|".join(line(cells[key][m]) if m in cells[key] else " " * 21 for m in [method] + beside))
