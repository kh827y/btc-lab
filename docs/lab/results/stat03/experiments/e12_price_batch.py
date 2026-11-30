"""e12: the candidate's batch test on price rules, which needs no symmetry of returns.

The randomisation of the price path by sign flips is exact only if the conditional law of a
return is symmetric; no other scheme did better on tuning seeds (e05, e10). The batch statistic
of the candidate (`lab.stat03.batch_test`, label `s3b`) uses no randomisation at all. Is it at
its level on price rules, where the weights follow the returns at every lag? Beside it `b1`
and `s2` (the batch statistic of STAT-02 on the same rules). No recomputation of a rule, so
1 000 worlds per world are cheap. Seeds 1 120 000 .. (script 12).

    python docs/lab/results/stat03/experiments/e12_price_batch.py [simulations]
"""
import sys

import common as C
from common import R3

R3.METHODS["s3b"] = R3._m_s3          # the batch statistic of the candidate, on the observed path only

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
LABELS = ("b1", "s2", "s3b")
CASES = (("stat02", "endo"), ("market", ()), ("stat03", "skew"), ("stat03", "lev"), ("stat03", "svjump"),
         ("stress", "garch"), ("lab", "null_garch"))

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(12)
    pool = R3._pool(2)
    records = []
    try:
        for source, kind in CASES:
            records += R3.measure_recursive(source, kind, first, SIMS, "price", (700, 2500), LABELS, n_total=2500,
                                            pool=pool, chunk=25, true_null=True)
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} simulations per world, labels {','.join(LABELS)}")
    C.pooled(records, LABELS, "pooled over horizons (summary only)", by=("world", "rule", "bars"))
    C.table(records, LABELS, "per cell")
    C.dump(records, "e12")
    timer.done()
