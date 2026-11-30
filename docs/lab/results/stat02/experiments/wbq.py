"""Scratch: within-block centring with longer blocks for responsive rules: size and retained signal."""
import sys
import time

import numpy as np

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import engine as G, evaluate as E, inference as I, sizemap as SZ, stat02_run as R, markets as M

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 400
crit = R._CRIT[0.95]


def qcap(n_bars, cap, floor):
    return int(min(cap, max(4, n_bars // floor)))


METHODS = {"cbt": lambda tr: I.causal_batch_t(tr),
           "wb40": lambda tr: I.within_block(tr),
           "wb20": lambda tr: I.within_block(tr, qcap(tr.hi - tr.lo, 20, 80)),
           "wb12": lambda tr: I.within_block(tr, qcap(tr.hi - tr.lo, 12, 120))}
cases = [("stress", "garch", 0.0, "stress", ("fb90_raw", "fb98_z90", "fb995_raw", "value_low"), 2500),
         ("stress", "drift400", 0.0, "stress", ("fb90_raw", "fb98_z90", "fb995_raw"), 2500),
         ("stat02", "endo", 0.0, "endo", ("cum_z90", "cum_raw", "lag3_raw", "absr_raw"), 2500),
         ("market", (), 0.0, "market", ("flow raw>0", "flow z90>0", "lev z90>0", "val z90>0", "val raw>0"), 2500),
         ("lab", "linear", 0.12, "power", ("f2_z90", "f2_raw"), 2500)]
t0 = time.time()
for source, kind, beta, name, rules, n_total in cases:
    specs = [n for n in R.specset(name) if n["extensions"]["rule"] in rules and n["target"]["horizon"] in (7, 28)]
    acc = {}
    for seed in range(121_491_000, 121_491_000 + SIMS):          # scratch block, outside every section
        ds, _ = R.world(source, kind, seed, beta, n_total)
        cache = {}
        full = [G.compute(n, ds, cache=cache) for n in specs]
        for rows in (700, 2500):
            for n, f in zip(specs, full):
                s = SZ.head_series(n, f, rows)
                if s["valid"].sum() < 100 or s["p"][s["valid"]].std() == 0:
                    continue
                tr = I.Trial(n, s)
                a = acc.setdefault((n["extensions"]["rule"], rows), np.zeros((len(METHODS), 4)))
                for m, fn in enumerate(METHODS.values()):
                    res = fn(tr)
                    t, q = res["t"], res["q"]
                    a[m] += (1, t > crit[q], t < -crit[q], t)
    print(R.kind_name(source, kind), beta, "| " + " | ".join(METHODS) + "   (up lo mean)")
    for k in sorted(acc):
        print(f"  {k[0]:11s}{k[1]:5d} | " + " | ".join(
            f"{100*a[1]/a[0]:4.1f} {100*a[2]/a[0]:4.1f} {a[3]/a[0]:+.2f}" for a in acc[k]))
print("seconds", round(time.time() - t0, 1))
