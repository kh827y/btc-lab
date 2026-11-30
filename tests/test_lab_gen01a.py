"""GEN-01A: taxonomy, hypothesis grammar, research-space generators, redundancy, proposal format
and semantic synthetic worlds (needs lab dependencies).

Eight of these tests were changed by GEN-01B, each where it is marked: the expectation they
held was a counterexample (docs/lab/handoffs/GEN-01B.md). The other 36 are as committed
at c890ca3. The property tests that GEN-01B planned are tests/test_lab_gen01b.py (GEN-01C);
every counterexample, its fix and its test are listed in docs/lab/results/gen01b/AUDIT.md.

These tests establish that the code computes what it claims on declarations and on synthetic
columns. Nothing here measures an error rate, a power or a discovery rate, and nothing here
says anything about any market.
"""
import importlib.util
import json
import unittest
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import engine
    from lab import features as F
    from lab import gen01a as A
    from lab import gen01a_generators as S
    from lab import gen01a_grammar as G
    from lab import gen01a_proposal as P
    from lab import gen01a_redundancy as R
    from lab import gen01a_taxonomy as T
    from lab import gen01a_worlds as W
    from lab.spec import compute_id, normalize

SKIP = "lab statistics need: pip install -r requirements-lab.txt"
ORIGINAL = Path(__file__).resolve().parents[1] / "docs" / "lab" / "results" / "gen01a"
RESULTS = ORIGINAL.with_name("gen01b")          # GEN-01B: the revised artifacts
Z = lambda w: [{"op": "zscore", "w": w}]
GT = lambda f, v=0.0: {"feature": f, "op": ">", "value": v}
LT = lambda f, v=0.0: {"feature": f, "op": "<", "value": v}


def H(features, when, direction="+", cls="expected_return", horizon=28, **extra):
    """A minimal valid hypothesis around the part a test is about."""
    return {"grammar": G.GRAMMAR, "title": "test", "mechanism": {"statement": "A statement."},
            "features": [{"name": n, "concept": c, "transforms": t} for n, c, t in features],
            "when": when, "target": {"class": cls, "horizon": horizon},
            "expected": {"direction": direction},
            "falsifier": {"statement": "Refuted.", "refuted_by": ["opposite_sign"]},
            "provenance": {"origin": "human", "generator": "test"}, **extra}


def N(*args, **kw):
    return G.normalize(H(*args, **kw))


def columns(n=900, seed=1):
    g = W.rng("latent", 50 + seed)                  # a fixture seed of namespace 122
    x, y = g.standard_normal(n), g.standard_normal(n)
    return {"funding_rate": x, "iv_skew": y, "close": 100.0 * np.exp(np.cumsum(0.02 * y))}


def raw_state(n, cols):
    """The state of a hypothesis exactly as written: no rewriting, straight from lab.features."""
    feats = {f["name"]: F.chain(cols[f["concept"]], f["transforms"]) for f in n["features"]}

    def flag(x, op, v):
        return np.where(np.isnan(x), np.nan, (x > v if op == ">" else x < v).astype(float))

    def ev(e):
        if "product" in e:
            return flag(feats[e["product"][0]] * feats[e["product"][1]], e["op"], e["value"])
        if "than" in e:
            return flag(feats[e["feature"]] - feats[e["than"]], e["op"], 0.0)
        if "feature" in e:
            return flag(feats[e["feature"]], e["op"], e["value"])
        if "not" in e:
            return 1.0 - ev(e["not"])
        parts = [ev(x) for x in e.get("all") or e["any"]]
        return np.prod(parts, axis=0) if "all" in e else 1.0 - np.prod([1 - p for p in parts], axis=0)
    return ev(n["when"])


def core_space():
    return A.spaces()["core"]


@unittest.skipUnless(HAVE, SKIP)
class TaxonomyTest(unittest.TestCase):
    def test_tables_are_consistent_and_cover_the_assignment(self):
        self.assertEqual(T.check(), [])
        domains = {"price", "volume", "spot_flow", "cvd", "derivatives", "open_interest", "funding",
                   "liquidations", "options", "orderbook", "onchain_valuation", "holders", "etf",
                   "macro", "liquidity", "events"}
        self.assertEqual(set(T.DOMAINS), domains)
        self.assertEqual({m["theme"] for m in T.MECHANISMS}, set(T.THEMES))
        self.assertEqual({r for m in T.MECHANISMS for r in m["relations"]}, set(T.RELATIONS))
        self.assertEqual({m["target"] for m in T.MECHANISMS}, set(T.TARGETS))
        for m in T.MECHANISMS:                       # falsifiable, with a competing explanation
            self.assertTrue(m["claim"] and m["channel"] and m["rivals"] and m["refuted_by"], m["id"])

    def test_export_is_plain_json_with_a_stable_hash(self):
        doc = T.export()
        self.assertEqual(json.loads(json.dumps(doc)), doc)
        self.assertEqual(doc["sha256"], T.export()["sha256"])
        self.assertEqual(len(doc["concepts"]), 30)
        self.assertEqual(len(doc["mechanisms"]), 35)

    def test_states_are_typed(self):
        self.assertEqual(T.state_atom("funding_rate", "high"), (Z(90), ">", 1.0))
        self.assertEqual(T.state_atom("close", "!above_ma", {"w": 1}), (Z(50), "<", 0.0))
        with self.assertRaises(ValueError):
            T.state_atom("funding_rate", "above_ma")          # a rate has no moving-average trend
        with self.assertRaises(ValueError):
            T.state_atom("spot_volume", "net_pos")            # an unsigned flow has no net sign

    def test_a_narrative_is_recorded_and_never_becomes_an_expectation(self):
        self.assertEqual(T.associations()[("funding_rate", "expected_return")], -1)
        self.assertEqual(T.associations()[("mvrv", "expected_return")], -1)
        members = S.members(A.spaces()["ladder"])
        self.assertEqual({n["expected"]["direction"] for n in members}, {"any"})
        self.assertTrue(all(n["rivals"] and n["falsifier"]["refuted_by"] for n in members))


