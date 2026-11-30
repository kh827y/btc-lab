"""Shared by the exploratory scripts of STAT-03. Tuning seeds only (block `tune_scratch`).

Script k uses in-namespace seeds 1 000 000 + 10 000 * k .. + 9 999. Every script prints a table
and its output is kept beside it as `<script>.out.txt`, whatever the outcome.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[5]))

from lab import stat02_run as R2          # noqa: E402
from lab import stat03 as S3              # noqa: E402
from lab import stat03_run as R3          # noqa: E402

STRESS_RESP = ("fb90_raw", "fb98_raw", "fb995_raw", "fb98_z90")
STRESS_PRICE = ("trend_z200", "mom_ret90", "dip_rank365", "dip_ret30", "value_low", "rvol_rank365")
STRESS_EXO = ("x90_z90", "x98_raw", "x995_raw", "vol_raw")


def first_seed(script):
    first = S3.BLOCKS["tune_scratch"][0] + 10_000 * script
    assert S3.block_of(first) == "tune_scratch" and S3.block_of(first + 9_999) == "tune_scratch"
    return first


def pct(rate):
    return "   - " if rate is None else f"{100 * rate[0]:5.1f}"


def table(records, methods, title):
    """One line per (world, rule, horizon, rows, class); per method: eligible, upper, lower, mean t."""
    cells = {}
    for r in records:
        cells.setdefault((r["world"], r["rule"], r["horizon"], r["bars"], r["class_assigned"]), {})[r["method"]] = r
    print(title)
    print(f"{'world':14s} {'rule':13s} {'h':>3s} {'rows':>5s} {'class':10s} | "
          + " | ".join(f"{m:>6s}: elig   up   lo  mean" for m in methods))
    for key in sorted(cells):
        line = f"{key[0][:14]:14s} {key[1][:13]:13s} {key[2]:3d} {key[3]:5d} {key[4]:10s} | "
        parts = []
        for m in methods:
            r = cells[key].get(m)
            if r is None or not r["eligible"]:
                parts.append(f"{'':6s}  {0 if r is None else r['eligible']:5d}    -    -     -")
                continue
            n = r["eligible"]
            parts.append(f"{'':6s}  {n:5d} {pct(R2.rate(r['upper'], n))} {pct(R2.rate(r['lower'], n))} "
                         f"{r['sum_t'] / n:+.2f}")
        print(line + " | ".join(parts))


def pooled(records, methods, title, by=("world", "class_assigned")):
    """Rates pooled over rules, horizons and rows: a summary, never a criterion."""
    acc = {}
    for r in records:
        key = tuple(r[k] for k in by) + (r["method"],)
        a = acc.setdefault(key, [0, 0, 0, 0, 0.0, 0, 0.0])
        a[0] += r["seen"]
        a[1] += r["eligible"]
        a[2] += r["upper"]
        a[3] += r["lower"]
        a[4] += r["sum_t"]
        if r["eligible"]:
            a[5] += 1
            a[6] = max(a[6], abs(r["sum_t"] / r["eligible"]))
    print(title)
    print(f"{' / '.join(by):28s} {'method':7s} {'seen':>7s} {'elig':>7s} {'up%':>5s} {'lo%':>5s} {'mean t':>7s} "
          f"{'max|mean t| of a cell':>22s}")
    for key in sorted(acc):
        a = acc[key]
        if not a[1]:
            print(f"{' / '.join(map(str, key[:-1])):28s} {key[-1]:7s} {a[0]:7d} {a[1]:7d}")
            continue
        print(f"{' / '.join(map(str, key[:-1])):28s} {key[-1]:7s} {a[0]:7d} {a[1]:7d} {100 * a[2] / a[1]:5.1f} "
              f"{100 * a[3] / a[1]:5.1f} {a[4] / a[1]:+7.3f} {a[6]:22.2f}")


class Timer:
    def __init__(self):
        self.t0 = time.time()

    def done(self):
        print(f"seconds {time.time() - self.t0:.1f}")


WORK = Path(__file__).resolve().parents[5] / "data" / "stat-03" / "work" / "exp"


def dump(records, name):
    """Records of a script as JSON in the ignored work directory, for ad hoc queries (`show`)."""
    import json
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / f"{name}.json").write_text(json.dumps(records), "utf-8")


def show(name, methods, where=None, min_eligible=200):
    """Print cells of a dumped script: `where` is a predicate on a record."""
    import json
    records = json.loads((WORK / f"{name}.json").read_text("utf-8"))
    cells = {}
    for r in records:
        if r["method"] in methods and (where is None or where(r)):
            cells.setdefault((r["world"], r["rule"], r["horizon"], r["bars"], r["class_assigned"]), {})[r["method"]] = r
    print(f"{'world':8s} {'rule':12s} {'h':>2s} {'rows':>4s} {'cls':4s}|" + "|".join(f"{m:>5s} n  up  lo  mean" for m in methods))
    for key in sorted(cells):
        if max(r["eligible"] for r in cells[key].values()) < min_eligible:
            continue
        parts = []
        for m in methods:
            r = cells[key].get(m)
            if r is None or not r["eligible"]:
                parts.append(" " * 21)
                continue
            n = r["eligible"]
            parts.append(f"{n:5d} {100 * r['upper'] / n:4.1f} {100 * r['lower'] / n:4.1f} {r['sum_t'] / n:+.2f}")
        print(f"{key[0][:8]:8s} {key[1][:12]:12s} {key[2]:2d} {key[3]:4d} {key[4][:4]:4s}|" + "|".join(parts))


if __name__ == "__main__":
    # python common.py <script> <method,method> [world|any] [rule substring|any] [rows]
    a = sys.argv[1:]
    world = a[2] if len(a) > 2 and a[2] != "any" else None
    rule = a[3] if len(a) > 3 and a[3] != "any" else None
    rows = int(a[4]) if len(a) > 4 else None
    show(a[0], a[1].split(","), lambda r: (world is None or r["world"].startswith(world))
         and (rule is None or rule in r["rule"]) and (rows is None or r["bars"] == rows))
