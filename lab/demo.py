"""End-to-end prototype on synthetic data: `python -m lab demo`.

Shows the whole path once: trusted zone materialisation, an exploration worker that runs a
102-configuration programmatic search through the ledger, selection-adjusted screening, a
frozen candidate, one budgeted look at protected rows by a separate evaluator, and the
rejection of invalid or leaking experiments. It uses no market data and no model API.
"""
import copy
from collections import Counter
from pathlib import Path

import numpy as np

from . import search, worlds
from .access import Broker, materialize, zone_manifest
from scipy import stats

from .engine import Engine, compute, decision_series, register_plugin
from .ledger import Ledger

N_TOTAL, N_EXPLORE = 3200, 2500


def _leaky_plugin(features, y, maturity, params):
    """Deliberately wrong: standardises with full-sample moments, i.e. with future data."""
    x = features["x"]
    return (x - np.nanmean(x)) / np.nanstd(x)


def _search(explorer, evaluator, vault, ds_id, family, title):
    specs = search.grid(family, ds_id)
    explorer.measure(ds_id)
    explorer.open_family(family, title, specs[0]["question"],
                         search.generator_descriptor(("f0", "f1", "f2", "f3", "f4", "f5"), (7, 28)),
                         "fixed", specs)
    status = Counter(explorer.run(s)["status"] for s in specs)
    ev = explorer.evaluate_family(family)
    decision = explorer.decide(family)
    trials = explorer.ledger.trials
    # What a naive analysis would report: a plain t-test per configuration, ignoring both the
    # overlap of labels and the fact that 102 configurations were tried.
    ds = explorer.broker.dataset(ds_id)[0]
    naive = []
    for r in ev["trials"]:
        d = decision_series(compute(trials[r["trial_key"]]["spec"], ds))
        naive.append(float(2 * stats.norm.sf(abs(d.mean()) / (d.std(ddof=1) / np.sqrt(len(d))))))
    best = min(ev["trials"], key=lambda r: (r["p_sign_flip"], -abs(r["t_batch"])))
    out = {"configurations": len(specs), "status": dict(status),
           "naive_p_below_0.05": int(sum(p < 0.05 for p in naive)),
           "smallest_naive_p": float(min(naive)),
           "best_title": trials[best["trial_key"]]["spec"]["title"],
           "best_selection_adjusted_p": best["p_sign_flip"],
           "promoted": [], "held": [h["reason"] for h in decision["held"]]}
    for key in decision["promoted"]:
        frozen = explorer.freeze(key, {"next": "one reserve check, then prospective tracking"})
        check = evaluator.reserve_check(frozen["body"]["candidate"], vault)
        out["promoted"].append({"title": trials[key]["spec"]["title"], "grade": "E2",
                                "anchor_hash": frozen["hash"], "reserve_outcome": check["outcome"],
                                "reserve_grade": check["grade"]})
    return out, specs


def run_demo(out, beta=0.15, seed=1000):
    out = Path(out)
    # A caller-supplied output path may contain valuable data. Never delete it.
    out.mkdir(parents=True, exist_ok=False)
    explore_root, protected_root, vault = out / "explore", out / "protected", out / "vault"
    names = {}
    for kind, b in (("null_garch", 0.0), ("linear", beta)):         # trusted setup step
        ds, _ = worlds.make_world(kind, seed, N_TOTAL, b)
        zones = zone_manifest(ds.id, N_EXPLORE, N_TOTAL)
        materialize(ds, zones, "explore", explore_root)
        materialize(ds, zones, "evaluate", protected_root)
        names[kind] = ds.id
    summary = {}
    with Ledger(out / "ledger.jsonl") as ledger:
        explorer = Engine(ledger, Broker(explore_root, "explore"))
        evaluator = Engine(ledger, Broker(protected_root, "evaluate"))
        summary["null_world"], specs = _search(
            explorer, evaluator, vault, names["null_garch"], "DEMO-NULL",
            "Grid search on a world with no predictive relationship")
        summary["planted_world"], _ = _search(
            explorer, evaluator, vault, names["linear"], "DEMO-PLANTED",
            "Grid search on a world with a planted linear effect of f2")

        def attempt(change, engine=explorer):
            spec = copy.deepcopy(specs[0])
            change(spec)
            result = engine.run(spec)
            return result["status"], result.get("errors", [])[:1]

        sha = register_plugin("demo_leaky", _leaky_plugin)

        def plugin(s):
            s.update(family="DEMO-PLUGIN", signal={"kind": "plugin", "plugin": "demo_leaky",
                                                   "sha256": sha, "features": ["x"]})
        plugin_spec = copy.deepcopy(specs[0])
        plugin(plugin_spec)
        explorer.open_family("DEMO-PLUGIN", "Reviewed-plugin path with a deliberate lookahead",
                             "Does the truncation check catch full-sample statistics?",
                             {"kind": "human", "id": "demo"}, "fixed", [plugin_spec])
        summary["rejections"] = {
            "same_bar_execution": attempt(lambda s: s["target"].update(execution_lag=0)),
            "negative_lag": attempt(lambda s: s["features"][0]["transforms"].append(
                {"op": "lag", "k": -5})),
            "lead_operator": attempt(lambda s: s["features"][0]["transforms"].append(
                {"op": "lead", "k": 5})),
            "exploratory_spec_on_reserve": attempt(lambda s: s["data"].update(zone="reserve")),
            "outside_declared_universe": attempt(lambda s: s["position"].update(value=0.37)),
            "unknown_column": attempt(lambda s: s["features"][0].update(source="volume")),
            "path_as_dataset": attempt(lambda s: s["data"].update(dataset="../protected/x")),
            "explorer_given_protected_snapshot": attempt(
                lambda s: None, Engine(ledger, Broker(protected_root, "explore"))),
            "lookahead_in_plugin": attempt(plugin),
            "duplicate_request": attempt(lambda s: s.update(title="same computation, new label")),
        }
        first = ledger.families["DEMO-NULL"]["trials"][0]
        summary["replay_matches"] = explorer.replay(first)
        summary["ledger"] = {**ledger.verify(),
                             "kinds": dict(Counter(r["kind"] for r in ledger.records()))}
    return summary
