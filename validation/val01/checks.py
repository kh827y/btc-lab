"""VAL-01 deterministic checks: behaviours that are facts about one input, not rates.

Each check runs the lab's own code on a fixed synthetic input and records what happened.
"""
import copy
import tempfile
from pathlib import Path

import numpy as np

import cells as C
import harness as H
import indep as I
import worlds as W
from lab import search
from lab.access import Broker, Dataset, materialize, zone_manifest
from lab.engine import Engine
from lab.ledger import Ledger

G, E = H.G, H.E
SEED = W.FIXED_SEED0 + 100


def _engine(ds, tmp):
    materialize(ds, zone_manifest(ds.id, int(ds.t[-1]) + 1), "explore", tmp / "explore")
    ledger = Ledger(tmp / "ledger.jsonl", fsync=False)
    return ledger, Engine(ledger, Broker(tmp / "explore", "explore"))


def _for_dataset(specs, ds, family):
    out = []
    for n in specs:
        s = copy.deepcopy(n)
        s["family"], s["data"]["dataset"] = family, ds.id
        out.append(s)
    return out


def missing_price_bar():
    """Probe D, and what the same gap does to a family and to the per-decision path."""
    ds, _ = W.make("planted", SEED, 3200, beta=0.15)
    n = H.spec("f2 z90>0 h28", H._x("f2", H.Z(90)), H.ONE, H.GT(0.0), 28)
    base = G.trial_statistics(n, ds, G.compute(n, ds), H.POLICY)
    cols = {k: v.copy() for k, v in ds.columns.items()}
    cols["close"][1500] = np.nan                       # one missing daily close out of 3 200
    gap = Dataset(ds.id, ds.t, cols, ds.meta)
    s = G.compute(n, gap)
    d, _, _ = G.differential(n, s)
    hit = G.trial_statistics(n, gap, s, H.POLICY)
    mine = I.series(n, *H.columns_of(gap), gap.t)
    m = H.spec("f2 z90>0 h28 min", H._x("f2", H.Z(90)), H.ONE, H.GT(0.0), 28,
               kind="forward_min_return")
    per_decision = G.trial_statistics(m, gap, G.compute(m, gap), H.POLICY)
    out = {"complete_price": {k: base[k] for k in ("rows", "t", "p_two", "verdict")},
           "one_missing_close": {"rows": hit["rows"], "t": hit["t"], "p_two": hit["p_two"],
                                 "verdict": hit["verdict"], "timing_cov": hit["timing_cov"],
                                 "ci95_is_infinite": bool(np.isinf(hit["ci95"]).all()),
                                 "nan_terms_in_inference_series": int(np.isnan(d).sum()),
                                 "terms": int(len(d)),
                                 "independent_nan_terms": int(np.isnan(mine["values"]).sum())},
           "same_gap_forward_min_return": {k: per_decision[k] for k in ("rows", "t", "verdict")}}
    with tempfile.TemporaryDirectory() as tmp:
        ledger, eng = _engine(gap, Path(tmp))
        with ledger:
            specs = search.grid("G", gap.id)[:12]
            eng.open_family("G", "family on a price with one gap", "q",
                            search.generator_descriptor(("f0",), (7,)), "fixed", specs)
            verdicts = sorted({eng.run(s)["result"]["result"]["verdict"] for s in specs})
            try:
                eng.evaluate_family("G")
                family = "evaluated"
            except Exception as e:
                family = f"{type(e).__name__}: {e}"
    out["engine_family_on_gapped_price"] = {"trial_verdicts": verdicts,
                                            "evaluate_family": family}
    return out


