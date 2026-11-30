"""e10: the decision rule of TUNING.md section 2, applied to `tuning_path.json`.

No simulation. Rows are (world, rule, rows) of the null price-path sections pooled over the
horizons; a row fails if a one-sided 5% tail is above 7.0% or the absolute mean t is above 0.10.
`rgs` replaces sign flips (`s3`) if it has at least two failing rows fewer on the asymmetric
worlds and at most one more on the symmetric ones.

    python docs/lab/results/stat03/experiments/e10_scheme_decision.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASYMMETRIC = ("endo", "market", "skew", "lev", "svjump")
SYMMETRIC = ("garch", "null_garch")
LABELS = ("s3", "rgs", "s2flip")
TAIL, MEAN = 0.07, 0.10

if __name__ == "__main__":
    result = json.loads((HERE.parent / "tuning_path.json").read_text("utf-8"))
    acc = {}
    for unit in result["units"].values():
        if unit["section"] == "path_power":
            continue
        for r in unit["single"]:
            if r["method"] in LABELS and r["true_null"]:
                a = acc.setdefault((r["world"], r["rule"], r["bars"], r["method"]), [0, 0, 0, 0, 0.0])
                for i, k in enumerate(("seen", "eligible", "upper", "lower", "sum_t")):
                    a[i] += r[k]
    print(f"code {result['code_sha256'][:16]}, seeds {result['seed_block']}, complete {result['complete']}")
    print(f"{'world':11s} {'rule':12s} {'rows':>5s} | " + " | ".join(f"{m:>6s}: elig  up%  lo%  mean t  " for m in LABELS))
    fails = {m: {"asymmetric": 0, "symmetric": 0} for m in LABELS}
    rows = {m: {"asymmetric": 0, "symmetric": 0} for m in LABELS}
    for world, rule, bars in sorted({k[:3] for k in acc}):
        group = "asymmetric" if world in ASYMMETRIC else "symmetric" if world in SYMMETRIC else None
        parts = []
        for m in LABELS:
            a = acc.get((world, rule, bars, m))
            if not a or not a[1]:
                parts.append(" " * 31)
                continue
            n = a[1]
            bad = max(a[2], a[3]) / n > TAIL or abs(a[4] / n) > MEAN
            if group:
                rows[m][group] += 1
                fails[m][group] += bad
            parts.append(f"{'':6s}  {n:5d} {100 * a[2] / n:4.1f} {100 * a[3] / n:4.1f}  {a[4] / n:+.3f} {'F' if bad else ' '}")
        print(f"{world:11s} {rule:12s} {bars:5d} | " + " | ".join(parts))
    print()
    for m in LABELS:
        print(f"{m:7s} failing rows: asymmetric worlds {fails[m]['asymmetric']} of {rows[m]['asymmetric']}, "
              f"symmetric worlds {fails[m]['symmetric']} of {rows[m]['symmetric']}")
    better = fails["s3"]["asymmetric"] - fails["rgs"]["asymmetric"]
    worse = fails["rgs"]["symmetric"] - fails["s3"]["symmetric"]
    choice = "gjr" if better >= 2 and worse <= 1 else "flip"
    print(f"rgs has {better} failing rows fewer on asymmetric worlds and {worse} more on symmetric worlds: "
          f"SCHEME = {choice}")
