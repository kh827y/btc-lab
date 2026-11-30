"""e07: how many batches must a single test have? Selection by eligibility against few batches.

e03 and e06 showed that what is left of the skew of slow rules that follow returns is selection:
a rule is eligible on the paths where its weights switched often, and on those paths a rule that
follows the price lost. Rescaled weights give batches of nearly equal variance, so a t-test with
few batches may be usable and the selection avoidable. `s3` requires six batches (STAT-01),
`s3q4`, `s3q3`, `s3q2` four, three and two; the statistic is the same. Null worlds, including
the drift regimes for slow exogenous rules, where few batches are the risk. Seeds 1 070 000 ..
(script 7).

    python docs/lab/results/stat03/experiments/e07_batches.py [simulations]
"""
import sys

import common as C
import e04_scaled_2000 as E4
from common import R2, R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
METHODS = ("s2", "s3", "s3q4", "s3q3", "s3q2")
H = (7, 28, 90)
CASES = [
    ("stress", "garch", ("stress", C.STRESS_RESP + E4.EXO + ("value_low",), H)),
    ("stress", "drift400", ("stress", E4.EXO, H)),
    ("stress", "drift1400", ("stress", E4.EXO, H)),
    ("stat02", "endo", ("endo", None, H)),
    ("market", (), ("market_columns", None, None)),
    ("slow", (700, 0.003, 0.995), ("stress", ("x90_raw",), (28,))),
]

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(7)
    pool = R3._pool(2)
    records = []
    try:
        for source, kind, name in CASES[:-1]:
            records += R3.measure_single(source, kind, first, SIMS, name, (700, 2500), METHODS, n_total=2500,
                                         pool=pool, true_null=None if source == "stress" else True)
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} simulations per world")
    acc = {}
    for r in records:
        n = r["eligible"]
        if not r["true_null"] or r["seen"] < 0.5 * SIMS or n < 200:
            continue
        share = n / r["seen"]
        band = "all" if share >= 0.95 else "most" if share >= 0.8 else "some"
        a = acc.setdefault((r["class_assigned"], r["method"], band), [0, 0.0, 0.0, 0, 0, 0])
        a[0] += 1
        a[1] = max(a[1], r["upper"] / n, r["lower"] / n)
        a[2] = max(a[2], abs(r["sum_t"] / n))
        a[3] += n
        a[4] += r["upper"]
        a[5] += r["lower"]
    print("null cells by class, method and share of simulations that are eligible (all: >= 95%, most: >= 80%)")
    print(f"{'class':11s} {'method':6s} {'share':5s} {'cells':>5s} {'worst tail':>11s} {'worst |mean t|':>15s} "
          f"{'pooled up':>10s} {'pooled lo':>10s}")
    for key in sorted(acc):
        a = acc[key]
        print(f"{key[0]:11s} {key[1]:6s} {key[2]:5s} {a[0]:5d} {100 * a[1]:10.1f}% {a[2]:15.2f} "
              f"{100 * a[4] / a[3]:9.2f}% {100 * a[5] / a[3]:9.2f}%")
    C.table(records, METHODS, "per cell")
    C.dump(records, "e07")
    timer.done()
