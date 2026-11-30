"""e13: summary of the tuning suite (`tuning.json`, `tuning_path.json`). No simulation.

The assessment script applies the reporting rule (2 000 simulations per measurement), under
which every tuning cell is `incomplete`. This script pools instead: a summary of tuning seeds,
never a criterion.

    python docs/lab/results/stat03/experiments/e13_tuning_summary.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4]))

from lab import evaluate as E  # noqa: E402


def load(name):
    result = json.loads((HERE.parent / name).read_text("utf-8"))
    single, family, tour = [], [], []
    for u in result["units"].values():
        single += [dict(r, section=u["section"]) for r in u.get("single", ())]
        family += [dict(r, section=u["section"]) for r in u.get("family", ())]
        if u["type"] == "tournament":
            tour.append(u)
    return result, single, family, tour


def pooled(records, key, methods, title):
    acc = {}
    for r in records:
        if r["method"] not in methods or not r["true_null"]:
            continue
        share = r["eligible"] / r["seen"] if r["seen"] else 0.0
        bucket = "95%+" if share >= 0.95 else "80%+" if share >= 0.80 else "less"
        a = acc.setdefault(key(r) + (bucket, r["method"]), [0, 0, 0, 0, 0.0, 0])
        a[0] += 1
        for i, k in enumerate(("eligible", "upper", "lower", "sum_t")):
            a[1 + i] += r[k]
        a[5] += r["seen"]
    print(title)
    print(f"{'group':44s} {'elig. share':11s} {'method':7s} {'cells':>6s} {'eligible':>9s} {'up%':>6s} {'lo%':>6s} {'mean t':>7s}")
    for k in sorted(acc):
        a = acc[k]
        if a[1]:
            print(f"{' / '.join(map(str, k[:-2])):44s} {k[-2]:11s} {k[-1]:7s} {a[0]:6d} {a[1]:9d} "
                  f"{100 * a[2] / a[1]:6.2f} {100 * a[3] / a[1]:6.2f} {a[4] / a[1]:+7.3f}")
    print()


if __name__ == "__main__":
    result, single, family, tour = load("tuning.json")
    print(f"tuning.json: code {result['code_sha256'][:16]}, method {result['method']}, scale {result['scale']}, "
          f"seeds {result['seed_block']}, complete {result['complete']}")
    pooled(single, lambda r: (r["class_assigned"],), ("s3", "s2", "i1", "b1"),
           "single tests, null records pooled by assigned class and share of eligible simulations (candidate's class "
           "for s3, b1, i1; STAT-02's class for s2)")
    pooled([r for r in single if r["method"] == "s3"], lambda r: (r["section"], r["world"], r["class_assigned"]), ("s3",),
           "candidate by section, world and assigned class")
    pooled([r for r in single if r["method"] == "s3"],
           lambda r: (str(r["class_true"]) + " -> " + r["class_assigned"],), ("s3",),
           "candidate by true and assigned class")

    print("families in which every member is a true null: any false promotion at 5% / 10%, upper Wilson end")
    print(f"{'section':18s} {'world':38s} {'rows':>5s} {'n':>4s} | " + " | ".join(
        f"{m:>5s}: 5%  (up)   10%  (up)  members" for m in ("s3", "tier")))
    cells = {}
    for r in family:
        if r["true_null"] and r["method"] in ("s3", "tier"):
            cells.setdefault((r["section"], r["world"], r["bars"]), {})[r["method"]] = r
    over = {"s3": 0, "tier": 0}
    for k in sorted(cells):
        parts = []
        for m in ("s3", "tier"):
            r = cells[k].get(m)
            if not r:
                parts.append(" " * 39)
                continue
            n = r["seen"]
            u5, u10 = E.wilson(r["any_false_05"], n)[1], E.wilson(r["any_false_10"], n)[1]
            over[m] += r["any_false_05"] / n > 0.075 or r["any_false_10"] / n > 0.15
            parts.append(f"{'':5s} {100 * r['any_false_05'] / n:4.1f} ({100 * u5:4.1f}) {100 * r['any_false_10'] / n:5.1f} "
                         f"({100 * u10:4.1f}) {r['admitted_members'] / n:5.1f}/{r['size']:<3d}")
        print(f"{k[0]:18s} {k[1][:38]:38s} {k[2]:5d} {cells[k]['s3']['seen']:4d} | " + " | ".join(parts))
    print(f"cells whose observed rate is above 7.5% at 5% or 15% at 10%: s3 {over['s3']}, tier {over['tier']} "
          f"of {len(cells)}")
    for m in ("s3", "tier", "i1", "b1"):
        k5 = sum(r["any_false_05"] for r in family if r["true_null"] and r["method"] == m)
        k10 = sum(r["any_false_10"] for r in family if r["true_null"] and r["method"] == m)
        n = sum(r["seen"] for r in family if r["true_null"] and r["method"] == m)
        mem = sum(r["admitted_members"] for r in family if r["true_null"] and r["method"] == m)
        size = sum(r["size"] * r["seen"] for r in family if r["true_null"] and r["method"] == m)
        print(f"  pooled {m:5s}: {100 * k5 / n:5.2f}% at 5%, {100 * k10 / n:5.2f}% at 10%, {n} searches, "
              f"{100 * mem / size:4.1f}% of members took part")
    print()

    print("power: one-sided 5% rejection in the planted direction over all simulations, as a ratio to b1")
    acc = {}
    for r in single:
        if r["section"] == "power" and not r["true_null"]:
            a = acc.setdefault((r["world"], r["bars"], r["method"]), [0, 0])
            a[0] += r["seen"]
            a[1] += r["upper"]
    for world, bars in sorted({k[:2] for k in acc}):
        base = acc[(world, bars, "b1")]
        print(f"  {world:12s} {bars:5d}  b1 {100 * base[1] / base[0]:5.1f}%  " + "  ".join(
            f"{m} {acc[(world, bars, m)][1] / acc[(world, bars, m)][0] / (base[1] / base[0]):4.2f}"
            for m in ("s3", "s2", "i1")))
    fam = {}
    for r in family:
        if r["section"] == "family_power":
            a = fam.setdefault(r["method"], [0, 0, 0])
            a[0] += r["seen"]
            a[1] += r["any_true_10"]
            a[2] += r["any_false_10"]
    print("  family_power, pooled over 16 cells: a true member promoted at 10% / a false one")
    for m, a in sorted(fam.items()):
        print(f"    {m:10s} {100 * a[1] / a[0]:5.1f}%  / {100 * a[2] / a[0]:5.1f}%   ({a[0]} searches)")
    print()
    print("tournament: share of worlds with a true claim / with a false claim at the pipeline's own level")
    for u in sorted(tour, key=lambda u: (u["world"], u["pipeline"])):
        own = u.get("own", {})
        t, f = own.get("any_true", [0, 0]), own.get("any_false", [0, 0])
        print(f"  {u['world']:34s} {u['pipeline']:28s} {u['sims']:4d} worlds  true {100 * t[0] / max(t[1], 1):5.1f}%  "
              f"false {100 * f[0] / max(f[1], 1):5.1f}%")
    print()

    result, single, family, tour = load("tuning_path.json")
    print(f"tuning_path.json: code {result['code_sha256'][:16]}, scale {result['scale']}, seeds {result['seed_block']}, "
          f"complete {result['complete']}")
    pooled(single, lambda r: (r["world"],), ("s3", "rgs", "s2flip"),
           "price rules, null records pooled by world (s3: sign flips; rgs: GJR recursion; s2flip: STAT-02)")
    print("cost: seconds and recomputed paths per test")
    cost = {}
    for r in single:
        a = cost.setdefault(r["method"], [0, 0.0, 0])
        a[0] += r["seen"]
        a[1] += r.get("seconds", 0.0)
        a[2] += r.get("paths", 0)
    for m, a in sorted(cost.items()):
        print(f"  {m:7s} {a[1] / a[0]:8.4f} s  {a[2] / a[0]:6.1f} paths")
