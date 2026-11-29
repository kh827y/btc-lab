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
import harness as H  # noqa: E402
import worlds as W  # noqa: E402

BASE_SHA = "a818d4bf8a99e5ffc3c3da8649e2413171f32c94"


def code_sha256():
    """Hash of every Python file of this package: the code that produced a result file."""
    h = hashlib.sha256()
    for path in sorted(HERE.glob("*.py")):
        h.update(path.name.encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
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


def run_cells(ids, workers, scale=1.0, sims=None):
    out = {}
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        for cid in ids:
            c = C.REG[cid]
            n = sims or max(20, int(round(c["sims"] * scale)))
            c["seed0"] = W.TUNING_SEED0 if c["stage"] == "tuning" else W.REPORT_SEED0
            t0 = time.time()
            res = pool.map(C.run_world, [(cid, c["seed0"] + i, i) for i in range(n)], chunksize=8)
            out[cid] = C.summarise(c, res)
            out[cid]["seconds"] = round(time.time() - t0, 1)
            print(f"{cid}: {n} sims in {out[cid]['seconds']} s", file=sys.stderr, flush=True)
    return out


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
    if hasattr(C, "report"):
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
        if hasattr(C, "checks"):
            out["checks"] = C.checks()
    out["cells"] = run_cells(ids, a.workers, a.scale, a.sims)
    if a.all and hasattr(C, "digest"):
        out.update(C.digest(out))
    out["seconds"] = round(time.time() - t0, 1)
    text = json.dumps(out, indent=1, sort_keys=True, default=float)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    else:
        print(text)


if __name__ == "__main__":
    main()
