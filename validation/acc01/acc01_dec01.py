"""ACC-01 Part A, DEC-01: reproduce the committed tables and re-measure them on coordinator seeds.

    python validation/acc01/acc01_dec01.py [--out DIR] [--test]

Worker's seeds: `python -m lab.decision --report ...` and `--ceilings ...` exactly as in the
handoff, at the task commit and at BASE, compared with the committed JSON files.
Coordinator seeds (BASE): the task's own report() and ceilings() with one extra in-memory entry
of lab.decision.SEEDS, so every simulation uses seed integers 127000000.. instead of
104500000..; identities and pilot arithmetic on worlds drawn from 127002000..127002199.
`--test` uses the driver-test block (127900000..) with tiny counts and skips the worker-seed
regeneration. Writes results/dec01.json. The agreement rule is applied by acc01_decide.py.
"""
import argparse
import json
import math
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acc01_common as K  # noqa: E402
import acc01_parta as A  # noqa: E402

TASK = "DEC-01"
FILES = {"evaluation_report": ("docs/lab/results/dec01/evaluation_report.json",
                               ("--report", "--suite", "report", "--sims", "2000", "--risk-sims", "400", "--workers", "2")),
         "claim_ceilings": ("docs/lab/results/dec01/claim_ceilings.json",
                            ("--ceilings", "--suite", "report", "--sims", "1000", "--risk-sims", "500", "--workers", "2"))}
NULL_WORLDS = ("null_iid", "null_garch", "regime_null")
PRICE_STATE_RULES = ("trend", "deep_drawdown")
TOLERANCE = {"decomposition": 1e-12, "deferral_window_closed_form": 1e-12, "settle_equals_terminal": 1e-12,
             "skill_equals_engine_sample_covariance": 1e-14, "break_even_closed_form": 1e-10,
             "pilot_quantity_and_wealth": 1e-12, "pilot_split_worst_loss_and_drawdown": 1e-12}


# -- numbers of a pair of task documents, keyed for comparison ------------------------------------
def extract(rep, ceil):
    out = {}

    def put(cid, crit, reads, kind, entry, source, **extra):
        rec = A.rate_from(entry) if kind == "rate" else A.mean_from(entry)
        out[cid] = {"criterion": crit, "reads": reads, "kind": kind, "rec": rec, "source": source, **extra}

    for c in rep["cells"]:
        crit = "c" if c["world"] in NULL_WORLDS else "d"
        reads = "price" if c.get("rule") == "dip" else "no_price"
        for key, m in c["measured"].items():
            if "truth" in m or (reads == "price" and key in ("skill", "value")):
                put(f"d1/{c['cell']}/{key}", crit, reads, "mean", m,
                    f"evaluation_report.json: cells[{c['cell']}].measured.{key}", truth=m.get("truth"), z_truth=m.get("z"))
        put(f"d1/{c['cell']}/reject_skill", crit, reads, "rate", c["informational"]["reject_skill_one_sided_5pct"],
            f"evaluation_report.json: cells[{c['cell']}].informational.reject_skill_one_sided_5pct")
    for c in rep["risk"]:
        crit = "c" if c["world"] in NULL_WORLDS else "d"
        for key, m in c["measured"].items():
            if "truth" in m:
                put(f"risk/{c['cell']}/{key}", crit, "no_price", "mean", m,
                    f"evaluation_report.json: risk[{c['cell']}].measured.{key}", truth=m["truth"], z_truth=m.get("z"))
    for e in (ceil or {}).get("state_power", []):
        if e["world"] != "regime_null":
            continue
        reads = "price" if e["rule"] in PRICE_STATE_RULES else "no_price"
        for key in ("skill_sample", "skill_true_drift"):
            put(f"state/{e['rule']}/{key}", "c", reads, "mean", e[key],
                f"claim_ceilings.json: state_power[regime_null, {e['rule']}].{key}", truth=0.0)
        for key in ("reject_favourable", "reject_unfavourable"):
            put(f"state/{e['rule']}/{key}", "c", reads, "rate", e[key],
                f"claim_ceilings.json: state_power[regime_null, {e['rule']}].{key}")
    return out


def task_rule(rep):
    """The task's own rule on a document: every exact comparison within its z limit."""
    zs = [abs(m["z"]) for c in rep["cells"] + rep["risk"] for m in c["measured"].values() if "z" in m]
    return {"exact_comparisons": rep["exact_comparisons"], "z_limit": rep["z_limit"],
            "largest_abs_z": max(zs), "all_within_mc_error": rep["all_within_mc_error"],
            "sims": rep["sims"], "risk_sims": rep["risk_sims"], "seed_base": rep["seed_base"],
            "illustrative": rep["illustrative"], "code_sha256": rep["code_sha256"],
            "compute_fingerprint": rep["compute_fingerprint"]}


