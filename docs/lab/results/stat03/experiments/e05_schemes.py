"""e05: which randomisation of the price path holds its level when returns are not symmetric?

Recursive tests of the four price rules of the stress map (trend, momentum, two dip rules) at
horizons 7, 28, 90 and 700 / 2 500 rows, statistic `bar_stat`, 99 reference paths, conditional
on the rule having a test on the path. Schemes: `rf` sign flips (STAT-02), `rp` permutation of
standardised returns with the variance path in place, `rg` GJR recursion regenerated from
permuted shocks, and on request `rm` (Mammen weights), `rb` (permutation inside 60-bar windows).
Worlds: `endo` (skewed shocks, asymmetric volatility), `market` (BENCH-01: leverage effect, jumps,
slow volatility), `garch` (symmetric control). Seeds 1 050 000 .. (script 5).

    python docs/lab/results/stat03/experiments/e05_schemes.py [simulations] [labels]
"""
import sys

import common as C
from common import R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 300
LABELS = tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("rf", "rfs", "rps", "rgs")
WORLDS = {"endo": ("stat02", "endo"), "market": ("market", ()), "garch": ("stress", "garch"),
          "indep": ("stress", "indep"), "skew": ("stat03", "skew"), "lev": ("stat03", "lev"),
          "svjump": ("stat03", "svjump")}
CASES = [WORLDS[k] for k in (sys.argv[3].split(",") if len(sys.argv) > 3 else ("endo", "market"))]

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(5)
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
    C.dump(records, "e05_" + "_".join(LABELS) + ("_" + sys.argv[3].replace(",", "_") if len(sys.argv) > 3 else ""))
    timer.done()
