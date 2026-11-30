"""STAT-05: conditional randomisation of the feature (lab.stat05) behind the P1 method adapter.

Permanent regression tests on small fixed seed sets (seeds 900 000 - 900 999 of namespace 129, the
unit-test block of docs/lab/results/stat05/SEEDS.md). The measurements are in
docs/lab/results/stat05/; these tests pin the properties the method rests on: a column is
reproduced exactly from its model, a surrogate changes nothing but the column's own innovations,
the engine computes every surrogate, a rule with nothing of its own to randomise is refused, the
adapter has the call shapes of ICD-H, and one missing price changes a trial only locally.
"""
import importlib.util
import unittest
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import engine as G
    from lab import sizemap as SZ
    from lab import stat02 as S
    from lab import stat05 as X
    from lab import stat05_engine as XE
    from lab import stress_worlds as SW
    from lab.access import Dataset

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "lab" / "results" / "stat05"
SEED = 900_000


def spec(rule, horizon):
    return next(n for n in SZ.stress_specs()
                if n["extensions"]["rule"] == rule and n["target"]["horizon"] == horizon)


def world(seed, rows=700, kind="garch"):
    return SW.make(kind, X.world_seed(seed), rows)[0]


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class SeedTest(unittest.TestCase):
    def test_world_seeds_stay_inside_the_declared_range(self):
        self.assertEqual(X.world_seed(0), 129_000_000_000)
        self.assertLess(X.world_seed(10 ** 9 - 1), 2 ** 52)
        for bad in (-1, 10 ** 9):
            with self.assertRaises(ValueError):
                X.world_seed(bad)

    def test_declaration_names_the_streams_and_blocks_the_code_uses(self):
        text = (RESULTS / "SEEDS.md").read_text("utf-8")
        for name, stream in X.STREAM.items():
            self.assertIn(f"| {stream} | `{name}` |", text)
        self.assertIn("129 000 000 000 + s", text)
        self.assertEqual(X.NAMESPACE, 129)

    def test_signs_are_a_function_of_namespace_stream_and_seed(self):
        a, b = X.signs(5, 40, SEED), X.signs(5, 40, SEED)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, X.signs(5, 40, SEED, "family")))
        self.assertTrue(set(np.unique(a)) <= {-1.0, 1.0})


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class ColumnModelTest(unittest.TestCase):
    def setUp(self):
        self.ds = world(SEED + 1)
        self.r = X.bar_returns(self.ds.columns["close"])

    def test_unchanged_signs_reproduce_the_column_exactly(self):
        for col in ("x90", "fb98", "x995"):
            part = X.exogenous_part(self.ds.columns[col], self.r)
            self.assertTrue(part["ok"], col)
            same = X.surrogates(self.ds.columns[col], part, np.ones((2, 700)))
            self.assertTrue(np.allclose(same, self.ds.columns[col][None, :], rtol=0, atol=1e-9), col)

    def test_a_surrogate_keeps_the_first_bars_and_differs_afterwards(self):
        part = X.exogenous_part(self.ds.columns["x90"], self.r)
        sur = X.surrogates(self.ds.columns["x90"], part, X.signs(3, 700, SEED + 1))
        first = int(np.flatnonzero(part["xi"])[0])
        self.assertTrue(np.array_equal(sur[:, :first], np.tile(self.ds.columns["x90"][:first], (3, 1))))
        self.assertGreater(np.abs(sur[:, first:] - self.ds.columns["x90"][first:]).max(), 0.1)

    def test_the_response_to_returns_is_found_and_left_out_of_the_own_innovations(self):
        # fb98: the shock has correlation 0.8 with the same day's return shock, so 36% is its own.
        own = X.exogenous_part(self.ds.columns["fb98"], self.r)
        free = X.exogenous_part(self.ds.columns["x98"], self.r)
        self.assertTrue(0.25 < own["share"] < 0.5, own["share"])
        self.assertGreater(free["share"], 0.9)
        d = X.return_terms(self.r)[0]
        self.assertLess(abs(np.corrcoef(own["xi"][50:], d[50:])[0, 1]), 0.01)

    def test_columns_that_cannot_be_randomised_are_refused_with_the_reason(self):
        x = self.ds.columns["x90"].copy()
        cases = {"moves in steps": self.ds.columns["state"], "constant": np.ones(700),
                 "no observed value": np.full(700, np.nan), "150 are needed": x[:100]}
        gap = x.copy()
        gap[300] = np.nan
        cases["a gap inside"] = gap
        close = np.log(self.ds.columns["close"])
        cases["too little of its own"] = close - np.concatenate([[close[0]], close[:-1]]) * 0.5
        for word, col in cases.items():
            part = X.exogenous_part(col, self.r[:len(col)])
            self.assertFalse(part["ok"], word)
            self.assertIn(word, part["reason"])
            self.assertFalse(np.any(part["xi"]))

    def test_a_column_may_start_late(self):
        x = self.ds.columns["x90"].copy()
        x[:200] = np.nan
        part = X.exogenous_part(x, self.r)
        self.assertTrue(part["ok"])
        self.assertEqual(part["start"], 200)
        self.assertFalse(np.any(part["xi"][:200]))


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class TestTest(unittest.TestCase):
    def setUp(self):
        self.ds = world(SEED + 2)
        self.eta = X.signs(59, 700, SEED + 2)

    def run_one(self, rule, h, ds=None):
        ds = ds or self.ds
        n = spec(rule, h)
        return n, G.compute(n, ds), X.test(n, ds, G.compute(n, ds), self.eta)

    def test_an_exogenous_and_a_responsive_rule_are_judged(self):
        for rule in ("x90_z90", "fb98_raw"):
            _, _, res = self.run_one(rule, 28)
            self.assertTrue(res["eligible"], rule)
            reps = res["reps"]                  # the surrogate columns on which the rule is usable
            self.assertTrue(X.MIN_LIVE <= reps <= 59)
            for key in ("p_upper", "p_lower"):
                self.assertTrue(1 / (reps + 1) <= res[key] <= 1.0)
            self.assertAlmostEqual(res["p_upper"] + res["p_lower"], 1 + 1 / (reps + 1), places=9)
            self.assertEqual(res["p_two"], min(1.0, 2 * min(res["p_upper"], res["p_lower"])))

    def test_the_observed_statistic_is_the_correlation_of_position_and_forward_return(self):
        n, s, res = self.run_one("x90_z90", 28)
        v = s["valid"]
        self.assertAlmostEqual(res["stat"], float(np.corrcoef(s["p"][v], s["y"][v])[0, 1]), places=10)
        self.assertAlmostEqual(res["stat"] * s["p"][v].std() * s["y"][v].std(),
                               float(G.decision_series(s).mean()), places=12)

    def test_a_price_path_rule_and_a_hidden_price_column_are_refused(self):
        ds = world(SEED + 2, 2500)
        for rule in ("trend_z200", "mom_ret90", "value_low"):
            n = spec(rule, 28)
            res = X.test(n, ds, G.compute(n, ds), X.signs(59, 2500, SEED + 2))
            if res["reasons"] == ["no usable rows"]:
                continue
            self.assertFalse(res["eligible"], rule)
            self.assertEqual(res["reasons"][-1], X.DOMAIN)
            self.assertEqual((res["p_upper"], res["p_lower"], res["p_two"]), (1.0, 1.0, 1.0))

    def test_sharing_positions_between_horizons_changes_no_number(self):
        specs = [spec(rule, h) for rule in ("x90_z90", "fb98_raw", "x90_z90_in_state") for h in (7, 28, 90)]
        series = [G.compute(n, self.ds) for n in specs]
        many = X.test_many(specs, self.ds, series, self.eta)
        for n, s, got in zip(specs, series, many):
            alone = X.test(n, self.ds, s, self.eta)
            for key in ("t", "p_upper", "p_lower", "stat", "reps", "eligible"):
                self.assertEqual(got[key], alone[key], (n["title"], key))

    def test_the_test_is_deterministic_and_depends_on_the_signs(self):
        _, _, a = self.run_one("fb98_raw", 28)
        _, _, b = self.run_one("fb98_raw", 28)
        self.assertEqual(a, b)
        n = spec("fb98_raw", 28)
        c = X.test(n, self.ds, G.compute(n, self.ds), X.signs(59, 700, SEED + 3))
        self.assertNotEqual(a["t"], c["t"])
        self.assertEqual(a["stat"], c["stat"])

    def test_one_missing_price_changes_a_trial_only_locally(self):
        n = spec("x90_z90", 7)
        cols = dict(self.ds.columns)
        cols["close"] = cols["close"].copy()
        cols["close"][300] = np.nan
        cut = Dataset(self.ds.id, self.ds.t, cols, self.ds.meta)
        full, part = G.compute(n, self.ds), G.compute(n, cut)
        _, ok_full = X.label(n, full)
        _, ok_cut = X.label(n, part)
        lost = np.flatnonzero(ok_full & ~ok_cut)
        # Decisions whose holding period (bars t+2 .. t+8) contains bar 300 or 301, the two bars without a return.
        self.assertTrue(set(lost) <= set(range(291, 301)))
        self.assertFalse((ok_cut & ~ok_full).any())
        a, b = X.test(n, self.ds, full, self.eta), X.test(n, cut, part, self.eta)
        self.assertTrue(b["eligible"])
        self.assertLess(abs(a["stat"] - b["stat"]), 0.02)
        model = X.exogenous_part(cut.columns["x90"], X.bar_returns(cut.columns["close"]))
        whole = X.exogenous_part(self.ds.columns["x90"], X.bar_returns(self.ds.columns["close"]))
        fixed = np.flatnonzero((model["xi"] == 0) & (whole["xi"] != 0))
        self.assertTrue(set(fixed) <= set(range(300, 300 + X.OPTIONS["near"] + 1)), fixed)


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.ds = world(SEED + 4)

    def test_single_test_has_the_shape_of_icd_h(self):
        n = spec("fb98_raw", 28)
        s = G.compute(n, self.ds)
        out = XE.single_test(n, self.ds, s, reps=59)
        for key in ("class", "method", "t", "p_two", "p_upper", "p_lower", "eligible", "coords", "reasons"):
            self.assertIn(key, out)
        self.assertIn(out["class"], S.CLASSES)
        self.assertEqual(set(out["coords"]), {"horizon", "bars", "tau"})
        self.assertEqual(out["coords"]["horizon"], 28)
        self.assertGreater(out["coords"]["tau"], 1.0)
        self.assertEqual(out, XE.single_test(n, self.ds, s, matrix={"anything": "validated"}, reps=59))
        self.assertTrue(XE.METHOD_ID.startswith("stat05.xrand/"))

    def test_the_class_is_that_of_the_stat02_screen_and_never_decides_eligibility(self):
        for rule, cls in (("fb98_raw", "responsive"), ("x90_z90", "exogenous"), ("trend_z200", "price_path")):
            n = spec(rule, 28)
            s = G.compute(n, self.ds)
            self.assertEqual(XE.classify(n, s, S.sources(n, self.ds))["class"], cls)
        n = spec("trend_z200", 28)
        out = XE.single_test(n, self.ds, G.compute(n, self.ds), reps=59)
        self.assertFalse(out["eligible"])
        self.assertIsNone(out["method"])
        self.assertEqual(out["reasons"][-1], X.DOMAIN)

    def test_family_evaluation_adjusts_and_refuses_members_with_nothing_to_randomise(self):
        specs = [spec(rule, h) for rule in ("x90_z90", "x98_raw", "fb98_raw", "trend_z200") for h in (7, 28)]
        series = [G.compute(n, self.ds) for n in specs]
        rows, summary = XE.family_evaluation(specs, series, self.ds, 99, SEED + 4)
        self.assertEqual(len(rows), 8)
        self.assertEqual(summary["members"], 6)
        self.assertEqual(summary["draws"], 99)
        for n, row in zip(specs, rows):
            price = n["extensions"]["rule"] == "trend_z200"
            self.assertEqual(row["eligible"], not price)
            self.assertEqual(row["rule_class"], "price_path" if price else row["rule_class"])
            if price:
                self.assertEqual((row["p_adj"], row["reason"]), (1.0, X.DOMAIN))
        again, _ = XE.family_evaluation(specs, series, self.ds, 99, SEED + 4)
        self.assertEqual(rows, again)

    def test_stopping_early_changes_no_decision_up_to_the_stopping_level(self):
        specs = [spec(rule, h) for rule in ("x90_z90", "x98_raw", "fb98_raw", "x50_z90") for h in (7, 28)]
        series = [G.compute(n, self.ds) for n in specs]
        sides = np.array([np.zeros(8), np.ones(8), -np.ones(8)])
        full = X.family(specs, series, self.ds, 99, SEED + 5, sides)
        cut = X.family(specs, series, self.ds, 99, SEED + 5, sides, stop=0.10)
        self.assertEqual(full["draws"], 99)
        self.assertLessEqual(cut["draws"], 99)
        for level in (0.05, 0.10):
            self.assertTrue(np.array_equal(full["p_adj"] <= level, cut["p_adj"] <= level))
        self.assertEqual(full["p_adj"].shape, (3, 8))


if __name__ == "__main__":
    unittest.main()
