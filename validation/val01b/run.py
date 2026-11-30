"""VAL-01B runner. Synthetic data only; imports the lab and VAL-01 and changes neither.

    python validation/val01b/run.py --list
    python validation/val01b/run.py --cross-check --system all --out validation/val01b/crosscheck.json
        VAL-01's failure worlds and BENCH-01's trap and control cells on fresh seeds against the B1
        reference, the I1 engine at BASE and the STAT-02 candidate with its declared matrix
    python validation/val01b/run.py --cross-check --system lab.stat03_engine --matrix new_matrix.json --out x.json
        the same cross-check for any ICD-H module by dotted name and any admissibility file
        (--lookup module:function for a matrix with other coordinates)
    python validation/val01b/run.py --cross-check --system stat02 --cells B.len700.rho0.999
        the minimal reproduction of the records of one cell (printed, nothing is written)
    python validation/val01b/run.py --attacks --out validation/val01b/result.json
        the Part B attacks on reporting seeds (--tune: the tuning scan, which decides nothing)

Runs are resumable: finished chunks are kept under data/VAL-01B/work/ and read back when the code,
the seeds and the system are unchanged. Reporting seeds are refused while the simulation code or
the protocol has uncommitted changes; --dev runs the same cells on development seeds.
"""
import argparse
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if sys.path and Path(sys.path[0] or ".").resolve() == HERE:      # as a script: keep this directory off the path,
    del sys.path[0]                                              # VAL-01 imports its own modules by bare name
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from validation.val01b import BASE_SHA, NAMESPACE, TASK  # noqa: E402
from validation.val01b import adapters as A  # noqa: E402
from validation.val01b import decide as D  # noqa: E402
from validation.val01b import xcheck as X  # noqa: E402

FROZEN = ("PROTOCOL.md", "PROTOCOL_ATTACKS.md", "seeds.json") + X.CODE + ("attack_worlds.py", "attacks.py", "run.py")


def git(*args):
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:                                       # noqa: BLE001
        return ""


def frozen_state():
    """(commit of the protocol, HEAD, files of this task that differ from HEAD)."""
    rel = [f"validation/val01b/{name}" for name in FROZEN]
    dirty = [line.split(maxsplit=1)[1] for line in git("status", "--porcelain", "--", *rel).splitlines()
             if len(line.split(maxsplit=1)) == 2]
    return git("log", "-1", "--format=%H", "--", "validation/val01b/PROTOCOL.md"), git("rev-parse", "HEAD"), dirty


def provenance(stage):
    import numpy
    import pandas
    import scipy
    import statsmodels
    protocol, head, dirty = frozen_state()
    val01 = json.loads((X.VAL01 / "failure_worlds.json").read_text(encoding="utf-8"))
    return {"task": TASK, "base_sha": BASE_SHA, "git_head": head, "protocol_commit": protocol,
            "uncommitted": dirty, "stage": stage, "namespace": NAMESPACE,
            "code_sha256": X.code_sha256(), "runner_sha256": A.file_sha256([HERE / "run.py"]),
            "val01_failure_worlds": {"records": len(val01["failures"]), "code_sha256": val01["code_sha256"],
                                     "sha256": A.file_sha256([X.VAL01 / "failure_worlds.json"])},
            "lab_compute_fingerprint": A.P.compute_fingerprint(), "lab_policy": A.P.policy_id(A.POLICY),
            "versions": {"python": platform.python_version(), "numpy": numpy.__version__, "scipy": scipy.__version__,
                         "pandas": pandas.__version__, "statsmodels": statsmodels.__version__},
            "rule": {"threshold": D.THRESHOLD, "min_simulations": D.MIN_SIMS, "interval": "two-sided 95% Wilson",
                     "not_applicable_classes": D.NOT_APPLICABLE,
                     "status": "validation/val01b/decide.py status(); PROTOCOL.md section 3"}}


def wanted_systems(spec, matrix, lookup):
    names = list(A.BUILTIN) if spec == "all" else [s for s in spec.split(",") if s]
    return [(n, None, None) if n in ("b1", "i1") else (n, matrix, lookup) for n in names]


