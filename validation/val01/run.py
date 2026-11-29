"""VAL-01 runner. Synthetic data only; reads the lab core and changes nothing in it.

    python validation/val01/run.py --all --out validation/val01/result.json
        agreement on fixed inputs, deterministic checks and every reporting cell
    python validation/val01/run.py --tuning --out validation/val01/tuning.json
        the parameter scan on tuning seeds (decides nothing, reported nowhere as a rate)
    python validation/val01/run.py --cells A.garch --sims 2000
        any subset of cells by id prefix: the minimal reproduction of one failure

Seeds are fixed, so a rerun on the same library versions reproduces the committed JSON.
"""
import argparse
import hashlib
import json
import multiprocessing
import platform
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import agree  # noqa: E402
import cells as C  # noqa: E402
import checks  # noqa: E402
import digest  # noqa: E402
import harness as H  # noqa: E402
import worlds as W  # noqa: E402

BASE_SHA = "a818d4bf8a99e5ffc3c3da8649e2413171f32c94"


SIMULATION_CODE = ("agree.py", "cells.py", "checks.py", "harness.py", "indep.py", "run.py",
                   "worlds.py")


def code_sha256(names=SIMULATION_CODE):
    """Hash of the code that produces the numbers. digest.py only tabulates them and has its
    own hash, so a change of wording there does not pretend to be a change of method."""
    h = hashlib.sha256()
    for name in sorted(names):
        h.update(name.encode() + b"\0" + (HERE / name).read_bytes().replace(b"\r\n", b"\n")
                 + b"\0")
    return h.hexdigest()


def provenance():
    import numpy
    import pandas
    import scipy
    import statsmodels
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True,
                              text=True, timeout=10).stdout.strip() or None
    except Exception:
        head = None
    return {"code_sha256": code_sha256(), "base_sha": BASE_SHA, "git_head_at_run": head,
            "lab_compute_fingerprint": H.P.compute_fingerprint(),
            "lab_policy": H.P.policy_id(H.POLICY),
            "versions": {"python": platform.python_version(), "numpy": numpy.__version__,
                         "scipy": scipy.__version__, "pandas": pandas.__version__,
                         "statsmodels": statsmodels.__version__},
            "random_namespace": W.NAMESPACE,
            "seed_ranges": {"tuning_from": W.TUNING_SEED0, "reporting_from": W.REPORT_SEED0,
                            "fixed_inputs_from": W.FIXED_SEED0},
            "failure_threshold": f"lower 95% Wilson bound above {H.THRESHOLD} x nominal"}


def run_cells(ids, workers, scale=1.0, sims=None, partial=None):
    """Run cells in order. With `partial`, finished cells are saved after each one and a
    restarted run with the same code reuses them, so an interrupted session loses one cell."""
    out, sha = {}, code_sha256()
    if partial and Path(partial).is_file():
        saved = json.loads(Path(partial).read_text(encoding="utf-8"))
        if saved.get("code_sha256") == sha and saved.get("scale") == [scale, sims]:
            out = {k: v for k, v in saved["cells"].items() if k in ids}
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        for cid in ids:
            if cid in out:
                print(f"{cid}: reused from {partial}", file=sys.stderr, flush=True)
                continue
            c = C.REG[cid]
            n = sims or max(20, int(round(c["sims"] * scale)))
            c["seed0"] = W.TUNING_SEED0 if c["stage"] == "tuning" else W.REPORT_SEED0
            t0 = time.time()
            res = pool.map(C.run_world, [(cid, c["seed0"] + i, i) for i in range(n)], chunksize=8)
            out[cid] = C.summarise(c, res)
            out[cid]["seconds"] = round(time.time() - t0, 1)
            print(f"{cid}: {n} sims in {out[cid]['seconds']} s", file=sys.stderr, flush=True)
            if partial:
                Path(partial).write_text(json.dumps(
                    {"code_sha256": sha, "scale": [scale, sims], "cells": out}, default=float),
                    encoding="utf-8")
    return {k: out[k] for k in ids}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--all", action="store_true", help="everything the report quotes")
    ap.add_argument("--tuning", action="store_true", help="the parameter scan on tuning seeds")
    ap.add_argument("--cells", help="comma-separated id prefixes of cells to run")
    ap.add_argument("--list", action="store_true", help="list cell ids and exit")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--scale", type=float, default=1.0, help="multiply every simulation count")
    ap.add_argument("--sims", type=int, help="simulation count for every selected cell")
    ap.add_argument("--out")
    a = ap.parse_args()

    if a.tuning:
        C.tuning()
    C.report()
    stage = "tuning" if a.tuning else "report"
    ids = [k for k, c in C.REG.items() if c["stage"] == stage]
    if a.cells:
        ids = [k for k in C.REG if any(k.startswith(p) for p in a.cells.split(","))]
    if a.list:
        print("\n".join(f"{k}\t{C.REG[k]['stage']}\t{C.REG[k]['sims']}" for k in ids))
        return
    t0 = time.time()
    out = {"val01": "btc-lab/val01-result/1", "stage": stage, **provenance()}
    if a.all:
        out["agreement"] = agree.run()
        out["checks"] = checks.run()
    out["cells"] = run_cells(ids, a.workers, a.scale, a.sims,
                             a.out + ".partial" if a.out else None)
    if stage == "report":
        out.update(digest.tabulate(out))
        out["digest_sha256"] = code_sha256(("digest.py", "notes.json"))
    out["seconds"] = round(time.time() - t0, 1)
    text = json.dumps(out, indent=1, sort_keys=True, default=float)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8", newline="\n")
        Path(a.out + ".partial").unlink(missing_ok=True)
    else:
        print(text)


if __name__ == "__main__":
    main()
