"""ACC-01: tables of the review, rendered from the result files and from nothing else.

    python validation/acc01/acc01_tables.py [--out DIR]                 # results/tables.md
    python validation/acc01/acc01_tables.py --build TEMPLATE REVIEW     # fill {{table}} placeholders
    python validation/acc01/acc01_tables.py --check TEMPLATE REVIEW     # the review is what the template renders
    python validation/acc01/acc01_tables.py --export-runtimes           # work log -> validation/acc01/runtimes.json

Presentation only: no rule is applied here (acc01_decide.py applies the agreement rule) and no
number is computed that is not already in a result file. runtimes.json is the one file that a
rerun does not reproduce (wall-clock seconds of this workspace); it lives outside results/.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402

RUNTIMES = K.HERE / "runtimes.json"
PART_B = (("BENCH-01", "bench01"), ("SEARCH-01", "search01"), ("STAT-01", "stat01"), ("VAL-01", "val01"))


def res(name, src):
    path = Path(src) / f"{name}.json"
    return K.load(path) if path.is_file() else None


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |" for r in rows]
    return "\n".join(out)


def g(x, digits=3):
    if x is None:
        return "–"
    if isinstance(x, float) and (x != x or x in (float("inf"), float("-inf"))):
        return str(x)
    return f"{x:.{digits}g}"


def pct(x):
    return f"{100 * x:.2f}%"


def num(kind, r):
    if r is None:
        return "not produced"
    if kind == "exact":
        v = r.get("value")
        if isinstance(v, dict):
            v = "; ".join(f"{k.replace('_', ' ')}: {g(x) if isinstance(x, float) else x}" for k, x in v.items())
        return ("holds" if r["holds"] else "does not hold") + (f" ({str(v)[:420]})" if v not in (None, "") else "")
    if kind == "rate":
        return f"{r['k']}/{r['n']} = {pct(r['rate'])} [{pct(r['ci95'][0])}, {pct(r['ci95'][1])}]"
    return f"{g(r['mean'], 4)} ± {g(r['se'])} (n {r['n']}) [{g(r['ci95'][0], 4)}, {g(r['ci95'][1], 4)}]"


def same(kind, r, w):
    if r is None:
        return "not run"
    if kind == "exact":
        return num(kind, r)
    return "identical" if {k: r[k] for k in ("k", "n", "mean", "se") if k in r} == {k: w[k] for k in ("k", "n", "mean", "se") if k in w} \
        else num(kind, r)


def diffcell(e):
    if e is None:
        return "not run"
    if not e.get("produced", True) or e.get("identical") is None:
        return "not produced"
    if e.get("byte_identical") or e["identical"]:
        return ("byte-identical" if e.get("byte_identical") else "identical") \
            + (f" ({e['leaves_compared']} leaves)" if "leaves_compared" in e else "")
    extra = e.get("only_in_committed", 0) + e.get("only_in_regenerated", 0)
    return (f"{e['differing_leaves']} of {e['leaves_compared']} leaves differ"
            + (f" ({extra} keys on one side only)" if extra else "") + f"; largest numeric difference {g(e['max_abs_numeric_difference'])}")


def tests(t):
    if not t:
        return "not run"
    bad = f"; failing: {', '.join(x.split(' ')[0] for x in t['failing'])}" if t.get("failing") else ""
    return f"{t['ran']} ran, {t['failures']} failed, {t['errors']} errors, {t['skipped']} skipped{bad}"


# -- blocks ------------------------------------------------------------------------------------
def ownership(o):
    rows, core, integ = [], [], []
    for task, f in o["tasks"].items():
        outside = ", ".join(f"`{p}`" for p in f["paths_outside"]) or "none"
        hunks = sum(c.get("hunks_outside", 0) for c in f["core"].values())
        total = sum(c.get("hunks_total", 0) for c in f["core"].values())
        rows.append([task, f"`{f['base'][:7]}..{f['commit'][:7]}`", f["commits"], f["paths_changed"], outside,
                     f"{hunks} of {total}" if total else "no core file changed"])
        for path, c in f["core"].items():
            where = sorted({w for h in c["hunks"] for w in h["in"]})
            out = "; ".join(f"lines {h['new'][0]}+{h['new'][1]} in {', '.join(h['in'])}" for h in c["hunks"]
                            if not h["inside_named_functions"]) or "none"
            core.append([task, f"`{path}`", c["hunks_total"], ", ".join(f"`{w}`" for w in where), out,
                         ", ".join(f"`{x}`" for x in c["definitions_added"]) or "none"])
        for c in f["core_patch_commits"]:
            later = f.get("commits_after_last_core_patch", [])
            core.append([task, f"commit `{c['commit'][:7]}`", "–", ", ".join(f"`{x}`" for x in c["core_files"]),
                         "also touches: " + (", ".join(f"`{x}`" for x in c["other_paths"]) or "nothing else"),
                         f"{len(later)} later commits: " + ("; ".join(
                             f"`{x['commit'][:7]}` ({', '.join(x['paths'][:3])}{', …' if len(x['paths']) > 3 else ''})"
                             for x in later) or "none")])
        if f["task_paths_differing_at_base"]:
            integ.append([task, "; ".join(f"`{x['path']}` +{x['added']} −{x['removed']}" for x in f["task_paths_differing_at_base"])])
        else:
            integ.append([task, "none"])
    return {
        "ownership": table(["Task", "Range", "Commits", "Paths changed", "Paths outside the task's row", "Core hunks outside the named functions"], rows),
        "ownership_core": table(["Task", "Core file or commit", "Hunks", "Definitions touched", "Outside the named functions", "Definitions added / later commits"], core),
        "integration": table(["Task", "Task paths that differ between the task commit and BASE"], integ)}


def seeds(s):
    rows = [[t, e["namespace"], e["files_scanned"], sum(len(v) for v in e["coordinator_integers_found"].values()),
             "; ".join(r["what"] for r in e["declared_ranges"]), "confirmed" if e["confirmed"] else "NOT confirmed"]
            for t, e in s["tasks"].items()]
    return {"seeds": table(["Task", "Namespace", "Files scanned", "Integers of 127000000–127099999 found", "Declared seed ranges", "Result"], rows)}


def samples(s):
    rows = [[t, e["file"], f"[127, {e['generator'][1]}, {e['generator'][2]}]", e["units"], len(e["sample"]),
             f"{e['sample_cost_s']} of {e['total_cost_of_all_units_s']} s", e["budget_s"], len(e["excluded_by_cost"])]
            for t, e in s["tasks"].items()]
    return {"samples": table(["Task", "Committed file", "Generator", "Units", "Sampled", "Worker's own timing of the sample", "Budget (s)", "Units above the budget"], rows)}


def part_a(task, doc, agr):
    key = task.lower().replace("-", "")
    out = {}
    v = doc["verification"]
    rows = [[k.replace("_", " "), e.get("command", ""), tests(e) if "ran" in e else json.dumps({x: e[x] for x in e if x not in ("command", "checks")})[:160]]
            for k, e in v.items() if isinstance(e, dict) and "probe_c" not in k]
    if "probe_c" in v:
        for label in ("b1", "task_commit", "base"):
            p = v["probe_c"][label]
            rates = "; ".join(f"{name.replace('post_hoc_fixed_family_of_', '').replace('honest_full_fixed_family_of_', 'honest ')}: "
                              f"{round(x['rate'] * x['n'])}/{x['n']}" for name, x in p["promoted"].items())
            rows.append([f"probe C at {label.replace('_', ' ')}", v["probe_c"]["command"],
                         f"against `{p['compared_with']}`: {diffcell(p)}; promoted {rates}"])
    out[f"{key}_verification"] = table(["Check", "Command", "Result"], rows)
    rows = []
    for name, e in doc["reproduction"].items():
        rows.append([f"`{e['committed']}`", f"`{e['command']}`", diffcell(e.get("task_commit")), diffcell(e.get("base"))])
    out[f"{key}_reproduction"] = table(["Committed file", "Command (worker's seeds)", "At the task commit", "At BASE"], rows)
    rows = []
    for c in agr["criteria"]:
        name = f"({c['criterion']})" + (f" {c['group_label']}" if c["group_label"] else "")
        if task == "DATA-01" and c["criterion"] == "d":
            name = "(d) the recorded hashes, on this operating system only"
        t, b = c["task_commit_reproduces_worker"], c["base_reproduces_worker"]
        rows.append([name, c["z_comparisons"], f"{c['exact_hold_on_both_sides']} of {c['exact_statements']}",
                     f"{g(c['largest_abs_z'])}" + (f" (`{c['largest_abs_z_id']}`)" if c["largest_abs_z_id"] else ""),
                     c["beyond_3"], c["beyond_bonferroni"], f"{t[0]} of {t[1]}", f"{b[0]} of {b[1]}",
                     g(c["largest_abs_change_at_base"]), c["status"]])
    for o in agr["other"]:
        rows.append([f"({o['criterion']}) {o['statement']}. Reason: {o['reason']}", "–", "–", "–", "–", "–", "–", "–", "–", o["status"]])
    out[f"{key}_status"] = (
        f"Comparisons with a z: {agr['z_comparisons_found']} (declared {agr['m_declared']}); "
        f"Bonferroni-corrected limit |z| ≤ {agr['z_limit']:.3f}.\n\n"
        + table(["Criterion", "z-comparisons", "Exact statements holding on both sides", "Largest \\|z\\|", "Beyond 3", "Beyond the limit",
                 "Numbers identical at the task commit", "Numbers identical at BASE (worker's seeds)", "Largest change at BASE", "Status"], rows))
    rows = []
    for r in agr["comparisons"]:
        k = r["kind"]
        z = "–" if r["z"] is None else f"{r['z']:+.2f}" + ("" if r["within_3"] else " (beyond 3)")
        zb = "–" if r.get("z_base_worker_seeds_vs_coordinator") is None else f"{r['z_base_worker_seeds_vs_coordinator']:+.2f}"
        status = "not reproduced" if not r["produced"] else ("agrees" if r["agrees"] else "disagrees")
        rows.append([r["criterion"] + (f" ({r['group'].replace('_', ' ')})" if r.get("group") else ""),
                     f"{num(k, r['worker'])}<br>`{r['worker_source']}`",
                     same(k, r["worker_seeds_at_task_commit"], r["worker"]), same(k, r["worker_seeds_at_base"], r["worker"]),
                     num(k, r["coordinator"]), z, zb, status])
    out[f"{key}_numbers"] = table(["Criterion", "Worker's number (file, key)", "Worker's seeds, task commit", "Worker's seeds, BASE",
                                   "Coordinator seeds, BASE", "z (worker vs coordinator)", "z (BASE worker's seeds vs coordinator)", "Agree"], rows)
    return out


def unresolved(u):
    rows = []
    for label in ("base", "task_commit"):
        r = u["results"][label]
        for name, s in r.get("scenarios", {}).items():
            flags = "; ".join(f"{k.replace('_', ' ')}: {v['k']}/{v['n']}" for k, v in s["worlds_where"].items())
            vals = "; ".join(f"{k.replace('_', ' ')}: {', '.join(map(str, v))}" for k, v in s["per_world_values"].items())
            why = "; ".join(f"{k.replace('_', ' ')}: " + ", ".join(f"“{x}” in {n} worlds" for x, n in sorted(v.items()))
                            for k, v in s["held_reasons_worlds"].items())
            rows.append([label.replace("_", " "), name.replace("_", " "), s["worlds"], flags, vals, why or "–",
                         ", ".join(s["raised"]) or "none"])
    return {"mem01_unresolved": table(["Tree", "Scenario", "Worlds", "Worlds in which", "Values seen per world", "Reasons recorded for held rows", "Exceptions"], rows)}


def part_b(task, key, doc):
    rows = [[f"`{u['unit']}`", u["worker_cost_s"], diffcell(u["base"]), diffcell(u.get("task_commit"))] for u in doc["units"]]
    d = doc["determinism"]
    det = "not produced" if not d.get("produced") else (
        f"unit `{d['unit']}`: second run with two workers {'identical' if d['two_runs_identical'] else 'DIFFERS'}; "
        f"one worker against two workers {'identical' if d['one_worker_equals_two_workers'] else 'DIFFERS'}")
    s, v = doc["sample"], doc["verification"]

    def ident(x):
        x = x.get("code", x) if isinstance(x, dict) else {}
        keys = [k for k in ("code_sha256", "adaptive_sha256", "spaces_sha256", "compute_fingerprint", "lab_compute_fingerprint") if x.get(k)]
        return ", ".join(f"{k} `{x[k][:12]}…`" for k in keys) or "–"
    first = doc["units"][0]
    code = table(["Code identity recorded by", "Hashes"], [
        ["the committed file", ident(doc["committed_provenance"])],
        ["the run at the task commit", ident(first.get("task_commit", {}).get("provenance", {}))],
        ["the run at BASE", ident(first["base"].get("provenance", {}))]])
    text = (f"Committed file `{doc['committed_file']}`; {s['sampled']} of {s['units']} units sampled "
            f"({pct(s['share_of_all_units_by_worker_cost'])} of the worker's own timing).\n\n" + code + "\n\n"
            + table(["Sampled unit", "Worker's timing (s)", "BASE, two workers, against the committed file", "Task commit, two workers, against the committed file"], rows)
            + f"\n\nDeterminism at BASE: {det}.\n\nUnit tests at BASE: {tests(v.get('tests_at_base'))}. "
              f"At the task commit: {tests(v.get('tests_at_task_commit'))}.")
    return {f"partb_{key}": text}


def part_c(stat02, conf01a, gen01):
    out = {}
    for key, doc, extra in (("stat02", stat02, ("matrix_rebuild", "tables")), ("conf01a", conf01a, ("analytic_rebuild",))):
        if not doc:
            continue
        s = doc["sample"]
        rows = [[f"`{u['unit']}`", u["worker_cost_s"], diffcell(u["base"])] for u in doc["units"]]
        checks = [["unit tests", doc["tests"]["command"], tests(doc["tests"])]]
        for name in extra:
            e = doc[name]
            if "files" in e:
                for f, r in e["files"].items():
                    checks.append([name.replace("_", " "), e["command"], f"`{f}`: " + ("byte-identical" if r["byte_identical"] else diffcell(r) if "identical" in r else "differs")])
            else:
                checks.append([name, e["command"], f"`{e['compared_with']}`: " + ("identical line for line" if e["byte_identical"] else
                                                                           f"{e['differing_lines']} lines differ") + f" ({e['lines_regenerated']} lines)"])
        h = doc["code_hash"]
        checks.append(["code hash", "–", "; ".join(f"{k}: `{str(v)[:12]}…`" for k, v in h.items() if k != "equal")
                       + f"; equal: {'yes' if h['equal'] else 'NO'}"])
        out[f"partc_{key}"] = (table(["Check", "Command", "Result"], checks)
                               + f"\n\nSample: {s['sampled']} of {s['units']} units ({pct(s['share_of_all_units_by_worker_cost'])} of the worker's own timing) "
                                 f"of `{doc['committed_file']}`, same seeds, at BASE.\n\n"
                               + table(["Sampled unit", "Worker's timing (s)", "BASE, two workers, against the committed file"], rows))
    if gen01:
        rows = [[e["command"], f"exit {e['exit']}; {' / '.join(e['output'])}"] for e in (gen01["check_gen01b"], gen01["intact_gen01a"])]
        rows.append([gen01["tests"]["command"], tests(gen01["tests"])])
        rows.append(["`git status --porcelain docs/lab/results/gen01a docs/lab/results/gen01b` before and after",
                     "empty" if gen01["artifact_directories_unchanged_by_the_commands"] else "NOT empty"])
        out["partc_gen01"] = table(["Command", "Result"], rows)
    return out


def runtimes():
    if not RUNTIMES.is_file():
        return {}
    doc = K.load(RUNTIMES)
    rows = [[e["label"], e["runs"], ", ".join(str(x) for x in e["seconds"])] for e in doc["steps"]]
    return {"runtimes": table(["Step", "Runs", "Seconds of each run, in order"], rows)}


def export_runtimes():
    """Wall-clock seconds from the ignored work log; not reproducible, kept outside results/."""
    log = [json.loads(x) for x in (K.WORK / "runtimes.jsonl").read_text("utf-8").splitlines() if x.strip()]
    steps = {}
    for e in log:
        if e["label"].startswith("step ") or "-test" in e["label"] or not e["label"].startswith("run.py "):
            continue
        s = steps.setdefault(e["label"], {"label": e["label"], "runs": 0, "seconds": []})
        s["runs"] += 1
        s["seconds"].append(e["seconds"])
    doc = {"what": "wall-clock seconds of each step of validation/acc01/run.py in this workspace (2 cores), every run in "
                   "order; not reproducible; not a result file",
           "source": "data/ACC-01/work/runtimes.jsonl (ignored)", "steps": list(steps.values())}
    RUNTIMES.write_text(K.dump(doc), encoding="utf-8", newline="\n")
    return RUNTIMES


def blocks(src):
    out = {}
    o, s, sm, agr = (res(n, src) for n in ("ownership", "seed_confirmation", "samples", "agreement"))
    if o:
        out.update(ownership(o))
    if s:
        out.update(seeds(s))
    if sm:
        out.update(samples(sm))
    for task, name in (("DATA-01", "data01"), ("DEC-01", "dec01"), ("MEM-01", "mem01")):
        doc = res(name, src)
        if doc and agr and task in agr["tasks"]:
            out.update(part_a(task, doc, agr["tasks"][task]))
    u = res("mem01_unresolved", src)
    if u:
        out.update(unresolved(u))
    for task, key in PART_B:
        doc = res(key, src)
        if doc:
            out.update(part_b(task, key, doc))
    out.update(part_c(res("stat02", src), res("conf01a", src), res("gen01", src)))
    out.update(runtimes())
    return out


def build(template, got):
    text = Path(template).read_text("utf-8")
    missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", text)) - set(got))
    if missing:
        raise SystemExit(f"template names tables that do not exist: {missing}")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: got[m.group(1)], text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    ap.add_argument("--build", nargs=2, metavar=("TEMPLATE", "REVIEW"))
    ap.add_argument("--check", nargs=2, metavar=("TEMPLATE", "REVIEW"))
    ap.add_argument("--export-runtimes", action="store_true")
    a = ap.parse_args(argv)
    if a.export_runtimes:
        print(export_runtimes())
        return 0
    src = Path(a.out) if a.out else K.RESULTS
    got = blocks(src)
    if a.check:
        ok = build(a.check[0], got) == Path(a.check[1]).read_text("utf-8")
        print("the review is what the template renders" if ok else "the review DIFFERS from the rendered template")
        return 0 if ok else 1
    if a.build:
        Path(a.build[1]).write_text(build(a.build[0], got), encoding="utf-8", newline="\n")
        print(a.build[1])
        return 0
    got.pop("runtimes", None)                  # wall-clock seconds are not a result; they appear in the review only
    text = "# ACC-01 tables\n\nRendered by `validation/acc01/acc01_tables.py` from the result files in this directory.\n\n" \
        + "\n\n".join(f"## {name}\n\n{body}" for name, body in got.items()) + "\n"
    src.mkdir(parents=True, exist_ok=True)
    (src / "tables.md").write_text(text, encoding="utf-8", newline="\n")
    print(src / "tables.md", f"({len(got)} tables)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
