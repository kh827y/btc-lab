"""Exploratory: why the I1 candidate finds nothing in the positive control (tournament tuning worlds).

    python docs/lab/results/stat02/experiments/pc1.py [worlds]

Uses the first worlds of the tournament's own tuning block (lab.markets seeds 0, 1, ...), the worlds
of tests/test_lab_markets_effects.py. A rule counts as planted when its only source is the planted
column; the tournament's labels (capture over oracle worlds) are in the tuning and report files.
"""
import sys
import time
from collections import Counter

import numpy as np

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import engine as G, evaluate as E, inference as I, markets as M, stat02 as S, tournament as T
from lab.markets import b1_reference as B1

N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
c = next(x for x in T.dev_cells() if x["id"] == "effect/linear@3")
specs = T._specs(c)
DESIGNS = (("tier (recommended)", {}), ("tier, single-test batches", {"rule": I.RULE, "energy": False}),
           ("causal centring, B1 batches", {"rule": ("kappa", 0.0), "energy": False}),
           ("common calendar", {"common": True}),
           ("tier + screen", {"exclude": ("responsive", "price_path")}),
           ("common calendar + screen", {"common": True, "exclude": ("responsive", "price_path")}))
hits, info = Counter(), Counter()
t0 = time.time()
for seed in range(N):
    ds, truth = T.build_world(c["world"], seed)
    ex = M.head(ds, c["explore"])
    cache = {}
    series = [G.compute(n, ex, cache=cache) for n in specs]
    keep = T.live(series)
    ns, ss = [specs[i] for i in keep], [series[i] for i in keep]
    trials = [I.Trial(n, s) for n, s in zip(ns, ss)]
    planted = np.array([T._sources(n) == set(truth["sources"]) for n in ns])
    classes = [S.classify(n, s, S.sources(n, ex)) for n, s in zip(ns, ss)]
    screened = np.array([I.return_driven(n, s) is not None for n, s in zip(ns, ss)])
    out = {}
    bars, gap = B1.family_matrix(ns, ss)
    out["B1"] = E.sign_flip_max_t(E.batch_matrix(bars, E.batches(len(bars), gap), gap), 1999, seed)["p_adj"]
    D, fi = I.family_blocks(ns, ss, trials=trials)
    out["I1"] = E.sign_flip_max_t(E.batch_matrix(D, E.batches(len(D))), 1999, seed)["p_adj"]
    info["I1: members"] += int(fi["admitted"].sum())
    info["I1: planted members"] += int(fi["admitted"][planted].sum())
    info["I1: batches"] += E.batches(len(D))
    info["planted rules"] += int(planted.sum())
    info["planted rules the STAT-01 screen calls return-driven"] += int(screened[planted].sum())
    info["planted rules of class responsive (raw column tested)"] += sum(
        x["class"] == "responsive" for x, p in zip(classes, planted) if p)
    for name, opt in DESIGNS:
        res = S.family_test(ns, ss, ex, 1999, seed, trials=trials, classes=classes, **opt)
        out[name] = res["p_adj"]
        info[name + ": members"] += res["members"]
        info[name + ": planted members"] += int(res["admitted"][planted].sum())
    for name, p in out.items():
        hits[name] += bool((p[planted] <= 0.10).any())
print("worlds", N, "seconds", round(time.time() - t0, 1))
print("share of worlds with a planted-source rule promoted at 0.10")
for k, v in hits.items():
    print(f"   {k:32s} {v / N:.2f}")
print("means per world")
for k in sorted(info):
    print(f"   {k:56s} {info[k] / N:.1f}")
