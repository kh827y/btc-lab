"""Decomposition of single-test power relative to B1 (section `power` of a STAT-02 result file).

    python docs/lab/results/stat02/decompose.py docs/lab/results/stat02/report.json

Unconditional one-sided 5% power in the planted direction, as a ratio to B1, averaged by sample
size and by horizon. Columns that a file does not hold are left out. `*_any` is the statistic of
a method on every usable trial, whether eligible or not: the difference to the method itself is
what admission costs.
"""
import json
import sys
from collections import defaultdict

report = json.load(open(sys.argv[1]))
cells = report["sections"]["power"]["cells"]
steps = [("cbt", 4), ("i1open_any", 8), ("i1open", 4), ("i1_any", 8), ("i1", 4), ("s2_any", 8), ("s2", 4),
         ("s2dual", 4), ("wb", 4)]
first = next(iter(cells.values()))["methods"]
steps = [s for s in steps if s[0].replace("_any", "") in first]
agg, below, total = defaultdict(lambda: defaultdict(list)), defaultdict(int), 0
adm = defaultdict(lambda: defaultdict(list))
for key, c in cells.items():
    kind, rule, h, rows = key.split("|")
    if kind.endswith("@0"):
        continue
    m = c["methods"]
    base = m["b1"][4] / m["b1"][0]
    total += 1
    for name, field in steps:
        src = m[name.replace("_any", "")]
        ratio = (src[field] / src[0]) / base
        for group in (rows, h, kind.split("@")[1]):
            agg[group][name].append(ratio)
        below[name] += ratio < 0.9
        adm[rows][name].append(src[1] / src[0])
print(f"{total} cells; below 90% of b1:", dict(below))
print("mean ratio".ljust(11) + "".join(s[0].ljust(11) for s in steps))
for k in ("rows700", "rows1200", "rows2500", "rows4000", "h7", "h28", "h56", "h90", "0.06", "0.12"):
    print(k.ljust(11) + "".join(f"{sum(agg[k][s[0]]) / len(agg[k][s[0]]):.3f}".ljust(11) for s in steps))
print("admission".ljust(11) + "".join(s[0].ljust(11) for s in steps))
for k in ("rows700", "rows1200", "rows2500", "rows4000"):
    print(k.ljust(11) + "".join(f"{sum(adm[k][s[0]]) / len(adm[k][s[0]]):.3f}".ljust(11) for s in steps))
# size of every method at signal-to-noise 0 (the same rules on the same worlds without the effect)
null = defaultdict(lambda: [0, 0, 0, 0.0])
for key, c in cells.items():
    if key.split("|")[0].endswith("@0"):
        for name, v in c["methods"].items():
            a = null[name]
            a[0] += v[1]; a[1] += v[4]; a[2] += v[5]; a[3] += v[2]
print("null (signal-to-noise 0), pooled over cells: upper% lower% mean t")
for name, a in null.items():
    if a[0]:
        print(f"   {name:8s} {100 * a[1] / a[0]:5.2f} {100 * a[2] / a[0]:5.2f} {a[3] / a[0]:+.3f}")
