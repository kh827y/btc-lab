"""Statistical building blocks, cross-checked against statsmodels and arch.

These tests establish that the code computes what it claims. They do not establish that any
method is valid for market data; measured error rates are in docs/lab/BENCHMARK.md.
"""
import importlib.util
import unittest

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
HAVE_ARCH = HAVE and importlib.util.find_spec("arch") is not None
if HAVE:
    from scipy import stats

    from lab import benchmark as B
    from lab import comparators as C
    from lab import evaluate as E
    from lab import worlds


def ar1(rng, n, rho, k=1):
    x = np.zeros((n, k))
    e = rng.standard_normal((n, k))
    for t in range(1, n):
        x[t] = rho * x[t - 1] + e[t]
    return x


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class StatisticsTest(unittest.TestCase):
    def test_newey_west_matches_statsmodels(self):
        import statsmodels.api as sm
        x = ar1(np.random.default_rng(0), 500, 0.6, 3) + 0.1
        for lags in (0, 5, 27):
            ours = C.nw_se(x, lags)
            for k in range(3):
                ref = sm.OLS(x[:, k], np.ones(500)).fit(
                    cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": False}).bse[0]
                self.assertAlmostEqual(ours[k], ref, delta=1e-10 * ref)
        self.assertEqual(C.auto_lags(2500, 27), 27)
        self.assertEqual(C.auto_lags(2500, 0), 8)

    def test_stationary_bootstrap_resamples(self):
        rng = np.random.default_rng(1)
        counts = C.sb_counts(400, 300, 20, rng)
        self.assertTrue((counts.sum(axis=1) == 400).all())
        self.assertAlmostEqual(counts.mean(), 1.0)
        x = ar1(np.random.default_rng(2), 4000, 0.5)[:, 0]
        boot = (C.sb_counts(4000, 500, 40, rng) / 4000) @ x
        truth = np.sqrt(1.0 / (1 - 0.5) ** 2 / 4000)        # long-run sd of the mean of an AR(1)
        self.assertAlmostEqual(boot.std(ddof=1) / truth, 1.0, delta=0.2)

    @unittest.skipUnless(HAVE_ARCH, "arch is not installed")
    def test_bootstrap_max_t_agrees_with_arch_reality_check(self):
        from arch.bootstrap import SPA
        rng = np.random.default_rng(4)
        for shift in (0.0, 0.25):
            d = ar1(rng, 600, 0.3, 8)
            d[:, 0] += shift
            ours = C.bootstrap_max_t(d, 20, 1999, 5, one_sided=True)["p_global"]
            spa = SPA(np.zeros(600), -d, block_size=20, reps=1999, seed=5)
            spa.compute()
            # "upper" recentres every model, like White's Reality Check in studentised form.
            self.assertAlmostEqual(ours, float(spa.pvalues["upper"]), delta=0.06)
        self.assertGreater(C.pw_block(ar1(rng, 2000, 0.8)[:, 0]), 5.0)

    def test_batch_matrix_purges_the_start_of_each_batch(self):
        d = np.arange(100.0).reshape(100, 1)
        self.assertTrue(np.allclose(E.batch_matrix(d, 4)[:, 0], [12, 37, 62, 87]))
        self.assertTrue(np.allclose(E.batch_matrix(d, 4, 5)[:, 0], [14.5, 39.5, 64.5, 89.5]))
        self.assertEqual(E.batch_matrix(np.arange(103.0), 4).shape, (4, 1))
        self.assertEqual([E.batches(n, g) for n, g in ((2463, 0), (2463, 27), (690, 0), (50, 27))],
                         [40, 29, 17, 4])
        bm = E.batch_means(np.repeat([1.0, 1.0, 3.0, 3.0], 25), 4)
        self.assertEqual((bm["q"], bm["gap"]), (4, 0))
        self.assertAlmostEqual(bm["t"], 2.0 / (np.std([1, 1, 3, 3], ddof=1) / 2))

    def test_sign_flip_is_exact_and_matches_the_t_test_for_one_hypothesis(self):
        rng = np.random.default_rng(6)
        bm = rng.standard_normal((10, 1)) + 0.9
        out = E.sign_flip_max_t(bm)
        self.assertEqual(out["patterns"], 1024)             # every sign pattern enumerated
        t = bm.mean() / (bm.std(ddof=1) / np.sqrt(10))
        self.assertAlmostEqual(out["t"][0], t)
        ref = stats.permutation_test((bm[:, 0],), lambda x: abs(np.mean(x) / np.std(x, ddof=1)),
                                     permutation_type="samples", n_resamples=np.inf,
                                     alternative="greater").pvalue
        self.assertAlmostEqual(out["p_adj"][0], ref)
        self.assertAlmostEqual(out["p_adj"][0], 2 * stats.t.sf(abs(t), 9), delta=0.02)
        sampled = E.sign_flip_max_t(rng.standard_normal((30, 4)), reps=999, seed=1)
        self.assertEqual(sampled["patterns"], 1000)

    def test_sign_flip_adjustment_properties(self):
        rng = np.random.default_rng(7)
        bm = rng.standard_normal((12, 6))
        bm[:, 0] += 1.5
        full = E.sign_flip_max_t(bm)["p_adj"]
        alone = E.sign_flip_max_t(bm[:, :1])["p_adj"][0]
        self.assertGreaterEqual(full[0], alone)             # more hypotheses never help
        self.assertEqual(int(np.argmin(full)), 0)
        scaled = E.sign_flip_max_t(bm * np.array([1, 10, 0.1, 5, 2, 3]))["p_adj"]
        self.assertTrue(np.allclose(full, scaled))          # studentised: scale-free
        dead = E.sign_flip_max_t(np.column_stack([bm[:, 0], np.zeros(12)]))
        self.assertEqual(dead["p_adj"][1], 1.0)             # a rule that never trades
        one = E.sign_flip_max_t(bm, sides=np.ones(6))["p_adj"][0]
        self.assertLessEqual(one, full[0])

    def test_family_error_rate_on_independent_nulls_is_near_nominal(self):
        # 400 searches over 20 serially dependent null series, heteroskedastic across batches.
        rng = np.random.default_rng(8)
        hits = 0
        for _ in range(400):
            d = ar1(rng, 1200, 0.5, 20) * np.repeat(rng.uniform(0.5, 3.0, 12), 100)[:, None]
            hits += E.sign_flip_max_t(E.batch_matrix(d, 12, 10))["p_global"] <= 0.10
        lo, hi = E.wilson(hits, 400)
        self.assertLess(lo, 0.10)
        self.assertGreater(hi, 0.10 * 0.5)
        self.assertLess(hits / 400, 0.16)

    def test_intervals_and_adjustments_use_reference_implementations(self):
        lo, hi = E.wilson(5, 100)
        self.assertAlmostEqual(lo, 0.0215, delta=5e-4)
        self.assertAlmostEqual(hi, 0.1118, delta=5e-4)
        p = np.array([0.001, 0.02, 0.04, 0.5])
        self.assertTrue(np.allclose(E.adjust(p, "holm"), [0.004, 0.06, 0.08, 0.5]))
        self.assertTrue((E.adjust(p, "fdr_by") >= E.adjust(p, "holm") - 1e-12).any())


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class BenchmarkTest(unittest.TestCase):
    def test_worlds_are_deterministic_and_seed_sets_are_separate(self):
        a, truth = worlds.make_world("linear", 5, 800, 0.1)
        b, _ = worlds.make_world("linear", 5, 800, 0.1)
        c, _ = worlds.make_world("linear", 6, 800, 0.1)
        self.assertEqual(a.content_sha256, b.content_sha256)
        self.assertNotEqual(a.content_sha256, c.content_sha256)
        self.assertEqual(truth["sources"], ["f2"])
        self.assertEqual(worlds.make_world("null_garch", 5, 800)[1]["sources"], [])
        self.assertTrue(np.isnan(worlds.make_world("missing", 5, 800, 0.1)[0].columns["f2"]).any())
        with self.assertRaises(PermissionError):
            worlds.seeds("protected", 3)
        protected = worlds.seeds("protected", 3, b"owner-secret")
        self.assertEqual(protected, worlds.seeds("protected", 3, b"owner-secret"))
        self.assertNotEqual(protected, worlds.seeds("protected", 3, b"another-secret"))
        self.assertFalse(set(protected) & set(worlds.seeds("dev", 1000)))

    def test_planted_effect_has_the_documented_sign_and_timing(self):
        ds, _ = worlds.make_world("linear", 11, 6000, 0.3)
        r = np.diff(np.log(ds.columns["close"]))             # r[i] is the return of bar i + 1
        f = ds.columns["f2"]
        lead2 = np.corrcoef(f[:-3], r[2:])[0, 1]             # f[t] drives the return of bar t + 2
        same = np.corrcoef(f[1:], r)[0, 1]                   # persistence only: weaker
        self.assertGreater(lead2, 0.2)
        self.assertGreater(lead2, same)

    def test_truth_labels(self):
        specs = B.grid_specs()
        self.assertEqual(len(specs), 102)
        by = lambda title: next(n for n in specs if n["title"] == title)
        linear = {"sources": ["f2"], "effect": "linear"}
        self.assertEqual(B.label(by("f2 z90>0 h7"), linear), "true")
        self.assertEqual(B.label(by("f2 |z90|>1 h7"), linear), "false")
        self.assertEqual(B.label(by("f1*f2 z90 product>0 h7"), linear), "false")
        self.assertEqual(B.label(by("f3 z90>0 h7"), linear), "false")
        pair = {"sources": ["f2", "f4"], "effect": "interaction"}
        self.assertEqual(B.label(by("f2*f4 z90 product>0 h28"), pair), "true")
        self.assertEqual(B.label(by("f2 z90>0 h28"), pair), "false")
        self.assertEqual(B.label(by("f0 rank90>0.8 h7"), {"sources": ["f0"], "effect": "ushape"}),
                         "ambiguous")
        self.assertEqual(B.label(by("f2 z90>0 h7"), {"sources": [], "effect": None}), "false")

    def test_one_world_is_deterministic_and_reports_every_procedure(self):
        task = ("null_garch", 1000, 0.0, 99, 49)
        a, b = B.one_world(task), B.one_world(task)
        self.assertEqual(a, b)
        self.assertEqual(set(B.PROCEDURES) | {"kind", "beta", "single", "winner"}, set(a))
        self.assertTrue(all(a[p][1] == 0 for p in B.PROCEDURES))      # nothing true in a null world
        self.assertGreater(a["naive_iid"][0], 5)                      # naive testing finds "effects"
        strong = B.one_world(("linear", 1000, 0.2, 99, 49))
        self.assertGreater(strong["sign_flip"][1], 0)
        self.assertEqual(strong["winner"][:3], ("true", True, "replicated"))

    def test_report_structure_and_adaptive_experiment(self):
        report = B.run("dev", sims=2, kinds=("null_iid", "linear"), betas=(0.3,), reps=99,
                       surrogates=49)
        self.assertEqual(set(report["cells"]), {"null_iid@0", "linear@0.3"})
        cell = report["cells"]["linear@0.3"]
        rate = cell["procedures"]["sign_flip"]["any_true"]
        self.assertEqual((rate["n"], len(rate["ci95"])), (2, 2))
        self.assertIn("batch_means_t", cell["single_test_size"])
        self.assertEqual(report["family_size"], 102)
        out = B.adaptive_world(("null_garch", 1000))
        self.assertEqual((len(out), out[6]), (7, 82))
        self.assertTrue(set(out[:6]) <= {0, 1})
        check = B.centring_experiment(sims=2, skip=3)
        self.assertEqual((check["sims"], check["first_seed"]), (2, 1003))
        self.assertEqual(set(check["false_rejection"]["alpha_0.05"]), {"sample_mean", "true_drift"})


if __name__ == "__main__":
    unittest.main()
