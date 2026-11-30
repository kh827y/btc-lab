"""Scratch: does a skewness correction of the batch t-statistic repair responsive rules?"""
import sys
import time

import numpy as np
from scipy import stats

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import engine as G, evaluate as E, inference as I, sizemap as SZ, stat02 as S, stat02_run as R

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 400
crit = R._CRIT[0.95]


def hall(d, q):
    m = len(d) // q
    x = d[:m * q].reshape(q, m).mean(axis=1)
    mean, s = x.mean(), x.std(ddof=1)
    if s <= 0:
        return 0.0, 0.0
    t = np.sqrt(q) * mean / s
    c = x - mean
    g = (c ** 3).mean() / (c ** 2).mean() ** 1.5
    return t, t + g * t * t / (3 * np.sqrt(q)) + g * g * t ** 3 / (27 * q) + g / (6 * np.sqrt(q))


cases = [("stress", "garch", "stress", ("fb90_raw", "fb98_z90", "fb995_raw", "value_low", "x90_z90")),
         ("stat02", "endo", "endo", ("cum_z90", "cum_raw", "lag3_raw", "absr_raw"))]
t0 = time.time()
for source, kind, name, rules in cases:
    specs = [n for n in R.specset(name) if n["extensions"]["rule"] in rules and n["target"]["horizon"] in (7, 28)]
    acc = {}
    for seed in range(121_490_000, 121_490_000 + SIMS):          # scratch block, outside every section
        ds, _ = R.world(source, kind, seed, 0.0, 2500)
        cache = {}
        full = [G.compute(n, ds, cache=cache) for n in specs]
        for rows in (700, 2500):
            for n, f in zip(specs, full):
                s = SZ.head_series(n, f, rows)
                if s["valid"].sum() < 100:
                    continue
                tr = I.Trial(n, s)
                e = I.causal_bars(tr)
                q = E.batches(len(e))
                t, th = hall(e, q)
                a = acc.setdefault((n["extensions"]["rule"], n["target"]["horizon"], rows), np.zeros(7))
                a += (1, t > crit[q], t < -crit[q], th > crit[q], th < -crit[q], t, th)
    print(kind, "rule h rows | t: up lo mean | hall: up lo mean")
    for k in sorted(acc):
        a = acc[k]
        print(f"  {k[0]:10s} h{k[1]:<3d} {k[2]:5d} | {100*a[1]/a[0]:4.1f} {100*a[2]/a[0]:4.1f} {a[5]/a[0]:+.2f} | "
              f"{100*a[3]/a[0]:4.1f} {100*a[4]/a[0]:4.1f} {a[6]/a[0]:+.2f}")
print("seconds", round(time.time() - t0, 1))
