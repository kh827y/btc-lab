"""e01: does a variance clock remove the skew of the batch t-test for rules that follow returns?

Batch t-test of STAT-02 (`s2`, equal calendar length) against the same batches cut by a clock of
predictable variance: `vcw` weights only, `vc` weights x causal return variance. Null worlds, so
every rate is a size. Seeds 1 010 000 .. (script 1 of block `tune_scratch`).

    python docs/lab/results/stat03/experiments/e01_clock.py [simulations]
"""
import sys

import common as C
from common import R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 400
METHODS = ("b1", "s2", "vcw", "vc")
H = (7, 28, 90)
CASES = [
    ("stress", "garch", ("stress", C.STRESS_RESP + C.STRESS_PRICE + C.STRESS_EXO, H)),
    ("stat02", "endo", ("endo", None, H)),
    ("stat02", "weak", ("weak", ("w40_90_raw", "w40_98_raw", "w40_98_z90", "w20_98_raw", "w10_98_raw"), H)),
    ("market", (), ("market", None, None)),
]

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(1)
    pool = R3._pool(2)
    records = []
    try:
        for source, kind, name in CASES:
            n_total = 2500
            records += R3.measure_single(source, kind, first, SIMS, name, (700, 2500), METHODS, n_total=n_total,
                                         pool=pool, true_null=True)
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} simulations per world")
    C.pooled(records, METHODS, "pooled over rules and horizons (summary only)", by=("world", "class_assigned", "bars"))
    C.table(records, METHODS, "per cell")
    C.dump(records, "e01")
    timer.done()
