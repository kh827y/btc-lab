"""MEM-01: declaration guard, campaigns, fingerprints, null records, context packs.

Synthetic worlds only. Needs the lab dependencies (requirements-lab.txt).
"""
import copy
from collections import Counter
import importlib.util
import tempfile
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import campaign as C
    import numpy as np

    from lab import engine as G
    from lab import memory as M
    from lab import search, worlds
    from lab.access import Broker, Dataset, materialize, zone_manifest
    from lab.canonical import canonical
    from lab.ledger import Ledger, LedgerError
    from lab.spec import normalize

N, EXPLORE = 2000, 1500
FEATURES = ("f1", "f2", "f5")
WHO = {"kind": "human", "id": "test"}


class Lab(unittest.TestCase):
    """One temporary laboratory: snapshots, a ledger, an explorer and an evaluator."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def world(self, kind="null_garch", beta=0.0, seed=7, gap=None, twin=None):
        ds, _ = worlds.make_world(kind, seed, N, beta)
        if gap is not None or twin:
            cols = {k: v.copy() for k, v in ds.columns.items()}
            if gap is not None:                           # one missing close (PLAN-01 probe D)
                cols["close"][gap] = np.nan
            if twin:                                      # two columns that carry one series
                cols[twin[0]] = cols[twin[1]].copy()
            ds = Dataset(ds.id, ds.t, cols, ds.meta)
        zones = zone_manifest(ds.id, EXPLORE, N)
        materialize(ds, zones, "explore", self.root / "explore")
        materialize(ds, zones, "evaluate", self.root / "protected")
        return ds.id

    def engines(self, name="ledger.jsonl", clock=None):
        ledger = Ledger(self.root / name, fsync=False, clock=clock)
        self.addCleanup(ledger.close)
        return (G.Engine(ledger, Broker(self.root / "explore", "explore")),
                G.Engine(ledger, Broker(self.root / "protected", "evaluate")))

    @staticmethod
    def renamed(specs, family, **data):
        out = [dict(copy.deepcopy(s), family=family) for s in specs]
        for s in out:
            s["data"].update(data)
        return out

    def screen(self, engine, family):
        engine.evaluate_family(family)
        return C.decide(engine, family)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class DeclarationGuardTest(Lab):
    def wide_look(self, engine, ds_id):
        """PLAN-01 probe C, first half: an adaptive family looks at everything."""
        specs = search.grid("A", ds_id, FEATURES, (7,))
        C.open_family(engine, "A", "wide look", "q?", WHO, "adaptive")
        done = [(s, engine.run(s)["result"]["result"]) for s in specs]
        return specs, [s for s, r in sorted(done, key=lambda x: -abs(x[1]["t"]))]

    def test_probe_c_family_declared_after_its_outcomes_promotes_nothing(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        specs, ranked = self.wide_look(explorer, ds_id)
        for k in (1, 3):
            fam = f"B{k}"
            picked = self.renamed(ranked[:k], fam)
            body = C.open_family(explorer, fam, "declared after the fact", "q?",
                                 search.generator_descriptor(("f1",), (7,)), "fixed", picked)
            self.assertEqual((body["guard"]["status"], body["guard"]["prior_exact"],
                              body["guard"]["prior_outcomes"], body["guard"]["prior_families"]),
                             ("exposed", k, len(specs), ["A"]))
            self.assertEqual([explorer.run(s)["status"] for s in picked], ["duplicate"] * k)
            ev = explorer.evaluate_family(fam)
            self.assertTrue(ev["universe_complete"])       # the old rule would have promoted
            decision = C.decide(explorer, fam)
            self.assertEqual(decision["promoted"], [])
            passing = [r for r in ev["trials"] if r["p_sign_flip"] <= 0.10]
            self.assertEqual(len(decision["held"]), len(passing))
            self.assertTrue(all("21 outcome(s) on overlapping data" in h["reason"]
                                for h in decision["held"]))
        # Expected value for this world: the best of 21 passes alone, which is the defect.
        self.assertLessEqual(min(r["p_sign_flip"] for r in explorer.ledger.families["B1"][
            "evaluation"]["trials"]), 0.10)

    def test_reparameterised_copies_of_examined_rules_are_exposed_too(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        _, ranked = self.wide_look(explorer, ds_id)
        near = self.renamed(ranked[:1], "NEAR")
        near[0]["position"]["value"] += 1e-6               # a new computation, the same bet
        body = C.open_family(explorer, "NEAR", "near copy", "q?", WHO, "fixed", near)
        self.assertEqual((body["guard"]["status"], body["guard"]["prior_exact"]), ("exposed", 0))
        self.assertEqual(explorer.run(near[0])["status"], "completed")
        self.assertEqual(self.screen(explorer, "NEAR")["promoted"], [])

    def test_family_declared_first_is_clean_and_promotes_a_planted_effect(self):
        ds_id = self.world("linear", beta=0.2)
        explorer, _ = self.engines()
        specs = search.grid("FAM", ds_id, FEATURES, (7,))
        args = ("FAM", "honest", "q?", search.generator_descriptor(FEATURES, (7,)), "fixed", specs)
        body = C.open_family(explorer, *args)
        self.assertEqual((body["guard"]["status"], body["guard"]["prior_outcomes"]), ("clean", 0))
        explorer.run_all(specs)
        self.assertEqual(C.open_family(explorer, *args), body)   # reopening keeps the first guard
        with self.assertRaises(ValueError):
            C.open_family(explorer, "FAM", "another title", *args[2:])
        decision = self.screen(explorer, "FAM")
        self.assertGreaterEqual(len(decision["promoted"]), 1)
        self.assertEqual(decision["grade"], "E2")

    def test_nonadmitted_and_missing_admission_cannot_be_promoted(self):
        # A deliberately inconsistent synthetic ledger view: even if a family has
        # small adjusted p-values, its ineligible single-trial members cannot promote.
        from unittest.mock import patch
        ds_id = self.world("linear", beta=0.2)
        explorer, _ = self.engines()
        specs = search.grid("FAM", ds_id, FEATURES, (7,))
        C.open_family(explorer, "FAM", "honest", "q?", WHO, "fixed", specs)
        explorer.run_all(specs)
        ev = explorer.evaluate_family("FAM")
        passing = [r for r in ev["trials"] if r["p_sign_flip"] <= 0.10]
        self.assertGreaterEqual(len(passing), 1)
        # Change in-memory copies only; never edit immutable records on disk.
        trials = copy.deepcopy(explorer.ledger.trials)
        for i, row in enumerate(passing):
            result = trials[row["trial_key"]]["result"]["result"]
            if i % 2:
                result.pop("admitted", None)
            else:
                result["admitted"] = False
                result["flags"] = list(set(result["flags"]) | {"not_admitted"})
        with patch.object(explorer.ledger, "trials", trials):
            decision = C.decide(explorer, "FAM")
        self.assertEqual(decision["promoted"], [])
        self.assertIsNone(decision["grade"])
        self.assertEqual(len(decision["held"]), len(passing))
        self.assertTrue(all("inference not admitted" in row["reason"]
                            for row in decision["held"]))

    def test_families_declared_together_are_clean_and_later_ones_are_not(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        one = search.grid("ONE", ds_id, ("f1",), (7,))
        two = search.grid("TWO", ds_id, ("f2",), (7,))
        C.open_family(explorer, "ONE", "t", "q?", WHO, "fixed", one)
        second = C.open_family(explorer, "TWO", "t", "q?", WHO, "fixed", two)
        explorer.run_all(one + two)
        # Another column, another concept: still informed by what the first families showed.
        late = C.open_family(explorer, "LATE", "t", "q?", WHO, "fixed",
                             search.grid("LATE", ds_id, ("f5",), (7,)))
        self.assertEqual((second["guard"]["status"], late["guard"]["status"],
                          late["guard"]["prior_exact"], late["guard"]["prior_families"]),
                         ("clean", "exposed", 0, ["ONE", "TWO"]))

    def test_rows_no_outcome_has_reached_stay_clean(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        ds = explorer.broker.dataset(ds_id)[0]
        self.assertEqual(C.first_clean_time(explorer.ledger, ds), 0)
        discovery = self.renamed(search.grid("D", ds_id, ("f1",), (7,)), "D", end=700)
        C.open_family(explorer, "D", "discovery part", "q?", WHO, "adaptive")
        explorer.run_all(discovery)
        # Decisions before bar 700, entered one bar later, held 7 bars: prices up to bar 707.
        start = C.first_clean_time(explorer.ledger, ds)
        self.assertEqual(start, 707)
        shortlist = search.grid("V", ds_id, ("f1",), (7,))[:2]
        clean = C.open_family(explorer, "V", "validation part", "q?", WHO, "fixed",
                              self.renamed(shortlist, "V", start=start))
        early = C.open_family(explorer, "V2", "one bar early", "q?", WHO, "fixed",
                              self.renamed(shortlist, "V2", start=start - 1))
        self.assertEqual((clean["guard"]["status"], early["guard"]["status"]), ("clean", "exposed"))
        self.assertEqual(clean["guard"]["windows"][ds_id]["first_t"], 707)

    def test_unreadable_data_and_unguarded_declarations_are_not_quantified(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        wrong = G.Engine(explorer.ledger, Broker(self.root / "protected", "explore"))
        body = C.open_family(wrong, "X", "t", "q?", WHO, "fixed", search.grid("X", ds_id, ("f1",), (7,)))
        self.assertEqual(body["guard"]["status"], "unverified")
        self.assertIn("declaration not verified", C._guard_block(body["guard"]))
        self.assertIn("without a declaration guard", C._guard_block(None))
        with self.assertRaises(ValueError):
            C.open_family(explorer, "Y", "t", "q?", WHO, "fixed")     # no universe listed


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class CampaignTest(Lab):
    BUDGET = {"families": 2, "trials": 30, "promotion_alpha": 0.10}

    def test_budget_is_declared_once_and_enforced_when_families_open(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        ledger = explorer.ledger
        for bad in ({"families": 2}, {**self.BUDGET, "trials": 0},
                    {**self.BUDGET, "promotion_alpha": 1.5}):
            with self.assertRaises(ValueError):
                C.open_campaign(ledger, "CAMP", "t", "q?", bad)
        with self.assertRaises(ValueError):
            C.open_campaign(ledger, "bad id", "t", "q?", self.BUDGET)
        body = C.open_campaign(ledger, "CAMP", "t", "q?", self.BUDGET)
        self.assertEqual(C.open_campaign(ledger, "CAMP", "t", "q?", self.BUDGET), body)
        with self.assertRaises(ValueError):
            C.open_campaign(ledger, "CAMP", "t", "q?", {**self.BUDGET, "trials": 31})
        one = search.grid("ONE", ds_id, ("f1",), (7,))
        two = search.grid("TWO", ds_id, ("f2",), (7,))
        opened = C.open_family(explorer, "ONE", "t", "q?", WHO, "fixed", one, campaign="CAMP",
                               alpha=0.05)
        self.assertEqual((opened["campaign"], opened["alpha"]), ("CAMP", 0.05))
        with self.assertRaises(ValueError):                 # 0.05 + the policy level 0.10 > 0.10
            C.open_family(explorer, "TWO", "t", "q?", WHO, "fixed", two, campaign="CAMP")
        C.open_family(explorer, "TWO", "t", "q?", WHO, "fixed", two, campaign="CAMP", alpha=0.05)
        with self.assertRaises(ValueError):
            C.open_family(explorer, "THREE", "t", "q?", WHO, "adaptive", campaign="CAMP")
        with self.assertRaises(ValueError):
            C.open_family(explorer, "Z", "t", "q?", WHO, "adaptive", campaign="NOPE")
        with self.assertRaises(ValueError):                 # above the policy level
            C.open_family(explorer, "Z", "t", "q?", WHO, "fixed", one, alpha=0.5)
        C.open_campaign(ledger, "SMALL", "t", "q?", {"families": 5, "trials": 8,
                                                     "promotion_alpha": 0.2})
        C.open_family(explorer, "S1", "t", "q?", WHO, "fixed", self.renamed(one, "S1"),
                      campaign="SMALL")
        with self.assertRaises(ValueError):                 # 6 declared + 6 more > 8
            C.open_family(explorer, "S2", "t", "q?", WHO, "fixed", self.renamed(two, "S2"),
                          campaign="SMALL")
        self.assertEqual([(r["body"]["note"], r["body"]["family"], r["body"]["reason"])
                          for r in ledger.records("memory_note")],
                         [("refusal", "TWO", "campaign: promotion level exhausted"),
                          ("refusal", "THREE", "campaign: family budget exhausted"),
                          ("refusal", "S2", "campaign: trial budget exhausted")])
        self.assertNotIn("S2", ledger.families)
        explorer.run_all(one + two)
        state = C.campaign_state(ledger, "CAMP")
        self.assertEqual(
            (state["families"], state["quantified_families"], state["trials_declared"],
             state["trials_attempted"], state["alpha_allocated"], state["false_promotion_bound"],
             state["over_budget"]), (["ONE", "TWO"], 2, 12, 12, 0.10, 0.10, False))

    def test_family_level_and_campaign_budget_govern_promotion(self):
        ds_id = self.world("linear", beta=0.2)
        explorer, _ = self.engines()
        ledger = explorer.ledger
        C.open_campaign(ledger, "CAMP", "t", "q?", {"families": 3, "trials": 13,
                                                    "promotion_alpha": 0.10})
        strict = search.grid("STRICT", ds_id, ("f2",), (7,))
        loose = self.renamed(strict, "LOOSE", step=2)       # other computations, same rows
        C.open_family(explorer, "STRICT", "t", "q?", WHO, "fixed", strict, campaign="CAMP",
                      alpha=1e-4)                           # below the smallest attainable p
        C.open_family(explorer, "LOOSE", "t", "q?", WHO, "fixed", loose, campaign="CAMP",
                      alpha=0.05)
        C.open_family(explorer, "GROW", "t", "q?", WHO, "adaptive", campaign="CAMP")
        explorer.run_all(strict + loose)
        held_back, promoted = self.screen(explorer, "STRICT"), self.screen(explorer, "LOOSE")
        self.assertEqual((held_back["promoted"], held_back["held"], held_back["rule"]["alpha"]),
                         ([], [], 1e-4))
        self.assertTrue(promoted["promoted"])
        self.assertEqual((promoted["rule"]["alpha"], promoted["campaign"]), (0.05, "CAMP"))
        # The adaptive family outgrows the campaign: nothing more is promoted in it.
        for s in search.grid("GROW", ds_id, ("f1",), (7,))[:2]:
            explorer.run(s)
        self.assertTrue(C.campaign_state(ledger, "CAMP")["over_budget"])
        blocked = self.screen(explorer, "LOOSE")
        self.assertEqual(blocked["promoted"], [])
        self.assertEqual({h["reason"] for h in blocked["held"]}, {"campaign: budget exceeded"})


def variant(base, **changes):
    """A copy of a spec with one deliberate edit; see the keys below."""
    s = copy.deepcopy(base)
    for kind, value in changes.items():
        if kind == "condition":            # true on every row: regime is +1 or -1
            s["features"].append({"name": "r", "source": "regime", "transforms": []})
            s["condition"] = {"feature": "r", "op": ">", "value": -2.0}
        elif kind == "control":
            s["features"].append({"name": "c", "source": "f5", "transforms": []})
            s["baseline"] = {"kind": "controls", "features": ["c"], "min_train": value}
        elif kind == "factor":             # multiply the signal by |regime| = 1
            s["features"].append({"name": "one", "source": "regime", "transforms": [{"op": "abs"}]})
            s["signal"] = {"kind": "product", "features": ["x", "one"]}
        elif kind == "window":
            s["features"][0]["transforms"][0]["w"] = value
        elif kind == "source":
            s["features"][0]["source"] = value
        elif kind == "relabel":
            s.update(title=value, question="Asked differently?")
            s["features"][0]["name"] = s["signal"]["feature"] = "renamed"
        else:
            s[kind].update(value)
    return s


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class FingerprintTest(Lab):
    def setUp(self):
        super().setUp()
        self.ds_id = self.world("linear", beta=0.2, twin=("f1", "f2"))
        self.base = next(s for s in search.grid("F", self.ds_id, ("f2",), (7,))
                         if s["title"] == "f2 z90>0 h7")

    def test_same_bet_is_recognised_whatever_the_text_and_other_bets_are_not(self):
        ds, _ = worlds.make_world("null_garch", 7, N, 0.0)
        cache = {}
        fp = lambda **kw: M.fingerprint(normalize(variant(self.base, **kw)), ds, cache)
        base = fp()
        same = {"relabel": fp(relabel="another title"), "condition": fp(condition=True),
                "factor": fp(factor=True), "mirror": fp(position={"op": "<"}),
                "window of evaluation": fp(data={"start": 500})}
        for name, other in same.items():
            self.assertAlmostEqual(M.similarity(base, other), 1.0, places=9, msg=name)
        # Expected values on this world (seed 7): a control only shortens the common span; small
        # parameter changes stay one bet; another horizon or column does not.
        got = {k: round(M.similarity(base, v), 2) for k, v in {
            "control": fp(control=300), "long warm-up": fp(control=1200),
            "z91": fp(window=91), "z120": fp(window=120),
            "h28": fp(target={"horizon": 28}), "f1": fp(source="f1")}.items()}
        self.assertEqual(got, {"control": 1.0, "long warm-up": 1.0, "z91": 1.0, "z120": 0.92,
                               "h28": 0.62, "f1": 0.07})
        prints = [base, same["condition"], same["mirror"], fp(source="f1"), same["factor"],
                  fp(source="volume"), fp(target={"horizon": 28})]
        self.assertIsNone(prints[5])                       # no such column: no behaviour
        self.assertEqual(M.clusters(prints), [0, 0, 0, 3, 0, 5, 6])
        self.assertEqual(M.clusters(prints[::-1]), [0, 1, 2, 3, 2, 2, 2])   # same partition
        short = Dataset(ds.id, ds.t[:300], {k: v[:300] for k, v in ds.columns.items()}, ds.meta)
        self.assertIsNone(M.similarity(M.fingerprint(normalize(self.base), short),
                                       M.fingerprint(normalize(self.base), short)))
        key = lambda **kw: C.concept_of(normalize(variant(self.base, **kw)))
        self.assertEqual({key(condition=True), key(control=300), key(window=91)}, {key()})
        self.assertNotEqual(key(factor=True), key())       # the coarse key alone is evaded
        factor = normalize(variant(self.base, factor=True))
        self.assertEqual((M.effective_sources(factor, ds), M.behavioural_concept(factor, ds)),
                         (["f2"], key()))                  # the decorative column is dropped
        both = normalize(next(s for s in search.grid("F", ds.id, ("f2", "f4"), (7,))
                              if s["signal"]["kind"] == "product"))
        self.assertEqual(M.effective_sources(both, ds), ["f2", "f4"])
        # A column that is decoration in the signal and real in the condition stays a condition.
        mixed = normalize(variant(variant(self.base, factor=True), condition=True))
        mixed["condition"]["value"] = 0.0
        self.assertEqual(M.effective_sources(mixed, ds), ["f2"])

    def test_vacuous_condition_control_or_factor_buys_no_promotion_and_no_reserve_look(self):
        explorer, evaluator = self.engines()
        # In this world column f1 is a copy of f2: another name for the same series.
        wrapped = [variant(self.base, condition=True), variant(self.base, factor=True),
                   variant(self.base, source="f1")]
        specs = [self.base] + wrapped + search.grid("F", self.ds_id, ("f5",), (7,))
        sibling = self.renamed([variant(self.base, factor=True, position={"value": 1e-9}),
                                variant(self.base, window=91, source="f1")], "G")
        C.open_family(explorer, "F", "t", "q?", WHO, "fixed", specs)
        C.open_family(explorer, "G", "declared with F", "q?", WHO, "fixed", sibling)
        explorer.run_all(specs + sibling)
        decision = self.screen(explorer, "F")
        title = lambda k: explorer.ledger.trial(k)["spec"]["title"]
        self.assertEqual(len(decision["promoted"]), 1)
        # Four texts, one bet: whichever is listed first is promoted and the others are held,
        # by the concept where the columns that matter are the same and by behaviour where
        # another column carries the same series.
        self.assertEqual([h["reason"][:10] for h in decision["held"]], ["redundant:"] * 3)
        self.assertTrue(any("behaves like a stronger configuration (similarity 1.00)"
                            in h["reason"] for h in decision["held"]))
        self.assertEqual(list(decision["concepts"]), decision["promoted"])
        other = self.screen(explorer, "G")                 # clean family, same bet: nothing new
        self.assertEqual(other["promoted"], [])
        self.assertEqual(sorted(h["reason"][:60] for h in other["held"]),
                         ["redundant: behaves like a configuration promoted by family F",
                          "redundant: family F promoted a configuration of the same con"])
        candidate = explorer.freeze(decision["promoted"][0])["body"]["candidate"]
        looks = [evaluator.reserve_check(candidate, self.root / "vault")["outcome"]
                 for _ in range(3)]
        self.assertEqual(looks[2], "denied")
        for held in decision["held"] + other["held"]:      # no freeze, hence no reserve access
            with self.assertRaises(ValueError, msg=title(held["trial_key"])):
                explorer.freeze(held["trial_key"])
        self.assertEqual(explorer.ledger.reserve_queries(1), 2)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class NullRecordTest(Lab):
    def family(self, engine, ds_id, useful=1.0, measure=True):
        specs = search.grid("FAM", ds_id, ("f1",), (7,))
        for s in specs[:3]:
            s["evaluation"] = {"minimum_useful_effect": useful}
        if measure:
            engine.measure(ds_id)
        C.open_family(engine, "FAM", "t", "q?", WHO, "fixed", specs)
        engine.run_all(specs)
        return specs

    def test_excluded_is_separated_from_not_detected_and_needs_clean_provenance(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        specs = self.family(explorer, ds_id)
        ledger = explorer.ledger
        nulls = M.nulls(ledger)
        verdicts = Counter(t["result"]["result"]["verdict"] for t in ledger.trials.values())
        self.assertEqual(dict(verdicts), {"bounded_null": 3, "inconclusive": 3})
        self.assertEqual(Counter(x["class"] for x in nulls), {"excluded": 3, "not_detected": 3})
        one = next(x for x in nulls if x["class"] == "excluded")
        self.assertEqual((one["minimum_useful_effect"], one["quality"], one["status"],
                          one["target"], one["baseline"], one["conditioned"]),
                         (1.0, [], "standing", {"kind": "forward_log_return", "horizon": 7,
                                                "execution_lag": 1}, "exposure_matched", False))
        self.assertTrue(one["code"]["compute_fingerprint"] and one["mde80"] > 0
                        and one["ci95"][0] < one["ci95"][1] and one["sample"]["windows"] > 100)
        # The same results without a data profile, or with one missing close, exclude nothing.
        blind, _ = self.engines("blind.jsonl")
        self.family(blind, ds_id, measure=False)
        self.assertEqual({(x["class"], tuple(x["quality"])) for x in M.nulls(blind.ledger)},
                         {("not_detected", ("unmeasured",))})
        self.tmp2 = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp2.cleanup)
        self.root = Path(self.tmp2.name)
        gap, _ = self.engines("gap.jsonl")
        self.family(gap, self.world(gap=700))
        self.assertEqual({(x["class"], tuple(x["quality"])) for x in M.nulls(gap.ledger)},
                         {("not_detected", ("price_gaps",))})
        self.assertEqual(len(M.nulls(gap.ledger)), 6)      # the gap turned every result into a null

    def test_nulls_reopen_when_their_code_is_superseded_and_lookup_follows(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        specs = self.family(explorer, ds_id)
        ledger = explorer.ledger
        ds = explorer.broker.dataset(ds_id)[0]
        again = variant(specs[0], window=95, evaluation={"minimum_useful_effect": 1.0})
        other_horizon = variant(specs[0], target={"horizon": 28})
        near = variant(specs[4], window=91)                # twin of a non-detection
        advice = lambda s, panel=None: M.lookup(ledger, s, panel)["advice"]
        self.assertEqual([advice(specs[0]), advice(again), advice(other_horizon),
                          advice(near, ds), advice(variant(specs[0], source="f5"), ds)],
                         ["duplicate", "excluded", "new", "near_duplicate", "new"])
        self.assertEqual(M.lookup(ledger, near, ds)["near"][0]["similarity"] > 0.99, True)
        # An exclusion of effects of 1.0 says nothing to someone who would call 0.001 useful.
        finer = variant(again, evaluation={"minimum_useful_effect": 0.001})
        self.assertEqual((advice(finer), M.lookup(ledger, again)["excluded"][0]["effect"]),
                         ("retry_allowed", 1.0))
        one = M.nulls(ledger)[0]
        self.assertEqual((M.more_information(one, 1493), M.more_information(one, 3000)),
                         (False, True))
        closed = M.close_family(ledger, "FAM", "completed", "No member survived the screen.")
        self.assertEqual((closed["nulls"], closed["promoted"], closed["counts"]["completed"]),
                         ({"excluded": 3, "not_detected": 3, "reopened": 0}, [], 6))
        with self.assertRaises(ValueError):
            M.close_family(ledger, "FAM", "completed", "again")
        with self.assertRaises(ValueError):
            C.note(ledger, "code_superseded", cause="no fingerprint named")
        fingerprint = one["code"]["compute_fingerprint"]
        C.note(ledger, "code_superseded", compute_fingerprint=fingerprint,
               cause="A missing price bar voided the per-bar series (probe D).")
        reopened = M.nulls(ledger)
        self.assertEqual({x["status"] for x in reopened}, {"reopened"})
        self.assertEqual((reopened[0]["reopen"][0]["condition"], reopened[0]["reopen"][0]["why"]),
                         (2, "code_superseded"))
        self.assertEqual((advice(again), M.lookup(ledger, again)["reopened"]),
                         ("retry_allowed", 5))             # the conditioned rule is another shape
        # Reopening is a new family that names the old one and inherits its exposure.
        with self.assertRaises(ValueError):
            C.open_family(explorer, "R0", "t", "q?", WHO, "adaptive",
                          reopens={"family": "NOPE", "condition": 2, "statement": "defect"})
        body = C.open_family(explorer, "R1", "t", "q?", WHO, "fixed", self.renamed(specs, "R1"),
                             reopens={"family": "FAM", "condition": 2, "statement": "defect"})
        self.assertEqual((body["reopens"]["family"], body["guard"]["status"],
                          body["guard"]["prior_exact"]), ("FAM", "exposed", 6))

    def test_exposure_counts_looks_by_concept_period_and_reserve_generation(self):
        ds_id = self.world()
        explorer, _ = self.engines()
        self.family(explorer, ds_id)
        ledger = explorer.ledger
        for outcome in ("replicated", "denied", "inconclusive"):
            ledger.append("access", {"generation": 1, "concept": "c1", "outcome": outcome})
        table = M.exposure(ledger)
        self.assertEqual(len(table["looks"]), 1)           # one concept, one target, one horizon
        row = table["looks"][0]
        self.assertEqual((row["dataset"], row["sources"], row["horizon"], row["trials"],
                          row["families"], row["first_t"], row["last_t"], row["verdicts"]),
                         (ds_id, ["f1"], 7, 6, ["FAM"], 29, EXPLORE - 9,
                          {"bounded_null": 3, "inconclusive": 3}))
        self.assertGreater(row["mde80"], 0)
        self.assertEqual(table["reserve"], [{"generation": 1, "concept": "c1", "granted": 2,
                                             "denied": 1}])


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class ContextPackTest(Lab):
    WORD, NUMBER = "CANARY-7f3a9c1e5b", 0.123456789123

    def test_canary_planted_in_reserve_zone_records_never_reaches_a_pack(self):
        ds_id = self.world("linear", beta=0.2)
        explorer, evaluator = self.engines()
        ledger = explorer.ledger
        explorer.measure(ds_id)
        specs = search.grid("F", ds_id, ("f1", "f2"), (7,))
        C.open_family(explorer, "F", "t", "q?", WHO, "fixed", specs)
        explorer.run_all(specs)
        key = self.screen(explorer, "F")["promoted"][0]
        candidate = explorer.freeze(key, {"note": self.WORD})["body"]["candidate"]
        evaluator.reserve_check(candidate, self.root / "vault")
        # Reserve-zone records, real and forged, and every free-text channel an author has.
        ledger.append("access", {"generation": 1, "concept": "c", "candidate": candidate,
                                 "outcome": self.WORD, "p_one_sided": self.NUMBER})
        C.open_family(evaluator, "EVAL", self.WORD, "q?", WHO, "adaptive")
        seen = evaluator.run(self.renamed(search.grid("EVAL", ds_id, ("f5",), (7,))[:1], "EVAL")[0])
        self.assertGreaterEqual(seen["result"]["data_scope"]["last_decision_t"], EXPLORE)
        C.note(ledger, "annotation", text=f"reserve said {self.WORD}")
        C.open_family(explorer, self.WORD, self.WORD, self.WORD, WHO, "adaptive")
        told = variant(specs[0], window=77, relabel=self.WORD)
        told.update(family=self.WORD, extensions={"hint": self.WORD, "p": self.NUMBER})
        told["hypothesis"] = {"statement": self.WORD, "expected_sign": "any",
                              "mechanism": self.WORD, "falsifier": self.WORD}
        told["features"][0]["name"] = told["signal"]["feature"] = "canary_7f3a9c1e5b"
        self.assertEqual(explorer.run(told)["status"], "completed")
        M.close_family(ledger, "F", "completed", f"closed after {self.WORD}")

        pack = M.context_pack(ledger)
        text = canonical(pack).decode()
        for secret in (self.WORD, "canary", repr(self.NUMBER), "replicated", "contradicted",
                       seen["trial_key"], repr(seen["result"]["result"]["timing_cov"]),
                       ledger.access[0]["detail_sha256"], ledger.access[0]["content_sha256"]):
            self.assertNotIn(secret.lower(), text.lower())
        self.assertEqual((len(pack["trials"]), len(pack["families"]), pack["format"]),
                         (len(specs) + 1, 2, M.PACK))       # structure of every exploration trial
        self.assertEqual(M.context_pack(ledger), pack)     # deterministic
        self.assertEqual({t["rule"]["target"]["horizon"] for t in pack["trials"]}, {7})
        self.assertEqual(M.context_pack(ledger, boundaries={ds_id: 100})["trials"], [])
        self.assertEqual(len(M.context_pack(ledger, limit=3)["trials"]), 3)
        # The self-check is not decoration: a builder that lets a protected value through fails.
        honest = M._rule
        M._rule = lambda n: {"leak": self.WORD, "target": n["target"]}
        try:
            with self.assertRaises(LedgerError):
                M.context_pack(ledger)
        finally:
            M._rule = honest


if __name__ == "__main__":
    unittest.main()
