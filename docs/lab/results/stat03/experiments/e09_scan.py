"""e09: what does the extended response scan see, and how often does it cry wolf?

Worlds `resp` and `respa` of `lab.stat03_worlds` (truth recorded per column: how it responds, at
what lag, how strongly). Every column raw and as a 90-bar z-score at horizon 28, plus the rule
whose eligibility mask responds, at 700 and 2 500 rows. For each threshold of the scan
(RESPONSE_Z = 4, 5, 6) the share of simulations in which the rule is classed `responsive`, and
for comparison the classifier of STAT-02 (linear, lags 0-5). Seeds 1 090 000 .. (script 9).

    python docs/lab/results/stat03/experiments/e09_scan.py [simulations]
"""
import sys

import common as C
from common import R2, R3, S3

SIMS = int(sys.argv[1]) if len(sys.argv) > 1 else 300
ZS = (4.0, 5.0, 6.0)
ROWS = (700, 2500)
NAME = ("resp", None, (28,))


def chunk(task):
    """{(spec index, rows, label): simulations classed responsive}; label "s2" or the threshold."""
    kind, seeds = task
    from lab import engine as G
    from lab import sizemap as SZ
    from lab import stat02 as S2
    specs = R3.specs_of(NAME)
    out = {}
    for seed in seeds:
        ds, _ = R3.world("stat03", kind, seed, 0.0, max(ROWS))
        cache = {}
        full = [G.compute(n, ds, cache=cache) for n in specs]
        raw = [S2.sources(n, ds) for n in specs]
        for rows in ROWS:
            basis = None
            for i, n in enumerate(specs):
                s = SZ.head_series(n, full[i], rows)
                if basis is None:
                    basis = S3.response_basis(s["r"])
                x = [v[:rows] for v in raw[i]]
                hit = S2.classify(n, s, x)["class"] == "responsive"
                out[(i, rows, "s2")] = out.get((i, rows, "s2"), 0) + hit
                for z in ZS:
                    S3.RESPONSE_Z = z
                    hit = S3.classify(n, s, x, basis)["class"] == "responsive"
                    out[(i, rows, z)] = out.get((i, rows, z), 0) + hit
    return out


if __name__ == "__main__":
    timer = C.Timer()
    first = C.first_seed(9)
    specs = R3.specs_of(NAME)
    pool = R3._pool(2)
    print(f"seeds {first} .. {first + SIMS - 1}, {SIMS} simulations per world; share classed responsive (%)")
    try:
        for kind in ("resp", "respa"):
            truth = R3.column_truth("stat03", kind)
            from lab import stat03_worlds as W3
            detail = W3.make(kind, 0, 400)[1]["columns"]
            acc = {}
            for part in pool.map(chunk, [(kind, c) for c in R2._chunks(first, SIMS, 10)]):
                for key, k in part.items():
                    acc[key] = acc.get(key, 0) + k
            print(f"\nworld {kind}")
            print(f"{'rule':18s} {'truth':10s} {'how':10s} {'lag':>3s} {'d':>4s} | "
                  + " | ".join(f"rows {r}: {'s2':>5s} " + " ".join(f"z={z:g}".rjust(5) for z in ZS) for r in ROWS))
            for i, n in enumerate(specs):
                rule = n["extensions"]["rule"]
                col = "gate" if "gate" in rule else rule.split("_raw")[0].split("_z90")[0]
                t = detail[col]
                line = (f"{rule[:18]:18s} {R3.class_true(n, truth) or '?':10s} {str(t['how'] or '-'):10s} "
                        f"{'-' if t['lag'] is None else t['lag']:>3} {'-' if t['strength'] is None else t['strength']:>4} | ")
                line += " | ".join(f"{'':10s} " + " ".join(f"{100 * acc[(i, r, lab)] / SIMS:5.1f}" for lab in ("s2",) + ZS)
                                   for r in ROWS)
                print(line)
    finally:
        pool.shutdown()
    timer.done()
