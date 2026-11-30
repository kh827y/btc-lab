"""Scratch: effective number of batches (participation of the weight energy) in probe-B level families."""
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import engine as G, evaluate as E, inference as I, sizemap as SZ, stat02 as S, stat02_run as R

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 300


def q_eff(tr, q):
    w = tr.weights()
    m = len(w) // q
    e = (w[:q * m] ** 2).reshape(q, m).sum(axis=1)
    return float(e.sum() ** 2 / (e @ e)) if e.sum() > 0 else 0.0


for kind, rows in (((700, 0.003, 0.999), 2500), ((400, 0.003, 0.98), 2500), ((100, 0.003, 0.9), 2500)):
    specs = SZ.FAMILIES["level"]()
    cut = (0.0, 0.5, 0.7, 0.85)
    fam = np.zeros((len(cut), 3))
    one = defaultdict(lambda: np.zeros(4))
    for seed in range(121_495_000, 121_495_000 + SIMS):
        ds, truth = R.world("slow", kind, seed, 0.0, rows)
        cache = {}
        series = [G.compute(n, ds, cache=cache) for n in specs]
        live = [i for i, s in enumerate(series) if s["valid"].sum() >= 100 and s["p"][s["valid"]].std() > 0]
        sp, se = [specs[i] for i in live], [series[i] for i in live]
        trials = [I.Trial(n, s) for n, s in zip(sp, se)]
        res = S.family_test(sp, se, ds, 999, seed, trials=trials)
        share = np.zeros(len(sp))
        for k in np.flatnonzero(res["admitted"]):
            q = min(S.CAP, (max(t.hi for t in trials) - min(t.lo for t in trials)) // res["length"][k])
            share[k] = q_eff(trials[k], q) / q
        for c, lim in enumerate(cut):
            keep = [k for k in np.flatnonzero(res["admitted"]) if share[k] >= lim]
            if keep:
                sub = S.family_test([sp[k] for k in keep], [se[k] for k in keep], ds, 999, seed,
                                    trials=[trials[k] for k in keep])
                ok = sub["admitted"]
                fam[c] += (1, bool(ok.any() and (sub["p_adj"][ok] <= 0.05).any()), ok.sum())
            else:
                fam[c] += (1, 0, 0)
        for k, tr in enumerate(trials):
            t = S.block_test(tr)
            if t["eligible"]:
                s_k = q_eff(tr, t["q"]) / t["q"]
                b = min(3, int(s_k * 4))
                one[b] += (1, t["p_two"] <= 0.05, t["t"] > R._CRIT[0.95][t["q"]], t["t"] < -R._CRIT[0.95][t["q"]])
    print(kind, "family any-false@5% by minimum energy share q_eff/q:",
          {lim: (round(100 * f[1] / f[0], 1), round(f[2] / f[0], 1)) for lim, f in zip(cut, fam)})
    print("   single eligible tests by q_eff/q quartile: (n, two-sided%, up%, lo%)",
          {b: (int(a[0]), round(100 * a[1] / a[0], 1), round(100 * a[2] / a[0], 1), round(100 * a[3] / a[0], 1))
           for b, a in sorted(one.items())})
