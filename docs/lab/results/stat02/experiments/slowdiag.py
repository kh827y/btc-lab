"""Scratch: which slow level rules are admitted and rejected in a probe-B family."""
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import engine as G, evaluate as E, inference as I, sizemap as SZ, stat02 as S, stat02_run as R

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 200
kind, rows = (700, 0.003, 0.999), 2500
specs = SZ.FAMILIES["level"]()
agg = defaultdict(lambda: np.zeros(8))
fam = np.zeros(3)
for seed in range(121_494_000, 121_494_000 + SIMS):
    ds, truth = R.world("slow", kind, seed, 0.0, rows)
    cache = {}
    series = [G.compute(n, ds, cache=cache) for n in specs]
    live = [i for i, s in enumerate(series) if s["valid"].sum() >= 100 and s["p"][s["valid"]].std() > 0]
    sp, se = [specs[i] for i in live], [series[i] for i in live]
    trials = [I.Trial(n, s) for n, s in zip(sp, se)]
    res = S.family_test(sp, se, ds, 999, seed, trials=trials)
    fam += (1, (res["p_adj"][res["admitted"]] <= 0.05).any() if res["admitted"].any() else 0, res["admitted"].sum())
    for k, (n, tr) in enumerate(zip(sp, trials)):
        name = n["title"].split(" ", 1)[1]
        one = S.block_test(tr)
        a = agg[name]
        a += (1, res["admitted"][k], tr.tau(), S.guard_memory(tr.weights()), res["length"][k],
              res["admitted"][k] and res["p_adj"][k] <= 0.05, one["eligible"],
              one["eligible"] and one["p_two"] <= 0.05)
print("family any-false@5%", fam[1] / fam[0], "members", fam[2] / fam[0])
print("rule            n   adm%   tau  guard  tier  famrej/adm  single elig%  rej|elig%")
for k in sorted(agg):
    a = agg[k]
    print(f"{k:14s}{int(a[0]):5d} {100*a[1]/a[0]:5.1f} {a[2]/a[0]:6.0f} {a[3]/a[0]:6.0f} {a[4]/a[0]:5.0f} "
          f"{100*a[5]/max(a[1],1):8.1f} {100*a[6]/a[0]:10.1f} {100*a[7]/max(a[6],1):9.1f}")
