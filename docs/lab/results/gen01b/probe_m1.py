"""Counterexamples against the first GEN-01B revision as committed at 3088dc9 (second round).

Run on an unchanged export of that commit:

    git archive 3088dc9 | tar -x -C <dir>
    PYTHONPATH=<dir> python docs/lab/results/gen01b/probe_m1.py > counterexamples_m1.json

The answers of the present code to the same probes are in counterexamples_revised.json.
"""
import json
import sys

import numpy as np

from lab import gen01a_grammar as G
from lab import gen01a_redundancy as R
from lab import gen01b_extensions as X

Z = lambda w: [{"op": "zscore", "w": w}]
GT = lambda f, v=0.0: {"feature": f, "op": ">", "value": v}
LT = lambda f, v=0.0: {"feature": f, "op": "<", "value": v}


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


def chain_pack():
    """Two definitions, the second on the first, and the mechanism that uses them."""
    concept = lambda name, source, op: {
        "type": "concept", "id": name, "domain": "price", "kind": "rate", "signed": True,
        "unit": "z", "definition": "A smoothed series.", "rationale": "Probe.",
        "derive": {"from": source, "transforms": [op]}}
    mechanism = {
        "type": "mechanism", "id": "PRB-1", "theme": "regime_transition", "relations": ["single"],
        "target": "expected_return", "horizons": "micro", "roles": {"x": [["probe_outer", "positive"]]},
        "when": "x", "narrative": None, "claim": "A probe claim.", "channel": "A probe channel.",
        "rivals": [{"statement": "Nothing but the trend."}], "refuted_by": ["opposite_sign"],
        "rationale": "Probe."}
    return [concept("probe_inner", "close", {"op": "zscore", "w": 50}),
            concept("probe_outer", "probe_inner", {"op": "rmean", "w": 7}), mechanism]


out = {}
zx = [("x", "funding_rate", Z(90))]
under = lambda ref: G.normalize({**H(zx, GT("x", 1.0), "-"), "mechanism": {"ref": ref, "statement": "s"}})
a, b = under("OVH-1"), under("TRD-1")
out["C22_mechanism_shares_claim_id"] = {
    "same_claim_id": G.claim_id(a) == G.claim_id(b), "relation": R.relation(a, b),
    "kept": len(R.reduce([a, b]))}

big = {"funding_rate": np.array([1e200, 2.0, 0.0, -3.0, np.nan])}
a = N([("x", "funding_rate", [{"op": "sq"}, {"op": "sign"}])], GT("x"))
b = N([("x", "funding_rate", [{"op": "sq"}])], GT("x"))
with np.errstate(over="ignore"):
    out["C23_sign_of_an_infinite_value"] = {
        "same_structure": G.structure_id(a) == G.structure_id(b), "relation": R.relation(a, b),
        "canonical_rows_differ_from_written": differ(G.state(a, big)[0], G.state(a, big, canon="exact")[0])}

step = {"funding_rate": np.array([0, 0, 1, 1, -1, 0, 0, 2, 2, 0, -3, 0, 0, 0, 1, 0], float)}
x = [("x", "funding_rate", [])]
never = N(x, {"all": [GT("x", 1.0), {"not": GT("x", 1.0)}]})
always = N(x, {"any": [GT("x", 1.0), {"not": GT("x", 1.0)}]})
equal = N(x, {"all": [{"not": LT("x", 1.0)}, {"not": GT("x", 1.0)}]})
out["C24_boolean_forms_at_a_threshold"] = {
    "never_true_issues": G.canonical(never)["issues"],
    "rows_where_never_true_holds": int((G.state(never, step)[0] == 1).sum()),
    "always_true_issues": G.canonical(always)["issues"],
    "rows_where_always_true_is_false": int((G.state(always, step)[0] == 0).sum()),
    "equal_to_threshold_issues": G.canonical(equal)["issues"],
    "rows_equal_to_threshold": int((G.state(equal, step)[0] == 1).sum())}

pack = chain_pack()
status = lambda items: {r["id"]: r["status"] for r in X.review(items)["items"]}
out["C25_extension_pack_order"] = {"as_written": status(pack), "reversed": status(pack[::-1]),
                                   "inner_two_swapped": status([pack[1], pack[0], pack[2]])}

neg = [{"op": "neg"}]
a = N([("p", "funding_rate", neg), ("q", "funding_rate", neg + [{"op": "lag", "k": 7}])],
      {"feature": "p", "op": ">", "than": "q"})
b = N([("p", "funding_rate", []), ("q", "funding_rate", [{"op": "lag", "k": 7}])],
      {"feature": "p", "op": "<", "than": "q"})
cols = {"funding_rate": np.array([0.3, -1.0, 2.0, 2.0, 0.0, np.nan, 1.0, 4.0, -2.0, 0.3, 0.3, 5.0,
                                  -1.0, 2.0, 2.5, 0.0, 1.0, 1.0, 4.0, -2.0])}
out["C26_one_computation_two_identities"] = {
    "rows_differ": differ(G.state(a, cols)[0], G.state(b, cols)[0]),
    "same_structure": G.structure_id(a) == G.structure_id(b), "relation": R.relation(a, b)}
json.dump(out, sys.stdout, indent=1, default=str)
