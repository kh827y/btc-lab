"""Scratch: recursive sign randomisation with an estimated response of the feature to returns."""
import sys
import time

import numpy as np
from scipy.signal import lfilter

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[5]))
from lab import engine as G, evaluate as E, inference as I, sizemap as SZ, stat02 as S, stat02_run as R
from lab.access import Dataset

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 200
ROWS = int(sys.argv[2]) if len(sys.argv) > 2 else 1200
REPS, K, LAM = 99, 5, 0.94
crit = R._CRIT[0.95]


def shocks(price):
    r = np.diff(np.log(price))
    dev = r - r.mean()
    v = np.empty(len(dev))
    v[0] = dev.var()
    for t in range(1, len(dev)):
        v[t] = LAM * v[t - 1] + (1 - LAM) * dev[t - 1] ** 2
    return r.mean(), dev, dev / np.sqrt(v)          # all aligned with bars 1..n-1


def response_fit(x, s):
    """x[t] = a + rho x[t-1] + sum_k b[k] s[t-k] + u[t] on bars 1..n-1 (s[j] is the shock of bar j+1)."""
    n = len(x)
    t = np.arange(K + 2, n)
    ok = np.isfinite(x[t]) & np.isfinite(x[t - 1])
    if ok.sum() < 100:
        return None
    t = t[ok]
    A = np.column_stack([np.ones(len(t)), x[t - 1]] + [s[t - 1 - k] for k in range(K + 1)])
    coef = np.linalg.lstsq(A, x[t], rcond=None)[0]
    return float(np.clip(coef[1], -0.9999, 0.9999)), coef[2:]


def flipped(ds, target, cols, reps, seed):
    price = ds.columns[target]
    mean, dev, s = shocks(price)
    eta = np.where(np.random.default_rng([121, 0, int(seed)]).random((reps, len(dev))) < 0.5, -1.0, 1.0)
    eta = np.vstack([np.ones(len(dev)), eta])
    paths = price[0] * np.exp(np.concatenate([np.zeros((reps + 1, 1)), np.cumsum(mean + eta * dev, axis=1)], axis=1))
    out = {}
    for c in cols:
        fit = response_fit(ds.columns[c], s)
        if fit is None:
            out[c] = None
            continue
        rho, b = fit
        change = (eta - 1.0) * s                       # (reps+1, n-1), bar j+1
        drive = np.zeros((reps + 1, len(price)))
        for k in range(K + 1):
            drive[:, 1 + k:] += b[k] * change[:, :len(dev) - k]
        delta = lfilter([1.0], [1.0, -rho], drive, axis=1)
        out[c] = np.where(np.isfinite(ds.columns[c]), ds.columns[c] + delta, np.nan)
    return paths, out


cases = [("stress", "garch", "stress", ("fb90_raw", "fb98_z90", "fb995_raw", "value_low", "x90_z90")),
         ("stat02", "endo", "endo", ("cum_z90", "cum_raw", "lag3_raw", "absr_raw", "lag10_raw", "ma200_z90")),
         ("market", (), "market", ("flow raw>0", "flow z90>0", "lev z90>0", "val z90>0", "val raw>0"))]
t0 = time.time()
for source, kind, name, rules in cases:
    specs = [n for n in R.specset(name) if n["extensions"]["rule"] in rules and n["target"]["horizon"] in (7, 28)]
    cols = sorted({f["source"] for n in specs for f in n["features"]} - {"close"})
    acc = {}
    for seed in range(121_492_000, 121_492_000 + SIMS):          # scratch block, outside every section
        ds, _ = R.world(source, kind, seed, 0.0, 2500)
        ex = SZ._head(ds, ROWS)
        paths, new = flipped(ex, "close", cols, REPS, seed)
        T = np.full((REPS + 1, len(specs)), np.nan)
        tq = [None] * len(specs)
        for j in range(REPS + 1):
            columns = dict(ex.columns, close=paths[j], **{c: v[j] for c, v in new.items() if v is not None})
            one = Dataset(ex.id, ex.t, columns, ex.meta)
            cache = {}
            for i, n in enumerate(specs):
                tr = I.Trial(n, G.compute(n, one, cache=cache))
                if tr.usable and tr.rows >= 100:
                    T[j, i] = S.bar_t(tr)
                    if j == 0:
                        res = I.causal_batch_t(tr)
                        tq[i] = (res["t"], res["q"])
        out = S.flip_summary(T)
        for i, n in enumerate(specs):
            if not np.isfinite(T[:, i]).all() or tq[i] is None:
                continue
            t, q = tq[i]
            a = acc.setdefault((n["extensions"]["rule"], n["target"]["horizon"]), np.zeros(7))
            a += (1, out["p_upper"][i] <= 0.05, out["p_lower"][i] <= 0.05, out["t"][i], t > crit[q], t < -crit[q], t)
    print(R.kind_name(source, kind), ROWS, "| flip+response: up lo mean | cbt: up lo mean | n")
    for k in sorted(acc):
        a = acc[k]
        print(f"  {k[0]:11s} h{k[1]:<3d}| {100*a[1]/a[0]:4.1f} {100*a[2]/a[0]:4.1f} {a[3]/a[0]:+.2f} | "
              f"{100*a[4]/a[0]:4.1f} {100*a[5]/a[0]:4.1f} {a[6]/a[0]:+.2f} | {int(a[0])}")
print("seconds", round(time.time() - t0, 1))
