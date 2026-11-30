"""Runs of STAT-03: baseline reproduction, tuning and reporting. Synthetic data only.

    python -m lab.stat03_run --baseline --out docs/lab/results/stat03/baseline.json

`--baseline` evaluates the sections of the STAT-02 tuning suite declared in
docs/lab/results/stat03/SEEDS.md with the frozen STAT-02 code and compares every cell with the
committed tuning file. It uses spent STAT-02 tuning seeds, decides nothing and draws no seed of
namespace 124.
"""
import argparse
import json
import multiprocessing
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import stat02_run as R2

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "lab" / "results"
BASELINE_SECTIONS = ("map_market", "power", "flip_lab")       # SEEDS.md section 3
BASELINE_FILE = RESULTS / "stat02" / "tuning_v1.json"


def _pool(workers):
    if workers <= 1:
        return None
    return ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn"))


def compare_cells(want, got):
    """Field-by-field comparison of two section results (cell -> record).

    Every number both sides hold is compared exactly. A field or method that only one side holds
    is listed and not counted: the committed tuning file predates additions of the frozen code.
    Returns {"compared", "equal", "different": {field: [count, example]}, "only_run", "only_file"}.
    """
    compared = equal = 0
    different, only_run, only_file = {}, set(), set()

    def check(field, a, b, key):
        nonlocal compared, equal
        compared += 1
        if a == b:
            equal += 1
        else:
            entry = different.setdefault(field, [0, [key, a, b]])
            entry[0] += 1

    for key in sorted(set(want) | set(got)):
        a, b = want.get(key), got.get(key)
        if a is None or b is None:
            (only_file if b is None else only_run).add("cell " + key)
            continue
        for field in sorted((set(a) | set(b)) - {"methods"}):
            if field not in a or field not in b:
                (only_run if field not in a else only_file).add(field)
            else:
                check(field, a[field], b[field], key)
        for m in sorted(set(a["methods"]) | set(b["methods"])):
            if m not in a["methods"] or m not in b["methods"]:
                (only_run if m not in a["methods"] else only_file).add("methods." + m)
                continue
            for name, x, y in zip(R2.FIELDS, a["methods"][m], b["methods"][m]):
                check(f"methods.{m}.{name}", x, y, key)
    return {"compared": compared, "equal": equal, "different": different,
            "only_run": sorted(only_run), "only_file": sorted(only_file)}


def baseline(workers=2, log=None, work="data/stat-03/work"):
    """Reproduce the declared STAT-02 tuning sections and compare them with the committed file.

    A finished section is kept in `work` and reused, so the comparison can be repeated without
    simulating again.
    """
    committed = json.loads(BASELINE_FILE.read_text("utf-8"))["sections"]
    out = {"format": "btc-lab/stat03-baseline/2", "compared_with": "docs/lab/results/stat02/tuning_v1.json",
           "stat02_code_sha256": R2.code_sha256(), "sections": {}}
    work = Path(work) / "baseline"
    work.mkdir(parents=True, exist_ok=True)
    pool = None
    try:
        for index, (name, kind, cfg, tune, _) in enumerate(R2.PLAN):
            if name not in BASELINE_SECTIONS:
                continue
            saved = work / f"{name}-{tune}-{out['stat02_code_sha256'][:12]}.json"
            if saved.is_file():
                got = json.loads(saved.read_text("utf-8"))
            else:
                pool = pool or _pool(workers)
                t0 = time.time()
                got = R2.run_section(index, name, kind, cfg, tune, "tune", pool, R2.DESIGNS["tune"])
                got["elapsed_s"] = round(time.time() - t0, 1)
                saved.write_text(json.dumps(got), "utf-8")
                got = json.loads(saved.read_text("utf-8"))      # as the committed file: through JSON
            want = committed[name]
            cmp = compare_cells(want["cells"], got["cells"])
            out["sections"][name] = dict(cmp, seeds=got["seeds"], seeds_committed=want["seeds"], sims=got["sims"],
                                         cells=len(got["cells"]), cells_committed=len(want["cells"]),
                                         elapsed_s=got["elapsed_s"])
            if log:
                log(f"{name}: {cmp['equal']} of {cmp['compared']} shared numbers equal, {got['elapsed_s']} s")
    finally:
        if pool:
            pool.shutdown()
    out["reproduced"] = all(s["equal"] == s["compared"] and s["seeds"] == s["seeds_committed"]
                            and s["cells"] == s["cells_committed"] for s in out["sections"].values())
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m lab.stat03_run", description=__doc__.split("\n")[0])
    ap.add_argument("--baseline", action="store_true", help="reproduce the declared STAT-02 tuning cells")
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args(argv)
    log = lambda m: print(m, file=sys.stderr, flush=True)
    if not a.baseline:
        ap.error("nothing to do: give --baseline")
    result = baseline(a.workers, log)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"reproduced": result["reproduced"],
                      "sections": {k: [v["equal"], v["compared"], sorted(v["different"])]
                                   for k, v in result["sections"].items()}}))
    return 0 if result["reproduced"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