@unittest.skipUnless(HAVE, SKIP)
class GrammarTest(unittest.TestCase):
    def test_every_generated_hypothesis_validates_and_normalisation_is_idempotent(self):
        for n in S.members(A.spaces()["wide"]):
            again, errors = G.validate(n)
            self.assertEqual(errors, [])
            self.assertEqual(again, n)
            self.assertEqual(G.canonical(n)["issues"], [])

    def test_invalid_documents_are_listed_not_executed(self):
        base = H([("x", "funding_rate", Z(90))], GT("x", 1.0))
        cases = {
            "unknown field": {**base, "code": "import os"},
            "unknown concept": H([("x", "/etc/passwd", [])], GT("x")),
            "lookahead": H([("x", "funding_rate", [{"op": "lag", "k": -1}])], GT("x")),
            "unknown": H([("x", "funding_rate", [{"op": "lead", "k": 1}])], GT("x")),
            "never used": H([("x", "funding_rate", []), ("y", "mvrv", [])], GT("x")),
            "must equal the domains": {**base, "data": {"domains": ["options"]}},
            "controls are given exactly": {**base, "versus": "controls"},
            "needs `given`": {**base, "versus": "outside"},
            "finite number": H([("x", "funding_rate", [])], GT("x", float("inf"))),
            "llm origin requires": {**base, "provenance": {"origin": "llm", "generator": "g"}},
            "nested at most": H([("x", "funding_rate", [])], {"not": {"not": {"not": {"not": GT("x")}}}}),
        }
        for message, doc in cases.items():
            n, errors = G.validate(doc)
            self.assertTrue(any(message in e for e in errors), (message, errors))
            with self.assertRaises(G.GrammarError):
                G.normalize(doc)
        for junk in (None, [], "x", 3, {"grammar": G.GRAMMAR, "features": "x", "when": []}):
            self.assertTrue(G.validate(junk)[1])              # reported, never raised

    def test_no_value_of_any_type_in_any_field_makes_validation_raise(self):
        junk = (None, [], {}, "x", 3, 1.5, True, [[]], {"a": []}, [{"op": []}], float("nan"))

        def paths(obj, at=()):
            yield at
            for k, v in obj.items() if isinstance(obj, dict) else enumerate(obj) \
                    if isinstance(obj, list) else ():
                yield from paths(v, at + (k,))

        def swapped(obj, at, value):
            if not at:
                return value
            out = dict(obj) if isinstance(obj, dict) else list(obj)
            out[at[0]] = swapped(obj[at[0]], at[1:], value)
            return out
        docs = [{**P._dip(), "grammar": G.GRAMMAR, "provenance": {"origin": "human", "generator": "t"}},
                {**P._etf(), "grammar": G.GRAMMAR, "provenance": {"origin": "human", "generator": "t"}}]
        tried = 0
        for doc in docs:
            self.assertEqual(G.validate(doc)[1], [])
            for at in paths(doc):
                for value in junk:
                    n, errors = G.validate(swapped(doc, at, value))     # must not raise
                    if not errors:                                      # still valid: usable
                        G.canonical(n), G.complexity(n), G.components(n)
                    tried += 1
        self.assertGreater(tried, 1000)
        text = json.dumps({"format": P.PROPOSAL, "hypotheses": [P._dip()]})
        for at in paths(json.loads(text)):
            for value in junk[:-1]:
                rep = P.review(json.dumps(swapped(json.loads(text), at, value)), P._ENVELOPE)
                self.assertIn("summary", rep)

    def test_equivalent_spellings_share_one_identity(self):
        base = N([("x", "funding_rate", Z(90))], GT("x", 1.0), "-")
        same = {
            "renamed": N([("funding", "funding_rate", Z(90))], GT("funding", 1.0), "-"),
            "neg folded": N([("x", "funding_rate", [{"op": "neg"}] + Z(90))], LT("x", -1.0), "-"),
            "double neg": N([("x", "funding_rate", [{"op": "neg"}, {"op": "neg"}] + Z(90))],
                            GT("x", 1.0), "-"),
            "lag 0": N([("x", "funding_rate", [{"op": "lag", "k": 0}] + Z(90))], GT("x", 1.0), "-"),
        }
        for name, n in same.items():
            self.assertEqual(G.claim_id(n), G.claim_id(base), name)
            self.assertNotEqual(G.hypothesis_id(n), G.hypothesis_id(base), name)
        # GEN-01B (C1-C5): what holds only without ties, or only for a symmetric estimand, is a
        # relation between two hypotheses and no longer one identity.
        for mode, n in (("ties", N([("x", "funding_rate", Z(90))], {"not": LT("x", 1.0)}, "-")),
                        ("mirror", N([("x", "funding_rate", Z(90))], LT("x", 1.0), "+"))):
            self.assertNotEqual(G.claim_id(n), G.claim_id(base), mode)
            self.assertEqual(G.claim_id(n, mode=mode), G.claim_id(base, mode=mode), mode)
        ma = N([("p", "close", Z(200))], GT("p"))
        rel = N([("p", "close", []), ("m", "close", [{"op": "rmean", "w": 200}])],
                {"feature": "p", "op": ">", "than": "m"})
        flipped = N([("p", "close", []), ("m", "close", [{"op": "rmean", "w": 200}])],
                    {"feature": "m", "op": "<", "than": "p"})
        self.assertEqual(G.claim_id(flipped), G.claim_id(rel))
        self.assertNotEqual(G.claim_id(rel), G.claim_id(ma))
        self.assertEqual(G.claim_id(rel, mode="ties"), G.claim_id(ma, mode="ties"))
        up = N([("p", "close", [{"op": "logret", "k": 28}])], GT("p"))
        diff = N([("p", "close", [{"op": "diff", "k": 28}])], GT("p"))
        lagged = N([("p", "close", []), ("q", "close", [{"op": "lag", "k": 28}])],
                   {"feature": "p", "op": ">", "than": "q"})
        self.assertEqual(G.claim_id(lagged), G.claim_id(diff))          # exact: one subtraction
        self.assertNotEqual(G.claim_id(diff), G.claim_id(up))
        self.assertEqual(G.claim_id(diff, mode="ties"), G.claim_id(up, mode="ties"))
        a = N([("a", "funding_rate", Z(90)), ("b", "iv_skew", Z(90))], {"all": [GT("a", 1.0), GT("b")]})
        b = N([("u", "iv_skew", Z(90)), ("v", "funding_rate", Z(90))],
              {"all": [GT("u"), {"all": [GT("v", 1.0), GT("v", 0.5)]}]})
        self.assertEqual(G.structure_id(a), G.structure_id(b))
        self.assertIn("a bound implied by another bound on the same feature was dropped",
                      G.canonical(b)["notes"])
    def test_different_claims_keep_different_identities(self):
        base = N([("x", "funding_rate", Z(90))], GT("x", 1.0), "-")
        for other in (N([("x", "funding_rate", Z(365))], GT("x", 1.0), "-"),
                      N([("x", "funding_rate", Z(90))], GT("x", 1.5), "-"),
                      N([("x", "funding_rate", Z(90))], GT("x", 1.0), "-", horizon=7),
                      N([("x", "perp_basis", Z(90))], GT("x", 1.0), "-")):
            self.assertNotEqual(G.structure_id(other), G.structure_id(base))
        opposite = N([("x", "funding_rate", Z(90))], GT("x", 1.0), "+")
        self.assertEqual(G.structure_id(opposite), G.structure_id(base))
        self.assertNotEqual(G.claim_id(opposite), G.claim_id(base))
        # A rank has ties, so its complement is not folded into the other side.
        low = N([("x", "funding_rate", [{"op": "rank", "w": 90}])], LT("x", 0.1), "-")
        self.assertEqual(G.canonical(low)["core"]["when"]["op"], "<")

    def test_canonical_rewriting_keeps_the_state_on_data(self):
        cols = columns()
        lag = lambda k: [{"op": "lag", "k": k}]
        docs = [
            N([("x", "funding_rate", lag(3) + Z(30) + lag(4))], GT("x", 0.5)),
            N([("x", "funding_rate", [{"op": "neg"}] + Z(30))], LT("x", -0.5)),
            N([("x", "funding_rate", [{"op": "neg"}, {"op": "diff", "k": 5}, {"op": "rmean", "w": 4}])],
              GT("x", 0.1)),
            N([("x", "funding_rate", [{"op": "neg"}, {"op": "clip", "lo": -1.0, "hi": 0.5}])], GT("x", 0.2)),
            N([("x", "funding_rate", [{"op": "neg"}, {"op": "abs"}, {"op": "abs"}])], GT("x", 0.7)),
            N([("x", "funding_rate", [{"op": "sq"}])], GT("x", 0.49)),
            N([("x", "funding_rate", [{"op": "sign"}])], GT("x", 0.5)),
            N([("x", "funding_rate", [{"op": "sign"}, {"op": "sign"}])], LT("x", -0.5)),
            N([("x", "funding_rate", [{"op": "clip", "lo": -1.0, "hi": 1.0},
                                      {"op": "clip", "lo": -0.5, "hi": 2.0}])], GT("x", 0.3)),
            N([("p", "close", []), ("m", "close", [{"op": "rmean", "w": 50}])],
              {"feature": "p", "op": ">", "than": "m"}),
            N([("p", "close", lag(2)), ("m", "close", [{"op": "rmean", "w": 50}] + lag(2))],
              {"feature": "m", "op": ">", "than": "p"}),
            N([("p", "close", []), ("q", "close", lag(10))], {"feature": "p", "op": "<", "than": "q"}),
            N([("p", "close", [{"op": "diff", "k": 7}])], GT("p")),
            N([("x", "funding_rate", Z(30))], {"not": GT("x", 0.4)}),
            N([("x", "funding_rate", Z(30))], LT("x", -0.4)),
            N([("a", "funding_rate", [{"op": "neg"}] + Z(30)), ("b", "iv_skew", Z(30))],
              {"product": ["a", "b"], "op": ">", "value": 0.2}),
            N([("a", "funding_rate", Z(30)), ("b", "iv_skew", Z(30))],
              {"all": [GT("a", 0.2), GT("a", -0.3), {"not": LT("b", 0.0)}]}),
            N([("a", "funding_rate", Z(30)), ("b", "iv_skew", Z(30))],
              {"any": [LT("a", -1.0), {"all": [GT("b", 0.5), GT("a", 0.0)]}]}),
        ]
        for i, n in enumerate(docs):
            c = G.canonical(n)
            self.assertEqual(c["issues"], [], i)
            mine = W.evaluate(c["core"]["when"], c["core"]["features"], cols)
            want = raw_state(n, cols)
            if c["direction"] != n["expected"]["direction"]:      # the complement was taken
                want = 1.0 - want
            both = np.isfinite(mine) & np.isfinite(want)
            self.assertGreater(both.sum(), 500, i)
            self.assertTrue(np.array_equal(np.isfinite(mine), np.isfinite(want)), i)
            self.assertTrue(np.array_equal(mine[both], want[both]), i)
            self.assertTrue(0.02 < mine[both].mean() < 0.98, i)   # a state, not a constant

    def test_impossible_and_empty_states_are_issues(self):
        x = [("x", "funding_rate", Z(90))]
        cases = {
            "unsatisfiable: the state in `when` is never true": N(x, {"all": [GT("x", 1.0), LT("x", 0.0)]}),
            "unsatisfiable: the state cannot occur inside the regime": N(x, GT("x", 0.5), given=LT("x")),
            "vacuous: the regime already implies the state": N(x, GT("x", 0.5), given=GT("x", 1.0)),
            "vacuous: the state in `when` is always true": N(
                [("x", "funding_rate", [{"op": "abs"}])], GT("x", -1.0)),
        }
        cases["unsatisfiable: the state in `when` is never true "] = N(
            [("x", "funding_rate", [{"op": "rank", "w": 90}])], GT("x", 1.0))
        for issue, n in cases.items():
            self.assertIn(issue.strip(), G.canonical(n)["issues"])
            with self.assertRaises(G.GrammarError):
                G.lower(n, {"funding_rate": "f", "close": "close"}, "d", "fam")
        both = N([("p", "close", Z(50)), ("q", "close", Z(50))], {"product": ["p", "q"], "op": ">",
                                                                    "value": 0.0})
        self.assertIn("degenerate: a product of a feature with itself is its square",
                      G.canonical(both)["issues"])

    def test_unnecessary_transformations_are_named(self):
        chain = [{"op": "lag", "k": 3}, {"op": "neg"}, {"op": "neg"}, {"op": "abs"}, {"op": "abs"},
                 {"op": "lag", "k": 4}]
        simple, notes = G.simplify_chain(chain)
        self.assertEqual(simple, [{"op": "abs"}, {"op": "lag", "k": 7}])
        self.assertEqual(sorted(notes), ["abs applied twice is abs", "neg applied twice cancels",
                                         "two lags are one lag"])
        self.assertEqual(G.simplify_chain(Z(90) + [{"op": "lag", "k": 5}]),
                         (Z(90) + [{"op": "lag", "k": 5}], []))          # nothing to remove

    def test_complexity_relations_and_keys(self):
        by = {n["mechanism"]["ref"]: n for n in reversed(S.members(core_space()))}
        self.assertEqual(G.relations(by["TRD-1"]), ["single"])
        self.assertIn("divergence", G.relations(by["TRD-3"]))
        self.assertIn("lead_lag", G.relations(by["REG-5"]))
        self.assertIn("behaviour_change", G.relations(by["REG-3"]))
        self.assertEqual(G.relations(by["DIP-1"]), ["conditional", "regime_dependent"])
        for mid, n in by.items():                    # the structure shows what the taxonomy says
            declared = set(T.BY_ID[mid]["relations"])
            self.assertTrue(declared & set(G.relations(n)) or declared == {"single"}, mid)
            self.assertEqual(G.complexity(n)["over"], [], mid)
        self.assertEqual(G.complexity(by["DDN-4"])["level"], 3)
        wide = N([(k, c, Z(90)) for k, c in zip("abcd", ("funding_rate", "iv_skew", "mvrv", "sopr"))],
                 {"all": [GT(k, 1.0) for k in "abcd"]})
        self.assertEqual(G.complexity(wide)["over"], ["atoms", "parameters", "quantities"])
        cvd = N([("x", "cvd", [{"op": "diff", "k": 28}])], GT("x"))
        flow = N([("x", "taker_net_flow", [{"op": "rmean", "w": 28}])], GT("x"))
        self.assertEqual(G.bet_id(cvd), G.bet_id(flow))              # one quantity, two views
        self.assertNotEqual(G.structure_id(cvd), G.structure_id(flow))
        self.assertEqual(G.association(N([("x", "funding_rate", Z(90))], LT("x", -1.0), "+")),
                         ("funding_rate", -1))
        self.assertIsNone(G.association(by["TRD-1"]))                 # two-sided: no orientation

    def test_decomposition_is_a_lattice_of_valid_simpler_hypotheses(self):
        deep = next(n for n in S.members(core_space()) if n["mechanism"]["ref"] == "DDN-4")
        roles = [c["role"] for c in G.components(deep)]
        self.assertEqual(roles, ["without:0", "without:1", "without:2"])
        levels = [G.complexity(a)["level"] for a in G.ancestors(deep)]
        self.assertEqual(sorted(levels), [1, 1, 1, 2, 2, 2])
        dip = next(n for n in S.members(core_space()) if n["mechanism"]["ref"] == "DIP-1")
        self.assertEqual([c["role"] for c in G.components(dip)], ["inside", "outside", "regime"])
        ovh = next(n for n in S.members(core_space()) if n["mechanism"]["ref"] == "OVH-1")
        rival = [c for c in G.components(ovh) if c["role"].startswith("rival")]
        self.assertEqual(len(rival), 1)                   # the rival explanation as a computation
        self.assertEqual(rival[0]["hypothesis"]["versus"], "controls")
        self.assertEqual(G.ancestors(ovh), [])
        for n in S.members(core_space()):
            for c in G.components(n):
                self.assertEqual(G.validate(c["hypothesis"])[1], [])
                self.assertEqual(c["hypothesis"]["provenance"]["parents"], [G.hypothesis_id(n)])
                if not c["role"].startswith("rival"):
                    self.assertLess(G.complexity(c["hypothesis"])["level"], G.complexity(n)["level"])

    def test_lowering_gives_valid_contract_specs_or_names_what_is_missing(self):
        ds, _ = W.make("null", 0, 600)
        with_dd, without_dd = W.binding(ds), A.v1_binding()
        seen = {}
        for n in S.members(A.spaces()["wide"]):
            low = G.lower(n, without_dd, "panel", "FAM")
            seen[low["status"]] = seen.get(low["status"], 0) + 1
            self.assertEqual(low["status"] == "needs_core02", not low["specs"])
            for s in low["specs"]:
                self.assertEqual(normalize(s["spec"]), s["spec"])
                ext = s["spec"]["extensions"][G.TASK]
                self.assertEqual(ext["hypothesis"], G.hypothesis_id(n))
                self.assertEqual(ext["structure"], G.structure_id(n))
                self.assertEqual(s["spec"]["provenance"]["origin"], "programmatic")
                self.assertGreaterEqual(s["spec"]["target"]["execution_lag"], 1)
        self.assertEqual(set(seen), {"v1", "partial", "needs_core02"})
        dd = next(n for n in S.members(core_space()) if n["mechanism"]["ref"] == "DDN-1")
        self.assertEqual(G.lower(dd, without_dd, "panel", "FAM")["needs"], ["transform:drawdown"])
        self.assertEqual(G.lower(dd, with_dd, "panel", "FAM")["status"], "v1")
        with self.assertRaises(G.LowerError):
            G.lower(dd, {"funding_rate": "f"}, "panel", "FAM")
        vol = next(n for n in S.members(core_space()) if n["mechanism"]["ref"] == "REG-1")
        self.assertEqual(G.lower(vol, without_dd, "panel", "FAM")["needs"], ["target:forward_realized_vol"])
        dip = next(n for n in S.members(core_space()) if n["mechanism"]["ref"] == "DIP-1")
        low = G.lower(dip, without_dd, "panel", "FAM")
        self.assertEqual((low["status"], low["needs"]),
                         ("partial", ["complement_condition", "contrast_inference"]))   # GEN-01B
        inside, outside = (s["spec"]["condition"] for s in low["specs"])
        self.assertEqual((inside["op"], outside["op"], inside["value"]), (">", "<", outside["value"]))
        ent = next(n for n in S.members(core_space()) if n["mechanism"]["ref"] == "ENT-1")
        spec = G.lower(ent, without_dd, "panel", "FAM")["specs"][0]["spec"]
        self.assertEqual(spec["extensions"]["DEC-01"]["policy"], {"on": "now", "off": "wait"})
        self.assertEqual(spec["target"]["horizon"], spec["extensions"]["DEC-01"]["decision"]["deadline"])

    def test_equivalent_spellings_lower_to_one_computation(self):
        b = {"funding_rate": "f", "close": "close"}
        ids = [compute_id(G.lower(n, b, "panel", "FAM")["specs"][0]["spec"]) for n in (
            N([("x", "funding_rate", Z(90))], GT("x", 1.0), "-"),
            N([("y", "funding_rate", [{"op": "neg"}] + Z(90))], LT("y", -1.0), "-"),
            N([("x", "funding_rate", Z(90))], LT("x", 1.0), "+"))]
        self.assertEqual(ids[0], ids[1])
        self.assertNotEqual(ids[0], ids[2])      # GEN-01B (C1, C7): the other side is another position
    def test_eligibility_is_decided_from_a_catalog_and_assumes_nothing(self):
        n = N([("x", "funding_rate", Z(90))], GT("x", 1.0), data={"min_grade": "verified"})
        need = G.requirements(n)
        self.assertEqual((need["concepts"], need["lookback_bars"], need["min_history_bars"]),
                         (["close", "funding_rate"], 89, 89 + 28 + 1))
        good = {"history_bars": 2000, "grade": "verified", "uses": ["explore"]}
        self.assertEqual(G.eligible(n, {"close": good, "funding_rate": good}), [])
        self.assertEqual(G.eligible(n, {"close": good}), ["funding_rate: not available"])
        weak = {"history_bars": 60, "grade": "assumed", "uses": ["measure"], "staleness_bars": 0}
        self.assertEqual(len(G.eligible(n, {"close": good, "funding_rate": weak})), 3)
        held = N([("x", "funding_rate", Z(90))], GT("x", 1.0), data={"zone": "reserve"})
        self.assertEqual(G.eligible(held, {"close": good, "funding_rate": good}),
                         ["close: not permitted for use 'evaluate'",
                          "funding_rate: not permitted for use 'evaluate'"])     # a registry use
        vol = N([("x", "realized_vol", Z(90))], GT("x", 1.0))
        self.assertEqual(G.requirements(vol)["concepts"], ["close"])        # derived from price