def select(prefixes, source=None):
    reg = X.registry()
    ids = [k for k, c in reg.items() if source is None or c["source"] in source]
    if prefixes:
        ids = [k for k in ids if any(k.startswith(p) for p in prefixes.split(","))]
    return ids


def write(doc, out):
    text = json.dumps(doc, indent=1, sort_keys=True, default=float)
    if out:
        Path(out).write_text(text + "\n", encoding="utf-8", newline="\n")
    else:
        print(text)


def guard_reporting(stage):
    """Reporting seeds are evaluated only by committed code under a committed protocol."""
    protocol, _, dirty = frozen_state()
    if stage == "report" and (dirty or not protocol):
        sys.exit("refusing to evaluate reporting seeds: commit the protocol and the code first "
                 f"(uncommitted: {dirty or 'PROTOCOL.md has no commit'}); use --dev for development seeds")


def cross_check(a):
    stage = "dev" if a.dev else "report"
    guard_reporting(stage)
    wanted = wanted_systems(a.system, a.matrix, a.lookup)
    ids = select(a.cells, ("val01", "bench01"))
    t0, prov = time.time(), provenance(stage)
    results = X.run(ids, wanted, a.workers, stage, a.sims,
                    meta={"git_head": prov["git_head"], "protocol_commit": prov["protocol_commit"]})
    recs = X.records(results, wanted, stage)
    reg = X.registry()
    doc = {"schema": "btc-lab/val01b-crosscheck/1", **prov,
           "systems": {X.system(*w).name: X.system(*w).describe() for w in wanted},
           "cells": {cid: {"source": reg[cid]["source"], "class": reg[cid]["class"], "world": reg[cid]["kind"],
                           "rows": reg[cid]["rows"], "params": reg[cid]["params"], "simulations": r["n"],
                           "seeds": [r["seed0"], r["seed0"] + r["n"] - 1], "seconds": r["seconds"],
                           "first_run": r["meta"]} for cid, r in results.items()},
           "seed_block": [min(r["seed0"] for r in results.values()),
                          max(r["seed0"] + r["n"] - 1 for r in results.values())] if results else None,
           "records": recs, "summary": X.summary(recs), "seconds": round(time.time() - t0, 1)}
    write(doc, a.out)
    for name, s in doc["summary"].items():
        print(name, s["status"], s.get("reference", ""), file=sys.stderr)


def listing(a):
    reg = X.registry()
    for cid in select(a.cells):
        c = reg[cid]
        print(f"{cid}\t{c['source']}\t{c['class']}\trows={c['rows']}\tsims={c['sims']}\t"
              f"targets={len(X.targets(c))}\treport_seeds={X.seed0(c)}-{X.seed0(c) + c['sims'] - 1}")
    print(f"systems: {', '.join(A.BUILTIN)} or any ICD-H module by dotted name", file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--list", action="store_true", help="list cells with their seed blocks and exit")
    ap.add_argument("--cross-check", action="store_true", help="VAL-01 failure worlds and BENCH-01 cells")
    ap.add_argument("--attacks", action="store_true", help="the Part B attacks")
    ap.add_argument("--tune", action="store_true", help="with --attacks: the tuning scan on tuning seeds")
    ap.add_argument("--system", default="all", help="all, b1, i1, stat02 or a dotted ICD-H module (comma-separated)")
    ap.add_argument("--matrix", help="admissibility file for the ICD-H systems")
    ap.add_argument("--lookup", help="module:function, the lookup of a matrix with other coordinates")
    ap.add_argument("--cells", help="comma-separated id prefixes of cells")
    ap.add_argument("--sims", type=int, help="simulation count for every selected cell")
    ap.add_argument("--dev", action="store_true", help="development seeds; decides nothing")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.attacks:
        from validation.val01b import attacks
        return attacks.main(a, sys.modules[__name__])
    if a.list:
        return listing(a)
    if a.cross_check:
        return cross_check(a)
    ap.error("one of --list, --cross-check, --attacks")


if __name__ == "__main__":
    main()
