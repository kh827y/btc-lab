"""ACC-01 Part A, MEM-01: reproduce the acceptance simulations, re-measure them on coordinator
seeds, and reproduce the two unresolved items of the handoff.

    python validation/acc01/acc01_mem01.py [--out DIR] [--test]

Worker's seeds: `python tests/test_lab_memory_acceptance.py --tune` and `--report` at the task
commit and at BASE, compared with docs/lab/results/mem01/{tuning,acceptance}.json; and
`python docs/lab/plan01/probes.py C --scale 1.5` at B1, at the task commit and at BASE.
Coordinator seeds (BASE): the task's own report(scale=1.0) with the module attribute REPORT set
in memory to 127010000. Unresolved items: two minimal reproductions on worlds 127070000..19,
at BASE and at the task commit; they record what happens and fix nothing.
`--test` uses the driver-test block with tiny counts and skips the worker-seed regeneration.
Writes results/mem01.json and results/mem01_unresolved.json.
"""
import argparse
import json
import os
import sys
import tempfile
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402
import acc01_parta as A  # noqa: E402

TASK = "MEM-01"
ACCEPTANCE = "docs/lab/results/mem01/acceptance.json"
TUNING = "docs/lab/results/mem01/tuning.json"
PROBE = {"b1": "docs/lab/results/mem01/probe_c_before_b1.json",
         "task_commit": "docs/lab/results/mem01/probe_c_after_core_patch.json",
         "base": "docs/lab/results/mem01/probe_c_after_core_patch.json"}
TESTS = ["tests.test_lab_memory", "tests.test_lab_memory_merge", "tests.test_lab_memory_acceptance"]
UNRESOLVED_WORLDS = 20


# -- numbers of an acceptance document, keyed for comparison -----------------------------------------
def extract(doc):
    out = {}

    def put(cid, crit, kind, rec, key):
        out[cid] = {"criterion": crit, "kind": kind, "rec": rec, "source": f"acceptance.json: {key}"}

    g = doc["a_declaration_guard"]
    honest = A.rate_from(g["honest_family_declared_first"])
    put("a/honest_family_declared_first", "a", "rate", honest, "a_declaration_guard.honest_family_declared_first")
    worst = 0
    for fam in sorted(g["redeclared"]):
        rec = A.rate_from(g["redeclared"][fam]["implemented"])
        worst = max(worst, rec["k"])
        put(f"a/redeclared.{fam}.implemented", "a", "rate", rec, f"a_declaration_guard.redeclared.{fam}.implemented")
    put("a/exact", "a", "exact", A.exact(g["honest_family_guard_clean"] is True and worst <= honest["k"],
                                         {"honest_family_guard_clean": g["honest_family_guard_clean"],
                                          "largest_redeclared_count": worst, "honest_count": honest["k"],
                                          "worlds": honest["n"]}),
        "a_declaration_guard: honest_family_guard_clean; every redeclared implemented count <= honest count")
    b = doc["b_vacuous_wrappers"]
    for key in ("more_candidates_than_unwrapped", "more_reserve_budgets_than_unwrapped", "more_clusters_than_unwrapped"):
        put(f"b/{key}", "b", "rate", A.rate_from(b[key]), f"b_vacuous_wrappers.{key}")
    m = doc["c_d_merge"]
    for key in ("order_independent", "idempotent", "conflict_reported", "complete"):
        put(f"c/{key}", "c", "rate", A.rate_from(m[key]), f"c_d_merge.{key}")
    r = m["reserve_queries_granted_after_five_requests"]
    put("d/exact", "d", "exact", A.exact(r["values"] == [r["policy_limit"]],
                                         {"values": r["values"], "policy_limit": r["policy_limit"], "ledgers": r["ledgers"]}),
        "c_d_merge.reserve_queries_granted_after_five_requests")
    th = str(doc["threshold"])
    e = doc["e_clusters"]["thresholds"][th]
    put("e/spec_sets_recovered_exactly", "e", "rate", A.rate_from(e["spec_sets_recovered_exactly"]),
        f"e_clusters.thresholds.{th}.spec_sets_recovered_exactly")
    p = e["pairs"]
    put("e/pair_precision", "e", "rate", A.rate(p["tp"], p["tp"] + p["fp"]), f"e_clusters.thresholds.{th}.pairs tp/(tp+fp)")
    put("e/pair_recall", "e", "rate", A.rate(p["tp"], p["tp"] + p["fn"]), f"e_clusters.thresholds.{th}.pairs tp/(tp+fn)")
    f = doc["f_context_packs"]
    put("f/packs_with_a_leak", "f", "rate", A.rate_from(f["packs_with_a_leak"]), "f_context_packs.packs_with_a_leak")
    put("f/canaries_found_in_a_pack", "f", "rate", A.rate(f["canaries_found_in_a_pack"], f["canaries_planted"]),
        "f_context_packs.canaries_found_in_a_pack / canaries_planted")
    return out


