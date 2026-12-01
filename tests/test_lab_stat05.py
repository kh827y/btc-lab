"""STAT-05: conditional randomisation of the feature (lab.stat05) behind the P1 method adapter.

Permanent regression tests on small fixed seed sets (seeds 900 000 - 900 999 of namespace 129, the
unit-test block of docs/lab/results/stat05/SEEDS.md). The measurements are in
docs/lab/results/stat05/; these tests pin the properties the method rests on: a column is
reproduced exactly from its model, a surrogate changes nothing but the column's own innovations,
the engine computes every surrogate, a rule outside the domain is refused with the reason, the
adapter has the call shapes of ICD-H, one missing price changes a trial only locally, and the
runner resumes and writes the measurement file of ICD-G.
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
    from lab import inference as I
    from lab import markets as M
    from lab import sizemap as SZ
    from lab import stat02 as S
    from lab import stat05 as X
    from lab import stat05_assess as A
    from lab import stat05_engine as XE
    from lab import stat05_run as R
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

    def test_suites_draw_from_disjoint_blocks_and_sections_do_not_overlap(self):
        blocks = {"smoke": (0, 999_999), "tune": (1_000_000, 49_999_999), "report": (50_000_000, 10 ** 9 - 1)}
        for suite, (lo, hi) in blocks.items():
            ranges = sorted({(u["first"], u["first"] + R.BLOCK[suite] - 1) for u in R.units(suite)})
            for k, (_, sims, _) in enumerate(R.TOURNAMENT):
                first, step = R.TOUR[suite]
                ranges.append((first + step * k, first + step * (k + 1) - 1))
            ranges.sort()
            self.assertTrue(all(lo <= a <= b <= hi for a, b in ranges), suite)
            self.assertTrue(all(b < c for (_, b), (c, _) in zip(ranges, ranges[1:])), suite)
            self.assertTrue(all(u["sims"] <= R.BLOCK[suite] for u in R.units(suite)), suite)
        self.assertTrue(all(index >= 10 for index, *_ in R.PLAN))      # 0-9: the first tuning plan, retired


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class ColumnModelTest(unittest.TestCase):
    def setUp(self):
        self.ds = world(SEED + 1)
        self.r = X.bar_returns(self.ds.columns["close"])

    def test_unchanged_signs_reproduce_the_column_exactly(self):
        for col in ("x90", "x98", "x995"):
            for mode in X.MODES.values():
                part = X.exogenous_part(self.ds.columns[col], self.r, mode)
                self.assertTrue(part["ok"], col)
                same = X.surrogates(self.ds.columns[col], part, np.ones((2, 700)))
                self.assertTrue(np.allclose(same, self.ds.columns[col][None, :], rtol=0, atol=1e-9), col)

    def test_a_surrogate_keeps_the_first_bars_and_differs_afterwards(self):
        part = X.exogenous_part(self.ds.columns["x90"], self.r)
        sur = X.surrogates(self.ds.columns["x90"], part, X.signs(3, 700, SEED + 1))
        first = int(np.flatnonzero(part["xi"])[0])
        self.assertTrue(np.array_equal(sur[:, :first], np.tile(self.ds.columns["x90"][:first], (3, 1))))
        self.assertGreater(np.abs(sur[:, first:] - self.ds.columns["x90"][first:]).max(), 0.1)

    def test_a_column_that_responds_to_returns_is_refused_and_can_be_held_instead(self):
        # fb98: the shock has correlation 0.8 with the same day's return shock, so 36% is its own.
        own = X.exogenous_part(self.ds.columns["fb98"], self.r)
        self.assertFalse(own["ok"])
        self.assertEqual(own["code"], "responds")
        self.assertIn("responds to returns", own["reason"])
        held = X.exogenous_part(self.ds.columns["fb98"], self.r, X.MODES["hold"])
        self.assertTrue(held["ok"])
        self.assertTrue(0.25 < held["share"] < 0.5, held["share"])
        d = X.return_terms(self.r)[0]
        self.assertLess(abs(np.corrcoef(held["xi"][50:], d[50:])[0, 1]), 0.01)
        free = X.exogenous_part(self.ds.columns["x98"], self.r)
        self.assertGreater(free["share"], X.OPTIONS["own_min"])
        self.assertIsNone(free["break_at"])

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

    def test_a_definition_break_keeps_its_step_in_every_surrogate(self):
        x = self.ds.columns["x90"].copy()
        x[350:] = 2.5 * x[350:] + 1.5
        part = X.exogenous_part(x, self.r)
        self.assertTrue(part["ok"])
        self.assertLess(abs(part["break_at"] - 350), 10)
        sur = X.surrogates(x, part, X.signs(40, 700, SEED + 1))
        step = sur[:, 400:].mean(axis=1) - sur[:, :330].mean(axis=1)
        self.assertGreater(step.mean(), 1.0)                     # the step of 1.5 is in the surrogates
        without = X.exogenous_part(x, self.r, {"break": 0.0})
        lost = X.surrogates(x, without, X.signs(40, 700, SEED + 1))
        self.assertLess((lost[:, 400:].mean(axis=1) - lost[:, :330].mean(axis=1)).mean(), 0.6 * step.mean())


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class TestTest(unittest.TestCase):
    def setUp(self):
        self.ds = world(SEED + 2)
        self.eta = X.signs(59, 700, SEED + 2)

    def run_one(self, rule, h, options=None, ds=None):
        ds = ds or self.ds
        n = spec(rule, h)
        s = G.compute(n, ds)
        return n, s, X.test(n, ds, s, self.eta, None, options, S.classify(n, s, S.sources(n, ds))["class"])

    def test_an_exogenous_rule_is_judged_one_tail_at_a_time(self):
        _, _, res = self.run_one("x90_z90", 28)
        self.assertTrue(res["eligible"])
        reps = res["reps"]                  # the surrogate columns on which the rule is usable
        self.assertTrue(X.MIN_LIVE <= reps <= 59)
        for key in ("p_upper", "p_lower"):
            self.assertTrue(1 / (reps + 1) <= res[key] <= 1.0)
        self.assertAlmostEqual(res["p_upper"] + res["p_lower"], 1 + 1 / (reps + 1), places=9)
        self.assertEqual(res["p_two"], min(1.0, 2 * min(res["p_upper"], res["p_lower"])))

    def test_the_statistic_is_the_timing_covariance_of_the_lab(self):
        n, s, res = self.run_one("x90_z90", 28, {"stat": "corr"})
        v = s["valid"]
        self.assertAlmostEqual(res["stat"], float(np.corrcoef(s["p"][v], s["y"][v])[0, 1]), places=10)
        self.assertAlmostEqual(res["stat"] * s["p"][v].std() * s["y"][v].std(),
                               float(G.decision_series(s).mean()), places=12)
        # "bar": the same sum written per bar (the weights of B1) over its realised variation.
        _, _, bar = self.run_one("x90_z90", 28)
        tr = I.Trial(n, s)
        e = tr.weights("full") * (s["r"][tr.lo:tr.hi] - s["r"][1:].mean())
        self.assertAlmostEqual(bar["stat"], float(e.sum() / np.sqrt(e @ e)), places=10)
        self.assertEqual(np.sign(bar["stat"]), np.sign(res["stat"]))

    def test_rules_outside_the_domain_are_refused_with_the_reason(self):
        ds = world(SEED + 2, 2500)
        eta = X.signs(59, 2500, SEED + 2)
        for rule, cls in (("fb98_raw", "responsive"), ("trend_z200", "price_path"), ("mom_ret90", "price_path")):
            n = spec(rule, 28)
            s = G.compute(n, ds)
            self.assertEqual(S.classify(n, s, S.sources(n, ds))["class"], cls)
            res = X.test(n, ds, s, eta, None, None, cls)
            self.assertFalse(res["eligible"], rule)
            self.assertEqual(res["code"], f"class:{cls}")
            self.assertTrue(res["reasons"][-1].startswith("domain:"))
            self.assertEqual((res["p_upper"], res["p_lower"], res["p_two"]), (1.0, 1.0, 1.0))
        # Without a class the column model alone decides, and it refuses the same rules.
        for rule, code in (("fb98_raw", "domain:responds"), ("trend_z200", "domain:target")):
            n = spec(rule, 28)
            res = X.test(n, ds, G.compute(n, ds), eta)
            self.assertEqual((res["eligible"], res["code"], res["reasons"][-1]), (False, code, X.DOMAIN))

    def test_the_alternative_mode_judges_a_responsive_rule(self):
        _, _, res = self.run_one("fb98_raw", 28, X.MODES["hold"])
        self.assertTrue(res["eligible"])
        self.assertEqual(res["random"], ["fb98"])

    def test_sharing_positions_between_horizons_changes_no_number(self):
        specs = [spec(rule, h) for rule in ("x90_z90", "x98_raw", "x90_z90_in_state") for h in (7, 28, 90)]
        series = [G.compute(n, self.ds) for n in specs]
        for options in (None, {"stat": "corr"}, {"stat": "causal"}):
            many = X.test_many(specs, self.ds, series, self.eta, None, options)
            for n, s, got in zip(specs, series, many):
                alone = X.test(n, self.ds, s, self.eta, None, options)
                for key in ("t", "p_upper", "p_lower", "stat", "reps", "eligible"):
                    self.assertEqual(got[key], alone[key], (n["title"], key))

    def test_the_test_is_deterministic_and_depends_on_the_signs(self):
        _, _, a = self.run_one("x98_raw", 28)
        _, _, b = self.run_one("x98_raw", 28)
        self.assertEqual(a, b)
        n = spec("x98_raw", 28)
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
        ok_full, ok_cut = X.label(n, full)["ok"], X.label(n, part)["ok"]
        lost = np.flatnonzero(ok_full & ~ok_cut)
        # Decisions whose holding period (bars t+2 .. t+8) contains bar 300 or 301, the two bars without a return.
        self.assertTrue(set(lost) <= set(range(291, 301)))
        self.assertEqual(set(lost), set(np.flatnonzero(I.Trial(n, full).valid & ~I.Trial(n, part).valid)))
        self.assertFalse((ok_cut & ~ok_full).any())
        # Ten of some 600 decisions are lost; the statistic moves by what they carried and no more.
        for options in (None, {"stat": "corr"}):
            a, b = X.test(n, self.ds, full, self.eta, None, options), X.test(n, cut, part, self.eta, None, options)
            self.assertTrue(b["eligible"])
            self.assertLess(abs(a["t"] - b["t"]), 0.4)
            self.assertLess(abs(a["p_upper"] - b["p_upper"]), 0.2)
        whole = X.exogenous_part(self.ds.columns["x90"], X.bar_returns(self.ds.columns["close"]))
        # The column model holds fixed only the bars whose return terms (lags 0-5) touch the gap.
        for mode in X.MODES.values():
            model = X.exogenous_part(cut.columns["x90"], X.bar_returns(cut.columns["close"]), mode)
            self.assertTrue(model["ok"])
            fixed = np.flatnonzero((model["xi"] == 0) & (whole["xi"] != 0))
            self.assertTrue(0 < len(fixed) and set(fixed) <= set(range(300, 300 + X.OPTIONS["near"] + 1)), fixed)


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.ds = world(SEED + 4)

    def test_single_test_has_the_shape_of_icd_h(self):
        n = spec("x90_z90", 28)
        s = G.compute(n, self.ds)
        out = XE.single_test(n, self.ds, s, reps=59)
        for key in ("class", "method", "t", "p_two", "p_upper", "p_lower", "eligible", "coords", "reasons"):
            self.assertIn(key, out)
        self.assertEqual((out["class"], out["eligible"], out["method"], out["reasons"]),
                         ("exogenous", True, "xrand", []))
        self.assertEqual(set(out["coords"]), {"horizon", "bars", "tau"})
        self.assertEqual(out["coords"]["horizon"], 28)
        self.assertGreater(out["coords"]["tau"], 1.0)
        self.assertEqual(out, XE.single_test(n, self.ds, s, matrix={"anything": "validated"}, reps=59))
        self.assertTrue(XE.METHOD_ID.startswith("stat05.xrand.own/"))
        self.assertEqual(XE.CLAIM, ("exogenous",))

    def test_every_class_outside_the_claim_is_refused_explicitly(self):
        for rule, cls in (("fb98_raw", "responsive"), ("trend_z200", "price_path")):
            n = spec(rule, 28)
            out = XE.single_test(n, self.ds, G.compute(n, self.ds), reps=59)
            self.assertEqual((out["class"], out["eligible"], out["method"]), (cls, False, None))
            self.assertTrue(out["reasons"][-1].startswith("domain:"))
            self.assertEqual((out["p_upper"], out["p_lower"]), (1.0, 1.0))

    def test_family_evaluation_adjusts_and_refuses_members_outside_the_domain(self):
        specs = [spec(rule, h) for rule in ("x90_z90", "x98_raw", "fb98_raw", "trend_z200") for h in (7, 28)]
        series = [G.compute(n, self.ds) for n in specs]
        rows, summary = XE.family_evaluation(specs, series, self.ds, 99, SEED + 4)
        self.assertEqual(len(rows), 8)
        self.assertEqual(summary["members"], 4)
        self.assertEqual(summary["draws"], 99)
        for n, row in zip(specs, rows):
            inside = n["extensions"]["rule"] in ("x90_z90", "x98_raw")
            self.assertEqual(row["eligible"], inside)
            if not inside:
                self.assertEqual(row["p_adj"], 1.0)
                self.assertTrue(row["reason"].startswith("domain:"))
        self.assertGreaterEqual(min(r["p_adj"] for r in rows), 0.01)
        again, _ = XE.family_evaluation(specs, series, self.ds, 99, SEED + 4)
        self.assertEqual(rows, again)
        single = [XE.single_test(n, self.ds, s, reps=59) for n, s in zip(specs, series)]
        self.assertEqual([r["eligible"] for r in rows], [r["eligible"] for r in single])

    def test_stopping_early_changes_no_decision_up_to_the_stopping_level(self):
        specs = [spec(rule, h) for rule in ("x90_z90", "x98_raw", "x995_raw", "x50_z90") for h in (7, 28)]
        series = [G.compute(n, self.ds) for n in specs]
        sides = np.array([np.zeros(8), np.ones(8), -np.ones(8)])
        full = X.family(specs, series, self.ds, 99, SEED + 5, sides)
        cut = X.family(specs, series, self.ds, 99, SEED + 5, sides, stop=0.10)
        self.assertEqual(full["draws"], 99)
        self.assertLess(cut["draws"], 99)
        for level in (0.05, 0.10):
            self.assertTrue(np.array_equal(full["p_adj"] <= level, cut["p_adj"] <= level))
        self.assertEqual(full["p_adj"].shape, (3, 8))
        # A two-sided family rejects a member only if one of the one-sided families could at half the level.
        self.assertTrue((full["p_adj"][0] >= np.minimum(full["p_adj"][1], full["p_adj"][2]) - 1e-12).all())

    def test_the_tournament_pipelines_are_registered(self):
        self.assertEqual(set(XE.PIPELINES), {"pipeline", "pipeline_own", "pipeline_own_upper", "pipeline_hold",
                                             "pipeline_hold_upper"})
        ds = M.make("market", X.world_seed(SEED + 6), 1200)[0]
        out = XE.pipeline(ds, {"family": None, "mode": "family", "trials": 12}, X.world_seed(SEED + 6))
        self.assertEqual(len(out), 12)
        self.assertTrue(all(r["grade"] in (None, "E2") for r in out))
        self.assertEqual(XE.own_seed(X.world_seed(SEED + 6)), SEED + 6)


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class RunnerTest(unittest.TestCase):
    def test_an_interrupted_run_resumes_to_the_same_result_and_writes_icd_g(self):
        sections = ["map_weak", "family_slow"]
        with tempfile.TemporaryDirectory() as tmp:
            whole = R.run("smoke", workers=1, work=Path(tmp) / "a", sections=sections)
            self.assertTrue(whole["complete"])
            cut = R.run("smoke", workers=1, work=Path(tmp) / "b", sections=sections, deadline=0.0)
            self.assertFalse(cut["complete"])
            self.assertEqual(cut["sections"], {})
            again = R.run("smoke", workers=1, work=Path(tmp) / "b", sections=sections)
        self.assertEqual(whole["sections"].keys(), again["sections"].keys())
        for name in whole["sections"]:
            self.assertEqual(whole["sections"][name]["cells"], again["sections"][name]["cells"])
        doc = R.measurements(whole, whole["primary"], "0" * 40)
        self.assertEqual(doc["schema"], "btc-lab/measurement/1")
        self.assertEqual((doc["namespace"], doc["nominal"], doc["protocol_commit"]), (129, 0.05, "0" * 40))
        self.assertTrue(doc["method"].startswith("stat05.xrand.own/"))
        keys = {"world", "true_null", "rule", "class_true", "class_assigned", "horizon", "bars", "tau", "seen",
                "eligible", "dropped", "upper", "lower", "two_sided", "sum_t", "sum_t2"}
        self.assertTrue(doc["single"] and all(set(r) == keys for r in doc["single"]))
        for r in doc["single"]:
            self.assertEqual(r["seen"], r["eligible"] + sum(r["dropped"].values()))
            self.assertIn(r["class_assigned"], S.CLASSES)
            if r["class_assigned"] != "exogenous":
                self.assertEqual(r["eligible"], 0)          # outside the claim nothing is eligible
        # One record per (world, rule, horizon, bars, assigned class): none is repeated, none is dropped.
        ids = [(r["world"], r["rule"], r["horizon"], r["bars"], r["class_assigned"]) for r in doc["single"]]
        self.assertEqual(len(ids), len(set(ids)))
        per_cell = {}
        for r in doc["single"]:
            key = (r["world"], r["rule"], r["horizon"], r["bars"])
            per_cell[key] = per_cell.get(key, 0) + r["seen"]
        self.assertEqual(set(per_cell.values()), {whole["sections"]["map_weak"]["sims"]})
        fkeys = {"world", "true_null", "family", "size", "horizon", "bars", "seen", "eligible", "any_false_05",
                 "any_false_10", "any_true_05", "any_true_10", "admitted_members", "class_mix"}
        self.assertTrue(doc["family"] and all(set(r) == fkeys for r in doc["family"]))
        self.assertEqual({r["family"] for r in doc["family"]}, {"level/two_sided", "level/upper", "level/lower"})

    def test_the_assessment_judges_claimed_records_only_and_never_passes_an_incomplete_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            rep = R.run("smoke", workers=1, work=tmp, sections=["map_weak", "family_slow"])
        out = A.assess(rep, RESULTS / "PROTOCOL.md")
        b = out["b"]
        self.assertEqual((b["claimed"]["pass"], b["claimed"]["fail"]), (0, 0))
        self.assertGreater(b["claimed"]["incomplete"], 0)
        self.assertFalse(b["met"])
        self.assertEqual(b["outside"]["pass"] + b["outside"]["fail"] + b["outside"]["incomplete"], 0)
        self.assertFalse(out["c"]["met"])
        self.assertEqual(out["c"]["pass"] + out["c"]["fail"], 0)
        self.assertTrue(out["f"]["met"])
        self.assertEqual(A.single_status({"eligible": 0, "seen": 9})[0], "refused")
        full = {"eligible": 2000, "seen": 2000, "upper": 100, "lower": 100, "sum_t": 0.0}
        self.assertEqual(A.single_status(full)[0], "pass")
        self.assertEqual(A.single_status(dict(full, upper=131))[0], "fail")       # upper Wilson bound 7.7%
        self.assertEqual(A.single_status(dict(full, sum_t=-201.0))[0], "fail")    # mean statistic -0.1005
        self.assertEqual(A.single_status(dict(full, eligible=1999))[0], "incomplete")


if __name__ == "__main__":
    unittest.main()