# -- inner modes: run inside a tree, with `lab` of that tree ---------------------------------------
def inner_coordinator(seed_base, sims, risk_sims, csims, crisk, workers, out):
    from lab import decision as D
    D.SEEDS["acc01"] = int(seed_base)            # in memory only; the task file is not edited
    doc = {"report": D.report("acc01", sims, risk_sims, workers=workers),
           "ceilings": D.ceilings("acc01", csims, crisk, workers=workers)}
    Path(out).write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")


def inner_identities(first, count, out):
    """Exact identities and the pilot arithmetic on worlds drawn from the given seeds."""
    import numpy as np
    from lab import decision as D, engine as G, policy as P, worlds
    from lab.spec import normalize
    kinds = (("null_iid", 0.0), ("null_garch", 0.0), ("linear", 0.06), ("regime_null", None), ("regime", None))
    worst = {k: 0.0 for k in TOLERANCE}
    counts = {"worlds": 0, "decompositions": 0, "paths": 0, "pilot_scenarios": 0, "engine_trials": 0}
    policy = P.load()
    for i in range(count):
        seed = first + i
        kind, beta = kinds[i % len(kinds)]
        ds, _ = D.make(kind, seed, 2000) if beta is None else worlds.make_world(kind, seed, 2000, beta)
        k, c = (7, 28)[(i // len(kinds)) % 2], (0.0, 0.0003)[(i // (2 * len(kinds))) % 2]
        rule = {"source": "regime", "op": "<", "value": 0.5} if beta is None else {"source": "f2"}
        prob = D.deferral_problem(k, cash_yield=c)
        spec = normalize(D.deferral_spec(ds.id, prob=prob, **rule))
        series = G.compute(spec, ds)
        f = D.frame(spec, ds, series)
        p, W, M = f["p"], f["W"], f["M"]
        counts["worlds"] += 1
        # value = skill + static + mix, both forms, for the rule's position and a graded one
        ones, wait = np.ones(len(p)), D.terminal(prob, W["off"], M) / D.terminal(prob, W["on"], M)
        for share in (p, 0.25 + 0.5 * p):
            for log in (False, True):
                d = D.decompose(share, ones, wait, log)
                worst["decomposition"] = max(worst["decomposition"], abs(d["value"] - d["skill"] - d["static"] - d["mix"]))
                counts["decompositions"] += 1
        # log skill of the canonical deferral = the engine's sample covariance; break-even closed form
        read, trial = D.reading(spec, ds, series), G.trial_statistics(spec, ds, series, policy)
        sample = trial["timing_cov_sample"] if "timing_cov_sample" in trial else trial["timing_cov"]
        worst["skill_equals_engine_sample_covariance"] = max(
            worst["skill_equals_engine_sample_covariance"], abs(read["log"]["skill"] - sample))
        closed = c + read["log"]["skill"] / ((1 - read["log"]["exposure"]) * k)
        worst["break_even_closed_form"] = max(worst["break_even_closed_form"],
                                              abs(read["log"]["break_even_drift_per_bar"] - closed))
        counts["engine_trials"] += 1
        # deferral value depends only on prices in the deferral window (closed form), with fees
        price = np.asarray(ds.columns["close"], dtype=float)
        rows = np.arange(0, len(price) - 91, 47)
        feep = D.problem({**D.PILOT_V1, "cash_yield": 0.0003, "fee_bps": 10.0, "fee_bps_at": {"7": 25.0},
                          "terminal": [90], "schedules": {"now": [[0, 1.0]], "wait": [[7, 1.0]],
                                                          "thirds": [[0, 0.2], [3, 0.3], [7, 0.5]]}})
        P90 = D.windows(price, rows, 91)
        fee, now = D.fees(feep), D.terminal(feep, D.weights(feep, "now"), P90)
        for name in ("wait", "thirds"):
            w = D.weights(feep, name)
            o = np.flatnonzero(w)
            ratio = D.terminal(feep, w, P90) / now
            form = (w[o] * np.exp(0.0003 * o) * (1 - fee[o]) / (1 - fee[0]) * P90[:, :1] / P90[:, o]).sum(axis=1)
            worst["deferral_window_closed_form"] = max(worst["deferral_window_closed_form"],
                                                       float(np.max(np.abs(ratio / form - 1.0))))
            s = D.settle(feep, w, P90)["wealth"]
            worst["settle_equals_terminal"] = max(worst["settle_equals_terminal"],
                                                  float(np.max(np.abs(s / D.terminal(feep, w, P90) - 1.0))))
        counts["paths"] += 2 * len(rows)
        # pilot card arithmetic, recomputed here from first principles
        for r in rows[:6]:
            p0, p7, pt = price[r], price[r + 7], price[r + 28]
            for b, f0, f7 in ((100.0, 0.0, 0.0), (12345.0, 0.001, 0.0025), (1.0, 0.01, 0.0)):
                got = D.pilot_v1(p0, p7, pt, b, f0, f7)
                q0, q7 = b * (1 - f0) / p0, b * (1 - f7) / p7
                for name, q in (("now", q0), ("wait", q7), ("split", (q0 + q7) / 2)):
                    worst["pilot_quantity_and_wealth"] = max(
                        worst["pilot_quantity_and_wealth"], abs(got[name]["btc"] / q - 1.0),
                        abs(got[name]["wealth"] / (q * pt) - 1.0))
                marks = [b, b / 2 + q0 / 2 * p0, b / 2 + q0 / 2 * p7, (q0 + q7) / 2 * p7, (q0 + q7) / 2 * pt]
                dd = min(x / max(marks[:j + 1]) for j, x in enumerate(marks)) - 1
                worst["pilot_split_worst_loss_and_drawdown"] = max(
                    worst["pilot_split_worst_loss_and_drawdown"], abs(got["split"]["worst_loss"] - (min(marks) / b - 1)),
                    abs(got["split"]["max_drawdown"] - dd))
                counts["pilot_scenarios"] += 1
    example = D.pilot_v1(100, 80, 100), D.pilot_v1(100, 120, 100)
    card = [[round(example[0][n]["wealth"], 4) for n in ("now", "wait", "split")],
            [round(example[1][n]["wealth"], 4) for n in ("now", "wait", "split")]]
    doc = {"seeds": [first, first + count - 1], "counts": counts, "tolerance": TOLERANCE,
           "largest_residual": worst, "within_tolerance": {k: bool(worst[k] <= TOLERANCE[k]) for k in TOLERANCE},
           "pilot_card_example_wealth": card,
           "pilot_card_example_matches": card == [[100.0, 125.0, 112.5], [100.0, 83.3333, 91.6667]],
           "labels": {"problem_parameters": prob["parameters"], "pilot_parameters": D.PILOT_V1["parameters"],
                      "reading_illustrative": bool(read["illustrative"])}}
    Path(out).write_text(json.dumps(doc, sort_keys=True), encoding="utf-8")


# -- outer driver --------------------------------------------------------------------------------
def inner(step, root, args, out_file):
    cmd = [K.python(), str(Path(__file__).resolve()), "--inner", *[str(x) for x in args], "--inner-out", str(out_file)]
    return A.regenerate(step, root, cmd, out_file, __file__)


def untestable_section():
    lines = (K.ROOT / "docs/lab/DECISION_EVALUATION.md").read_text("utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.startswith("## ") and "cannot be tested" in line.lower():
            end = next((j for j in range(i + 1, len(lines)) if lines[j].startswith("## ")), len(lines))
            body = lines[i + 1:end]
            return {"file": "docs/lab/DECISION_EVALUATION.md", "heading": line.strip(), "line": i + 1,
                    "lines": len(body), "numbered_or_bulleted_items": sum(bool(re.match(r"\s*(\d+\.|[-*]) ", x)) for x in body),
                    "status": "not verifiable here",
                    "reason": "documentary criterion with no number; the script confirms only that the section exists"}
    return {"file": "docs/lab/DECISION_EVALUATION.md", "heading": None, "status": "not reproduced"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--inner", nargs="*")
    ap.add_argument("--inner-out")
    a = ap.parse_args(argv)
    if a.inner:
        sys.path.insert(0, os.environ["ACC01_TREE"])
        mode, *rest = a.inner
        if mode == "coordinator":
            inner_coordinator(*[int(x) for x in rest], a.inner_out)
        else:
            inner_identities(int(rest[0]), int(rest[1]), a.inner_out)
        return 0

    d = K.declaration()
    alloc = d["seeds"]["coordinator_block"]["allocation"][TASK]
    base, tag = K.ROOT, "dec01-test" if a.test else "dec01"
    committed = {name: K.load(K.ROOT / path) for name, (path, _) in FILES.items()}
    worker = extract(committed["evaluation_report"], committed["claim_ceilings"])

    verification, reproduction, regenerated = {}, {}, {"task_commit": {}, "base": {}}
    if not a.test:
        task_tree = K.tree(TASK)
        tests = ["tests.test_lab_decision", "tests.test_lab_decision_worlds"]
        verification["tests_at_base"] = A.unittest_in(base, f"{tag} tests base", tests)
        verification["tests_at_task_commit"] = A.unittest_in(task_tree, f"{tag} tests task", tests)
        for label, root in (("base", base), ("task_commit", task_tree)):
            done = K.run([K.python(), "-m", "lab.decision", "--selfcheck", "--workers", "2"], cwd=root,
                         label=f"{tag} selfcheck {label}", check=False)
            shown = json.loads(done.stdout) if done.stdout.strip().startswith("{") else {}
            verification[f"selfcheck_at_{label}"] = {
                "command": "python -m lab.decision --selfcheck --workers 2", "exit": done.returncode,
                "passed": shown.get("passed"), "checks": {k: v.get("passed") for k, v in shown.get("checks", {}).items()},
                "largest_abs_z": shown.get("checks", {}).get("c_d_closed_forms_within_mc_error", {}).get("largest_abs_z"),
                "z_limit": shown.get("checks", {}).get("c_d_closed_forms_within_mc_error", {}).get("z_limit")}
        for name, (path, args) in FILES.items():
            entry = {"committed": path, "command": "python -m lab.decision " + " ".join(args) + " --out <file>"}
            for label, root in (("task_commit", task_tree), ("base", base)):
                out_file = K.WORK / "dec01" / label / f"{name}.json"
                got = A.regenerate(f"{tag}-{name}-{label}", root,
                                   [K.python(), "-m", "lab.decision", *args, "--out", out_file], out_file, __file__)
                regenerated[label][name] = got["doc"]
                entry[label] = {"exit": got["exit"], **(A.summary(K.diff(committed[name], got["doc"]))
                                                        if got["doc"] else {"identical": False})}
            reproduction[name] = entry
        done = K.run([K.python(), "-m", "lab.decision", "--tables", *[p for p, _ in FILES.values()]], cwd=base,
                     label=f"{tag} tables", check=False)
        document = (K.ROOT / "docs/lab/DECISION_EVALUATION.md").read_text("utf-8").splitlines()
        rows = [x for x in done.stdout.splitlines() if x.startswith("|")]
        verification["tables_at_base"] = {
            "command": "python -m lab.decision --tables <the two committed files>", "exit": done.returncode,
            "table_rows": len(rows), "table_rows_found_verbatim_in_document": sum(x in document for x in set(rows)),
            "distinct_table_rows": len(set(rows))}

    seed_base = d["seeds"]["driver_test_block"]["integers"][0] if a.test else alloc["evaluation and claim-ceiling suites"][0]
    counts = (20, 8, 20, 8) if a.test else (2000, 400, 1000, 500)
    got = inner(f"{tag}-coordinator", base, ["coordinator", seed_base, *counts, 2], K.WORK / "dec01" / f"{tag}-coordinator.json")
    if not got["doc"]:
        raise SystemExit(f"coordinator run failed: {got}")
    coord = extract(got["doc"]["report"], got["doc"]["ceilings"])
    first, last = (seed_base + 5000, seed_base + 5009) if a.test else alloc["identities and pilot arithmetic"]
    ident = inner(f"{tag}-identities", base, ["identities", first, last - first + 1], K.WORK / "dec01" / f"{tag}-identities.json")["doc"]
    if not ident:
        raise SystemExit("identity run failed")

    sides = {label: extract(docs["evaluation_report"], docs.get("claim_ceilings"))
             if docs.get("evaluation_report") else {} for label, docs in regenerated.items()}
    comparisons = []
    for cid, w in worker.items():
        t, b, c = sides["task_commit"].get(cid), sides["base"].get(cid), coord.get(cid)
        comparisons.append(A.comparison(
            cid, w["criterion"], w["kind"], cid, w["source"], w["rec"], t and t["rec"], b and b["rec"], c and c["rec"],
            reads=w["reads"], truth=w.get("truth"),
            z_against_truth={"worker": w.get("z_truth"), "coordinator": c and c.get("z_truth")}))
    if not a.test:
        assert len(comparisons) == d["agreement"]["comparisons"][TASK]["m"], len(comparisons)
    labels = {"evaluation_report.illustrative": committed["evaluation_report"]["illustrative"],
              "claim_ceilings.illustrative": committed["claim_ceilings"]["illustrative"]}
    coord_labels = {"evaluation_report.illustrative": got["doc"]["report"]["illustrative"],
                    "claim_ceilings.illustrative": got["doc"]["ceilings"]["illustrative"], **ident["labels"]}
    label_ok = lambda x: all(v in (True, "illustrative") for v in x.values())
    base_docs = regenerated["base"]
    exact_rows = [
        ("a", "identity residuals within the task's tolerances",
         "tests/test_lab_decision.py IdentityTest, EngineBridgeTest; lab.decision.selfcheck checks a_*",
         verification.get("selfcheck_at_task_commit"), verification.get("selfcheck_at_base"),
         A.exact(all(ident["within_tolerance"][k] for k in ("decomposition", "deferral_window_closed_form",
                                                           "settle_equals_terminal", "skill_equals_engine_sample_covariance",
                                                           "break_even_closed_form")),
                 {k: ident["largest_residual"][k] for k in ident["largest_residual"] if not k.startswith("pilot")}),
         lambda v: v and A.exact(all(p for n, p in v["checks"].items() if n.startswith("a_")),
                                 {n: p for n, p in v["checks"].items() if n.startswith("a_")})),
        ("b", "pilot arithmetic equals the card's formulas",
         "tests/test_lab_decision.py PilotTest; lab.decision.selfcheck check b_pilot_v1_example",
         verification.get("selfcheck_at_task_commit"), verification.get("selfcheck_at_base"),
         A.exact(ident["within_tolerance"]["pilot_quantity_and_wealth"]
                 and ident["within_tolerance"]["pilot_split_worst_loss_and_drawdown"] and ident["pilot_card_example_matches"],
                 {k: ident["largest_residual"][k] for k in ident["largest_residual"] if k.startswith("pilot")}),
         lambda v: v and A.exact(bool(v["checks"].get("b_pilot_v1_example")), v["checks"].get("b_pilot_v1_example"))),
    ]
    for crit, label, source, vt, vb, c, conv in exact_rows:
        w_holds = A.exact(True, "handoff: met; evidence is the test file and the selfcheck, rerun in `verification`")
        comparisons.append(A.comparison(f"{crit}/exact", crit, "exact", label, source, w_holds, conv(vt), conv(vb), c))
    comparisons.append(A.comparison(
        "e/exact", "e", "exact", "`illustrative` is true in every document", "the two committed files: illustrative",
        A.exact(label_ok(labels), labels),
        A.exact(all(x and x["illustrative"] for x in regenerated["task_commit"].values())) if regenerated["task_commit"] else None,
        A.exact(all(x and x["illustrative"] for x in base_docs.values())) if base_docs else None,
        A.exact(label_ok(coord_labels), coord_labels)))

    body = {
        "task": TASK, "test_run": a.test, "verification": verification, "reproduction": reproduction,
        "coordinator": {"how": alloc["how"], "seed_base": seed_base,
                        "evaluation": task_rule(got["doc"]["report"]),
                        "ceilings": {k: got["doc"]["ceilings"][k] for k in ("sims", "risk_sims", "seed_base", "illustrative")}},
        "worker_task_rule": task_rule(committed["evaluation_report"]),
        "worker_seeds_at_base_task_rule": base_docs.get("evaluation_report") and task_rule(base_docs["evaluation_report"]),
        "identities_on_coordinator_seeds": ident, "document": {"f": untestable_section()},
        "comparisons": comparisons, "extra_support_sha256": A.support(),
    }
    path = K.write_result("dec01", __file__, body, (K.WORK / "test") if a.test else a.out)
    print(f"{TASK}: {len(comparisons)} comparisons; coordinator all_within_mc_error="
          f"{body['coordinator']['evaluation']['all_within_mc_error']} largest |z| "
          f"{body['coordinator']['evaluation']['largest_abs_z']:.2f} of {body['coordinator']['evaluation']['z_limit']:.2f}; "
          f"identities within tolerance: {all(ident['within_tolerance'].values())}")
    for name, e in reproduction.items():
        print(f"  {name}: task commit identical={e['task_commit']['identical']}, BASE identical={e['base']['identical']} "
              f"({e['base'].get('differing_leaves')} differing leaves)")
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
