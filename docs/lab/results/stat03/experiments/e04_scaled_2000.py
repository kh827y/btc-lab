"""e04: the rescaled batch statistics at 2 000 simulations, where criterion (b) can be read.

Null worlds only. `s2` (STAT-02), `sgn` (sign weights), `nrm`, `nrm97`, `nrm90` (weights over
their own scale, decay 0.99 / 0.97 / 0.90 per bar), all over the causal volatility. Includes the
drift-regime worlds of STAT-01 for exogenous rules: rescaling must not cost the robustness that
memory-sized batches bought. Seeds 1 040 000 .. (script 4).

    python docs/lab/results/stat03/experiments/e04_scaled_2000.py [simulations]
"""
import sys

import common as C
from common import R2, R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
METHODS = ("s2", "sgn", "nrm", "nrm97", "nrm90")
H = (7, 28, 90)
EXO = ("x50_z90", "x90_z90", "x98_z90", "x90_raw", "x98_raw", "x995_raw", "x999_raw", "vol_raw")
CASES = [
    ("stress", "garch", ("stress", C.STRESS_RESP + EXO, H)),
    ("stress", "drift400", ("stress", EXO, H)),
    ("stress", "drift1400", ("stress", EXO, H)),
    ("stat02", "endo", ("endo", None, H)),
    ("stat02", "weak", ("weak", None, (28,))),
    ("market", (), ("market", None, None)),
    ("market", (("regime_drift", 0.003),), ("market", None, None)),
]


def criterion(records, methods):
    """Per method and class: cells with at least 1 800 eligible simulations, and how many of them
    have both Wilson upper bounds at or below 7.5% and |mean t| at or below 0.1 (tuning only)."""
    acc = {}
    for r in records:
        n = r["eligible"]
        if n < 1800 or not r["true_null"]:
            continue
        a = acc.setdefault((r["class_assigned"], r["method"]), [0, 0, 0.0, 0.0])
        ok = (R2.rate(r["upper"], n)[2] <= 0.075 and R2.rate(r["lower"], n)[2] <= 0.075
              and abs(r["sum_t"] / n) <= 0.1)
        a[0] += 1
        a[1] += ok
        a[2] = max(a[2], r["upper"] / n, r["lower"] / n)
        a[3] = max(a[3], abs(r["sum_t"] / n))
    print("cells with >= 1 800 eligible simulations: pass / cells, worst tail, worst |mean t|")
    for key in sorted(acc):
        a = acc[key]
        print(f"  {key[0]:11s} {key[1]:6s} {a[1]:4d} / {a[0]:4d}   {100 * a[2]:5.1f}%   {a[3]:.2f}")


if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(4)
    pool = R3._pool(2)
    records = []
    try:
        for source, kind, name in CASES:
            got = R3.measure_single(source, kind, first, SIMS, name, (700, 2500), METHODS, n_total=2500,
                                    pool=pool, true_null=None if source == "stress" else True)
            if source == "market" and kind:       # with drift regimes only exogenous columns are null
                for r in got:
                    r["true_null"] = r["rule"].split(" ")[0] in ("flow", "slow", "macro", "macro_r1", "late", "brk",
                                                                 "event")
            records += got
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} simulations per world")
    criterion(records, METHODS)
    C.pooled(records, METHODS, "pooled (summary only)", by=("world", "class_assigned", "bars"))
    C.table(records, METHODS, "per cell")
    C.dump(records, "e04")
    timer.done()
