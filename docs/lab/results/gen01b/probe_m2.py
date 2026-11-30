"""Counterexamples against the GEN-01B checkpoint as contained in 95514f6 (third round, GEN-01C).

Found by the property tests of tests/test_lab_gen01b.py (namespace 122, stream 6) and recorded
here before any of them was fixed. Run on an unchanged checkout of that commit:

    git worktree add --detach <dir> 95514f61bb82d6013dbfe18a4655c6a8d494901f
    PYTHONPATH=<dir> python docs/lab/results/gen01b/probe_m2.py > counterexamples_m2.json

`probes()` is also what lab.gen01a.audit() calls, so counterexamples_revised.json holds the
answers of the present code to exactly these probes. Synthetic values only; nothing is tested
on data and nothing here says anything about a market.
"""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

from lab import gen01a_grammar as G
from lab import gen01a_proposal as P
from lab import gen01a_redundancy as R
from lab import gen01a_taxonomy as T
from lab import gen01b_extensions as X

Z = lambda w: [{"op": "zscore", "w": w}]
GT = lambda f, v=0.0: {"feature": f, "op": ">", "value": v}
LT = lambda f, v=0.0: {"feature": f, "op": "<", "value": v}
STEP = np.array([0, 0, 1, 1, -1, 0, 0, 2, 2, 0, -3, 0, 0, 0, 1, 0.5, 0.2, np.nan, 1e200, -1e200], float)
COLS = {"funding_rate": STEP, "iv_skew": STEP[::-1].copy()}


def H(features, when, direction="+", **extra):
    return {"grammar": G.GRAMMAR, "title": "t", "mechanism": {"statement": "s"},
            "features": [{"name": n, "concept": c, "transforms": t} for n, c, t in features],
            "when": when, "target": {"class": "expected_return", "horizon": 28},
            "expected": {"direction": direction},
            "falsifier": {"statement": "r", "refuted_by": ["opposite_sign"]},
            "provenance": {"origin": "human", "generator": "probe"}, **extra}


N = lambda *a, **k: G.normalize(H(*a, **k))


def differ(a, b):
    return int((~((a == b) | (np.isnan(a) & np.isnan(b)))).sum())


def rows(a, b, cols=COLS):
    with np.errstate(all="ignore"):
        return differ(G.state(a, cols)[0], G.state(b, cols)[0])


def attempt(fn):
    """The value of fn(), or the exception it raised, as text: a probe never stops the others."""
    try:
        return fn()
    except Exception as e:                                                     # noqa: BLE001
        return f"raised {type(e).__name__}: {str(e)[:70]}"


def pair(a, b):
    return {"rows_differ": rows(a, b), "same_structure": G.structure_id(a) == G.structure_id(b),
            "relation": R.relation(a, b), "kept": len(R.reduce([a, b]))}


def concept(name, source, op):
    return {"type": "concept", "id": name, "domain": "price", "kind": "rate", "signed": True,
            "unit": "z", "definition": "A smoothed series.", "rationale": "Probe.",
            "derive": {"from": source, "transforms": [op]}}


def mechanism(uses):
    return {"type": "mechanism", "id": "PRB-1", "theme": "regime_transition", "relations": ["single"],
            "target": "expected_return", "horizons": "micro", "roles": {"x": [[uses, "positive"]]},
            "when": "x", "narrative": None, "claim": "A probe claim.", "channel": "A probe channel.",
            "rivals": [{"statement": "Nothing but the trend."}], "refuted_by": ["opposite_sign"],
            "rationale": "Probe."}


