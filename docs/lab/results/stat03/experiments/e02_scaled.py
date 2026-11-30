"""e02: is the skew of rules that follow returns a feedback from past gains to the size of the weights?

If it is, a weight whose size does not follow the path removes it. Compared on null worlds, same
batches as `s2`: `sgn` sign of the weight over the causal volatility, `sgnw` sign only, `nrm`
weight over its own slow scale and the volatility, `rawv` weight over the volatility, `sgnz` and
`rawz` the per-return (zero-sum) allocation. Seeds 1 020 000 .. (script 2).

    python docs/lab/results/stat03/experiments/e02_scaled.py [simulations]
"""
import sys

import common as C
from common import R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 400
METHODS = ("s2", "sgn", "sgnw", "nrm", "rawv", "sgnz", "rawz")
H = (7, 28, 90)
CASES = [
    ("stress", "garch", ("stress", C.STRESS_RESP + C.STRESS_PRICE + C.STRESS_EXO, H)),
    ("stat02", "endo", ("endo", None, H)),
    ("market", (), ("market", None, None)),
]

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(2)
    pool = R3._pool(2)
    records = []
    try:
        for source, kind, name in CASES:
            records += R3.measure_single(source, kind, first, SIMS, name, (700, 2500), METHODS, n_total=2500,
                                         pool=pool, true_null=True)
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} simulations per world")
    C.pooled(records, METHODS, "pooled over rules and horizons (summary only)", by=("world", "class_assigned", "bars"))
    C.table(records, METHODS, "per cell")
    C.dump(records, "e02")
    timer.done()
