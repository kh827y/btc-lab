"""e03: what the rescaled weights cost in power, and how much of the remaining skew is selection.

(a) Power on the committed `linear` world at daily signal-to-noise 0.06 and 0.12 (and size at 0):
    `b1`, `s2`, `sgn`, `sgnw`, `nrm`. One-sided 5% rejection of the planted direction, counted
    over every usable trial (a trial that is not eligible does not reject).
(b) Null worlds: the same statistics with any number of batches (`*any`), to separate the skew of
    the statistic from the selection that eligibility makes among paths.
Seeds 1 030 000 .. (script 3).

    python docs/lab/results/stat03/experiments/e03_power_selection.py [simulations]
"""
import sys

import common as C
from common import R3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 400
POWER = ("b1", "s2", "sgn", "sgnw", "nrm")
NULL = ("s2", "s2any", "sgn", "sgnany", "nrm", "nrmany")
H = (7, 28, 90)

if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(3)
    pool = R3._pool(2)
    power, null = [], []
    try:
        for beta in (0.0, 0.06, 0.12):
            power += R3.measure_single("lab", "linear", first, SIMS, "power", (700, 1200, 2500, 4000), POWER,
                                       beta=beta, n_total=4000, pool=pool, true_null=beta == 0.0)
        for source, kind, name in (("stress", "garch", ("stress", C.STRESS_RESP + C.STRESS_PRICE, H)),
                                   ("stat02", "endo", ("endo", None, H)), ("market", (), ("market", None, None))):
            null += R3.measure_single(source, kind, first, SIMS, name, (700, 2500), NULL, n_total=2500, pool=pool,
                                      true_null=True)
    finally:
        pool.shutdown()
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} simulations per world")
    # unconditional power: upper-tail rejections of eligible trials over all trials seen
    acc = {}
    for r in power:
        a = acc.setdefault((r["world"], r["bars"], r["method"]), [0, 0, 0])
        a[0] += r["seen"]
        a[1] += r["eligible"]
        a[2] += r["upper"]
    print("unconditional one-sided 5% rejection of the planted direction, pooled over 8 rules")
    print(f"{'world':12s} {'rows':>5s} | " + " | ".join(f"{m:>5s} elig%  rej%  /b1" for m in POWER))
    for world in ("linear", "linear@0.06", "linear@0.12"):
        for rows in (700, 1200, 2500, 4000):
            base = acc[(world, rows, "b1")]
            parts = []
            for m in POWER:
                a = acc[(world, rows, m)]
                ratio = (a[2] / a[0]) / (base[2] / base[0]) if base[2] else float("nan")
                parts.append(f"{'':5s} {100 * a[1] / a[0]:5.1f} {100 * a[2] / a[0]:5.1f} {ratio:4.2f}")
            print(f"{world:12s} {rows:5d} | " + " | ".join(parts))
    C.pooled(null, NULL, "null worlds, pooled (summary only)", by=("world", "class_assigned", "bars"))
    C.table(null, NULL, "null worlds, per cell")
    C.dump(power, "e03_power")
    C.dump(null, "e03_null")
    timer.done()