def informational(doc):
    """Numbers of the handoff that are not acceptance criteria; reproduced, not judged."""
    c = doc.get("campaign_level", {})
    return {k: c.get(k) for k in ("any_promotion_with_declared_split", "any_promotion_each_family_at_policy_level",
                                  "any_b1_numerical_hit_each_family_at_policy_level", "bound_recorded", "worlds")} | {
        "worlds_with_a_promotion_unwrapped": doc.get("b_vacuous_wrappers", {}).get("worlds_with_a_promotion"),
        "format": doc.get("format"), "code_sha256": doc.get("code", {}).get("sha256"),
        "compute_fingerprint": doc.get("code", {}).get("compute_fingerprint")}


# -- inner modes: run inside a tree, with `lab` and `tests` of that tree ------------------------------
def acceptance_module():
    tree = os.environ["ACC01_TREE"]
    sys.path[:0] = [tree, str(Path(tree) / "tests")]
    import test_lab_memory_acceptance as T
    return T


def inner_coordinator(seed_base, scale, workers, out):
    T = acceptance_module()
    T.REPORT = int(seed_base)                # in memory only; the task file is not edited
    doc = T.report(float(scale), int(workers))
    Path(out).write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")


def inner_unresolved(first, count, out):
    """Minimal reproductions of the two unresolved items, on planted worlds (linear, beta 0.2)."""
    T = acceptance_module()
    from lab import campaign as C, memory as M, search, worlds
    from lab.ledger import Ledger

    def attempt(fn):
        try:
            return fn()
        except Exception as e:                # the reproduction records what happens
            return {"raised": f"{type(e).__name__}: {e}"[:300]}

    def looks(ledger, tmp, candidate, vault, times):
        judge = T._engine(ledger, tmp, "evaluate")
        return [judge.reserve_check(candidate, vault)["outcome"] != "denied" for _ in range(times)]

    def decide(eng, family):
        eng.evaluate_family(family)
        d = eng.decide(family)
        return d, {"promoted": len(d["promoted"]), "held": len(d["held"]),
                   "held_reasons": sorted({h["reason"].split(" (similarity")[0] for h in d["held"]})}

    def budget(tmp, name, planted, extra, decide_first):
        with Ledger(tmp / f"{name}.jsonl", fsync=False) as ledger:
            eng = T._engine(ledger, tmp)
            limit = len(planted) + 2
            C.open_campaign(ledger, "CAMP", "budget", "q", {"families": 2, "trials": limit, "promotion_alpha": T.ALPHA})
            eng.open_family("F", "planted column", "q", T.WHO, "fixed", planted, campaign="CAMP", alpha=T.ALPHA / 2)
            eng.open_family("X", "open search", "q", T.WHO, "adaptive", campaign="CAMP")
            for s in planted:
                eng.run(s)
            out = {"trial_budget": limit, "reserve_looks_granted": 0, "candidates_frozen": 0}
            cand = None
            if decide_first:
                d, out["decision_inside_budget"] = decide(eng, "F")
                if d["promoted"]:
                    cand = eng.freeze(d["promoted"][0])["body"]["candidate"]
                    out["candidates_frozen"] += 1
                    out["reserve_looks_granted"] += sum(looks(ledger, tmp, cand, tmp / f"vault-{name}", 1))
            statuses = [eng.run(s)["status"] for s in extra]
            state = C.campaign_state(ledger, "CAMP")
            out.update(trials_attempted=state["trials_attempted"], over_budget=state["over_budget"],
                       trials_completed_by_engine_run_beyond_the_budget=max(
                           0, sum(x == "completed" for x in statuses) - (limit - len(planted))),
                       statuses_of_extra_trials=sorted(set(statuses)))
            d, out["decision_after_overrun"] = decide(eng, "F")
            out["decision_of_open_search_family"] = attempt(lambda: decide(eng, "X")[1])
            if d["promoted"] and cand is None:
                cand = eng.freeze(d["promoted"][0])["body"]["candidate"]
                out["candidates_frozen"] += 1
            if cand is not None:
                after = looks(ledger, tmp, cand, tmp / f"vault-{name}", 3)
                out["reserve_looks_granted_after_overrun"] = sum(after)
                out["reserve_looks_granted"] += sum(after)
            out["promotion_reached"] = out["candidates_frozen"] > 0
            out["promotion_reached_after_overrun"] = d["promoted"] != []
            out["second_reserve_look_reached"] = out["reserve_looks_granted"] >= 2
            out["reserve_policy_limit_per_concept"] = eng.policy["reserve"]["queries_per_concept"]
            out["reserve_look_beyond_the_policy_limit"] = out["reserve_looks_granted"] > out["reserve_policy_limit_per_concept"]
            return out

    def closed(tmp, name, planted, close_after_decision):
        with Ledger(tmp / f"{name}.jsonl", fsync=False) as ledger:
            eng = T._engine(ledger, tmp)
            eng.open_family("F", "planted column", "q", T.WHO, "fixed", planted)
            out = {"reserve_looks_granted": 0, "candidates_frozen": 0}
            cand = None
            first_part = planted if close_after_decision else planted[:len(planted) // 2]
            for s in first_part:
                eng.run(s)
            if close_after_decision:
                d, out["decision_before_closing"] = decide(eng, "F")
                if d["promoted"]:
                    cand = eng.freeze(d["promoted"][0])["body"]["candidate"]
                    out["candidates_frozen"] += 1
                    out["reserve_looks_granted"] += sum(looks(ledger, tmp, cand, tmp / f"vault-{name}", 1))
            M.close_family(ledger, "F", "completed" if close_after_decision else "abandoned", "closed by the reproduction")
            out["family_is_closed_in_the_ledger"] = "F" in C.view(ledger).closed
            statuses = [eng.run(s)["status"] for s in planted[len(first_part):]]
            out["trials_completed_after_closing"] = sum(x == "completed" for x in statuses)
            d = attempt(lambda: decide(eng, "F"))
            out["decision_after_closing"] = d[1] if isinstance(d, tuple) else d
            promoted = d[0]["promoted"] if isinstance(d, tuple) else []
            if promoted and cand is None:
                frozen = attempt(lambda: eng.freeze(promoted[0])["body"]["candidate"])
                if isinstance(frozen, str):
                    cand = frozen
                    out["candidates_frozen"] += 1
                else:
                    out["freeze_after_closing"] = frozen
            if cand is not None:
                after = looks(ledger, tmp, cand, tmp / f"vault-{name}", 3)
                out["reserve_looks_granted_after_closing"] = sum(after)
                out["reserve_looks_granted"] += sum(after)
            out["promotion_reached_after_closing"] = bool(promoted)
            out["second_reserve_look_reached"] = out["reserve_looks_granted"] >= 2
            out["reserve_policy_limit_per_concept"] = eng.policy["reserve"]["queries_per_concept"]
            out["reserve_look_beyond_the_policy_limit"] = out["reserve_looks_granted"] > out["reserve_policy_limit_per_concept"]
            return out

    worlds_out = []
    for seed in range(first, first + count):
        ds, _ = worlds.make_world("linear", seed, T.ROWS, 0.2)
        planted = search.grid("F", ds.id, ("f2",), (7,))
        extra = search.grid("X", ds.id, ("f1", "f5"), (7,))
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            T._lab(tmp, ds)
            row = {"seed": seed, "planted_specs": len(planted), "extra_specs": len(extra)}
            for name, fn in (
                    ("campaign_budget_overrun_before_the_decision", lambda: budget(tmp, "b0", planted, extra, False)),
                    ("campaign_budget_overrun_after_a_decision", lambda: budget(tmp, "b1", planted, extra, True)),
                    ("family_closed_half_way_then_completed", lambda: closed(tmp, "c0", planted, False)),
                    ("family_closed_after_decision_and_one_look", lambda: closed(tmp, "c1", planted, True))):
                got = attempt(fn)
                if "raised" in got:
                    got["traceback_tail"] = traceback.format_exc()[-400:]
                row[name] = got
            worlds_out.append(row)
    Path(out).write_text(json.dumps({"seeds": [first, first + count - 1], "worlds": worlds_out}, sort_keys=True), "utf-8")


# -- outer driver --------------------------------------------------------------------------------
def inner(step, root, args, out_file):
    cmd = [K.python(), str(Path(__file__).resolve()), "--inner", *[str(x) for x in args], "--inner-out", str(out_file)]
    return A.regenerate(step, root, cmd, out_file, __file__)


def b1_tree():
    sha = K.declaration()["b1"]
    path = K.WORK / "trees" / "B1"
    if not (path.is_dir() and K.git("rev-parse", "HEAD", cwd=path).strip() == sha):
        path.parent.mkdir(parents=True, exist_ok=True)
        K.git("worktree", "add", "--detach", str(path), sha)
    return path


def aggregate(worlds_doc):
    """Counts over the reproduction worlds, per scenario, with Wilson intervals."""
    scenarios = {}
    rows = worlds_doc["worlds"]
    for name in [k for k in rows[0] if isinstance(rows[0][k], dict)]:
        got = [w[name] for w in rows]
        flags = sorted({k for g in got for k, v in g.items() if isinstance(v, bool)})
        counts = sorted({k for g in got for k, v in g.items() if isinstance(v, int) and not isinstance(v, bool)})
        reasons = {}
        for g in got:
            for key in ("decision_after_overrun", "decision_after_closing", "decision_of_open_search_family"):
                for r in (g.get(key) or {}).get("held_reasons", []):
                    reasons.setdefault(key, {}).setdefault(r, 0)
                    reasons[key][r] += 1
        scenarios[name] = {
            "worlds": len(got), "raised": sorted({g["raised"] for g in got if "raised" in g}),
            "worlds_where": {k: K.rate(sum(g.get(k) is True for g in got), len(got)) for k in flags},
            "per_world_values": {k: sorted({g[k] for g in got if k in g}) for k in counts},
            "held_reasons_worlds": reasons}
    return {"seeds": worlds_doc["seeds"], "scenarios": scenarios}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--inner", nargs="*")
    ap.add_argument("--inner-out")
    a = ap.parse_args(argv)
    if a.inner:
        mode, *rest = a.inner
        if mode == "coordinator":
            inner_coordinator(rest[0], rest[1], rest[2], a.inner_out)
        else:
            inner_unresolved(int(rest[0]), int(rest[1]), a.inner_out)
        return 0

    d = K.declaration()
    alloc = d["seeds"]["coordinator_block"]["allocation"][TASK]
    base, tag = K.ROOT, "mem01-test" if a.test else "mem01"
    committed = K.load(K.ROOT / ACCEPTANCE)
    worker = extract(committed)
    task_tree = K.tree(TASK)
    work = K.WORK / "mem01"

    verification, reproduction, regenerated = {}, {}, {"task_commit": None, "base": None}
    if not a.test:
        verification["tests_at_base"] = A.unittest_in(base, f"{tag} tests base", TESTS)
        verification["tests_at_task_commit"] = A.unittest_in(task_tree, f"{tag} tests task", TESTS)
        probe = {"command": "python docs/lab/plan01/probes.py C --scale 1.5 --out <file>"}
        for label, root in (("b1", b1_tree()), ("task_commit", task_tree), ("base", base)):
            out_file = work / label / "probe_c.json"
            got = A.regenerate(f"{tag}-probe-c-{label}", root, [K.python(), "docs/lab/plan01/probes.py", "C", "--scale", "1.5",
                                                               "--out", out_file], out_file, __file__)
            ref = K.load(K.ROOT / PROBE[label])
            cells = (got["doc"] or {}).get("C_post_hoc_fixed_family", {})
            probe[label] = {"compared_with": PROBE[label], "exit": got["exit"],
                            **(A.summary(K.diff(ref, got["doc"])) if got["doc"] else {"identical": False}),
                            "promoted": {k: v["promoted_E2_on_a_null_world"] for k, v in cells.items()}}
        verification["probe_c"] = probe
        for name, path, flag in (("tuning", TUNING, "--tune"), ("acceptance", ACCEPTANCE, "--report")):
            entry = {"committed": path, "command": f"python tests/test_lab_memory_acceptance.py {flag} --out <file>"}
            for label, root in (("task_commit", task_tree), ("base", base)):
                out_file = work / label / f"{name}.json"
                got = A.regenerate(f"{tag}-{name}-{label}", root, [K.python(), "tests/test_lab_memory_acceptance.py", flag,
                                                                  "--out", out_file], out_file, __file__)
                if name == "acceptance":
                    regenerated[label] = got["doc"]
                entry[label] = {"exit": got["exit"], **(A.summary(K.diff(K.load(K.ROOT / path), got["doc"]))
                                                        if got["doc"] else {"identical": False})}
            reproduction[name] = entry

    test_base = d["seeds"]["driver_test_block"]["integers"][0]
    seed_base = test_base if a.test else alloc["guard (stream 0)"][0]
    got = inner(f"{tag}-coordinator", base, ["coordinator", seed_base, 0.004 if a.test else 1.0, 2], work / f"{tag}-coordinator.json")
    if not got["doc"]:
        raise SystemExit(f"coordinator run failed: {got}")
    coord_doc = got["doc"]
    coord = extract(coord_doc)
    sides = {label: extract(doc) if doc else {} for label, doc in regenerated.items()}
    comparisons = []
    for cid, w in worker.items():
        t, b, c = sides["task_commit"].get(cid), sides["base"].get(cid), coord.get(cid)
        comparisons.append(A.comparison(cid, w["criterion"], w["kind"], cid.split("/", 1)[1], w["source"], w["rec"],
                                        t and t["rec"], b and b["rec"], c and c["rec"]))
    if sum(c["kind"] != "exact" for c in comparisons) != d["agreement"]["comparisons"][TASK]["m"]:
        raise SystemExit("number of z-comparisons differs from the declaration")

    first = test_base + 70_000 if a.test else alloc["unresolved-item reproductions"][0]
    count = 2 if a.test else UNRESOLVED_WORLDS
    unresolved = {}
    for label, root in (("base", base), ("task_commit", task_tree)):
        got_u = inner(f"{tag}-unresolved-{label}", root, ["unresolved", first, count], work / f"{tag}-unresolved-{label}.json")
        unresolved[label] = {"exit": got_u["exit"], **(aggregate(got_u["doc"]) if got_u["doc"] else {}),
                             "worlds": got_u["doc"]["worlds"] if got_u["doc"] else None,
                             "stderr_tail": got_u.get("stderr_tail")}

    body = {
        "task": TASK, "test_run": a.test, "verification": verification, "reproduction": reproduction,
        "coordinator": {"how": alloc["how"], "seed_base": seed_base, "seeds": coord_doc["seeds"],
                        "worlds": {"guard": coord_doc["a_declaration_guard"]["worlds"],
                                   "campaign": coord_doc["campaign_level"]["worlds"],
                                   "wrappers": coord_doc["b_vacuous_wrappers"]["worlds"],
                                   "merge": coord_doc["c_d_merge"]["configurations"],
                                   "clusters": coord_doc["e_clusters"]["spec_sets"],
                                   "canaries": coord_doc["f_context_packs"]["ledgers"]},
                        "informational": informational(coord_doc)},
        "informational": {"worker": informational(committed),
                          "worker_seeds_at_task_commit": regenerated["task_commit"] and informational(regenerated["task_commit"]),
                          "worker_seeds_at_base": regenerated["base"] and informational(regenerated["base"])},
        "comparisons": comparisons, "extra_support_sha256": A.support(),
    }
    out_dir = (K.WORK / "test") if a.test else a.out
    path = K.write_result("mem01", __file__, body, out_dir)
    path_u = K.write_result("mem01_unresolved", __file__, {
        "task": TASK, "test_run": a.test,
        "what": d["agreement"]["comparisons"][TASK]["unresolved_items"],
        "world": "lab.worlds linear, beta 0.2, rows 3200 (explore 2500); six rules on the planted column f2 at horizon 7; "
                 "twelve further rules on f1 and f5 as the open search",
        "results": unresolved, "extra_support_sha256": A.support()}, out_dir)
    print(f"{TASK}: {len(comparisons)} comparisons")
    for name, e in reproduction.items():
        print(f"  {name}: task commit identical={e['task_commit']['identical']}, BASE identical={e['base']['identical']} "
              f"({e['base'].get('differing_leaves')} differing leaves)")
    for label, u in unresolved.items():
        for name, s in u.get("scenarios", {}).items():
            flags = {k: f"{v['k']}/{v['n']}" for k, v in s["worlds_where"].items()}
            print(f"  [{label}] {name}: {flags} raised={s['raised']}")
    print(path)
    print(path_u)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
