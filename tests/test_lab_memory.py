"""MEM-01: declaration guard, campaigns, fingerprints, null records, context packs.

Synthetic worlds only. Needs the lab dependencies (requirements-lab.txt).
"""
import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import campaign as C
    from lab import engine as G
    from lab import search, worlds
    from lab.access import Broker, materialize, zone_manifest
    from lab.ledger import Ledger

N, EXPLORE = 2000, 1500
FEATURES = ("f1", "f2", "f5")
WHO = {"kind": "human", "id": "test"}


class Lab(unittest.TestCase):
    """One temporary laboratory: snapshots, a ledger, an explorer and an evaluator."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def world(self, kind="null_garch", beta=0.0, seed=7):
        ds, _ = worlds.make_world(kind, seed, N, beta)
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


if __name__ == "__main__":
    unittest.main()
