"""Checks that the VAL-01 code computes what it claims. Run from the repository root:

    python -m unittest discover -s validation/val01 -p "test_*.py"

These tests say nothing about whether the lab's inference is valid; the measured rates are in
validation/val01/result.json and docs/lab/reviews/VAL-01.md.
"""
import ast
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import agree  # noqa: E402
import cells as C  # noqa: E402
import harness as H  # noqa: E402
import indep as I  # noqa: E402
import worlds as W  # noqa: E402


class IndependenceTest(unittest.TestCase):
    def test_independent_module_imports_nothing_from_the_lab(self):
        tree = ast.parse((HERE / "indep.py").read_text(encoding="utf-8"))
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names.append(node.module or "")
        self.assertEqual(sorted(set(names)), ["itertools", "math", "numpy", "pandas", "scipy"])

    def test_worlds_import_only_the_dataset_container(self):
        tree = ast.parse((HERE / "worlds.py").read_text(encoding="utf-8"))
        lab = [(n.module, [a.name for a in n.names]) for n in ast.walk(tree)
               if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("lab")]
        self.assertEqual(lab, [("lab.access", ["Dataset"])])


class TransformTest(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng([W.NAMESPACE, 90, 1])
        self.x = 50.0 + np.cumsum(rng.standard_normal(400))
        self.x[[40, 41, 200]] = np.nan

    def naive(self, w, fn):
        out = np.full(len(self.x), np.nan)
        for t in range(w - 1, len(self.x)):
            win = self.x[t - w + 1:t + 1]
            if not np.isnan(win).any():
                out[t] = fn(win)
        return out

    def test_rolling_transforms_match_their_definitions(self):
        for w in (5, 30):
            for op, fn in (("rmean", np.mean), ("rstd", lambda v: v.std(ddof=1)),
                           ("zscore", lambda v: (v[-1] - v.mean()) / v.std(ddof=1)),
                           ("rank", lambda v: (v <= v[-1]).mean())):
                got = I.transform(self.x, {"op": op, "w": w})
                np.testing.assert_allclose(got, self.naive(w, fn), rtol=1e-9, atol=1e-9,
                                           equal_nan=True, err_msg=f"{op} {w}")

    def test_shifts_never_read_the_future(self):
        x = self.x
        for op in ("lag", "diff", "logret"):
            full = I.transform(x, {"op": op, "k": 7})
            part = I.transform(x[:250], {"op": op, "k": 7})
            np.testing.assert_array_equal(full[:250], part)
        np.testing.assert_allclose(I.transform(x, {"op": "logret", "k": 3})[50],
                                   np.log(x[50] / x[47]))


class InferenceTest(unittest.TestCase):
    def test_label_timing(self):
        price = np.exp(np.cumsum(np.random.default_rng(3).standard_normal(60) * 0.02))
        y = I.label(price, "forward_log_return", 5, 2)
        self.assertAlmostEqual(y[10], np.log(price[17] / price[12]))
        self.assertTrue(np.isnan(y[60 - 7:]).all() and np.isfinite(y[:60 - 7]).all())
        m = I.label(price, "forward_min_return", 5, 2)
        self.assertAlmostEqual(m[10], np.log(price[13:18].min() / price[12]))

    def test_per_bar_series_sums_to_the_per_decision_sum(self):
        rng = np.random.default_rng(5)
        n, h, lag = 600, 28, 1
        price = 100 * np.exp(np.cumsum(0.001 + 0.03 * rng.standard_normal(n)))
        p = (rng.standard_normal(n) > 0.3).astype(float)
        y = I.label(price, "forward_log_return", h, lag)
        valid = np.isfinite(y) & (np.arange(n) % 3 != 1)
        e, lo = I.per_bar_series(p, valid, price, h, lag)
        total = ((p[valid] - p[valid].mean()) * y[valid]).sum()
        self.assertAlmostEqual(e.sum(), total, places=10)
        self.assertEqual(lo, np.flatnonzero(valid)[0] + lag + 1)

    def test_batches_and_t_test(self):
        self.assertEqual([I.n_batches(n) for n in (100, 400, 1600, 5000)], [4, 10, 40, 40])
        self.assertEqual(I.n_batches(2500, 27), 29)
        x = np.arange(24.0).reshape(12, 2)
        np.testing.assert_allclose(I.batch_means(x, 3, 1)[:, 0], [4.0, 12.0, 20.0])
        means = np.random.default_rng(7).standard_normal(17) + 0.4
        ref = stats.ttest_1samp(means, 0.0)
        got = I.t_test(means)
        self.assertAlmostEqual(got["t"], ref.statistic, places=12)
        self.assertAlmostEqual(got["p_two"], ref.pvalue, places=12)

    def test_sign_flips_are_an_exact_randomisation_test(self):
        signs = I.exhaustive_signs(6)
        self.assertEqual(signs.shape, (64, 6))
        self.assertTrue((signs[0] == 1).all())
        self.assertEqual(len({tuple(s) for s in signs}), 64)
        B = np.random.default_rng(9).standard_normal((6, 3))
        r = I.flip_max_t(B, signs)
        self.assertTrue(((r["p_adj"] >= 2 / 64) & (r["p_adj"] <= 1)).all())
        one = I.flip_max_t(B[:, :1], signs, [1])
        t = I.flip_t(B[:, :1], signs)[:, 0]
        self.assertAlmostEqual(one["p_adj"][0], (t >= t[0]).mean())

    def test_wilson_interval(self):
        from statsmodels.stats.proportion import proportion_confint
        for k, n in ((0, 50), (7, 200), (150, 2000)):
            ref = proportion_confint(k, n, alpha=0.05, method="wilson")
            np.testing.assert_allclose(I.wilson(k, n), ref, atol=1e-12)


class WorldTest(unittest.TestCase):
    def test_worlds_are_deterministic_and_follow_the_interface(self):
        a, truth = W.make("drift_regime", 12, 800)
        b, _ = W.make("drift_regime", 12, 800)
        c, _ = W.make("drift_regime", 13, 800)
        self.assertEqual(a.content_sha256, b.content_sha256)
        self.assertNotEqual(a.content_sha256, c.content_sha256)
        self.assertTrue({"kind", "beta", "effect", "sources"} <= set(truth))
        self.assertEqual(truth["null"], "N2")
        self.assertEqual(W.make("mds", 1, 300)[1]["null"], "N1")
        self.assertIsNone(W.make("planted", 1, 300)[1]["null"])
        with self.assertRaises(ValueError):
            W.make("mds", 1, 300, typo=1)

    def test_a_parameter_changes_only_its_own_component(self):
        a, _ = W.make("mds", 5, 500)
        b, _ = W.make("mds", 5, 500, rho=0.999)
        np.testing.assert_array_equal(a.columns["close"], b.columns["close"])
        self.assertFalse(np.array_equal(a.columns["f0"], b.columns["f0"]))

    def test_seed_ranges_do_not_overlap(self):
        self.assertEqual(W.NAMESPACE, 102)
        self.assertLess(W.TUNING_SEED0 + 500_000, W.REPORT_SEED0)
        self.assertLess(W.REPORT_SEED0 + 500_000, W.FIXED_SEED0)

    def test_planted_effect_has_the_documented_sign_and_timing(self):
        ds, truth = W.make("planted", 3, 4000, beta=0.5, vol="const", innov="gauss")
        r = np.diff(np.log(ds.columns["close"]))
        f2 = ds.columns["f2"]
        self.assertGreater(np.corrcoef(f2[:-2], r[1:])[0, 1], 0.3)      # f2[t] moves r[t+2]
        self.assertEqual(truth["sources"], ["f2"])


class AgreementTest(unittest.TestCase):
    def test_lab_and_independent_statistics_agree_on_fixed_inputs(self):
        rep = agree.run()
        self.assertGreaterEqual(rep["agreeing"], 3)
        self.assertTrue(rep["accepted"], [c["case"] for c in rep["cases"] if not c["agree"]])

    def test_one_world_of_a_cell_is_deterministic(self):
        C.cell("test.cell", "report", "test", "mds", 600, 1,
               single=C.rules(["f3_z90", "dip_ret30"], (7,)),
               family={"raw": H.raw_family("forward_log_return", 1, (7,))})
        a, b = C.run_world(("test.cell", 77, 0)), C.run_world(("test.cell", 77, 0))
        self.assertEqual(a, b)
        self.assertLessEqual(a["x"], 1e-9)
        del C.REG["test.cell"]


class AdapterTest(unittest.TestCase):
    def test_reserve_adapter_matches_the_labs_own_reserve_emulation(self):
        from lab import benchmark as B
        for seed in range(5):
            ds, _ = W.make("mds", W.FIXED_SEED0 + 200 + seed, 3200)
            for name, direction in (("dip_rank365", 1.0), ("mom_ret90", -1.0), ("f3_z90", 1.0)):
                n = H.rule(name, 28)
                mine, _ = H.Lab.reserve(n, ds, B.N_EXPLORE, direction)
                self.assertEqual(mine, B.reserve_outcome(n, ds, direction, 0.05)[0])

    def test_single_adapter_is_the_engines_trial_verdict(self):
        ds, _ = W.make("mds", W.FIXED_SEED0 + 210, 2500)
        n = H.rule("f3_z90", 28)
        t, q, verdict = H.Lab.single(n, ds)
        st = H.G.trial_statistics(n, ds, H.G.compute(n, ds), H.POLICY)
        self.assertEqual((t, q, verdict), (st["t"], st["batches"], st["verdict"]))


class DigestTest(unittest.TestCase):
    def test_failure_records_need_2000_simulations_and_an_interval_above_the_threshold(self):
        import digest
        def r(k, n, nominal=0.05):
            return H.rate(k, n, nominal)
        cell = lambda single: {"stage": "report", "class": "price_derived", "world": "mds",   # noqa: E731
                               "rows": 100, "params": {}, "seeds": [1, 2], "single": single}
        result = {"cells": {
            "a": cell({"x": {"two_sided_5": r(200, 2000)}}),          # 10%: fails
            "b": cell({"x": {"two_sided_5": r(160, 2000)}}),          # 8%: straddles 7.5%
            "c": cell({"x": {"two_sided_5": r(100, 2000)}}),          # 5%: clear
            "d": cell({"x": {"two_sided_5": r(150, 1000)}})}}         # 15% but too few sims
        tab = digest.tabulate(result)
        self.assertEqual([f["id"] for f in tab["failures"]], ["a/x/two_sided_5"])
        cov = tab["coverage"]["price_derived"]
        self.assertEqual((cov["FAIL"], cov["FAIL_below_2000_sims"], cov["inconclusive"],
                          cov["clear"]), (1, 1, 1, 1))
        self.assertEqual(tab["failures"][0]["reproduce"], "python validation/val01/run.py --cells a")


if __name__ == "__main__":
    unittest.main()
