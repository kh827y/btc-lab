"""Scratch: causal centring by a prior exposure taken from the spec (pseudo-count m0)."""
import sys
import time

import numpy as np
from scipy import stats

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import engine as G, evaluate as E, inference as I, sizemap as SZ, stat02_run as R

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 400
crit = R._CRIT[0.95]
COUNTS = (0.0, 200.0, 1000.0, 1e12)


def prior_exposure(n):
    pos, sig = n["position"], n["signal"]
    if pos["kind"] != "threshold" or sig["kind"] != "feature":
        return None
    f = next(x for x in n["features"] if x["name"] == sig["feature"])
    ops = [t for t in f["transforms"] if t["op"] != "lag"]
    if not ops:
        return None
    v, gt = pos["value"], pos["op"] == ">"
    if ops[-1]["op"] == "zscore":
        return float(stats.norm.sf(v) if gt else stats.norm.cdf(v))
    if ops[-1]["op"] == "rank":
        return float(min(1.0, max(0.0, 1 - v if gt else v)))
    return None


def t_prior(tr, prior, count):
    p, v = tr.series["p"], tr.valid
    known = tr.series["eligible"] & np.isfinite(p)
    mean = (count * prior + np.cumsum(np.where(known, p, 0.0))) / (count + np.maximum(np.cumsum(known), 1))
    w = I.tranche(np.where(v, p - mean, 0.0), tr.lag, tr.h)[tr.lo:tr.hi]
    d = w * tr.forward_returns()
    bm = I._test(d)
    return bm["t"], bm["q"]


cases = [("lab", "linear", 0.12, "power", ("f2_z90",)),
         ("stress", "garch", 0.0, "stress", ("x90_z90", "x999_z90", "fb98_z90", "rvol_rank365", "dip_rank365",
                                              "trend_z200")),
         ("stress", "drift400", 0.0, "stress", ("x90_z90", "x999_z90", "rvol_rank365"))]
t0 = time.time()
for source, kind, beta, name, rules in cases:
    specs = [n for n in R.specset(name) if n["extensions"]["rule"] in rules and n["target"]["horizon"] in (7, 28)]
    acc = {}
    for seed in range(121_493_000, 121_493_000 + SIMS):          # scratch block, outside every section
        ds, _ = R.world(source, kind, seed, beta, 2500)
        cache = {}
        full = [G.compute(n, ds, cache=cache) for n in specs]
        for rows in (700, 2500):
            for n, f in zip(specs, full):
                s = SZ.head_series(n, f, rows)
                if s["valid"].sum() < 100 or s["p"][s["valid"]].std() == 0:
                    continue
                tr = I.Trial(n, s)
                a = acc.setdefault((n["extensions"]["rule"], n["target"]["horizon"], rows), np.zeros((len(COUNTS), 4)))
                for m, count in enumerate(COUNTS):
                    t, q = t_prior(tr, prior_exposure(n), count)
                    a[m] += (1, t > crit[q], t < -crit[q], t)
    print(R.kind_name(source, kind), beta, "| m0 = " + " | ".join(f"{c:g}" for c in COUNTS) + "   (up lo mean)")
    for k in sorted(acc):
        print(f"  {k[0]:12s}h{k[1]:<3d}{k[2]:5d} | " + " | ".join(
            f"{100*a[1]/a[0]:4.1f} {100*a[2]/a[0]:4.1f} {a[3]/a[0]:+.2f}" for a in acc[k]))
print("seconds", round(time.time() - t0, 1))
