"""e08: the family test on the four null cells STAT-02 failed, and a few around them.

Designs: `tier` (frozen STAT-02), `s3_batch` (the tiers of STAT-02 with the batch statistic of
this task for every member), and on request `s3_rec` (price-path members in a tier of 99
randomised paths; slow). Any-false rates at 5% and 10% with the mean number of admitted members.
Seeds 1 080 000 .. (script 8).

    python docs/lab/results/stat03/experiments/e08_family.py [simulations] [designs]
"""
import sys

import common as C
from common import R2, R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 600
DESIGNS = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("tier", "s3_batch")
SLOW = (400, 0.003, 0.995)
CASES = [  # source, kind, family, rows; the first four are the cells STAT-02 failed
    ("stress", "drift400", "stressmap", 700), ("stress", "garch", "stressmap", 700),
    ("stress", "indep", "pricemix", 2500), ("stat02", "endo", "columns", 2500),
    ("stat02", "weak", "columns", 2500), ("stat02", "endo", "columns", 700),
    ("stress", "garch", "stressmap", 2500), ("lab", "null_feedback", "grid", 2500),
    ("lab", "null_garch", "grid", 2500), ("slow", SLOW, "level", 2500), ("slow", SLOW, "grid", 2500),
]

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(8)
    pool = R3._pool(2)
    records = []
    try:
        for source, kind, family, rows in CASES:
            records += R3.measure_family(source, kind, first, SIMS, family, rows, DESIGNS, n_total=rows, pool=pool)
            print(f"done {R2.kind_name(source, kind)} {family} after {C.time.time() - timer.t0:.0f} s", file=sys.stderr,
                  flush=True)
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} searches per cell")
    print(f"{'world':28s} {'family':10s} {'rows':>5s} {'design':9s} {'any 5%':>7s} {'upper':>6s} {'any 10%':>8s} "
          f"{'upper':>6s} {'members':>8s} {'of':>4s} {'s/search':>9s}")
    for r in records:
        n = r["seen"]
        a, b = R2.rate(r["any_false_05"], n), R2.rate(r["any_false_10"], n)
        print(f"{r['world'][:28]:28s} {r['family']:10s} {r['bars']:5d} {r['method']:9s} {100 * a[0]:7.1f} {100 * a[2]:6.1f} "
              f"{100 * b[0]:8.1f} {100 * b[2]:6.1f} {r['admitted_members'] / n:8.1f} {r['size']:4d} "
              f"{r['seconds'] / n:9.3f}")
    C.dump(records, "e08_" + "_".join(DESIGNS))
    timer.done()
