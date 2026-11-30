"""ACC-01: the declared agreement rule, applied to the Part A result files.

    python validation/acc01/acc01_decide.py [--out DIR]

Reads results/data01.json, dec01.json and mem01.json (those that exist) and writes
results/agreement.json. For every declared comparison: both estimates with their 95% intervals,
z, the uncorrected flag |z| <= 3 and the flag under the Bonferroni-corrected limit of the task;
then one status per criterion, from the four statuses of the declaration. Nothing here is an
acceptance decision: `agrees` means that the worker's number and the coordinator-seed number are
within Monte Carlo error of each other under the declared rule, and nothing else.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402

FILES = {"DATA-01": "data01", "DEC-01": "dec01", "MEM-01": "mem01"}
GROUP_LABEL = {"no_price": "rules that do not read the price", "price": "rules that read the price"}


def full(kind, rec):
    if rec is None:
        return None
    return K.rate(rec["k"], rec["n"]) if kind == "rate" else K.mean(rec["mean"], rec["se"], rec["n"])


def value(kind, rec):
    return None if rec is None else (rec["k"] / rec["n"] if kind == "rate" and rec["n"] else rec.get("mean"))


def row(c, limit):
    kind = c["kind"]
    w, t, b, co = (c[k] for k in ("worker", "worker_seeds_at_task_commit", "worker_seeds_at_base", "coordinator"))
    out = {"id": c["id"], "criterion": c["criterion"], "kind": kind, "label": c["label"],
           "worker_source": c["worker_source"],
           "group": c.get("reads") if c["criterion"] == "c" and "reads" in c else None,
           "worker_file": c.get("worker_file")}
    if kind == "exact":
        out.update(worker=w, worker_seeds_at_task_commit=t, worker_seeds_at_base=b, coordinator=co, z=None,
                   produced=w is not None and co is not None,
                   agrees=bool(w and co and w["holds"] and co["holds"]))
        return out
    cmp_ = K.compare(kind, full(kind, w), full(kind, co), limit) if w and co else None
    sec = K.compare(kind, full(kind, b), full(kind, co), limit) if b and co else None
    out.update(worker=full(kind, w), worker_seeds_at_task_commit=full(kind, t), worker_seeds_at_base=full(kind, b),
               coordinator=full(kind, co), produced=cmp_ is not None and cmp_["z"] is not None,
               z=cmp_ and cmp_["z"], within_3=cmp_ and cmp_["within_3"],
               within_bonferroni=cmp_ and cmp_["within_bonferroni"],
               agrees=bool(cmp_ and cmp_["within_bonferroni"]),
               task_commit_reproduces_worker=None if t is None else t == w,
               base_reproduces_worker=None if b is None else b == w,
               change_at_base=None if b is None else value(kind, b) - value(kind, w),
               z_base_worker_seeds_vs_coordinator=sec and sec["z"],
               truth=c.get("truth"), z_against_truth=c.get("z_against_truth"))
    return out


def status(rows):
    if any(not r["produced"] for r in rows):
        return "not reproduced"
    return "agrees" if all(r["agrees"] for r in rows) else "disagrees"


def criteria(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["criterion"], r["group"]), []).append(r)
    out = []
    for (crit, group), rs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        zs = [r for r in rs if r["kind"] != "exact"]
        absz = [abs(r["z"]) for r in zs if r["z"] is not None]
        big = max(zs, key=lambda r: abs(r["z"]) if r["z"] is not None else -1.0) if zs else None
        out.append({
            "criterion": crit, "group": group, "group_label": GROUP_LABEL.get(group),
            "status": status(rs), "comparisons": len(rs), "z_comparisons": len(zs),
            "exact_statements": len(rs) - len(zs),
            "exact_hold_on_both_sides": sum(r["agrees"] for r in rs if r["kind"] == "exact"),
            "largest_abs_z": max(absz) if absz else None, "largest_abs_z_id": big and big["id"],
            "beyond_3": sum(z > 3.0 for z in absz), "beyond_bonferroni": sum(not r["agrees"] for r in zs),
            "task_commit_reproduces_worker": [sum(r["task_commit_reproduces_worker"] is True for r in zs),
                                              sum(r["task_commit_reproduces_worker"] is not None for r in zs)],
            "base_reproduces_worker": [sum(r["base_reproduces_worker"] is True for r in zs),
                                       sum(r["base_reproduces_worker"] is not None for r in zs)],
            "largest_abs_change_at_base": max([abs(r["change_at_base"]) for r in zs
                                               if r["change_at_base"] is not None], default=None)})
    return out


def decide(task, doc, decl):
    m = decl["m"]
    limit = K.z_limit(m)
    rows = [row(c, limit) for c in doc["comparisons"]]
    counted = sum(r["kind"] != "exact" for r in rows)
    out = {"result_file": f"validation/acc01/results/{FILES[task]}.json", "result_driver_sha256": doc["driver_sha256"],
           "test_run": doc.get("test_run", False),
           "m_declared": m, "z_comparisons_found": counted, "m_matches_declaration": counted == m,
           "z_limit": limit, "criteria": criteria(rows), "comparisons": rows, "other": []}
    if task == "DATA-01":
        out["other"].append({"criterion": "d", "statement": "snapshot hashes are identical across operating systems",
                             "status": doc["cross_os"]["status"], "reason": doc["cross_os"]["reason"]})
    if task == "DEC-01":
        f = doc["document"]["f"]
        out["other"].append({"criterion": "f", "statement": "the document states plainly which questions cannot be "
                             "tested and why", "status": f["status"], "reason": f.get("reason"),
                             "evidence": {k: f.get(k) for k in ("file", "heading", "line", "numbered_or_bulleted_items")}})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    ap.add_argument("--from-dir", help="read the Part A result files from this directory (tests)")
    a = ap.parse_args(argv)
    d = K.declaration()
    src = Path(a.from_dir) if a.from_dir else (Path(a.out) if a.out else K.RESULTS)
    tasks = {}
    for task, name in FILES.items():
        path = src / f"{name}.json"
        if path.is_file():
            tasks[task] = decide(task, K.load(path), d["agreement"]["comparisons"][task])
    path = K.write_result("agreement", __file__, {
        "rule": {k: d["agreement"][k] for k in ("rate", "mean", "exact", "threshold", "other_reading", "status", "secondary")},
        "alpha_of_abs_z_3": K.ALPHA_Z3, "tasks": tasks}, a.out)
    for task, t in tasks.items():
        print(f"{task}: m={t['m_declared']} (found {t['z_comparisons_found']}), limit |z| <= {t['z_limit']:.3f}")
        for c in t["criteria"]:
            z = "-" if c["largest_abs_z"] is None else f"{c['largest_abs_z']:.2f}"
            print(f"   ({c['criterion']}{' ' + c['group'] if c['group'] else ''}) {c['status']}: "
                  f"{c['z_comparisons']} z-comparisons, largest |z| {z}, {c['beyond_3']} beyond 3, "
                  f"{c['beyond_bonferroni']} beyond the limit; {c['exact_hold_on_both_sides']}/{c['exact_statements']} exact")
        for o in t["other"]:
            print(f"   ({o['criterion']}) {o['status']}: {o['statement']}")
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