def posthoc_through_engine(worlds=25):
    """Probe C through the real Engine and ledger, compared world by world with the ledger-free
    computation that the C.posthoc cell runs 2 000 times."""
    agree, rows = 0, []
    for i in range(worlds):
        seed = W.REPORT_SEED0 + i                        # the first worlds of cell C.posthoc
        ds, truth = W.make("mds", seed, 2500)
        fast = C.posthoc(None, ds, truth, seed)
        with tempfile.TemporaryDirectory() as tmp:
            ledger, eng = _engine(ds, Path(tmp))
            with ledger:
                specs = search.grid("A", ds.id)
                eng.open_family("A", "wide look", "q", {"kind": "human", "id": "val01"},
                                "adaptive")
                done = [(s, eng.run(s)) for s in specs]
                scored = sorted(((abs(r["result"]["result"]["t"]), j) for j, (s, r) in
                                 enumerate(done) if r["status"] == "completed"
                                 and "t" in r["result"]["result"]), key=lambda x: (-x[0], x[1]))
                slow, dup = {}, {}
                for k in (1, 3, 5):
                    name = f"B{k}"
                    picked = [dict(copy.deepcopy(specs[j]), family=name) for _, j in scored[:k]]
                    eng.open_family(name, "declared after the fact", "q",
                                    search.generator_descriptor(("f0",), (7,)), "fixed", picked)
                    dup[k] = [eng.run(s)["status"] for s in picked].count("duplicate")
                    eng.evaluate_family(name)
                    slow[f"e:posthoc_top{k}_promoted"] = bool(eng.decide(name)["promoted"])
                full = [dict(copy.deepcopy(s), family="FULL") for s in specs]
                eng.open_family("FULL", "honest", "q",
                                search.generator_descriptor(("f0",), (7,)), "fixed", full)
                for s in full:
                    eng.run(s)
                eng.evaluate_family("FULL")
                slow["e:honest_full_family_promoted"] = bool(eng.decide("FULL")["promoted"])
        same = slow == {k: bool(v) for k, v in fast.items()}
        agree += same
        rows.append({"seed": seed, "engine": slow, "same_as_cell": bool(same),
                     "members_answered_as_duplicates": dup})
    return {"worlds": worlds, "engine_decisions_equal_cell_computation": agree,
            "engine_accepts_post_hoc_fixed_family": True,
            "post_hoc_promotions_top1": sum(r["engine"]["e:posthoc_top1_promoted"] for r in rows),
            "duplicates_top5_mean": float(np.mean([r["members_answered_as_duplicates"][5]
                                                   for r in rows]))}


def family_purge_gap():
    """The purge gap Engine.evaluate_family records for per-decision families with a step."""
    ds, _ = W.make("mds", SEED + 1, 2500, innov="gauss", vol="const")
    out = {}
    for step, h in ((1, 90), (5, 90), (14, 90), (7, 28)):
        specs = H.raw_family("forward_min_return", step, (h,))
        with tempfile.TemporaryDirectory() as tmp:
            ledger, eng = _engine(ds, Path(tmp))
            with ledger:
                mine = _for_dataset(specs, ds, "M")
                eng.open_family("M", "min-return family", "q",
                                search.generator_descriptor(("f0",), (h,)), "fixed", mine)
                for s in mine:
                    eng.run(s)
                ev = eng.evaluate_family("M")["sign_flip"]
        out[f"step{step}_h{h}"] = {
            "engine_purge_gap_rows": ev["purge_gap"], "engine_batches": ev["batches"],
            "rows_per_batch": 2500 // ev["batches"],
            "bars_needed_for_disjoint_label_windows": h - 1,
            "label_windows_of_adjacent_batches_share_prices": bool(ev["purge_gap"] < h - 1)}
    return out


def small_facts():
    rng = np.random.default_rng([W.NAMESPACE, 98, 1])
    strong = rng.standard_normal((4, 3)) * 0.01 + 1.0           # every batch mean near +1
    q4 = E.sign_flip_max_t(strong, H.FLIPS, 0)
    q5 = E.sign_flip_max_t(rng.standard_normal((5, 3)) * 0.01 + 1.0, H.FLIPS, 0)
    q13 = E.sign_flip_max_t(rng.standard_normal((13, 2)), H.FLIPS, 0)
    ds, _ = W.make("mds", SEED + 2, 700)
    default = G.trial_statistics(H.rule("trend_z200", 28), ds,
                                 G.compute(H.rule("trend_z200", 28), ds), H.POLICY)
    rank = H.rule("dip_rank365", 28)
    cov = G.trial_statistics(rank, ds, G.compute(rank, ds), H.POLICY)
    return {
        "family_test_with_4_batches": {
            "rows_that_give_4_batches": "fewer than 200 bars in the family matrix",
            "smallest_two_sided_p": float(q4["p_global"]), "patterns": q4["patterns"],
            "can_promote_at_0.10": bool(q4["p_global"] <= 0.10)},
        "family_test_with_5_batches": {"smallest_two_sided_p": float(q5["p_global"]),
                                       "can_reject_at_0.05": bool(q5["p_global"] <= 0.05)},
        "enumeration_threshold": {
            "docstring": "with q <= 12 all 2**q patterns are enumerated",
            "patterns_at_q13_with_4999_flips": q13["patterns"], "enumerated": q13["patterns"] == 2 ** 13},
        "coverage_rule_on_700_rows": {
            "trend_z200_h28_verdict_default_max_fraction": default["verdict"],
            "dip_rank365_h28_coverage": cov["coverage"],
            "dip_rank365_h28_verdict_default_max_fraction": cov["verdict"],
            "note": "a 365-bar window on 700 rows leaves coverage below 0.5, so the engine "
                    "returns insufficient_data unless the spec raises missing.max_fraction, "
                    "sets data.start, or the rule is judged in a reserve check"}}


def run():
    return {"missing_price_bar": missing_price_bar(),
            "posthoc_through_engine": posthoc_through_engine(),
            "family_purge_gap": family_purge_gap(),
            "small_facts": small_facts()}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=1, default=float))
