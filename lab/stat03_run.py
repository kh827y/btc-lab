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


def _differences(want, got):
    """Cells that differ between two section results, as (cell, method or field)."""
    out = []
    for key in sorted(set(want) | set(got)):
        a, b = want.get(key), got.get(key)
        if a is None or b is None:
            out.append((key, "missing in " + ("the run" if b is None else "the committed file")))
        elif a != b:
            fields = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
            if "methods" in fields:
                fields += ["methods." + m for m in sorted(set(a["methods"]) | set(b["methods"]))
                           if a["methods"].get(m) != b["methods"].get(m)]
            out.append((key, ", ".join(fields)))
    return out


def baseline(workers=2, log=None):
    """Reproduce the declared STAT-02 tuning sections and compare them with the committed file."""
    committed = json.loads(BASELINE_FILE.read_text("utf-8"))["sections"]
    out = {"format": "btc-lab/stat03-baseline/1", "compared_with": "docs/lab/results/stat02/tuning_v1.json",
           "stat02_code_sha256": R2.code_sha256(), "sections": {}}
    pool = _pool(workers)
    try:
        for index, (name, kind, cfg, tune, _) in enumerate(R2.PLAN):
            if name not in BASELINE_SECTIONS:
                continue
            t0 = time.time()
            got = R2.run_section(index, name, kind, cfg, tune, "tune", pool, R2.DESIGNS["tune"])
            # The committed file went through JSON, so the run does too before it is compared.
            got = json.loads(json.dumps(got))
            want = committed[name]
            diff = _differences(want["cells"], got["cells"])
            out["sections"][name] = {
                "seeds": got["seeds"], "seeds_committed": want["seeds"], "sims": got["sims"],
                "cells": len(got["cells"]), "cells_committed": len(want["cells"]),
                "identical": len(got["cells"]) - len([d for d in diff if d[0] in got["cells"]]),
                "different": [list(d) for d in diff], "elapsed_s": round(time.time() - t0, 1)}
            if log:
                log(f"{name}: {len(got['cells'])} cells, {len(diff)} differ, {out['sections'][name]['elapsed_s']} s")
    finally:
        if pool:
            pool.shutdown()
    out["reproduced"] = all(not s["different"] and s["seeds"] == s["seeds_committed"]
                            for s in out["sections"].values())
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
                      "sections": {k: [v["cells"], len(v["different"])] for k, v in result["sections"].items()}}))
    return 0 if result["reproduced"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