@unittest.skipUnless(HAVE, SKIP)
class GeneratorTest(unittest.TestCase):
    def test_spaces_are_deterministic_enumerable_and_counted_without_building(self):
        for name, space in A.spaces().items():
            u = S.declare(space)
            self.assertEqual(S.declare(u), u, name)
            emitted = sum(1 for _ in S._raw(u))
            self.assertEqual(S.size(space), emitted, name)
            S._MEMO.clear()
            first = S.members(space)
            S._MEMO.clear()
            self.assertEqual(S.members(space), first, name)
            ids = [G.structure_id(n) for n in first]
            self.assertEqual(len(set(ids)), len(ids), name)
            self.assertLessEqual(len(ids), emitted if not u["closed"] else 10 ** 6, name)

    def test_representative_sizes(self):
        got = {k: (S.size(s), len(S.members(s))) for k, s in A.spaces().items()}
        self.assertEqual(got["core"], (62, 62))
        self.assertEqual(got["ladder"], (445, 445))
        self.assertEqual(got["conditional_ladder"], (1247, 1247))
        self.assertEqual(got["wide"][0], 2511)
        naive = S.naive_product()
        self.assertEqual(naive["single"], 2_341_500)
        self.assertGreater(naive["conditional"], 10 ** 12)
        self.assertLess(got["wide"][1] * 10 ** 8, naive["conditional"])   # eight orders smaller

    def test_every_owner_theme_has_members_contract_v1_can_state(self):
        binding = A.v1_binding()
        themes = {}
        for n in S.members(A.spaces()["ladder"]):
            theme = T.BY_ID[n["mechanism"]["ref"]]["theme"]
            themes.setdefault(theme, set()).add(G.lower(n, binding, "panel", "FAM")["status"])
        self.assertEqual(set(themes), set(T.THEMES))
        for theme, statuses in themes.items():
            self.assertTrue(statuses & {"v1", "partial"}, theme)

    def test_a_closed_space_contains_the_parts_of_every_member(self):
        ms = S.members(A.spaces()["wide"])
        ids = {G.structure_id(n) for n in ms}
        for n in ms:
            for c in G.components(n):
                if not c["role"].startswith("rival"):
                    self.assertIn(G.structure_id(c["hypothesis"]), ids, n["title"])
        open_ids = {G.structure_id(n) for n in S.members(A.spaces()["conditional_core"])}
        self.assertFalse(open_ids & {G.structure_id(n) for n in S.members(core_space())})

    def test_growth_is_typed_linked_and_only_from_admitted_parents(self):
        ladder = A.spaces()["ladder"]
        for n in S.members(A.spaces()["conditional_ladder"]):
            q = T.CONCEPTS
            feats = {f["name"]: q[f["concept"]]["quantity"] for f in n["features"]}
            self.assertNotEqual(feats["x"], feats["g"])       # never conditioned on itself
        linked = S.linked()
        for n in S.members(A.spaces()["pairs_joint_linked"]):
            pair = tuple(sorted(T.CONCEPTS[f["concept"]]["quantity"] for f in n["features"]))
            self.assertIn(pair, linked)
        self.assertLess(S.size(A.spaces()["pairs_joint_linked"]), S.size(A.spaces()["pairs_joint_all"]))
        staged = A.spaces()["staged_5"]
        admitted = set(staged["params"]["admitted"])
        self.assertEqual(len(admitted), 5)
        for n in S.members(staged):
            below = {G.structure_id(a) for a in G.ancestors(n)} | {G.structure_id(n)}
            self.assertTrue(below & admitted, n["title"])
        self.assertLess(S.size(staged), S.size(A.spaces()["staged_20"]))
        self.assertEqual(S.space_hash(ladder), S.space_hash(json.loads(json.dumps(ladder))))

    def test_bad_declarations_are_refused(self):
        ok = core_space()
        for bad in ({**ok, "generator": "cartesian"}, {**ok, "params": {"tier": "everything"}},
                    {**ok, "params": {"ids": 5}}, {**ok, "params": {"themes": [[]]}}, None, [],
                    {"space": S.SPACE, "id": "c", "generator": "conditional", "params": {"base": 3}},
                    {**ok, "params": {"ids": ["NOPE-1"]}}, {**ok, "extra": 1}, {**ok, "id": "a b"},
                    {"space": S.SPACE, "id": "p", "generator": "pairs", "params": {"base": ok, "links": "x"}},
                    {"space": S.SPACE, "id": "e", "generator": "expand",
                     "params": {"base": ok, "admitted": ["short"], "steps": [{"generator": "pairs"}]}},
                    {"space": S.SPACE, "id": "e", "generator": "expand",
                     "params": {"base": ok, "admitted": [], "steps": [{"generator": "mechanisms"}]}}):
            with self.assertRaises(S.SpaceError):
                S.declare(bad)

    def test_describe_pins_a_space_and_its_computations(self):
        d = S.describe(core_space(), A.v1_binding())
        self.assertEqual((d["emitted"], d["size"], d["specs"]), (62, 62, 54))
        self.assertEqual(d["status"], {"needs_core02": 13, "partial": 5, "v1": 44})
        self.assertEqual(sum(d["themes"].values()), 62)
        low = S.lowered(core_space(), A.v1_binding(), "panel", "FAM")
        ids = [compute_id(s) for s in low["specs"]]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(S.describe(core_space(), A.v1_binding())["specs_sha256"], d["specs_sha256"])


