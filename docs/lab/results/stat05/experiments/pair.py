"""Paired comparison of option sets of lab.stat05 on the same worlds (development or tuning seeds).

    python docs/lab/results/stat05/experiments/pair.py SOURCE KIND BETA ROWS SIMS REPS FIRST-SEED RULES LABEL=JSON ...

SOURCE/KIND as in lab.stat05_run.world (`market` takes `null` or `drift`); RULES is a comma list of
rule-name prefixes or `all`. Prints, per rule and horizon group, the one-sided 5% rejection rates of
every option set and of the B1 reference, pooled over the horizons of the rule set.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from lab import engine as G
from lab import inference as I
from lab import sizemap as SZ
from lab import stat02 as S
from lab import stat02_run as R2
from lab import stat05 as X
from lab import stat05_run as R


def specs_of(source, kind, rules):
    name = {"stress": "stress", "stat02": kind, "market": "market", "lab": "power"}[source]
    specs = R2.specset(name)
    if rules != "all":
        specs = [n for n in specs if any(n["extensions"]["rule"].startswith(x) for x in rules.split(","))]
    return specs


def chunk(task):
    source, kind, beta, rows, seeds, reps, rules, variants = task
    specs = specs_of(source, kind, rules)
    wk = (() if kind == "null" else (("regime_drift", 0.003),)) if source == "market" else kind
    acc = {}
    for seed in seeds:
        ds, _ = R.world(source, wk, seed, beta, rows)
        eta = X.signs(reps, rows, seed, "experiment")
        cache = {}
        series = [G.compute(n, ds, cache=cache) for n in specs]
        classes = [S.classify(n, s, S.sources(n, ds))["class"] for n, s in zip(specs, series)]
        for i, (n, s) in enumerate(zip(specs, series)):
            tr = I.Trial(n, s)
            if not (tr.usable and tr.additive and s["valid"].sum() >= X.MIN_ROWS):
                continue
            t, q, _ = R2.METHODS["b1"](tr, None)
            a = acc.setdefault((n["extensions"]["rule"], n["target"]["horizon"], "b1"), [0, 0, 0, 0, 0.0])
            a[0] += 1; a[1] += 1; a[2] += int(t > R2._CRIT[0.95][q]); a[3] += int(t < -R2._CRIT[0.95][q]); a[4] += t
        for label, options in variants:
            got = X.test_many(specs, ds, series, eta, None, options, classes)
            for n, r in zip(specs, got):
                a = acc.setdefault((n["extensions"]["rule"], n["target"]["horizon"], label), [0, 0, 0, 0, 0.0])
                a[0] += 1
                if r["eligible"]:
                    a[1] += 1; a[2] += int(r["p_upper"] <= 0.05); a[3] += int(r["p_lower"] <= 0.05); a[4] += r["t"]
    return acc


def main(argv):
    source, kind, beta, rows, sims, reps, first, rules = argv[:8]
    beta, rows, sims, reps, first = float(beta), int(rows), int(sims), int(reps), int(first)
    variants = [(v.split("=", 1)[0], json.loads(v.split("=", 1)[1])) for v in argv[8:]]
    t0 = time.time()
    tasks = [(source, kind, beta, rows, list(range(a, min(a + 10, first + sims))), reps, rules, variants)
             for a in range(first, first + sims, 10)]
    with ProcessPoolExecutor(2) as pool:
        parts = list(pool.map(chunk, tasks))
    acc = {}
    for part in parts:
        for key, a in part.items():
            b = acc.setdefault(key, [0, 0, 0, 0, 0.0])
            for i in range(5):
                b[i] += a[i]
    print(f"# {source}/{kind} beta={beta:g} rows={rows} seeds={first}-{first + sims - 1} reps={reps} "
          f"elapsed={time.time() - t0:.0f}s variants={dict(variants)}")
    labels = ["b1"] + [v[0] for v in variants]
    for rule in sorted({k[0] for k in acc}):
        for h in sorted({k[1] for k in acc if k[0] == rule}):
            parts = []
            for label in labels:
                a = acc.get((rule, h, label))
                if not a or not a[1]:
                    parts.append(f"{label} -")
                    continue
                parts.append(f"{label} {a[1]} {100 * a[2] / a[1]:.1f}/{100 * a[3] / a[1]:.1f} {a[4] / a[1]:+.2f}")
            print(f"{rule[:14]:14s} h{h:<2d} | " + " | ".join(parts))
    for label in labels:
        tot = [sum(a[i] for k, a in acc.items() if k[2] == label) for i in range(4)]
        if tot[1]:
            print(f"pooled {label}: eligible {tot[1]}/{tot[0]} upper {100 * tot[2] / tot[0]:.2f}% of seen, "
                  f"{100 * tot[2] / tot[1]:.2f}% of eligible; lower {100 * tot[3] / tot[1]:.2f}% of eligible")


if __name__ == "__main__":
    main(sys.argv[1:])
