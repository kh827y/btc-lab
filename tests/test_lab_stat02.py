"""STAT-02: candidate inference (lab.stat02), its null worlds, runner and admissibility matrix.

Permanent regression tests on small fixed seed sets. The measurements themselves are in
docs/lab/results/stat02/; these tests pin the properties the design rests on: the class of a
rule is computed from inputs only, the recursive randomisation recomputes the rule exactly, the
family test is the engine's sign-flip test when there is one tier, a member is admitted to a
family only if its own test is eligible, and admission fails closed.
"""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import engine as G
    from lab import evaluate as E
    from lab import inference as I
    from lab import markets as M
    from lab import sizemap as SZ
    from lab import stat02 as S
    from lab import stat02_engine as SE
    from lab import stat02_matrix as X
    from lab import stat02_run as R
    from lab import stat02_worlds as W
    from lab import stress_worlds as SW
    from lab import tournament as T
    from lab.access import Dataset

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "lab" / "results" / "stat02"


def head(ds, rows):
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)


def spec_of(name, rule, horizon):
    return next(n for n in R.specset(name) if n["extensions"]["rule"] == rule and n["target"]["horizon"] == horizon)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class ClassTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = SW.make("garch", 121_000_001, 2500)[0]

    def classify(self, n, ds=None):
        ds = ds or self.ds
        return S.classify(n, G.compute(n, ds), S.sources(n, ds))

    def test_three_classes_from_spec_and_inputs(self):
        self.assertEqual(self.classify(spec_of("stress", "trend_z200", 28))["class"], "price_path")
        self.assertEqual(self.classify(spec_of("stress", "fb98_z90", 28))["class"], "responsive")
        got = self.classify(spec_of("stress", "x90_z90", 28))
        self.assertEqual(got["class"], "exogenous")
        self.assertIsNone(got["reason"])
        # A column that is a function of the price but is not named as such responds to returns.
        self.assertEqual(self.classify(spec_of("stress", "value_low", 28))["class"], "responsive")

    def test_response_is_the_arithmetic_of_the_stat01_screen(self):
        n = spec_of("stress", "fb98_z90", 28)
        s = G.compute(n, self.ds)
        corr, lag, count = S.response(s["signal"], s["r"])
        reason = I.return_driven(n, s)
        self.assertIn(f"correlation {corr:+.2f}", reason)
        self.assertIn(f"the return {lag} bars earlier", reason)
        self.assertGreater(count, 2000)

    def test_a_transform_cannot_hide_a_response(self):
        # The signal of a lagged rule responds eleven bars late, beyond the lags inspected; the raw
        # column does not hide it. lab.inference.return_driven looks at the signal only.
        ds = M.make("market", 121_000_002, 2500)[0]
        n = next(x for x in M.families.family("market_grid") if x["title"] == "flow z90 lag10>0 h7")
        s = G.compute(n, ds)
        self.assertIsNone(I.return_driven(n, s))
        self.assertEqual(S.classify(n, s)["class"], "exogenous")
        self.assertEqual(S.classify(n, s, S.sources(n, ds))["class"], "responsive")

    def test_class_uses_inputs_only(self):
        # Changing every return after a decision cannot change the class of the rule up to there:
        # the class on a prefix equals the class computed from the prefix alone.
        n = spec_of("stress", "fb98_z90", 7)
        full = G.compute(n, self.ds)
        part = SZ.head_series(n, full, 1200)
        alone = G.compute(n, head(self.ds, 1200))
        a = S.classify(n, part, [x[:1200] for x in S.sources(n, self.ds)])
        b = S.classify(n, alone, S.sources(n, head(self.ds, 1200)))
        self.assertEqual((a["class"], round(a["response"], 12)), (b["class"], round(b["response"], 12)))

    def test_weak_and_delayed_responses_stay_unseen_and_are_documented_as_such(self):
        ds = W.make("endo", 121_000_003, 2500)[0]
        self.assertEqual(self.classify(spec_of("endo", "lag3_raw", 28), ds)["class"], "responsive")
        self.assertEqual(self.classify(spec_of("endo", "lag10_raw", 28), ds)["class"], "exogenous")
        self.assertEqual(self.classify(spec_of("endo", "x90_raw", 28), ds)["class"], "exogenous")


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class BatchTest(unittest.TestCase):
    def test_direct_design_never_has_fewer_batches_than_whole_blocks(self):
        for n_bars in (560, 1100, 2400, 3900):
            for need in (0.0, 17.0, 41.0, 56.0, 80.0, 125.0, 225.0, 400.0):
                q, length = S.batch_design(n_bars, need)
                q1, length1 = S.batch_design(n_bars, need, "i1")
                self.assertGreaterEqual(q, min(q1, S.CAP) if length1 >= need else 0, (n_bars, need))
                self.assertLessEqual(q, S.CAP)
                if q:
                    self.assertGreaterEqual(length, max(need, E.MIN_BATCH_ROWS), (n_bars, need))
        self.assertEqual(S.batch_design(2400, 125.0), (19, 126))        # whole blocks give 15 batches of 160
        self.assertEqual(S.batch_design(2400, 125.0, "i1"), (15, 160))

    def test_block_test_is_the_stat01_statistic_for_an_exogenous_rule(self):
        ds = SW.make("drift400", 121_000_004, 2500)[0]
        for rule, h in (("x90_z90", 7), ("x98_raw", 28), ("x50_z90", 56)):
            n = spec_of("stress", rule, h)
            tr = I.Trial(n, G.compute(n, ds))
            ours, theirs = S.block_test(tr, design="i1"), I.causal_block(tr)
            self.assertAlmostEqual(ours["t"], theirs["t"], 12)
            self.assertEqual((ours["q"], ours["eligible"]), (theirs["q"], theirs["admitted"]))

    def test_eligible_means_enough_batches_of_the_needed_length(self):
        ds = SW.make("garch", 121_000_005, 4000)[0]
        seen = set()
        for rows in (700, 2500, 4000):
            for n in R.specset("stress"):
                s = SZ.head_series(n, G.compute(n, ds), rows)
                if s["valid"].sum() < 100:
                    continue
                tr = I.Trial(n, s)
                if not tr.usable:
                    continue
                res = S.block_test(tr)
                ok = res["q"] >= S.Q_MIN and res["batch_bars"] >= res["need"]
                self.assertEqual(res["eligible"], ok, n["title"])
                self.assertEqual(res["eligible"], not res["reasons"])
                seen.add(res["eligible"])
        self.assertEqual(seen, {True, False})

    def test_a_rule_that_follows_returns_is_computed_not_excluded(self):
        ds = SW.make("garch", 121_000_006, 2500)[0]
        n = spec_of("stress", "fb98_z90", 7)
        tr = I.Trial(n, G.compute(n, ds))
        self.assertFalse(I.causal_block(tr)["admitted"])
        self.assertIn("return-driven", I.causal_block(tr)["reasons"][0])
        self.assertTrue(S.block_test(tr)["eligible"])

    def test_paths_that_stay_excluded(self):
        ds = SW.make("garch", 121_000_007, 2500)[0]
        for n in SZ.stress_specs():
            if n["extensions"]["class"] in R.SKIP:
                tr = I.Trial(n, G.compute(n, ds))
                if tr.usable:
                    self.assertTrue(S.path_reasons(tr), n["title"])
                    self.assertFalse(S.admission(tr, {"class": "exogenous", "quiet": True}, matrix={})["eligible"])


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class RecursiveFlipTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = head(SW.make("garch", 121_000_008, 1200)[0], 1200)
        cls.specs = [n for n in R.specset("price") if n["target"]["horizon"] in (7, 28)]

    def test_paths_keep_sizes_and_the_first_is_the_data(self):
        price = self.ds.columns["close"]
        paths = S.flip_paths(price, 5, 3)
        self.assertTrue(np.allclose(paths[0], price, rtol=1e-12))
        r = np.diff(np.log(price))
        for p in paths[1:]:
            dev = np.diff(np.log(p)) - r.mean()
            self.assertTrue(np.allclose(np.abs(dev), np.abs(r - r.mean()), atol=1e-12))
            self.assertFalse(np.allclose(dev, r - r.mean()))
        self.assertTrue(np.array_equal(paths, S.flip_paths(price, 5, 3)))
        self.assertFalse(np.array_equal(paths, S.flip_paths(price, 5, 4)))
        gap = price.copy()
        gap[100] = np.nan
        self.assertIsNone(S.flip_paths(gap, 5, 3))                     # nothing is interpolated

    def test_row_zero_is_the_observed_statistic_and_rules_are_recomputed(self):
        T_, usable = S.recursive_flip(self.specs, self.ds, 9, 1)
        self.assertEqual(T_.shape, (10, len(self.specs)))
        for k, n in enumerate(self.specs):
            tr = I.Trial(n, G.compute(n, self.ds))
            if usable[k]:
                self.assertAlmostEqual(T_[0, k], S.bar_t(tr), 12)
        self.assertTrue(usable.any())
        # Each row is the statistic of the rule on that path, computed by the engine.
        path = S.flip_paths(self.ds.columns["close"], 9, 1)[4]
        one = Dataset(self.ds.id, self.ds.t, dict(self.ds.columns, close=path), self.ds.meta)
        k = int(np.flatnonzero(usable)[0])
        self.assertAlmostEqual(T_[4, k], S.bar_t(I.Trial(self.specs[k], G.compute(self.specs[k], one))), 12)

    def test_only_functions_of_the_price_are_recomputed(self):
        mixed = [spec_of("stress", "x90_z90", 7), spec_of("stress", "trend_z200", 7)]
        _, usable = S.recursive_flip(mixed, self.ds, 3, 0)
        self.assertEqual(list(usable), [False, True])

    def test_p_values_and_standardised_statistic(self):
        T_ = np.array([[2.0, -3.0], [0.0, 0.0], [1.0, -1.0], [-1.0, 1.0], [3.0, 0.5]])
        out = S.flip_summary(T_)
        self.assertEqual(list(out["p_upper"]), [0.4, 1.0])
        self.assertEqual(list(out["p_lower"]), [0.8, 0.2])
        self.assertEqual(list(out["p_two"]), [0.8, 0.4])
        null = T_[1:, 0]
        self.assertAlmostEqual(out["t"][0], (2.0 - null.mean()) / null.std(ddof=1))
        p, z = S.flip_max(T_)
        self.assertTrue((p >= np.minimum(1.0, out["p_two"] / 2)).all())   # the maximum is never easier
        self.assertEqual(len(z), 2)

    def test_size_on_a_small_fixed_set_of_null_worlds(self):
        # B1 rejects the trend rule in the unfavourable tail in about 15% of null worlds (probe A).
        n = spec_of("stress", "trend_z200", 28)
        low = up = count = 0
        for seed in range(121_000_100, 121_000_160):
            ds = head(SW.make("garch", seed, 700)[0], 700)
            out = S.flip_summary(S.recursive_flip([n], ds, 39, seed)[0])
            if np.isfinite(out["t"][0]):
                count += 1
                low += out["p_lower"][0] <= 0.05
                up += out["p_upper"][0] <= 0.05
        self.assertGreater(count, 50)
        self.assertLessEqual(low, 8)            # 13% of 60: far above nominal, far below B1 on these rules
        self.assertLessEqual(up, 8)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class FamilyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = SW.make("garch", 121_000_009, 2500)[0]
        cls.fast = [n for n in R.specset("stress") if n["extensions"]["rule"] in ("x50_z90", "x90_z90", "x50_raw")
                    and n["target"]["horizon"] == 7]
        cls.mixed = R._family_specs("stressmap")

    def run_family(self, specs, ds=None, **options):
        ds = ds or self.ds
        series = [G.compute(n, ds) for n in specs]
        keep = [i for i, s in enumerate(series) if s["valid"].sum() >= 100 and s["p"][s["valid"]].std() > 0]
        specs, series = [specs[i] for i in keep], [series[i] for i in keep]
        return specs, series, S.family_test(specs, series, ds, 499, 7, **options)

    def test_tier_ladder(self):
        self.assertEqual([S.tier_length(x) for x in (0.0, 40.0, 40.1, 80.0, 81.0, 300.0)], [40, 40, 80, 80, 160, 320])

    def test_one_tier_is_the_sign_flip_test_of_the_engine(self):
        specs, series, res = self.run_family(self.fast)
        self.assertEqual(res["tiers"], {40: len(specs)})
        trials = [I.Trial(n, s) for n, s in zip(specs, series)]
        lo, hi = min(t.lo for t in trials), max(t.hi for t in trials)
        D = np.zeros((hi - lo, len(trials)))
        for k, tr in enumerate(trials):
            D[tr.lo - lo:tr.hi - lo, k] = I.causal_bars(tr)
        q = min(S.CAP, len(D) // 40)
        want = E.sign_flip_max_t(E.batch_matrix(D[:q * (len(D) // q)], q), 499, 7)
        self.assertTrue(np.allclose(res["p_adj"], want["p_adj"]))
        self.assertTrue(np.allclose(res["t"], want["t"]))
        self.assertTrue(res["admitted"].all())

    def test_tiers_share_the_level_by_size(self):
        specs, series, res = self.run_family(self.mixed)
        self.assertGreater(len(res["tiers"]), 1)
        admitted = res["admitted"]
        self.assertTrue(admitted.any() and not admitted.all())
        for want in sorted(set(res["length"][admitted])):
            members = np.flatnonzero(admitted & (res["length"] == want))
            _, _, alone = self.run_family([specs[k] for k in members])
            ok = alone["admitted"]
            scale = admitted.sum() / len(members)
            # Judged alone the tier has the same batches; inside the family its p-values are
            # multiplied by (admitted members / members of the tier).
            self.assertTrue(np.allclose(res["p_adj"][members][ok], np.minimum(1.0, alone["p_adj"][ok] * scale)))
        self.assertTrue((res["p_adj"][~admitted] == 1.0).all())

    def test_family_admission_implies_an_eligible_single_test(self):
        for ds in (self.ds, head(self.ds, 1200), SW.make("drift400", 121_000_010, 4000)[0]):
            specs, series, res = self.run_family(self.mixed, ds)
            for k in np.flatnonzero(res["admitted"]):
                one = S.block_test(I.Trial(specs[k], series[k]))
                self.assertTrue(one["eligible"], specs[k]["title"])
                self.assertGreaterEqual(res["length"][k], one["need"])
            for k in np.flatnonzero(~res["admitted"]):
                self.assertIsNotNone(res["reasons"][k], specs[k]["title"])

    def test_a_member_that_covers_little_of_the_calendar_is_not_admitted(self):
        ds = M.make("market", 121_000_011, 2500)[0]
        late = dict(ds.columns)
        late["late"] = late["late"].copy()
        late["late"][:2000] = np.nan                       # the column starts 80% into the sample
        ds = Dataset(ds.id, ds.t, late, ds.meta)
        specs = [n for n in M.families.family("market_grid_exogenous") if n["target"]["horizon"] == 7
                 and n["signal"]["kind"] == "feature" and not n["condition"]]
        specs, series, res = self.run_family(specs, ds)
        for k, n in enumerate(specs):
            if n["extensions"]["sources"] == ["late"]:
                self.assertFalse(res["admitted"][k])
                self.assertIn("live in", res["reasons"][k])
        self.assertTrue(res["admitted"].any())

    def test_members_that_follow_returns_are_tested_two_sided(self):
        specs = [n for n in self.mixed if n["extensions"]["rule"] in ("fb98_z90", "x90_z90")
                 and n["target"]["horizon"] == 7]
        series = [G.compute(n, self.ds) for n in specs]
        two = S.family_test(specs, series, self.ds, 499, 7)
        one = S.family_test(specs, series, self.ds, 499, 7, sides=[1.0, 1.0])
        k = next(i for i, n in enumerate(specs) if n["extensions"]["rule"] == "fb98_z90")
        self.assertEqual(one["classes"][k], "responsive")
        relaxed = S.family_test(specs, series, self.ds, 499, 7, sides=[1.0, 1.0], two_sided=())
        self.assertNotEqual(one["p_adj"][k], relaxed["p_adj"][k])
        self.assertEqual(two["classes"], one["classes"])

    def test_screen_and_common_calendar_reproduce_the_stat01_family_as_options(self):
        specs, series, res = self.run_family(self.mixed, exclude=("responsive", "price_path"))
        for k, c in enumerate(res["classes"]):
            if c != "exogenous":
                self.assertFalse(res["admitted"][k])
                self.assertIn("takes no part", res["reasons"][k])
        _, _, common = self.run_family(self.fast + [spec_of("stress", "x98_raw", 28)], common=True)
        self.assertEqual(len(set(common["length"][common["length"] > 0])), 1)

    def test_recursive_tier_judges_price_path_members(self):
        specs = [spec_of("stress", r, 7) for r in ("trend_z200", "mom_ret90", "x90_z90", "x50_z90")]
        series = [G.compute(n, self.ds) for n in specs]
        res = S.family_test(specs, series, self.ds, 499, 7, recursive=19)
        self.assertEqual(list(res["length"][:2]), [-1, -1])
        self.assertTrue(res["admitted"].all())
        self.assertTrue((res["p_adj"][:2] >= 2 / 20).all())     # two members share half of the level each


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class AdmissionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds = SW.make("garch", 121_000_012, 2500)[0]
        cls.n = spec_of("stress", "x90_z90", 7)
        cls.tr = I.Trial(cls.n, G.compute(cls.n, cls.ds))
        cls.cls = S.classify(cls.n, cls.tr.series, S.sources(cls.n, cls.ds))

    def test_cell_keys_round_towards_the_harder_cell(self):
        self.assertEqual(S.cell_key("exogenous", 7, 2400, 30.0), "exogenous|h7|bars2000|tau32")
        self.assertEqual(S.cell_key("exogenous", 8, 1999, 32.1), "exogenous|h28|bars1000|tau64")
        self.assertEqual(S.cell_key("price_path", 28, 600), "price_path|h28|bars500")
        self.assertIsNone(S.cell_key("exogenous", 120, 2400, 30.0))         # horizon beyond the map
        self.assertIsNone(S.cell_key("exogenous", 7, 200, 30.0))            # sample below the map
        self.assertIsNone(S.cell_key("responsive", 7, 2400, 900.0))         # memory beyond the map
        self.assertIsNone(S.cell_key("exogenous", 7, 2400, None))

    def test_admission_fails_closed(self):
        test = S.block_test(self.tr, self.cls)
        key = S.cell_key("exogenous", 7, self.tr.hi - self.tr.lo, test["tau"])
        self.assertTrue(test["eligible"])
        for matrix, status in (({}, "unmapped"), ({key: {"one_sided": "failed"}}, "failed"),
                               ({key: {"one_sided": "incomplete"}}, "incomplete"),
                               ({key: {"two_sided": "validated"}}, "unmapped")):
            got = S.admission(self.tr, self.cls, matrix=matrix)
            self.assertTrue(got["eligible"])
            self.assertFalse(got["validated"])
            self.assertEqual(got["status"], status)
            self.assertIn(key, got["reasons"][-1])
        ok = {key: {"one_sided": "validated", "two_sided": "failed"}}
        self.assertTrue(S.admission(self.tr, self.cls, matrix=ok)["validated"])
        self.assertFalse(S.admission(self.tr, self.cls, "two_sided", matrix=ok)["validated"])

    def test_eligibility_is_separate_from_validation(self):
        n = spec_of("stress", "x999_raw", 90)
        ds = head(self.ds, 700)
        tr = I.Trial(n, G.compute(n, ds))
        got = S.admission(tr, S.classify(n, tr.series, S.sources(n, ds)), matrix={})
        self.assertFalse(got["eligible"])
        self.assertEqual(got["status"], "not_eligible")
        self.assertIn("effective sample", got["reasons"][0])

    def test_a_missing_matrix_file_admits_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(S.load_matrix(Path(tmp) / "absent.json"), {})
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not json", "utf-8")
            self.assertEqual(S.load_matrix(bad), {})

    def test_matrix_takes_the_worst_measurement_of_a_cell(self):
        def cell(n, up, lo, two, tau=30.0, bars=2400.0):
            return {"class": "c", "true_null": True, "methods": {},
                    "by_class": {"exogenous": [n, n, 0.0, up, lo, two, tau * n, bars * n]}}
        report = {"suite": "report", "code_sha256": "x", "seed_range": [0, 1], "scale": 1.0, "sections": {"map": {
            "cells": {f"w{i}|r|h7|rows2500": cell(3000, 150, 150, 150) for i in range(4)}}}}
        got = X.build(report)["cells"]["exogenous|h7|bars2000|tau32"]
        self.assertEqual((got["one_sided"], got["two_sided"], len(got["worlds"])), ("validated", "validated", 4))
        report["sections"]["map"]["cells"]["w4|r|h7|rows2500"] = cell(3000, 240, 150, 150)     # 8% in one tail
        self.assertEqual(X.build(report)["cells"]["exogenous|h7|bars2000|tau32"]["one_sided"], "failed")
        report["sections"]["map"]["cells"]["w4|r|h7|rows2500"] = cell(1500, 75, 75, 75)        # too few simulations
        self.assertEqual(X.build(report)["cells"]["exogenous|h7|bars2000|tau32"]["one_sided"], "incomplete")
        del report["sections"]["map"]["cells"]["w4|r|h7|rows2500"], report["sections"]["map"]["cells"]["w3|r|h7|rows2500"]
        self.assertEqual(X.build(report)["cells"]["exogenous|h7|bars2000|tau32"]["one_sided"], "incomplete")  # 3 worlds

    def test_criterion_b(self):
        self.assertEqual(X.judge(3000, 150, 150, 150, 0.0), ("validated", "validated"))
        self.assertEqual(X.judge(3000, 200, 100, 150, 0.0)[0], "failed")           # 6.7%: upper bound 7.6%
        self.assertEqual(X.judge(3000, 150, 150, 150, 330.0)[0], "failed")         # mean t 0.11
        self.assertEqual(X.judge(3000, 200, 100, 150, 330.0)[1], "validated")      # two-sided use only
        self.assertEqual(X.judge(1999, 100, 100, 100, 0.0), ("incomplete", "incomplete"))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class RunnerTest(unittest.TestCase):
    def test_worlds_are_deterministic_null_and_in_their_own_namespace(self):
        for kind in W.KINDS:
            a, truth = W.make(kind, 121_000_013, 800)
            b, _ = W.make(kind, 121_000_013, 800)
            c, _ = W.make(kind, 121_000_014, 800)
            self.assertTrue(all(np.array_equal(a.columns[k], b.columns[k], equal_nan=True) for k in a.columns))
            self.assertFalse(np.array_equal(a.columns["close"], c.columns["close"]))
            self.assertFalse(truth["returns_predictable"])
            self.assertEqual(truth["sources"], [])
        self.assertEqual((W.NAMESPACE, S.NAMESPACE), (121, 121))

    def test_seed_blocks_are_disjoint_and_inside_the_namespace(self):
        tune, report = S.SEEDS["tune"], S.SEEDS["report"]
        self.assertEqual((tune, report), (121_000_000, 121_600_000))
        last_plan = R.BLOCK * len(R.PLAN)
        cells = sum(len([c for c in T.dev_cells() if c["mode"] == "family" and c["id"].startswith(p)])
                    for p, *_ in R.TOURNAMENT)
        last_tour = R.TOUR_FIRST + R.TOUR_STEP * cells
        self.assertLess(last_plan, R.TOUR_FIRST)                    # sections end before the tournament cells
        self.assertLess(tune + last_tour, report)                   # tuning ends before reporting starts
        self.assertLess(report + last_tour, 122_000_000)            # and reporting stays inside namespace 121
        for _, _, _, tune_sims, report_sims in R.PLAN:
            self.assertLessEqual(max(tune_sims, report_sims), R.BLOCK)
        for _, tune_sims, report_sims, _ in R.TOURNAMENT:
            self.assertLessEqual(max(tune_sims, report_sims), R.TOUR_STEP)
        names = [p[0] for p in R.PLAN]
        self.assertEqual(len(names), len(set(names)))

    def test_single_worker_is_deterministic_and_counts_three_rates(self):
        task = ("stress", "garch", [121_000_015, 121_000_016], 0.0, "stress", (700, 2500), 2500, ("b1", "i1", "s2"))
        acc, aux, by = R.single_chunk(task)
        again = R.single_chunk(task)
        self.assertTrue(np.array_equal(acc, again[0]) and np.array_equal(by, again[2]))
        usable, eligible = acc[..., R.FIELDS.index("usable")], acc[..., R.FIELDS.index("eligible")]
        self.assertTrue((eligible <= usable).all())
        self.assertTrue((acc[..., R.FIELDS.index("upper")] <= acc[..., R.FIELDS.index("upper_any")]).all())
        specs = R.specset("stress")
        i = next(k for k, n in enumerate(specs) if n["title"] == "fb98_z90 h7")
        self.assertEqual(acc[i, 1, 1, 1], 0)                        # STAT-01 does not admit it
        self.assertEqual(acc[i, 1, 2, 1], 2)                        # the candidate computes and admits it
        self.assertEqual(by[i, 1, S.CLASSES.index("responsive"), 0], 2)
        self.assertEqual(by.sum(axis=2)[..., 0].tolist(), acc[:, :, 2, 0].tolist())

    def test_family_worker_counts(self):
        task = ("lab", "linear", [121_000_017, 121_000_018], 0.12, "grid", 2500, 2500, ("b1", "i1", "tier"))
        acc = R.family_chunk(task)
        self.assertEqual(acc.shape, (3, len(R.FAMILY_FIELDS)))
        self.assertTrue((acc[:, 0] == 2).all())
        self.assertTrue((acc[:, R.FAMILY_FIELDS.index("true_members")] > 0).all())
        self.assertTrue(np.array_equal(acc, R.family_chunk(task)))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class PipelineTest(unittest.TestCase):
    def test_positive_control_keeps_the_existing_requirement(self):
        # The requirement and the tuning worlds of tests/test_lab_markets_effects.py: more than 80% of
        # the worlds with a planted effect of ideal Sharpe 3 yield a true claim. The I1 candidate
        # finds none; without the response screen and with tiers the candidate does.
        cell = next(c for c in T.dev_cells() if c["id"] == "effect/linear@3")
        scores = T.run_cell(dict(cell, sims=40), "lab.stat02:pipeline", "tune")[0]
        own = scores["levels"]["own"]
        self.assertGreater(own["any_true"]["rate"], 0.8)
        self.assertGreater(scores["top_claim"]["true"]["rate"], 0.8)
        screened = T.run_cell(dict(cell, sims=40), "lab.stat02:pipeline_screen", "tune")[0]
        self.assertLess(screened["levels"]["own"]["any_true"]["rate"], 0.2)     # the screen alone removes it

    def test_pipeline_names_resolve_and_unknown_ones_do_not(self):
        for name in S.VARIANTS:
            self.assertTrue(callable(T.pipeline(f"lab.stat02:{name}")))
        with self.assertRaises(AttributeError):
            T.pipeline("lab.stat02:pipeline_missing")

    def test_single_rule_uses_the_recursive_test_for_price_rules(self):
        ds = head(SW.make("garch", 121_000_019, 1200)[0], 1200)
        specs = [spec_of("stress", "trend_z200", 7), spec_of("stress", "x90_z90", 7)]
        rule = S.single(0.10, reps=19)
        for n in specs:
            out = rule([n], [G.compute(n, ds)], ds, 5)
            self.assertEqual(len(out["p_adj"]), 1)
            self.assertTrue(0.0 < out["p_adj"][0] <= 1.0)
        out = rule([specs[0]], [G.compute(specs[0], ds)], ds, 5)
        self.assertAlmostEqual(out["p_adj"][0] * 20, round(out["p_adj"][0] * 20), 9)   # a rank among 20 paths


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class EngineAdapterTest(unittest.TestCase):
    """lab.stat02_engine: the calls of the unapplied core.patch. lab.engine does not import it."""
    @classmethod
    def setUpClass(cls):
        cls.ds = SW.make("garch", 121_000_021, 1200)[0]

    def test_single_test_reports_the_statistic_and_fails_closed_per_use(self):
        n = spec_of("stress", "x90_z90", 7)
        series = G.compute(n, self.ds)
        got = SE.single_test(n, self.ds, series, matrix={})
        self.assertEqual((got["class"], got["method"]), ("exogenous", "block_test"))
        self.assertTrue(got["eligible"])                                    # computable is not admitted
        self.assertEqual(got["admitted"], {"one_sided": False, "two_sided": False})
        for use in S.USES:
            self.assertIn(got["cell"], got["reasons"][use][-1])
        self.assertAlmostEqual(got["p_upper"] + got["p_lower"], 1.0, 9)
        matrix = {got["cell"]: {"one_sided": "failed", "two_sided": "validated"}}
        self.assertEqual(SE.single_test(n, self.ds, series, matrix=matrix)["admitted"],
                         {"one_sided": False, "two_sided": True})

    def test_a_price_path_rule_is_randomised_recursively_and_replays(self):
        n = spec_of("stress", "trend_z200", 7)
        series = G.compute(n, self.ds)
        got = SE.single_test(n, self.ds, series, matrix={}, reps=19)
        self.assertEqual((got["class"], got["method"], got["q"], got["paths"]),
                         ("price_path", "recursive_flip", None, 19))
        self.assertAlmostEqual(got["p_two"] * 20, round(got["p_two"] * 20), 9)   # a rank among 20 paths
        self.assertFalse(any(got["admitted"].values()))
        self.assertEqual(got, SE.single_test(n, self.ds, series, matrix={}, reps=19))   # seed from spec and data

    def test_family_evaluation_gives_one_record_per_member(self):
        specs = [spec_of("stress", rule, 7) for rule in ("x90_z90", "fb98_z90", "trend_z200")]
        rows, record = SE.family_evaluation(specs, [G.compute(n, self.ds) for n in specs], self.ds, 199, 3)
        self.assertEqual([r["rule_class"] for r in rows], ["exogenous", "responsive", "price_path"])
        self.assertEqual(record["members"], sum(r["admitted"] for r in rows))
        for r in rows:
            self.assertTrue(0.0 < r["p_sign_flip"] <= 1.0)
            self.assertEqual(r["admitted"], r["reason"] is None)
        self.assertEqual(record["p_global"], min(r["p_sign_flip"] for r in rows))


@unittest.skipUnless(HAVE and (RESULTS / "admissibility.json").is_file(), "no committed STAT-02 matrix")
class CommittedResultsTest(unittest.TestCase):
    def test_matrix_is_rebuilt_from_the_committed_report(self):
        report = json.loads((RESULTS / "report.json").read_text("utf-8"))
        saved = json.loads((RESULTS / "admissibility.json").read_text("utf-8"))
        self.assertEqual(X.build(report)["cells"], saved["cells"])
        self.assertEqual(report["seed_range"][0], S.SEEDS["report"])
        self.assertEqual(report["scale"], 1.0)

    def test_every_validated_cell_meets_its_criterion_in_every_world(self):
        report = json.loads((RESULTS / "report.json").read_text("utf-8"))
        cells = json.loads((RESULTS / "admissibility.json").read_text("utf-8"))["cells"]
        for m in X.measurements(report):
            cell = cells.get(m["cell"])
            if cell and cell["one_sided"] == "validated":
                self.assertGreaterEqual(m["eligible"], 2000, m)
                self.assertLessEqual(X.upper(round(m["upper"] * m["eligible"]), m["eligible"]), 0.075, m)
                self.assertLessEqual(X.upper(round(m["lower"] * m["eligible"]), m["eligible"]), 0.075, m)
                self.assertLessEqual(abs(m["mean_t"]), 0.1, m)


if __name__ == "__main__":
    unittest.main()