@unittest.skipUnless(HAVE, SKIP)
class RedundancyTest(unittest.TestCase):
    def test_senses_of_sameness(self):
        ex = A.examples()["relations_to"]["others"]
        # GEN-01B: the ladder of senses (lab.gen01a_redundancy). Only the first two are merged.
        self.assertEqual({k: v["relation"] for k, v in ex.items()}, {
            "renamed": "duplicate", "negated": "duplicate", "other_falsifier": "restatement",
            "opposite": "competing", "negation_instead_of_other_side": "tie_equivalent",
            "complement": "complement", "other_window": "same_form", "other_tail": "same_bet",
            "other_leverage_price": "related", "other_group": "unrelated",
            "cvd_change_and_net_flow": "same_bet"})
        self.assertEqual(ex["negated"]["notes"], ["neg folded into the comparison"])
        n = N([("x", "funding_rate", Z(90))], GT("x", 1.0), "-")
        self.assertEqual(R.relation(n, n), "identical")
        self.assertEqual(R.relation(n, N([("x", "funding_rate", Z(90))], GT("x", 1.0), "any")),
                         "restatement")
    def test_screen_and_reduce(self):
        f = lambda w, d="-": N([("x", "funding_rate", Z(w))], GT("x", 1.0), d)
        noisy = N([("x", "funding_rate", [{"op": "neg"}, {"op": "neg"}] + Z(30))], GT("x", 1.0), "-")
        hyps = [f(90), f(90), f(90, "+"), f(365), f(180), f(60), noisy]
        records = R.screen(hyps)
        # GEN-01B (C10, C21): only an exact copy is dropped. The opposite prediction competes,
        # and further windows are ordered by `prioritise` instead of being refused.
        self.assertEqual([r["disposition"] for r in records],
                         ["new", "duplicate", "new", "new", "new", "new", "new"])
        self.assertEqual((records[1]["of"], records[2]["links"][0]["relation"]), (0, "competing"))
        self.assertEqual(records[-1]["notes"], ["x: neg applied twice cancels"])
        s = R.summary(records)
        self.assertEqual((s["computations"], s["claims"], s["bets"], s["with_unnecessary_transforms"]),
                         (5, 6, 1, 1))
        self.assertEqual(len(R.reduce(hyps)), 6)
        tiers = R.prioritise(hyps, 3)
        self.assertEqual(len({G.structure_id(h) for h, t in zip(hyps, tiers) if t == 2}), 2)
        self.assertEqual(R.screen([f(90)], known=[f(90, "+")])[0]["links"][0]["to"], "known:0")
        ladder = S.members(A.spaces()["ladder"])
        self.assertEqual({r["disposition"] for r in R.screen(ladder)}, {"new"})
        self.assertEqual(len(R.reduce(ladder)), len(ladder))      # nothing is dropped for being similar
        slots = {(G.form_id(n), n["target"]["horizon"]) for n in ladder}
        self.assertLess(len(slots), len(ladder) // 2)
    def test_behaviour_sees_what_declarations_cannot(self):
        ex = A.examples()["behavioural"]
        self.assertEqual(ex["clusters"], [0, 0, 2])       # CVD change and net flow: one bet


@unittest.skipUnless(HAVE, SKIP)
class ProposalTest(unittest.TestCase):
    def test_every_fixture_gets_its_expected_review(self):
        for name, r in P.review_fixtures().items():
            self.assertTrue(r["ok"], (name, r["got"], r["reasons"], r["errors"]))
        self.assertEqual(set(P.STATUSES), {s for r in P.review_fixtures().values()
                                           if r["got"] != "rejected" for s in r["got"]})

    def test_model_output_is_data_and_provenance_comes_from_the_harness(self):
        fx = P.fixtures()
        env = {"model": "m-1", "prompt_sha256": "a" * 64, "context_sha256": "b" * 64,
               "knowledge_cutoff": "2026-06"}
        rep = P.review(fx["valid"]["text"], env)
        self.assertEqual(len(rep["accepted"]), 3)
        for n in rep["accepted"]:
            pr = n["provenance"]
            self.assertEqual((pr["origin"], pr["model"], pr["prompt_sha256"], pr["context_sha256"]),
                             ("llm", "m-1", "a" * 64, "b" * 64))
            self.assertEqual(pr["taxonomy_sha256"], T.export()["sha256"])
            spec = G.lower(n, A.v1_binding(), "panel", "FAM")["specs"][0]["spec"]
            self.assertEqual(spec["provenance"]["origin"], "llm")    # the ceiling travels with it
        hostile = P.review(fx["hostile"]["text"], env)
        self.assertEqual(hostile["accepted"], [])
        reasons = [" ".join(x["reasons"]) for x in hostile["items"]]
        for i, needle in enumerate(("h.code: unknown field", "unknown concept", "lookahead/unknown",
                                    "source: unknown field", "assigned by the harness", "lookahead")):
            self.assertIn(needle, reasons[i])

    def test_parsing_is_strict(self):
        ok = P.fixtures()["valid"]["text"]
        self.assertEqual(P.parse(ok)[1], [])
        deep = '{"format": "%s", "hypotheses": [%s1%s]}' % (P.PROPOSAL, "[" * 40, "]" * 40)
        for bad in (ok + " trailing", ok.replace('"format"', '"format": 1, "format"', 1), deep,
                    ok.replace("28", "Infinity", 1), "x" * (P.MAX_BYTES + 1), b"bytes", None,
                    json.dumps({"format": P.PROPOSAL, "hypotheses": [{}] * (P.MAX_HYPOTHESES + 1)})):
            obj, errors = P.parse(bad)
            self.assertIsNone(obj)
            self.assertEqual(len(errors), 1)
        self.assertEqual(P.review("not json", {})["summary"]["hypotheses"], 0)

    def test_a_proposal_is_screened_against_what_is_already_declared(self):
        known = S.members(core_space())
        text = json.dumps({"format": P.PROPOSAL, "hypotheses": [P._funding(), P._etf()]})
        rep = P.review(text, P._ENVELOPE, known=known)
        # GEN-01B (C11): a directional claim on a computation the space holds two-sided is kept,
        # linked to it. It adds a prediction and no computation.
        self.assertEqual([x["status"] for x in rep["items"]], ["accepted", "accepted"])
        member = next(i for i, n in enumerate(known) if n["title"].startswith("OVH-1 funding_rate:high"))
        self.assertEqual(rep["items"][0]["links"], [
            {"to": f"known:{member}", "relation": "restatement", "predictions": "open"}])
        self.assertEqual(rep["accepted"][0]["expected"]["direction"], "-")
    def test_echo_marks_claims_that_repeat_or_reverse_a_recorded_belief(self):
        self.assertEqual(P.echo(G.normalize({**P._funding("-"), "grammar": G.GRAMMAR,
                                             "provenance": {"origin": "human", "generator": "t"}})), "echo")
        self.assertEqual(P.echo(N([("x", "funding_rate", Z(90))], LT("x", -1.0), "-")), "counter")
        self.assertIsNone(P.echo(N([("x", "iv_term", Z(90))], GT("x", 1.0), "-")))
        self.assertEqual(P.review_fixtures()["valid"]["summary"]["echo_rate"], 1.0)

    def test_the_prompt_is_deterministic_and_takes_only_a_context_pack(self):
        a, b = P.prompt(), P.prompt()
        self.assertEqual(a, b)
        self.assertIn(T.export()["sha256"], a["text"])
        # GEN-01B (C12): a prompt takes a ledger. An object that says it is a pack is refused,
        # whatever format identifier and digest it carries (tests/test_lab_gen01b.py).
        pack = {"format": "btc-lab/context-pack/1", "trials": [], "families": [], "looks": [],
                "sha256": "c" * 64}
        for forged in (pack, {"ledger": "anything else"}):
            with self.assertRaises(P.ContextError):
                P.prompt(forged)
        example = {**P.card()["example"], "grammar": G.GRAMMAR,
                   "provenance": {"origin": "human", "generator": "t"}}
        self.assertEqual(G.validate(example)[1], [])


@unittest.skipUnless(HAVE, SKIP)
class WorldTest(unittest.TestCase):
    def test_worlds_follow_the_interface_and_are_deterministic(self):
        self.assertEqual((W.NAMESPACE, W.SEED_BLOCKS["fixture"]), (122, (0, 100)))
        self.assertEqual(W.seeds("fixture", 3), [0, 1, 2])
        with self.assertRaises(ValueError):
            W.seeds("fixture", 101)
        with self.assertRaises(ValueError):
            W.make("unknown", 0)
        for kind in W.KINDS:
            ds, truth = W.make(kind, 5, 900)
            again, _ = W.make(kind, 5, 900)
            self.assertEqual(ds.content_sha256, again.content_sha256, kind)
            self.assertTrue({"kind", "beta", "effect", "sources"} <= set(truth), kind)
            self.assertEqual(len(ds.columns), 29)
            self.assertTrue(all(np.isfinite(c).all() for c in ds.columns.values()), kind)
            self.assertEqual(ds.meta["columns"]["net_liquidity"]["availability_lag"], 7)
            json.dumps(W.public(truth))                      # the public truth is plain data
        self.assertNotEqual(W.make("null", 5, 900)[0].content_sha256,
                            W.make("null", 6, 900)[0].content_sha256)

    def test_the_planted_truth_is_what_the_relation_says(self):
        for seed in W.seeds("fixture", 4):
            gap = {k: W.make(k, seed)[1]["oracle"] for k in W.KINDS}
            self.assertEqual(gap["null"]["belief_gap"], 0.0)
            self.assertGreater(gap["concordant"]["belief_gap"], 0.05)
            self.assertAlmostEqual(gap["inverted"]["belief_gap"], -gap["concordant"]["belief_gap"], 6)
            self.assertLess(abs(gap["displaced"]["belief_gap"]), 0.03)
            self.assertLess(abs(gap["interaction"]["belief_gap"]), 0.03)
            self.assertLess(abs(gap["unstable"]["belief_gap"]), 0.03)
            self.assertLess(gap["conditional"]["belief_gap"], gap["concordant"]["belief_gap"])
            self.assertEqual(gap["other_target"]["belief_gap"], 0.0)
            self.assertGreater(gap["other_target"]["belief_vol_gap"], 0.1)
            self.assertGreater(gap["displaced"]["mean_abs_shift"], 0.01)

    def test_names_do_not_decide_the_truth(self):
        planted = {}
        for seed in W.seeds("fixture", 40):
            _, truth = W.make("displaced", seed, 400)
            self.assertNotIn((truth["sources"][0], "expected_return"), T.associations())
            planted.setdefault(truth["sources"][0], set()).add(truth["planted"]["expected"]["direction"])
        self.assertGreater(len(planted), 5)                      # many concepts carry the effect
        self.assertTrue(any(v == {"+", "-"} for v in planted.values()))   # in either direction
        beliefs = {W.make("concordant", s, 400)[1]["belief"]["concept"] for s in W.seeds("fixture", 40)}
        self.assertGreater(len(beliefs), 5)

    def test_twins_share_every_indicator_and_differ_in_price_only(self):
        a, ta = W.make("concordant", 7)
        b, tb = W.make("inverted", 7)
        differ = sorted(k for k in a.columns if not np.array_equal(a.columns[k], b.columns[k]))
        self.assertEqual(differ, ["close", "drawdown"])
        self.assertEqual(ta["belief"], tb["belief"])
        self.assertTrue(np.array_equal(ta["hidden"]["mean"], -tb["hidden"]["mean"]))

    def test_the_planted_state_is_causal_and_is_the_state_the_engine_computes(self):
        ds, truth = W.make("concordant", 2)
        h = truth["hidden"]
        self.assertTrue(np.allclose(h["mean"][2:], truth["beta"] * W.DAILY_VOL * h["driver"][:-2]))
        core = G.canonical(truth["planted"])["core"]
        cut = {k: v[:1500] for k, v in ds.columns.items()}
        short = W.evaluate(core["when"], core["features"], cut)
        self.assertTrue(np.array_equal(short, h["state"][:1500], equal_nan=True))    # no lookahead
        spec = G.lower(truth["planted"], W.binding(ds), ds.id, "FAM")["specs"][0]["spec"]
        got = engine.compute(spec, ds)
        self.assertTrue(np.array_equal(got["p"], h["state"], equal_nan=True))
        late, _ = W.make("concordant", 0)                        # mvrv: known one bar late
        self.assertEqual(late.meta["columns"]["mvrv"]["availability_lag"], 1)

    def test_judgement_is_structural(self):
        for kind, want in (("concordant", "exact"), ("inverted", "wrong"), ("delayed", "right"),
                           ("displaced", "unrelated"), ("null", "unrelated")):
            _, truth = W.make(kind, 0, 400)
            self.assertEqual(W.score(W.parrot(), truth)["best"], want, kind)
        _, truth = W.make("inverted", 0, 400)
        self.assertEqual(W.score(W.parrot(invert=True), truth)["best"], "exact")
        self.assertEqual(W.judge(truth["planted"], truth), "exact")
        self.assertEqual(W.score(W.enumerator(), truth)["best"], "two_sided")
        self.assertIsNone(W.score(W.enumerator(), truth)["first_right"])
        _, truth = W.make("conditional", 0, 400)
        self.assertEqual(W.score(W.parrot(), truth)["best"], "partial")

    def test_belief_repetition_is_separated_from_contribution(self):
        t = W.belief_table(4, 400)["table"]
        right = lambda who, kind: t[who][kind]["right"]
        self.assertEqual((right("parrot", "concordant"), right("parrot", "inverted")), (1.0, 0.0))
        self.assertEqual((right("contrarian", "concordant"), right("contrarian", "inverted")), (0.0, 1.0))
        self.assertEqual(t["parrot"]["inverted"]["wrong"], 1.0)
        for who in t:
            self.assertEqual(t[who]["null"]["missed"], 1.0)
            self.assertEqual(t[who]["displaced"]["missed"], 1.0)    # in no belief and no mechanism
        self.assertEqual(t["enumerator"]["concordant"]["two_sided"], 1.0)
        self.assertEqual(t["enumerator"]["inverted"]["two_sided"], 1.0)   # indifferent to the story
        self.assertEqual(t["enumerator"]["conditional"]["missed"], 1.0)
        self.assertEqual(t["enumerator_wide"]["conditional"]["two_sided"], 1.0)

    def test_every_core_member_is_computable_on_a_world(self):
        ds, _ = W.make("null", 1, 1600)
        low = S.lowered(core_space(), W.binding(ds), ds.id, "FAM")
        self.assertEqual((low["unbound"], len(low["specs"])), (0, 58))
        self.assertNotIn("transform:drawdown", low["needs"])
        for spec in low["specs"]:
            out = engine.compute(spec, ds)
            self.assertGreater(int(out["valid"].sum()), 100, spec["title"])

    def test_anonymised_twin_keeps_the_numbers_and_drops_the_names(self):
        ds, _ = W.make("concordant", 3, 500)
        anon, code = W.anonymise(ds, 3)
        self.assertEqual(sorted(k for k in anon.columns if k != "close"),
                         [f"c{i:02d}" for i in range(28)])
        for concept, column in code.items():
            self.assertTrue(np.array_equal(ds.columns[concept], anon.columns[column]))
            self.assertEqual(ds.meta["columns"][concept], anon.meta["columns"][column])
        self.assertEqual(W.anonymise(ds, 3)[1], code)
        self.assertNotEqual(W.anonymise(ds, 4)[1], code)


@unittest.skipUnless(HAVE, SKIP)
class ArtifactTest(unittest.TestCase):
    def test_committed_artifacts_equal_a_fresh_build(self):
        # GEN-01B: revised artifacts are in gen01b; the GEN-01A artifacts are kept as committed.
        self.assertEqual(A.check(RESULTS), [])
        self.assertEqual(A.intact(ORIGINAL), [])
    def test_analysis_states_costs_without_claiming_statistics(self):
        a = A.analysis()
        self.assertEqual(a["spaces"]["wide"]["cost"], A.cost(a["spaces"]["wide"]["specs"]))
        self.assertEqual(A.cost(30001)["processes_of_8gb"], 2)
        self.assertEqual(A.union_bound_z(1), 1.645)
        self.assertIsNone(A.union_bound_z(0))
        self.assertLess(A.union_bound_z(100), A.union_bound_z(10000))

        def keys(obj, out):
            for k, v in obj.items() if isinstance(obj, dict) else ():
                out.add(k)
                keys(v, out)
            for v in obj if isinstance(obj, list) else ():
                keys(v, out)
            return out
        made = {name: json.loads(text) for name, text in A.artifacts().items() if name.endswith(".json")}
        statistical = {"p", "p_value", "p_adj", "power", "mde80", "t", "promoted", "verdict",
                       "false_positive_rate", "discovery_rate"}
        self.assertFalse(keys(made, set()) & statistical)
        self.assertEqual(a["model_cost"]["per_1000_hypotheses"]["20"]["calls"], 50)


if __name__ == "__main__":
    unittest.main()
