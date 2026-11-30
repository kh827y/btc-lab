"""ACC-01 Part C: the post-I1 deliverables STAT-02, CONF-01A and GEN-01A/B, limited checks.

    python validation/acc01/acc01_partc.py --task STAT-02|CONF-01A|GEN-01 [--out DIR]

STAT-02: its unit tests; `python -m lab.stat02_matrix docs/lab/results/stat02/report.json` into
the work directory against the committed admissibility.json and assessment.json; summarise.py
against report_tables.md; lab.stat02_run.code_sha256() against the hash in report.json; the
declared sample of reporting cells with the same seeds (the reporting seeds are spent: the sample
tests reproducibility and nothing else).
CONF-01A: its three test files; `python -m lab.conf01a_tables --analytic` against analytic.json;
the code hash in declaration.json, tuning.json, report.json and of the present files; the
declared sample of report.json cells with the same seeds.
GEN-01A/B: `python -m lab.gen01a --check docs/lab/results/gen01b`, `--intact
docs/lab/results/gen01a`, `python -m unittest tests.test_lab_gen01a`.
Everything runs at BASE; nothing is written outside the ignored work directory. There is no
reduced test mode for the sampled cells: the assignment allows no run on the STAT-02 or CONF-01A
seed ranges other than these exact reproductions.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402
import acc01_parta as A  # noqa: E402

RESULT = {"STAT-02": "stat02", "CONF-01A": "conf01a", "GEN-01": "gen01"}
CONF_ID = {"size_power": ("world", "effect", "rho", "beta", "rows", "horizon"),
           "comparators": ("world", "rho", "beta", "rows", "horizon"),
           "search": ("world", "reserve_share", "prior", "beta", "persistence", "rule"),
           "sequential": ("world", "rho", "effect", "sharpe", "design"),
           "risk": ("vol_ratio", "accuracy", "rows", "horizon")}


# -- inner: one unit, inside the tree ---------------------------------------------------------------
def unit_stat02(unit, workers, scratch, scale):
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor
    from lab import stat02_run as R
    kind, rest = unit.split("/", 1)
    if kind == "tournament":
        got = R.run_tournament("report", workers, scale, str(scratch / "work"), only=[rest])
        return {"pieces": {"tournament": got}, "provenance": {"code_sha256": R.code_sha256(), "section": "tournament"}}
    index = next(i for i, p in enumerate(R.PLAN) if p[0] == kind)
    name, skind, cfg, _tune, report = R.PLAN[index]
    k = int(rest.split(":", 1)[0])
    narrowed = dict(cfg, kinds=(cfg["kinds"][k],))         # one world kind; same section index, same seeds
    if "rows_of" in cfg:
        narrowed["rows_of"] = (cfg["rows_of"][k],)
    sims = max(20, int(report * scale))
    pool = ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn")) if workers > 1 else None
    try:
        sec = R.run_section(index, name, skind, narrowed, sims, "report", pool, R.DESIGNS["report"])
    finally:
        if pool:
            pool.shutdown()
    return {"pieces": {"seeds": sec["seeds"], "sims": sec["sims"], "cells": json.loads(json.dumps(sec["cells"]))},
            "provenance": {"code_sha256": R.code_sha256(), "section": name}}


def unit_conf01a(unit, workers, scratch, scale):
    from lab import conf01a_choice, conf01a_sim as X
    R = X.Runner("report", workers, scale, verbose=False)
    n_sp, n_cmp, n_search, n_null, n_alt, n_risk = (R.sims(x) for x in X.PLAN["report"])
    section, rest = unit.split(" ", 1)
    part = rest.split("/")
    if section == "size_power":
        X.WORLDS = ((part[0], part[1]),)               # the module's loop tables, narrowed in memory
        out = X.run_size_power(R, n_sp)
    elif section == "comparators":
        X.COMP_WORLDS = (rest,)
        out = X.run_comparators(R, n_cmp)
    elif section == "search":
        X.SEARCH_WORLDS = (rest,)
        out = X.run_search(R, n_search)
    elif section == "sequential":
        kind, rho, effect, sharpe = part[0], float(part[1]), part[2], float(part[3])
        if effect == "stable" and sharpe == 0.0:
            X.SEQ_NULLS, X.SEQ_ALTS = ((kind, rho),), ()
        else:
            X.SEQ_NULLS, X.SEQ_ALTS, X.SEQ_SHARPES = (), ((kind, effect),), (sharpe,)
        out = X.run_sequential(R, n_null, n_alt, [list(d) for d in conf01a_choice.SEQ_CHOICE.values()])
    else:
        X.RISK_RATIOS, X.RISK_ACCURACY = (float(part[0]),), (float(part[1]),)
        out = X.run_risk(R, n_risk)
    if R.pool:
        R.pool.shutdown()
    return {"pieces": json.loads(json.dumps({"cells": out["cells"], "seeds": out["seeds"]})),
            "provenance": {"code_sha256": X.code_sha256(), "section": section}}


UNIT = {"STAT-02": unit_stat02, "CONF-01A": unit_conf01a}


def inner_main(task, unit, workers, scale, out):
    import shutil
    import tempfile
    sys.path.insert(0, os.environ["ACC01_TREE"])
    if task == "hash":
        import importlib
        mod = importlib.import_module(unit)
        Path(out).write_text(json.dumps({"code_sha256": mod.code_sha256()}), encoding="utf-8")
        return
    scratch = Path(tempfile.mkdtemp(prefix="acc01-partc-"))
    try:
        got = UNIT[task](unit, int(workers), scratch, float(scale))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    Path(out).write_text(json.dumps(got, sort_keys=True, allow_nan=True), encoding="utf-8")


# -- outer ---------------------------------------------------------------------------------------
def committed_pieces(task, unit, doc, got):
    pieces, section = got["pieces"], got["provenance"]["section"]
    if task == "STAT-02":
        if section == "tournament":
            return {"tournament": {cid: doc["tournament"].get(cid) for cid in pieces["tournament"]}}
        sec = doc["sections"][section]
        return {"seeds": sec["seeds"], "sims": sec["sims"], "cells": {k: sec["cells"].get(k) for k in pieces["cells"]}}
    sec = doc[section]                                           # CONF-01A
    ident = lambda c: json.dumps([c.get(k) for k in CONF_ID[section]])
    index = {ident(c): c for c in sec["cells"]}
    return {"cells": [index.get(ident(c)) for c in pieces["cells"]], "seeds": sec["seeds"]}


def run_inner(step, args, out_file):
    cmd = [K.python(), str(Path(__file__).resolve()), "--inner", *[str(x) for x in args], "--inner-out", str(out_file)]
    return A.regenerate(step, K.ROOT, cmd, out_file, __file__)


def file_check(step, cmd, produced, committed):
    """Run a command that writes files into the work directory; compare bytes with committed files."""
    def build():
        for p in produced:
            Path(p).parent.mkdir(parents=True, exist_ok=True)
            Path(p).unlink(missing_ok=True)
        done = K.run(cmd, cwd=K.ROOT, label=step, check=False)
        return {"exit": done.returncode, "stdout": done.stdout,
                "files": [Path(p).read_text("utf-8") if Path(p).is_file() else None for p in produced]}
    got = K.cached(step, build, {"driver": K.sha256_file(__file__), "tree": A.tree_key(K.ROOT), "cmd": [str(c) for c in cmd]})
    out = {"exit": got["exit"], "files": {}}
    for text, ref in zip(got["files"], committed):
        want = (K.ROOT / ref).read_text("utf-8")
        entry = {"byte_identical": text == want, "produced": text is not None}
        if text is not None and text != want and ref.endswith(".json"):
            entry.update(A.summary(K.diff(json.loads(want), json.loads(text))))
        out["files"][ref] = entry
    return out, got["stdout"]


def text_lines(a, b):
    a, b = a.splitlines(), b.splitlines()
    return {"byte_identical": a == b, "lines_committed": len(a), "lines_regenerated": len(b),
            "differing_lines": sum(x != y for x, y in zip(a, b)) + abs(len(a) - len(b))}


def sampled(task, tag, a):
    d = K.declaration()
    sample = K.load(K.RESULTS / "samples.json")["tasks"][task]
    rule, volatile = d["sampling"]["tasks"][task], d["volatile_keys"][task]
    committed = K.load(K.ROOT / rule["file"])
    units, scale = sample["sample"], 1.0
    rows, failed = [], []
    for unit in units:
        h = hashlib.sha256(unit.encode()).hexdigest()[:10]
        step = f"{tag}-base-w2-run1-{h}"
        got = run_inner(step, [task, unit, 2, scale], K.WORK / "partc" / RESULT[task] / f"{step}.json")
        row = {"unit": unit, "worker_cost_s": sample["cost_s"].get(unit)}
        if not got["doc"]:
            row["base"] = {"produced": False, "exit": got["exit"], "stderr_tail": got.get("stderr_tail")}
            failed.append(unit)
        else:
            ref = committed_pieces(task, unit, committed, got["doc"])
            row["base"] = {"produced": True, **A.summary(K.diff(K.strip(ref, volatile), K.strip(got["doc"]["pieces"], volatile))),
                           "provenance": got["doc"]["provenance"]}
        rows.append(row)
    return {"committed_file": rule["file"], "runner": rule["runner"],
            "sample": {"generator": sample["generator"], "units": sample["units"], "sampled": len(sample["sample"]),
                       "run_here": len(units), "worker_cost_s": sample["sample_cost_s"],
                       "share_of_all_units_by_worker_cost": round(sample["sample_cost_s"] / sample["total_cost_of_all_units_s"], 4)},
            "units": rows,
            "summary": {"units": len(rows), "identical_at_base": sum(bool(r["base"].get("identical")) for r in rows),
                        "not_produced": failed}}, committed


def stat02(a, tag):
    body, work = {}, K.WORK / "partc" / "stat02"
    if True:
        body["tests"] = A.unittest_in(K.ROOT, f"{tag} tests", ["tests.test_lab_stat02"])
        rebuilt, _ = file_check(f"{tag}-matrix", [K.python(), "-m", "lab.stat02_matrix", "docs/lab/results/stat02/report.json",
                                                  "--out", work / "admissibility.json", "--assess", work / "assessment.json"],
                                [work / "admissibility.json", work / "assessment.json"],
                                ["docs/lab/results/stat02/admissibility.json", "docs/lab/results/stat02/assessment.json"])
        body["matrix_rebuild"] = {"command": "python -m lab.stat02_matrix docs/lab/results/stat02/report.json --out <work> --assess <work>", **rebuilt}
        _, text = file_check(f"{tag}-summarise", [K.python(), "docs/lab/results/stat02/summarise.py",
                                                  "docs/lab/results/stat02/report.json"], [], [])
        body["tables"] = {"command": "python docs/lab/results/stat02/summarise.py docs/lab/results/stat02/report.json",
                          "compared_with": "docs/lab/results/stat02/report_tables.md",
                          **text_lines((K.ROOT / "docs/lab/results/stat02/report_tables.md").read_text("utf-8"), text)}
    part, committed = sampled("STAT-02", tag, a)
    now = run_inner(f"{tag}-hash", ["hash", "lab.stat02_run", 0, 0], work / f"{tag}-hash.json")["doc"]
    body["code_hash"] = {"report.json": committed["code_sha256"], "lab.stat02_run.code_sha256() at BASE": now and now["code_sha256"],
                         "equal": bool(now) and now["code_sha256"] == committed["code_sha256"]}
    return {**body, **part}


def conf01a(a, tag):
    body, work = {}, K.WORK / "partc" / "conf01a"
    root = "docs/lab/results/conf01a"
    if True:
        body["tests"] = A.unittest_in(K.ROOT, f"{tag} tests", ["tests.test_lab_conf01a", "tests.test_lab_conf01a_sim",
                                                             "tests.test_lab_conf01a_tables"])
        rebuilt, _ = file_check(f"{tag}-analytic", [K.python(), "-m", "lab.conf01a_tables", "--analytic", work / "analytic.json"],
                                [work / "analytic.json"], [f"{root}/analytic.json"])
        body["analytic_rebuild"] = {"command": "python -m lab.conf01a_tables --analytic <work>/analytic.json", **rebuilt}
    part, committed = sampled("CONF-01A", tag, a)
    now = run_inner(f"{tag}-hash", ["hash", "lab.conf01a_sim", 0, 0], work / f"{tag}-hash.json")["doc"]
    hashes = {name: K.load(K.ROOT / root / name).get("code_sha256") for name in ("declaration.json", "tuning.json", "report.json")}
    hashes["lab.conf01a_sim.code_sha256() at BASE"] = now and now["code_sha256"]
    body["code_hash"] = {**hashes, "equal": len(set(hashes.values())) == 1 and None not in hashes.values()}
    return {**body, **part}


def gen01(a, tag):
    def status(paths):
        return K.git("status", "--porcelain", "--", *paths).strip().splitlines()
    dirs = ["docs/lab/results/gen01a", "docs/lab/results/gen01b"]
    before = status(dirs)
    out = {}
    for name, args in (("check_gen01b", ["--check", "docs/lab/results/gen01b"]), ("intact_gen01a", ["--intact", "docs/lab/results/gen01a"])):
        done = K.run([K.python(), "-m", "lab.gen01a", *args], cwd=K.ROOT, label=f"{tag} {name}", check=False)
        out[name] = {"command": "python -m lab.gen01a " + " ".join(args), "exit": done.returncode,
                     "output": done.stdout.strip().splitlines()[-3:]}
    out["tests"] = A.unittest_in(K.ROOT, f"{tag} tests", ["tests.test_lab_gen01a"])
    out["artifact_directories_unchanged_by_the_commands"] = status(dirs) == before == []
    out["summary"] = {"all_as_stated_in_the_handoffs": out["check_gen01b"]["exit"] == 0 and out["intact_gen01a"]["exit"] == 0
                      and out["tests"]["ok"] and out["artifact_directories_unchanged_by_the_commands"]}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--task", choices=sorted(RESULT))
    ap.add_argument("--out")
    ap.add_argument("--inner", nargs="*")
    ap.add_argument("--inner-out")
    a = ap.parse_args(argv)
    if a.inner:
        inner_main(*a.inner, a.inner_out)
        return 0
    tag = RESULT[a.task]
    body = {"STAT-02": stat02, "CONF-01A": conf01a, "GEN-01": gen01}[a.task](a, tag)
    body = {"task": a.task, "test_run": False, **body, "extra_support_sha256": A.support()}
    path = K.write_result(RESULT[a.task], __file__, body, a.out)
    print(f"{a.task}: {json.dumps(body.get('summary'))}")
    for key in ("tests", "matrix_rebuild", "tables", "analytic_rebuild", "code_hash", "check_gen01b", "intact_gen01a"):
        if key in body:
            print(f"  {key}: {json.dumps(body[key])[:300]}")
    print(path)
    s = body.get("summary", {})
    return 0 if s.get("all_as_stated_in_the_handoffs", s.get("identical_at_base") == s.get("units")) else 1


if __name__ == "__main__":
    raise SystemExit(main())
