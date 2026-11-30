"""e11: is the candidate's randomisation test of price rules at its level where returns are
symmetric?

The tuning suite (300 worlds) showed tails of 7.0-7.3% for several price rules in `null_garch`
and none in `garch`; both worlds have symmetric shocks, where sign flips should be close to
exact. More worlds of both, candidate only (`rfs`: sign flips, rescaled statistic, 99 paths).
Seeds 1 110 000 .. (script 11).

    python docs/lab/results/stat03/experiments/e11_symmetric.py [simulations]
"""
import sys

import common as C
from common import R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
LABELS = ("rfs",)
CASES = (("lab", "null_garch"), ("stress", "garch"))

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(11)
    pool = R3._pool(2)
    records = []
    try:
        for source, kind in CASES:
            records += R3.measure_recursive(source, kind, first, SIMS, "price", (700, 2500), LABELS, n_total=2500,
                                            pool=pool, true_null=True)
            print(f"done {R3.R2.kind_name(source, kind)} after {C.time.time() - timer.t0:.0f} s", file=sys.stderr,
                  flush=True)
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} simulations per world, labels {','.join(LABELS)}")
    C.pooled(records, LABELS, "pooled over horizons (summary only)", by=("world", "rule", "bars"))
    C.table(records, LABELS, "per cell")
    C.dump(records, "e11")
    timer.done()
