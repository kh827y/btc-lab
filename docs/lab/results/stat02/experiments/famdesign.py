"""Scratch: family validity and power against the batch length of the family and the energy rule.

Designs: tier (as tuned so far), +energy (weights spread over Q_FAMILY batches), and +energy with
batches for a neighbour correlation of 0.05 and 0.033 instead of 0.10.
"""
import sys

import numpy as np

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import engine as G, evaluate as E, inference as I, sizemap as SZ, stat02 as S, stat02_run as R

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 300
DESIGNS = {"tier": {}, "energy": {"energy": True},
           "energy_c05": {"energy": True, "rule": ("stress", I.STRESS, 0.05)},
           "energy_c033": {"energy": True, "rule": ("stress", I.STRESS, 0.033)}}
CASES = [("slow", (700, 0.003, 0.999), 0.0, "level", 2500), ("slow", (400, 0.003, 0.98), 0.0, "level", 2500),
         ("slow", (400, 0.003, 0.995), 0.0, "level", 2500), ("slow", (700, 0.003, 0.995), 0.0, "level", 4000),
         ("slow", (700, 0.003, 0.995), 0.0, "grid", 2500), ("lab", "null_drift", 0.0, "grid", 2500),
         ("lab", "linear", 0.12, "grid", 2500), ("lab", "delayed", 0.12, "grid", 2500),
         ("lab", "regime", 0.12, "grid", 2500)]
for source, kind, beta, family, rows in CASES:
    specs = SZ.FAMILIES[family]()
    acc = np.zeros((len(DESIGNS), 6))
    for seed in range(121_496_000, 121_496_000 + SIMS):          # scratch block, outside every section
        ds, truth = R.world(source, kind, seed, beta, rows)
        cache = {}
        series = [G.compute(n, ds, cache=cache) for n in specs]
        live = [i for i, s in enumerate(series) if s["valid"].sum() >= 100 and s["p"][s["valid"]].std() > 0]
        sp, se = [specs[i] for i in live], [series[i] for i in live]
        trials = [I.Trial(n, s) for n, s in zip(sp, se)]
        labels = R._labels(sp, truth, source, kind, family)
        false, true = labels == "false", labels == "true"
        classes = [S.classify(n, s, S.sources(n, ds)) for n, s in zip(sp, se)]
        for d, opt in enumerate(DESIGNS.values()):
            res = S.family_test(sp, se, ds, 999, seed, trials=trials, classes=classes, **opt)
            p, used = res["p_adj"], res["admitted"]
            pf = p[false & used].min() if (false & used).any() else 1.0
            pt = p[true & used].min() if (true & used).any() else 1.0
            acc[d] += (1, pf <= 0.05, pf <= 0.10, pt <= 0.05, pt <= 0.10, used.sum())
    print(R.kind_name(source, kind), beta, family, rows)
    for name, a in zip(DESIGNS, acc):
        print(f"   {name:12s} false {100*a[1]/a[0]:4.1f} {100*a[2]/a[0]:4.1f}  true {100*a[3]/a[0]:4.1f} "
              f"{100*a[4]/a[0]:4.1f}  members {a[5]/a[0]:5.1f}")
