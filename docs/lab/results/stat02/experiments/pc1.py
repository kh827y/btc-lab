"""Scratch: why the I1 candidate finds nothing in the positive control (tournament tune worlds)."""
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
    classes = [S.classify(n, s, ex, cache) for n, s in zip(ns, ss)]
    out = {}
    bars, gap = B1.family_matrix(ns, ss)
    out["b1"] = E.sign_flip_max_t(E.batch_matrix(bars, E.batches(len(bars), gap), gap), 1999, seed)["p_adj"]
    D, fi = I.family_blocks(ns, ss, trials=trials)
    out["i1"] = E.sign_flip_max_t(E.batch_matrix(D, E.batches(len(D))), 1999, seed)["p_adj"]
    kw = dict(reps=1999, seed=seed, trials=trials, classes=classes)
    for name, opt in (("common+screen", dict(common=True, exclude=("responsive", "price_path"))),
                      ("common", dict(common=True)),
                      ("tier+screen", dict(exclude=("responsive", "price_path"))),
                      ("tier", {}), ("tier_dual", dict(centring="dual")),
                      ("tier_sqrt2", dict(ladder=2 ** 0.5))):
        res = S.family_test(ns, ss, ex, **kw, **opt)
        out[name] = res["p_adj"]
        info[name + ":members"] += res["members"]
        info[name + ":planted_members"] += int(res["admitted"][planted].sum())
        if name == "tier" and seed < 2:
            print("tiers", res["tiers"], "classes", Counter(res["classes"]),
                  "planted classes", Counter(np.array(res["classes"])[planted]))
    info["i1:members"] += int(fi["admitted"].sum())
    info["i1:planted_members"] += int(fi["admitted"][planted].sum())
    info["i1:batches"] += E.batches(len(D))
    info["planted"] += int(planted.sum())
    info["live"] += len(ns)
    for name, p in out.items():
        hits[name + ":planted@0.10"] += bool((p[planted] <= 0.10).any())
        hits[name + ":other@0.10"] += bool((p[~planted] <= 0.10).any())
print("worlds", N, "seconds", round(time.time() - t0, 1))
for k in sorted(hits):
    print(f"{k:32s} {hits[k] / N:.2f}")
for k in sorted(info):
    print(f"{k:32s} {info[k] / N:.1f}")
