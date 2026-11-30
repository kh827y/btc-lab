"""ACC-01 Part B: declared random samples of committed cells of BENCH-01, SEARCH-01, STAT-01, VAL-01.

    python validation/acc01/acc01_partb.py --task BENCH-01 [--out DIR] [--test]

For the sample of results/samples.json (drawn and committed before any of these runs):
  run 1  every sampled unit at BASE with two workers, compared with the committed file;
  run 2  the same units at the task commit with two workers, compared with the committed file;
  determinism, on the first sampled unit: BASE again with two workers and BASE with one worker;
         both must equal run 1.
The task's unit tests are run at BASE and at the task commit. Each unit is one process and one
cached step, so an interruption loses one unit. `--test` runs the units of the task at 2% of the
simulation count where the runner has a scale option; it compares nothing.
Writes results/<task>.json. No acceptance statement: these rates depend on the inference core.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402
import acc01_parta as A  # noqa: E402

TESTS = {"BENCH-01": ["tests.test_lab_markets", "tests.test_lab_markets_effects", "tests.test_lab_markets_stylized"],
         "SEARCH-01": ["tests.test_lab_adaptive"],
         "STAT-01": ["tests.test_lab_inference", "tests.test_lab_inference_core"],
         "VAL-01": ["discover", "-s", "validation/val01", "-p", "test_*.py"]}
RESULT = {"BENCH-01": "bench01", "SEARCH-01": "search01", "STAT-01": "stat01", "VAL-01": "val01"}


# -- inner: one unit, inside a tree ---------------------------------------------------------------
def unit_bench01(unit, workers, scratch, scale):
    out = scratch / "out.json"
    cmd = [sys.executable, "-m", "lab.tournament", "--suite", "dev", "--pipeline", "baseline", "--workers", str(workers),
           "--cells", unit, "--out", str(out)] + (["--scale", str(scale)] if scale != 1.0 else [])
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0 or not out.is_file():
        raise RuntimeError(f"lab.tournament exit {done.returncode}: {done.stderr[-1500:]}")
    doc = json.loads(out.read_text("utf-8"))
    return {"pieces": doc["cells"], "provenance": {k: doc.get(k) for k in ("code_sha256", "compute_fingerprint", "pipeline", "scale")}}


def unit_val01(unit, workers, scratch, scale):
    out = scratch / "out.json"
    cmd = [sys.executable, "validation/val01/run.py", "--cells", unit, "--workers", str(workers), "--out", str(out)] \
        + (["--scale", str(scale)] if scale != 1.0 else [])
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0 or not out.is_file():
        raise RuntimeError(f"validation/val01/run.py exit {done.returncode}: {done.stderr[-1500:]}")
    doc = json.loads(out.read_text("utf-8"))
    return {"pieces": doc["cells"], "provenance": {k: doc.get(k) for k in ("code_sha256", "lab_compute_fingerprint")}}


def unit_search01(unit, workers, scratch, scale):
    from lab import adaptive as S
    from lab.canonical import plain
    section, rest = unit.split("/", 1)
    if section in ("size", "power"):
        cell = [c for c in S.CELLS[section] if f"{c[0]}/{c[1]}@{c[2]:g}" == rest]
        S.CELLS[section] = cell                # the task's cell table, narrowed in memory
        piece = S.run_cells(section, "report", scale, workers)[rest]
    else:
        if section == "mde_power":
            S.MDE = dict(S.MDE, betas=tuple(b for b in S.MDE["betas"] if f"{b:g}" == rest))
        got = S.run_mde(section, "report", scale, workers)
        piece = {"batches": got["batches"], "sims": got["sims"], "first_seed": got["first_seed"], "cell": got["betas"][rest]}
    return {"pieces": {unit: plain(piece)}, "provenance": plain(S.code_fingerprint())}


def stat01_calls(S, r):
    """name of a build -> (Runner method, arguments), as lab.sizemap.run issues them for the report suite."""
    n_map, n_a, n_pow, n_b, n_fam, n_fpow, n_dense = (r.sims(x) if x else 0 for x in S.PLAN["report"])
    label = lambda kind: kind if isinstance(kind, str) else "_".join(map(str, kind))
    single = lambda sec, kind, beta: f"{sec}__{label(kind)}__b{beta:g}"
    family = lambda sec, fam, kind, beta, rows: f"{sec}__{fam}__{label(kind)}__b{beta:g}__r{rows}"
    calls = {}
    for kind in S.SW.NULLS:
        calls[single("stress_map", kind, 0.0)] = ("single", ("stress_map", "stress", kind, 0.0, "stress", S.ROWS, max(S.ROWS), n_map, True))
    for kind in ("null_iid", "null_garch"):
        calls[single("probe_a", kind, 0.0)] = ("single", ("probe_a", "lab", kind, 0.0, "price", (700, 1200, 2500), 3200, n_a, False))
    for beta in (0.06, 0.12):
        calls[single("single_power", "linear", beta)] = ("single", ("single_power", "lab", "linear", beta, "power", S.ROWS, max(S.ROWS), n_pow, False))
    for rows, regime, drift, rho in S.PROBE_B:
        for fam in ("grid", "level"):
            calls[family("probe_b", fam, (regime, drift, rho), 0.0, rows)] = (
                "family", ("probe_b", "slow", (regime, drift, rho), 0.0, fam, rows, rows, n_b))
    for kind in S.B.NULLS:
        calls[family("family_null", "grid", kind, 0.0, S.B.N_EXPLORE)] = (
            "family", ("family_null", "lab", kind, 0.0, "grid", S.B.N_EXPLORE, S.B.N_TOTAL, n_fam))
    for kind in S.B.EFFECTS:
        for beta in (0.06, 0.12):
            calls[family("family_power", "grid", kind, beta, S.B.N_EXPLORE)] = (
                "family", ("family_power", "lab", kind, beta, "grid", S.B.N_EXPLORE, S.B.N_TOTAL, n_fpow))
    for beta in (0.06, 0.12):
        calls[family("dense", "grid", "dense", beta, S.B.N_EXPLORE)] = (
            "family", ("dense", "stress", "dense", beta, "grid", S.B.N_EXPLORE, S.B.N_TOTAL, n_dense))
    return calls


def unit_stat01(unit, workers, scratch, scale):
    from lab import sizemap as S
    r = S.Runner("report", workers, scale, scratch / "work")      # fresh directory: nothing is reused
    method, args = stat01_calls(S, r)[unit]
    if method == "single":
        cells, fams, seeds = r.single(*args)
        piece = {"cells": cells, "families": fams, "seeds": seeds}
    else:
        piece = {"family": r.family(*args)}
    if r.pool is not None:
        r.pool.shutdown()
    piece = json.loads(json.dumps(piece))
    return {"pieces": piece, "provenance": {"code_sha256": S.code_sha256(), "section": args[0], "beta": args[3],
                                            "kind": args[2] if isinstance(args[2], str) else list(args[2]),
                                            "family": args[4] if method == "family" else None}}


UNIT = {"BENCH-01": unit_bench01, "SEARCH-01": unit_search01, "STAT-01": unit_stat01, "VAL-01": unit_val01}


def inner_main(task, unit, workers, scale, out):
    import shutil
    import tempfile
    sys.path.insert(0, os.environ["ACC01_TREE"])
    scratch = Path(tempfile.mkdtemp(prefix="acc01-partb-"))
    try:
        got = UNIT[task](unit, int(workers), scratch, float(scale))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    Path(out).write_text(json.dumps(got, sort_keys=True, allow_nan=True), encoding="utf-8")


# -- outer ---------------------------------------------------------------------------------------
def committed_pieces(task, unit, doc, got):
    """The part of the committed file that a unit's pieces are compared with, in the same shape."""
    pieces, prov = got["pieces"], got["provenance"]
    if task in ("BENCH-01", "VAL-01"):
        return {cid: doc["cells"].get(cid) for cid in pieces}
    if task == "SEARCH-01":
        section, rest = unit.split("/", 1)
        sec = doc["sections"][section]
        if section in ("size", "power"):
            return {unit: sec[rest]}
        return {unit: {"batches": sec["batches"], "sims": sec["sims"], "first_seed": sec["first_seed"], "cell": sec["betas"][rest]}}
    section = prov["section"]                                     # STAT-01
    if "family" in pieces:
        if section == "probe_b":
            rows = unit.rsplit("__r", 1)[1]
            regime, drift, rho = prov["kind"]
            return {"family": doc["probe_b"][f"rows{rows}_regime{regime}_drift{drift}_rho{rho}"][prov["family"]]}
        key = {"family_null": prov["kind"], "family_power": f"{prov['kind']}@{prov['beta']:g}",
               "dense": f"dense@{prov['beta']:g}"}[section]
        return {"family": doc[section][key]}
    sec = doc[section]
    name = (lambda k: f"{k}|beta{prov['beta']:g}") if section == "single_power" else (lambda k: k)
    return {"cells": {k: sec["cells"].get(name(k)) for k in pieces["cells"]},
            "families": {k: sec.get("families", {}).get(k) for k in pieces["families"]}, "seeds": sec["seeds"]}


