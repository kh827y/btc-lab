"""e06: rescaled weights with their mean taken off again, on nulls and on the power worlds.

e04 showed that dividing by the causal volatility breaks rules whose weights go with the
volatility (`vol_raw`: both tails 8-9%): the rescaled weights of a batch no longer sum to about
zero. `sgnc`, `nrmc`, `nrm90c` and `rawc` subtract the mean of the earlier rescaled weights.
Seeds 1 060 000 .. (script 6).

    python docs/lab/results/stat03/experiments/e06_centred.py [null simulations] [power simulations]
"""
import sys

import common as C
import e04_scaled_2000 as E4
from common import R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
POWER_SIMS = int(sys.argv[2]) if len(sys.argv) > 2 else 400
METHODS = ("s2", "sgn", "sgnc", "nrmc", "nrm90c", "rawc")
POWER = ("b1",) + METHODS
H = (7, 28, 90)
CASES = [
    ("stress", "garch", ("stress", C.STRESS_RESP + E4.EXO, H)),
    ("stress", "drift400", ("stress", E4.EXO, H)),
    ("stat02", "endo", ("endo", None, H)),
    ("market", (), ("market", None, None)),
]

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(6)
    pool = R3._pool(2)
    records, power = [], []
    try:
        for source, kind, name in CASES:
            records += R3.measure_single(source, kind, first, SIMS, name, (700, 2500), METHODS, n_total=2500,
                                         pool=pool, true_null=None if source == "stress" else True)
        for beta in (0.06, 0.12):
            power += R3.measure_single("lab", "linear", first, POWER_SIMS, "power", (700, 1200, 2500, 4000), POWER,
                                       beta=beta, n_total=4000, pool=pool, true_null=False)
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}: {SIMS} null simulations, {POWER_SIMS} power simulations per world")
    acc = {}
    for r in power:
        a = acc.setdefault((r["world"], r["bars"], r["method"]), [0, 0])
        a[0] += r["seen"]
        a[1] += r["upper"]
    print("unconditional one-sided 5% power as a ratio to b1, pooled over 8 rules")
    print(f"{'world':12s} {'rows':>5s} {'b1 %':>6s} | " + " ".join(f"{m:>6s}" for m in METHODS))
    for world in ("linear@0.06", "linear@0.12"):
        for rows in (700, 1200, 2500, 4000):
            base = acc[(world, rows, "b1")]
            print(f"{world:12s} {rows:5d} {100 * base[1] / base[0]:6.1f} | "
                  + " ".join(f"{(acc[(world, rows, m)][1] / acc[(world, rows, m)][0]) / (base[1] / base[0]):6.2f}"
                             for m in METHODS))
    acc = {}
    for r in records:
        n = r["eligible"]
        if n < 0.9 * SIMS or not r["true_null"]:
            continue
        a = acc.setdefault((r["class_assigned"], r["method"]), [0, 0.0, 0.0, 0.0])
        a[0] += 1
        a[1] = max(a[1], r["upper"] / n, r["lower"] / n)
        a[2] = max(a[2], abs(r["sum_t"] / n))
        a[3] += (r["upper"] + r["lower"]) / n / 2
    print("null cells with at least 90% eligible: cells, worst tail, mean tail, worst |mean t|")
    for key in sorted(acc):
        a = acc[key]
        print(f"  {key[0]:11s} {key[1]:7s} {a[0]:4d}   {100 * a[1]:5.1f}%  {100 * a[3] / a[0]:5.2f}%   {a[2]:.2f}")
    C.table(records, METHODS, "per cell")
    C.dump(records, "e06")
    C.dump(power, "e06_power")
    timer.done()