def heavy(i):
    """A valid hypothesis that is long to write down: five features of four transforms each."""
    steps = lambda w: [{"op": "diff", "k": 1 + i % 3}, {"op": "zscore", "w": w},
                       {"op": "clip", "lo": -3.0, "hi": 3.0}, {"op": "rmean", "w": 2 + i // 3}]
    return H([("x", "funding_rate", steps(20)), ("c", "iv_skew", steps(21)), ("k0", "iv_term", steps(22)),
              ("k1", "perp_basis", steps(23)), ("k2", "real_yield", steps(24))], GT("x"),
             given=GT("c"), versus="controls", controls=["k0", "k1", "k2"])


def long_ledger():
    """A hundred valid trials on a synthetic world, then the prompt a model would be given."""
    from lab import gen01a_worlds as W
    from lab import memory as M
    from lab.access import Broker, materialize, zone_manifest
    from lab.canonical import canonical
    from lab.engine import Engine
    from lab.ledger import Ledger
    ds, _ = W.make("null", 49, 2000)
    with tempfile.TemporaryDirectory() as tmp, np.errstate(all="ignore"):
        tmp = Path(tmp)
        materialize(ds, zone_manifest(ds.id, 1500, len(ds.t)), "explore", tmp / "explore")
        with Ledger(tmp / "ledger.jsonl", fsync=False) as ledger:
            eng = Engine(ledger, Broker(tmp / "explore", "explore"))
            eng.measure(ds.id)
            eng.open_family("F", "t", "q", {"kind": "human", "id": "probe"}, "adaptive")
            done = sum(eng.run(G.lower(G.normalize({**heavy(i), "target": {"class": "expected_return", "horizon": 7}}),
                                       W.binding(ds), ds.id, "F")["specs"][0]["spec"])["status"] == "completed"
                       for i in range(100))
            whole = M.context_pack(ledger, P.CONTEXT_TRIALS)
            # Sizes are reported against the bound, not as numbers: the record must not depend
            # on the last digit of a float in a trial outcome.
            return {"trials_completed": done, "trials_in_the_pack_of_mem01": len(whole["trials"]),
                    "over_the_bound": len(canonical(whole)) > P.CONTEXT_BYTES, "bound": P.CONTEXT_BYTES,
                    "check_pack": P.check_pack(whole),
                    "prompt": attempt(lambda: {"given": P.prompt(ledger)["tokens"] > 0,
                                               "fewer_trials_shown": len(P.context(ledger)["trials"]) < done,
                                               "fits": len(canonical(P.context(ledger))) <= P.CONTEXT_BYTES})}


def probes():
    out = {}
    x, sign = [("x", "funding_rate", [])], [("x", "funding_rate", [{"op": "sign"}])]

    # C27. De Morgan on bounds of one feature: one computation, two identities.
    a = N(x, {"not": {"any": [GT("x", 0.5), GT("x", 0.2), GT("x", 0.5)]}})
    b = N(x, {"all": [{"not": GT("x", 0.5)}, {"not": GT("x", 0.2)}, {"not": GT("x", 0.5)}]})
    c, d = N(x, {"all": [LT("x", 2.0), {"not": GT("x", 1.0)}]}), N(x, {"not": GT("x", 1.0)})
    out["C27_negated_bounds_are_not_merged"] = {"de_morgan": pair(a, b), "strict_bound_implied_by_a_closed_one": pair(c, d)}

    # C28. Two clips that do not overlap: the feature is one number, and nothing says so.
    two = lambda lo: [{"op": "clip", "lo": 0.0, "hi": 0.2}, {"op": "clip", "lo": lo, "hi": 0.0}]
    a, b = N([("x", "funding_rate", two(-0.5))], GT("x", -0.2)), N([("x", "funding_rate", two(-1.5))], GT("x", -0.2))
    with np.errstate(all="ignore"):
        values = G.series("funding_rate", two(-0.5), COLS)
        state = G.state(a, COLS)[0]
    out["C28_clips_that_do_not_overlap"] = {
        "issues": G.canonical(a)["issues"], "distinct_values_of_the_feature": len(set(values[np.isfinite(values)].tolist())),
        "rows_where_the_state_is_false": int((state == 0).sum()), "second_spelling": pair(a, b)}

    # C29. Minus zero as a clip bound is another identity.
    clip = lambda lo: [("x", "funding_rate", [{"op": "clip", "lo": lo, "hi": 1.0}])]
    out["C29_minus_zero_in_a_clip"] = pair(N(clip(0.0), GT("x", 0.5)), N(clip(-0.0), GT("x", 0.5)))

    # C30. A sign takes three values: every threshold inside one step selects the same rows.
    low = lambda n: attempt(lambda: (lambda r: [r["status"], r["needs"]])(
        G.lower(n, {"funding_rate": "funding_rate", "close": "close"}, "d", "F")))
    negated = N(sign, {"not": GT("x", 0.5)})
    out["C30_steps_of_a_sign"] = {
        "two_thresholds_in_one_step": pair(N(sign, GT("x", -0.5)), N(sign, GT("x", -0.2))),
        "the_other_step_and_its_negation": pair(N(sign, LT("x", 0.5)), negated),
        "negation_lowered": low(negated),
        "state_and_complement": R.relation(N([("x", "funding_rate", [{"op": "abs"}, {"op": "sign"}])], GT("x", 0.5), "+"),
                                           N([("x", "funding_rate", [{"op": "abs"}, {"op": "sign"}])], LT("x", 0.5), "-"))}

    # C31. States that hold only where a value equals its threshold: unrelated quantities are linked.
    only = lambda name, v: {"all": [{"not": GT(name, v)}, {"not": LT(name, v)}]}
    p, q = N(x, only("x", 1.0)), N([("y", "iv_skew", [])], only("y", 2.0))
    out["C31_states_that_hold_only_on_ties"] = {
        "relation_between_unrelated_quantities": R.relation(p, q), "rows_differ": rows(p, q),
        "rows_where_each_holds": [int((G.state(n, COLS)[0] == 1).sum()) for n in (p, q)],
        "issues_of_the_loose_form": G.canonical(p, None, "ties")["issues"]}

    # C32. A trailing rank takes w values: recorded, not changed (see AUDIT.md).
    rank = lambda v: N([("x", "funding_rate", [{"op": "rank", "w": 5}])], GT("x", v))
    out["C32_steps_of_a_rank"] = pair(rank(0.45), rank(0.5))

    # C33. A list where the name of an input belongs: the review of the pack raises.
    bad = {**concept("probe_inner", "close", {"op": "zscore", "w": 50}),
           "derive": {"from": ["close"], "transforms": [{"op": "zscore", "w": 50}]}}
    reply = json.dumps({"format": P.PROPOSAL, "hypotheses": [], "extensions": [bad]})
    out["C33_malformed_item_raises"] = {
        "review_of_the_pack": attempt(lambda: [r["status"] for r in X.review([bad])["items"]]),
        "review_of_a_model_reply": attempt(lambda: [r["status"] for r in P.review(reply, P._ENVELOPE)["extensions"]])}

    # C34. A valid hypothesis whose target is a derived concept: its status is asked for.
    doc = {**H([("x", "funding_rate", Z(90))], GT("x", 1.0), "-"),
           "target": {"class": "expected_return", "horizon": 7, "concept": "realized_vol"}}
    out["C34_status_of_a_derived_target"] = {
        "valid": G.validate(doc)[1] == [], "status": attempt(lambda: X.status(doc)["status"]),
        "missing_data": attempt(lambda: X.status(doc)["reasons"]["missing_data"])}

    # C35. A hundred valid trials are longer than the byte bound of a context pack.
    out["C35_long_ledger_gives_no_prompt"] = attempt(long_ledger)

    # C36. An object nested too deep to encode, offered as a pack.
    deep = []
    for _ in range(100_000):
        deep = [deep]
    forged = {"format": "btc-lab/context-pack/1", "trials": [], "families": [], "looks": deep, "sha256": "0" * 64}
    out["C36_deep_object_offered_as_a_pack"] = attempt(
        lambda: {"refused_with_problems_listed": "nesting too deep" in P.check_pack(forged)})

    # C37. A declared operator whose parameter `w` may be zero.
    op = {"type": "operator", "id": "rmin", "params": {"w": [0, 10]}, "causal": True,
          "definition": "The smallest of the last w values.", "rationale": "Probe."}
    state = {"type": "state", "id": "probe_low", "kinds": ["rate"], "chain": [["rmin", {"w": 0}]], "op": "<",
             "value": 0.0, "meaning": "low", "rationale": "Probe."}

    def under_review():
        rep = X.review([op])
        vocab = X.extend(T.vocabulary(), [rep["items"][0]["item"]], True)
        n, errors = G.validate(H([("x", "funding_rate", [{"op": "rmin", "w": 0}])], GT("x")), vocab)
        return {"valid": errors == [], "canonical": attempt(lambda: G.canonical(n, vocab)["issues"])}
    out["C37_operator_parameter_zero"] = {
        "hypothesis_that_names_it": attempt(under_review),
        "review_of_a_state_that_uses_it": attempt(lambda: [r["status"] for r in X.review([op, state])["items"]])}

    # C38. A concept named like a transform in use is kept, and the definition it rests on is dropped.
    pack = [concept("probe_inner", "close", {"op": "zscore", "w": 50}),
            concept("probe_outer", "probe_inner", {"op": "rmean", "w": 7}), mechanism("probe_outer"),
            concept("probe_side", "close", {"op": "zscore", "w": 60}),
            concept("rmean", "probe_side", {"op": "rstd", "w": 9})]

    def dangling():
        rep = X.review(pack)
        vocab = rep["vocab"]
        n, errors = G.validate(H([("x", "rmean", [])], GT("x")), vocab)
        return {"statuses": {r["id"]: r["status"] for r in rep["items"]},
                "concepts_of_the_proposed_version": sorted(set(vocab) - set(T.vocabulary())),
                "hypothesis_on_the_kept_concept": "valid" if not errors else errors[:1],
                "its_pending_vocabulary": attempt(lambda: G.pending(n, vocab)) if not errors else None}
    out["C38_orphan_check_mixes_names"] = attempt(dangling)
    return out


if __name__ == "__main__":
    json.dump(probes(), sys.stdout, indent=1, default=str)