def run_unit(task, unit, label, root, workers, repeat, scale, tag):
    h = hashlib.sha256(unit.encode()).hexdigest()[:10]
    step = f"{tag}-{label}-w{workers}-{repeat}-{h}"
    out_file = K.WORK / "partb" / RESULT[task] / f"{step}.json"
    cmd = [K.python(), str(Path(__file__).resolve()), "--inner", task, unit, str(workers), str(scale), "--inner-out", str(out_file)]
    return A.regenerate(step, root, cmd, out_file, __file__)


def canonical(doc, volatile):
    return json.dumps(K.strip(doc, volatile), sort_keys=True, allow_nan=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--task", choices=sorted(UNIT))
    ap.add_argument("--out")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--inner", nargs="*")
    ap.add_argument("--inner-out")
    a = ap.parse_args(argv)
    if a.inner:
        inner_main(*a.inner, a.inner_out)
        return 0

    task, d = a.task, K.declaration()
    sample = K.load(K.RESULTS / "samples.json")["tasks"][task]
    rule = d["sampling"]["tasks"][task]
    volatile = d["volatile_keys"][task]
    committed = K.load(K.ROOT / rule["file"])
    base, task_tree = K.ROOT, K.tree(task)
    tag = RESULT[task] + ("-test" if a.test else "")
    scale = 0.02 if a.test else 1.0
    units = sample["sample"][:2] if a.test else sample["sample"]

    verification = {}
    if not a.test:
        verification = {"tests_at_base": A.unittest_in(base, f"{tag} tests base", TESTS[task]),
                        "tests_at_task_commit": A.unittest_in(task_tree, f"{tag} tests task", TESTS[task])}

    rows, failed = [], []
    for unit in units:
        row = {"unit": unit, "worker_cost_s": sample["cost_s"].get(unit)}
        for label, root in (("base", base), ("task_commit", task_tree)):
            got = run_unit(task, unit, label, root, 2, "run1", scale, tag)
            if not got["doc"]:
                row[label] = {"produced": False, "exit": got["exit"], "stderr_tail": got.get("stderr_tail")}
                failed.append((unit, label))
                continue
            ref = committed_pieces(task, unit, committed, got["doc"])
            row[label] = {"produced": True, "pieces": sorted(got["doc"]["pieces"]),
                          **A.summary(K.diff(K.strip(ref, volatile), K.strip(got["doc"]["pieces"], volatile))),
                          "provenance": got["doc"]["provenance"]}
        rows.append(row)

    first = units[0]
    one = run_unit(task, first, "base", base, 2, "run1", scale, tag)["doc"]
    two = run_unit(task, first, "base", base, 2, "run2", scale, tag)["doc"]
    solo = run_unit(task, first, "base", base, 1, "run1", scale, tag)["doc"]
    determinism = {"unit": first, "produced": bool(one and two and solo)}
    if determinism["produced"]:
        determinism.update(
            two_runs_identical=canonical(one["pieces"], volatile) == canonical(two["pieces"], volatile),
            one_worker_equals_two_workers=canonical(one["pieces"], volatile) == canonical(solo["pieces"], volatile),
            second_run=A.summary(K.diff(K.strip(one["pieces"], volatile), K.strip(two["pieces"], volatile))),
            one_worker=A.summary(K.diff(K.strip(one["pieces"], volatile), K.strip(solo["pieces"], volatile))))

    count = lambda label: sum(bool(r[label].get("identical")) for r in rows)
    body = {"task": task, "test_run": a.test, "committed_file": rule["file"], "runner": rule["runner"],
            "sample": {"generator": sample["generator"], "units": sample["units"], "sampled": len(sample["sample"]),
                       "run_here": len(units), "worker_cost_s": sample["sample_cost_s"],
                       "share_of_all_units_by_worker_cost": round(sample["sample_cost_s"] / sample["total_cost_of_all_units_s"], 4)},
            "committed_provenance": {k: committed.get(k) for k in ("code_sha256", "compute_fingerprint", "lab_compute_fingerprint", "code")
                                     if k in committed},
            "verification": verification, "units": rows, "determinism": determinism,
            "summary": {"units": len(rows), "identical_at_base": count("base"), "identical_at_task_commit": count("task_commit"),
                        "not_produced": [list(x) for x in failed]},
            "extra_support_sha256": A.support()}
    path = K.write_result(RESULT[task], __file__, body, (K.WORK / "test") if a.test else a.out)
    s = body["summary"]
    print(f"{task}: {s['units']} units; identical at BASE {s['identical_at_base']}, at the task commit "
          f"{s['identical_at_task_commit']}; determinism {determinism}"[:400])
    print(path)
    return 0 if s["identical_at_base"] == s["units"] and not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
