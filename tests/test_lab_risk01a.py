"""RISK-01A: targets, scores, references, worlds, tests of a score difference and the runner.

Expected values are algebraic identities, closed forms, brute-force recomputations or the
outputs of an independent implementation in the repository. Seeds are in the test block of
namespace 128; no tuning or reporting seed is drawn here.
"""
import contextlib
import importlib.util
import io
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels", "arch"))
if HAVE:
    from scipy import special, stats

    from lab import decision, engine
    from lab import risk01a as R
    from lab import features as lab_features
    from lab import risk01a_sim as S
    from lab import risk01a_tables as T
    from lab import risk01a_worlds as W

NEED = "lab statistics need: pip install -r requirements-lab.txt"


def _returns(seed, n, kind="garch_t", **params):
    return W.path(kind, seed, n, **params)


@unittest.skipUnless(HAVE, NEED)
class TargetTest(unittest.TestCase):
    def setUp(self):
        self.r = _returns(1, 400)["r"]
        self.lp = np.cumsum(self.r)

    def test_realised_variance_is_the_sum_of_the_next_h_squared_returns(self):
        for h, lag in ((7, 0), (28, 0), (7, 1)):
            rv = R.realised_variance(self.r, h, lag)
            for t in (0, 5, 400 - lag - h - 1):
                self.assertAlmostEqual(rv[t], float((self.r[t + lag + 1:t + lag + h + 1] ** 2).sum()), places=14)
            self.assertTrue(np.isnan(rv[400 - lag - h:]).all())
            self.assertTrue(np.isfinite(rv[:400 - lag - h]).all())

    def test_forward_min_is_the_engine_label(self):
        price = 100.0 * np.exp(self.lp)
        for h, lag in ((7, 0), (28, 1), (90, 0)):
            mine = R.forward_min(self.r, h, lag)
            theirs = engine.target(price, {"kind": "forward_min_return", "horizon": h, "execution_lag": lag})
            np.testing.assert_allclose(mine, theirs, rtol=0, atol=1e-12, equal_nan=True)

    def test_max_drawdown_by_brute_force_and_its_bounds(self):
        for h in (7, 28):
            mdd = R.max_drawdown(self.r, h)
            mn = R.forward_min(self.r, h)
            for t in (0, 17, 400 - h - 1):
                w = np.concatenate([[0.0], np.cumsum(self.r[t + 1:t + h + 1])])
                brute = max(w[j] - w[k] for j in range(h + 1) for k in range(j, h + 1))
                self.assertAlmostEqual(mdd[t], brute, places=12)
            ok = np.isfinite(mdd)
            self.assertTrue((mdd[ok] >= 0).all())
            self.assertTrue((mdd[ok] >= -mn[ok] - 1e-12).all())      # the entry close is one of the peaks

    def test_gaussian_table_matches_closed_form_and_a_fresh_simulation(self):
        np.testing.assert_allclose(R.standard_quantiles("rv", 7), stats.chi2.ppf(R.LEVELS, 7) / 7)
        g = W.rng("table", 11)
        cs = np.cumsum(g.standard_normal((40_000, 28)), axis=1)
        mn = cs.min(axis=1) / math.sqrt(28)
        dd = (np.maximum(np.maximum.accumulate(cs, axis=1), 0.0) - cs).max(axis=1) / math.sqrt(28)
        np.testing.assert_allclose(R.standard_quantiles("min", 28), np.quantile(mn, R.LEVELS), atol=0.03)
        np.testing.assert_allclose(R.standard_quantiles("mdd", 28), np.quantile(dd, R.LEVELS), atol=0.03)
        self.assertTrue((np.diff(R.standard_quantiles("mdd", 90)) > 0).all())


@unittest.skipUnless(HAVE, NEED)
class ScoreTest(unittest.TestCase):
    def test_qlike_is_minimised_at_the_mean_even_with_a_noisy_proxy(self):
        g = W.rng("shocks", 2)
        proxy = 2.0 * g.chisquare(1, 400_000)                 # one squared return: mean 2, very noisy
        grid = np.array([1.0, 1.5, 2.0, 2.5, 3.0])
        loss = [float(R.qlike(proxy, f).mean()) for f in grid]
        self.assertEqual(int(np.argmin(loss)), 2)
        self.assertAlmostEqual(float(R.qlike(3.0, 3.0)), 0.0, places=14)

    def test_squared_log_error_elicits_the_mean_logarithm_not_the_mean(self):
        h = 7
        g = W.rng("shocks", 3)
        y = g.chisquare(h, 400_000) / h                       # mean 1
        mean_log = special.digamma(h / 2.0) + math.log(2.0 / h)
        self.assertLess(mean_log, -0.1)                       # below log(mean) = 0
        at_mean, at_mean_log = float(R.mse_log(y, 0.0).mean()), float(R.mse_log(y, mean_log).mean())
        self.assertLess(at_mean_log, at_mean)
        self.assertAlmostEqual(at_mean - at_mean_log, mean_log ** 2, delta=2e-3)

    def test_log_calibration_removes_the_level_error_causally(self):
        r = _returns(4, 3000, "const")["r"]
        h = 28
        y = R.realised_variance(r, h)
        F = h * R.variance_states(r)["uncond"]
        u = R.log_calibrated(F, y, h)
        ok = slice(1000, 3000 - h)
        self.assertLess(float((np.log(y[ok]) - np.log(F[ok])).mean()), -0.02)
        self.assertLess(abs(float((np.log(y[ok]) - u[ok]).mean())), 0.02)
        y2 = y.copy()
        y2[2000:] *= 5.0                                      # outcomes of windows that end after bar 2000 + h
        np.testing.assert_array_equal(R.log_calibrated(F, y2, h)[:2000 + h], u[:2000 + h])

    def test_mean_calibration_removes_the_ratio_error_that_qlike_penalises(self):
        r = _returns(4, 4000, "const")["r"]
        h = 7
        y = R.realised_variance(r, h)
        F = h * R.variance_states(r)["ewma94"]                # a noisy forecast: E[y / F] > 1
        C = R.mean_calibrated(F, y, h)
        ok = slice(1000, 4000 - h)
        self.assertGreater(float((y[ok] / F[ok]).mean()), 1.03)
        self.assertLess(abs(float((y[ok] / C[ok]).mean()) - 1.0), 0.02)
        self.assertLess(float(R.qlike(y[ok], C[ok]).mean()), float(R.qlike(y[ok], F[ok]).mean()))
        self.assertAlmostEqual(C[1500] / F[1500], float((y[:1500 - h + 1] / F[:1500 - h + 1]).mean()), places=12)
        y2 = y.copy()
        y2[2000:] *= 5.0
        np.testing.assert_array_equal(R.mean_calibrated(F, y2, h)[:2000 + h], C[:2000 + h])

    def test_grid_cdf_interpolates_and_keeps_half_the_tail_mass_outside(self):
        Q = np.tile(np.arange(1.0, 20.0), (4, 1))             # quantile at level k/20 is k
        c = np.array([0.5, 1.5, 10.5, 25.0])
        np.testing.assert_allclose(R.grid_cdf(Q, c), [0.025, 0.075, 0.525, 0.975])
        self.assertTrue((np.diff(R.grid_cdf(np.tile(Q[0], (50, 1)), np.linspace(0, 21, 50))) >= 0).all())

    def test_grid_scores_are_proper_and_equivariant(self):
        g = W.rng("shocks", 5)
        y = g.standard_normal(200_000) - 1.0
        base = stats.norm.ppf(R.LEVELS)
        true_q = np.tile(base - 1.0, (len(y), 1))
        thr = -1.5
        best = R.grid_losses("min", true_q, y, thr)
        for wrong in (np.tile(base - 1.3, (len(y), 1)), np.tile(1.4 * base - 1.0, (len(y), 1))):
            other = R.grid_losses("min", wrong, y, thr)
            for k in R.GRID_SCORES:
                self.assertLess(float(best[k].mean()), float(other[k].mean()), k)
        # rescaling the grid is the same as passing a scale; scores use the repository's rules
        s = np.full(len(y), 1.3)
        a, b = R.grid_losses("min", true_q, y, thr, s), R.grid_losses("min", 1.3 * true_q, y, thr)
        for k in R.GRID_SCORES:
            np.testing.assert_allclose(a[k], b[k])
        np.testing.assert_allclose(best["pinball"], decision.pinball(true_q[:, 1], y, 0.10))
        p = R.grid_cdf(true_q, thr)
        np.testing.assert_allclose(best["brier"], decision.brier(p, y < thr))
        self.assertAlmostEqual(float(p[0]), float(stats.norm.cdf(-0.5)), delta=0.004)
        # the grid CRPS is a quadrature of the sample CRPS of the same distribution
        sample = stats.norm.ppf((np.arange(2000) + 0.5) / 2000) - 1.0
        exact = float(decision.crps_sample(sample, y[:4000]).mean())
        self.assertAlmostEqual(float(best["crps"][:4000].mean()), exact, delta=0.05 * exact)

    def test_upper_tail_targets_score_the_exceedance_above_the_threshold(self):
        y = np.array([0.5, 3.0])
        Q = np.tile(np.linspace(0.1, 1.9, 19), (2, 1))
        out = R.grid_losses("mdd", Q, y, 1.0)
        p = 1.0 - R.grid_cdf(Q, 1.0)
        np.testing.assert_allclose(out["brier"], [(p[0] - 0.0) ** 2, (p[1] - 1.0) ** 2])
        np.testing.assert_allclose(out["log"], [-math.log(1 - p[0]), -math.log(p[1])])


@unittest.skipUnless(HAVE, NEED)
class ReferenceTest(unittest.TestCase):
    ORIGIN, N, CUT = 400, 900, 700

    @classmethod
    def setUpClass(cls):
        cls.r = _returns(6, cls.N, "regime")["r"]
        cls.full = R.references(cls.r, cls.ORIGIN, refit=150, refresh=28)

    def test_every_reference_is_blind_to_later_bars(self):
        cut = R.references(self.r[:self.CUT], self.ORIGIN, refit=150, refresh=28)
        for v in R.VREFS:
            np.testing.assert_array_equal(cut["F"][v], self.full["F"][v][:, :self.CUT], err_msg=v)
        for v in R.PREFS:
            np.testing.assert_array_equal(cut["FQ"][v], self.full["FQ"][v][:, :self.CUT], err_msg=v)
            np.testing.assert_array_equal(cut["U"][v], self.full["U"][v][:, :self.CUT], err_msg=v)
        rows = self.CUT - self.ORIGIN
        for t in R.TARGETS:
            np.testing.assert_array_equal(cut["thr"][t], self.full["thr"][t])
            for hi in range(len(R.HORIZONS)):
                for d in R.DREFS:
                    np.testing.assert_array_equal(cut["Q"][t][hi][d], self.full["Q"][t][hi][d][:rows], err_msg=d)

    def test_shapes_names_and_positivity(self):
        self.assertEqual(tuple(self.full["F"]), R.VREFS)
        self.assertEqual(set(self.full["FQ"]), set(R.PREFS))
        self.assertEqual(set(self.full["U"]), set(R.PREFS))
        np.testing.assert_array_equal(self.full["FQ"]["ewma94"], self.full["F"]["ewma94"])
        np.testing.assert_array_equal(self.full["U"]["ewma94"], np.log(self.full["F"]["ewma94"]))
        for v in R.VREFS:
            self.assertEqual(self.full["F"][v].shape, (len(R.HORIZONS), self.N))
            self.assertTrue((self.full["F"][v] > 0).all(), v)
        for t in R.TARGETS:
            for hi in range(len(R.HORIZONS)):
                self.assertEqual(tuple(self.full["Q"][t][hi]), R.DREFS)
                for d in R.DREFS:
                    q = self.full["Q"][t][hi][d]
                    self.assertEqual(q.shape, (self.N - self.ORIGIN, len(R.LEVELS)))
                    self.assertTrue((np.diff(q, axis=1) >= -1e-15).all(), d)

    def test_flat_references_by_direct_computation(self):
        r2 = self.r ** 2
        st = R.variance_states(self.r)
        t = 500
        self.assertAlmostEqual(st["uncond"][t], r2[:t + 1].mean(), places=15)
        self.assertAlmostEqual(st["roll90"][t], r2[t - 89:t + 1].mean(), places=15)
        self.assertAlmostEqual(st["roll90"][10], r2[:11].mean(), places=15)
        s = r2[:28].mean()
        for x in r2[:t + 1]:
            s = 0.94 * s + 0.06 * x
        self.assertAlmostEqual(st["ewma94"][t], s, places=15)
        np.testing.assert_allclose(self.full["F"]["roll28"][1], 28 * st["roll28"])

    def test_garch_aggregation_is_the_sum_of_the_step_forecasts(self):
        w, a, b = 2e-5, 0.07, 0.90
        with mock.patch.object(R, "garch_fit", return_value=(w, a, b)):
            F, fallbacks = R.garch_forecasts(self.r, self.ORIGIN, 150)
        self.assertEqual(fallbacks, 0)
        v = float((self.r[:self.ORIGIN] ** 2).mean())
        for x in self.r[:601] ** 2:
            v = w + a * x + b * v                             # variance of bar 601 given bars <= 600
        for hi, h in enumerate(R.HORIZONS):
            step, total = v, 0.0
            for _ in range(h):
                total += step
                step = w + (a + b) * step
            self.assertAlmostEqual(F[hi, 600], total, delta=1e-12)

    def test_a_failed_fit_keeps_the_previous_parameters_and_is_counted(self):
        with mock.patch.object(R, "garch_fit", return_value=None):
            F, fallbacks = R.garch_forecasts(self.r, self.ORIGIN, 150)
        self.assertEqual(fallbacks, len(R.refit_bars(self.N, self.ORIGIN, 150)))
        self.assertTrue(np.isfinite(F).all() and (F > 0).all())

    def test_garch_fit_recovers_a_simulated_process(self):
        r = _returns(7, 6000, "garch_t", shock="gauss")["r"]
        w, a, b = R.garch_fit(r)
        self.assertAlmostEqual(a, 0.08, delta=0.03)
        self.assertAlmostEqual(b, 0.90, delta=0.04)
        self.assertAlmostEqual(w / (1 - a - b), W.DAILY_VOL ** 2, delta=0.4 * W.DAILY_VOL ** 2)

    def test_expanding_quantiles_equal_numpy_on_every_prefix(self):
        g = W.rng("shocks", 8)
        Z = g.standard_normal((3, 500))
        counts = [40, 41, 250, 500]
        got = R.expanding_quantiles(Z, counts)
        for k, L in enumerate(counts):
            np.testing.assert_allclose(got[k], np.quantile(Z[:, :L], R.LEVELS, axis=1).T, rtol=0, atol=1e-13)

    def test_quantile_references_by_direct_computation(self):
        hi, h, t = 1, 28, 650
        y = self.full["Y"]["mdd"][hi]
        mark = self.ORIGIN + ((t - self.ORIGIN) // 28) * 28
        done = mark - h + 1
        q = self.full["Q"]["mdd"][hi]
        row = t - self.ORIGIN
        np.testing.assert_allclose(q["emp"][row], np.quantile(y[:done], R.LEVELS), atol=1e-13)
        np.testing.assert_allclose(q["emp365"][row], np.quantile(y[done - 365:done], R.LEVELS), atol=1e-13)
        f = self.full["F"]["ewma94"][hi]
        np.testing.assert_allclose(q["imp:ewma94"][row], math.sqrt(f[t]) * R.standard_quantiles("mdd", h))
        z = y[:done] / np.sqrt(f[:done])
        np.testing.assert_allclose(q["fhs:ewma94"][row], math.sqrt(f[t]) * np.quantile(z, R.LEVELS), atol=1e-13)
        self.assertAlmostEqual(self.full["thr"]["mdd"][hi], np.quantile(y[:self.ORIGIN - h + 1], 0.8), places=14)
        self.assertEqual(R.base_vref("fhs:har"), "har")
        self.assertEqual(R.base_vref("emp"), "uncond")

    def test_nested_coefficient_uses_history_only_and_finds_a_planted_slope(self):
        h, hi = 7, 0
        p = _returns(9, 1500, "signal", kappa=0.8)
        ref = R.references(p["r"], 1000, refit=400)
        z = p["features"]["x_sig"]
        g, m = R.gamma_hat(ref["F"]["ewma94"][hi], ref["Y"]["rv"][hi], z, 1000, h)
        self.assertGreater(g, 0.2)
        z2 = z.copy()
        z2[1000 - h + 1:] = 99.0                              # features of windows not complete at the origin
        self.assertEqual(R.gamma_hat(ref["F"]["ewma94"][hi], ref["Y"]["rv"][hi], z2, 1000, h), (g, m))


@unittest.skipUnless(HAVE, NEED)
class ScoreDifferenceTest(unittest.TestCase):
    def test_qlike_differences_regroup_exactly_over_realisation_bars(self):
        p = _returns(10, 900)
        r2 = p["r"] ** 2
        g = W.rng("features", 10)
        for h in (7, 28):
            y = R.realised_variance(p["r"], h)
            a, b = 300, 800 - h
            fa = np.exp(g.standard_normal((b - a, 3))) * 0.02
            fb = np.exp(g.standard_normal((b - a, 3))) * 0.02
            d = R.qlike(y[a:b, None], fb) - R.qlike(y[a:b, None], fa)
            per_bar = R.qlike_per_bar(r2, fa, fb, a, b, h)
            self.assertEqual(per_bar.shape, (b - a + h - 1, 3))
            np.testing.assert_allclose(per_bar.sum(axis=0), d.sum(axis=0), rtol=1e-10)

    def test_statistics_by_direct_computation(self):
        g = W.rng("shocks", 12)
        D = g.standard_normal((200, 2)) + 0.1
        h = 7
        out = R.score_tests(D, h, ("hln", "nw1", "fb05", "bm8", "sub", "iid"))
        x = D[:, 0]
        e = x - x.mean()
        ac = np.array([float(e[k:] @ e[:200 - k]) / 200 for k in range(200)])
        v = ac[0] + 2 * ac[1:h].sum()
        corr = (200 + 1 - 2 * h + h * (h - 1) / 200) / 200
        self.assertAlmostEqual(out["hln"][0][0], x.mean() / math.sqrt(v / 200) * math.sqrt(corr), places=10)
        self.assertAlmostEqual(out["hln"][1], stats.t.ppf(0.95, 199), places=12)
        M = h + 1
        v = ac[0] + 2 * sum((1 - k / M) * ac[k] for k in range(1, M))
        self.assertAlmostEqual(out["nw1"][0][0], x.mean() / math.sqrt(v / 200), places=10)
        self.assertAlmostEqual(out["nw1"][1], 1.6448536, places=6)
        M = 100
        v = ac[0] + 2 * sum((1 - k / M) * ac[k] for k in range(1, M))
        self.assertAlmostEqual(out["fb05"][0][0], x.mean() / math.sqrt(v / 200), places=10)
        self.assertAlmostEqual(out["fb05"][1], R.kv_cv95(0.5), places=12)
        bm = x[200 - 8 * 25:].reshape(8, 25).mean(axis=1)
        self.assertAlmostEqual(out["bm8"][0][0], math.sqrt(8) * bm.mean() / bm.std(ddof=1), places=10)
        self.assertAlmostEqual(out["bm8"][1], stats.t.ppf(0.95, 7), places=12)
        sub = x[np.arange(199, -1, -7)]
        self.assertAlmostEqual(out["sub"][0][0], math.sqrt(len(sub)) * sub.mean() / sub.std(ddof=1), places=10)
        self.assertAlmostEqual(out["iid"][0][0], x.sum() / math.sqrt((x * x).sum()), places=10)
        np.testing.assert_allclose(R.autocovariances(D, 30), R.autocovariances(D)[:31], rtol=0, atol=1e-13)
        np.testing.assert_allclose(R.autocovariances(D, 30)[:, 0], ac[:31], rtol=0, atol=1e-13)
        flipped = R.score_tests(-D, h, ("nw1", "bm8"))
        np.testing.assert_allclose(flipped["nw1"][0], -out["nw1"][0])
        np.testing.assert_allclose(flipped["bm8"][0], -out["bm8"][0])

    def test_refusals_are_coded_not_guessed(self):
        g = W.rng("shocks", 13)
        D = g.standard_normal((275, 3))
        D[:, 1] = 0.0
        out = R.score_tests(D, 90, ("bm12", "sub", "fb10", "hln"))
        self.assertTrue((out["bm12"][2] == 1).all() and np.isnan(out["bm12"][0]).all())   # 275 // 180 < 4 batches
        self.assertEqual(out["sub"][2].tolist(), [0, 2, 0])                                # 4 windows; flat column
        self.assertEqual(out["fb10"][2].tolist(), [0, 2, 0])
        self.assertTrue(np.isnan(out["fb10"][0][1]))
        self.assertEqual(out["hln"][2][1], 2)

    def test_fixed_b_critical_values_agree_with_simulation(self):
        g = W.rng("shocks", 14)
        X = g.standard_normal((400, 6000))
        for name, b, tol in (("fb02", 0.2, 0.12), ("fb05", 0.5, 0.18), ("fb10", 1.0, 0.30)):
            t, crit, _ = R.score_tests(X, 1, (name,))[name]
            self.assertAlmostEqual(crit, R.kv_cv95(b), places=12)
            self.assertAlmostEqual(float(np.quantile(t, 0.95)), crit, delta=tol)

    def test_level_on_independent_and_on_overlapping_series(self):
        g = W.rng("shocks", 15)
        names = ("hln", "nw1", "nw3", "fb02", "fb05", "fb10", "bm12h1", "bm12", "bm8", "bm4", "sub", "iid")
        out = R.score_tests(g.standard_normal((600, 3000)), 7, names)
        for name in names:
            t, crit, code = out[name]
            self.assertTrue((code == 0).all(), name)
            for rate in (float((t > crit).mean()), float((t < -crit).mean())):
                self.assertGreater(rate, 0.03, name)
                self.assertLess(rate, 0.075, name)
        h = 28
        e = g.standard_normal((1500 + h - 1, 1500))
        c = np.concatenate([np.zeros((1, 1500)), np.cumsum(e, axis=0)])
        overlap = c[h:] - c[:-h]                              # moving sums: the dependence of h-bar windows
        out = R.score_tests(overlap, h, names)
        self.assertGreater(float((out["iid"][0] > out["iid"][1]).mean()), 0.30)   # rows are not observations
        for name in ("nw3", "fb05", "fb10", "bm12", "bm8", "bm4", "sub"):
            t, crit, _ = out[name]
            self.assertLess(float((t > crit).mean()), 0.085, name)

    def test_wilson_interval(self):
        w = R.wilson(100, 2000)
        self.assertAlmostEqual(w["rate"], 0.05)
        self.assertAlmostEqual(w["lo"], 0.04128, places=4)
        self.assertAlmostEqual(w["hi"], 0.06044, places=4)
        self.assertIsNone(R.wilson(0, 0)["rate"])
        self.assertLess(R.wilson(123, 2000)["hi"], 0.075)     # the largest count that passes 7.5% at 2 000
        self.assertGreater(R.wilson(129, 2000)["hi"], 0.075)


@unittest.skipUnless(HAVE, NEED)
class WorldTest(unittest.TestCase):
    def test_interface_determinism_and_truth(self):
        for kind in W.NULL_KINDS + W.ALT_KINDS:
            ds, truth = W.make(kind, 21, 800)
            ds2, _ = W.make(kind, 21, 800)
            ds3, _ = W.make(kind, 22, 800)
            self.assertEqual(ds.id, f"risk01a-{kind}-21")
            np.testing.assert_array_equal(ds.columns["close"], ds2.columns["close"])
            self.assertFalse(np.array_equal(ds.columns["close"], ds3.columns["close"]))
            self.assertEqual(truth["null"], kind in W.NULL_KINDS, kind)
            self.assertEqual(truth["sigma"].shape, (800,))
            self.assertTrue((truth["sigma"] > 0).all())
            self.assertFalse(truth["returns_predictable"])
            expect = set(W.NULL_FEATURES) if kind in W.NULL_KINDS else {W.ALT_FEATURE[kind]}
            self.assertEqual(set(ds.columns) - {"close"}, expect)
            self.assertEqual(truth["sources"], [] if truth["null"] else [W.ALT_FEATURE[kind]])
        self.assertTrue(W.make("signal", 21, 300, kappa=0.0)[1]["null"])
        self.assertTrue(W.make("volstate", 21, 300, ratio=1.0)[1]["null"])
        with self.assertRaises(ValueError):
            W.make("const", 21, 300, nonsense=1)
        with self.assertRaises(ValueError):
            W.make("nonsense", 21, 300)

    def test_null_features_do_not_depend_on_the_price_process(self):
        a, b = W.path("const", 23, 600), W.path("breaks", 23, 600)
        self.assertFalse(np.array_equal(a["r"], b["r"]))
        for f in W.NULL_FEATURES:
            np.testing.assert_array_equal(a["features"][f], b["features"][f])
        signs = [np.sign(np.polyfit(np.arange(3000), W.null_features(s, 3000)["x_trend"], 1)[0]) for s in range(40)]
        self.assertTrue(8 < sum(s > 0 for s in signs) < 32)   # the trend has a random direction

    def test_standardised_features_are_the_lab_z_score_of_the_raw_ones(self):
        f = W.null_features(26, 1200)
        self.assertEqual(tuple(f), W.NULL_FEATURES)
        self.assertTrue(set(W.STATIONARY_FEATURES) < set(W.NULL_FEATURES))
        for raw in ("x_ar999", "x_trend"):
            z = f[f"{raw}_z90"]
            self.assertTrue(np.isfinite(z).all())                                  # no gap at the start
            want = lab_features.apply(f[raw], {"op": "zscore", "w": 90})
            np.testing.assert_allclose(z[89:], want[89:], rtol=1e-9, atol=1e-9)
            t = 700
            w = f[raw][t - 89:t + 1]
            self.assertAlmostEqual(z[t], (f[raw][t] - w.mean()) / w.std(ddof=1), places=9)
        slope = abs(np.polyfit(np.arange(1200), f["x_trend_z90"], 1)[0]) * 1200
        self.assertLess(slope, 0.5)                                                # the trend is gone
        self.assertGreater(abs(np.polyfit(np.arange(1200), f["x_trend"], 1)[0]) * 1200, 2.5)

    def test_volatility_processes_are_what_they_say(self):
        n = 4000
        self.assertTrue((W.path("const", 24, n)["sigma"] == W.DAILY_VOL).all())
        reg = W.path("regime", 24, n)["sigma"]
        self.assertEqual(set(np.unique(reg)), {0.015, 0.045})
        brk = W.path("breaks", 24, n)
        steps = np.flatnonzero(np.diff(brk["sigma"]) != 0)
        self.assertEqual([int(s) + 1 for s in steps], brk["extra"]["breaks"])
        self.assertIn(len(steps), (1, 2))
        self.assertAlmostEqual(float(np.log(brk["sigma"]).mean()), math.log(W.DAILY_VOL), places=12)
        dec = np.log(W.path("decline", 24, n, garch_a=0.0, garch_b=0.0)["sigma"])
        self.assertAlmostEqual(float(dec[0] - dec[-1]), math.log(3.0), places=9)
        vs = W.path("volstate", 24, n)
        self.assertAlmostEqual(float(vs["sigma"].max() / vs["sigma"].min()), 1.5, places=12)   # a volatility ratio
        np.testing.assert_array_equal(vs["features"]["x_state"], vs["extra"]["state"])
        noisy = W.path("volstate", 24, n, accuracy=0.75)
        self.assertAlmostEqual(float((noisy["features"]["x_state"] == noisy["extra"]["state"]).mean()), 0.75, delta=0.03)
        g = W.path("garch_t", 24, 60_000)
        self.assertAlmostEqual(float((g["sigma"] ** 2).mean()), W.DAILY_VOL ** 2, delta=0.15 * W.DAILY_VOL ** 2)
        lev = W.path("leverage", 24, 60_000)
        down = lev["r"][:-1] < 0
        self.assertGreater(float(lev["sigma"][1:][down].mean()), float(lev["sigma"][1:][~down].mean()))

    def test_the_signal_leads_variance_only_in_the_alternative(self):
        for kappa, lo, hi in ((0.0, -0.05, 0.05), (0.8, 0.5, 1.0)):
            p = W.path("signal", 25, 20_000, kappa=kappa)
            c = float(np.corrcoef(p["features"]["x_sig"][:-1], np.log(p["sigma"][1:]))[0, 1])
            self.assertTrue(lo < c < hi, (kappa, c))

    def test_seed_blocks_are_disjoint_and_lanes_stay_inside_them(self):
        self.assertEqual(W.suite_of(0), "test")
        self.assertEqual(W.suite_of(999_999), "test")
        self.assertEqual(W.suite_of(1_000_000), "tune")
        self.assertEqual(W.suite_of(50_000_000), "report")
        with self.assertRaises(ValueError):
            W.rng("shocks", -1)
        used = {}
        for suite in S.SUITES:
            ranges = S.seed_ranges(suite)
            block = S.SUITES[suite]["block"]
            for key, (first, last) in ranges.items():
                self.assertEqual(W.suite_of(first), block)
                self.assertEqual(W.suite_of(last), block)
                used[suite, key] = (first, last)
        spans = sorted(used.values())
        for (_, last), (first, _) in zip(spans, spans[1:]):
            self.assertLess(last, first)                      # no seed is shared by two cells or two suites
        self.assertLess(max(v[1] for k, v in used.items() if k[0] in ("refs", "tune")), 20_000_000)
        self.assertLess(max(v[1] for v in used.values()), 60_000_000)


@unittest.skipUnless(HAVE, NEED)
class RunnerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = S.cell_plan(S.make_plan("smoke"), "breaks", "breaks")
        cls.path = W.path("breaks", 31, S.N_TOTAL)
        cls.out = S.evaluate(cls.path, cls.plan)

    def test_the_symmetric_pair_is_an_exact_null_by_the_sign_of_the_feature(self):
        flipped = dict(self.path, features={k: -v for k, v in self.path["features"].items()})
        out = S.evaluate(flipped, self.plan)
        modes = [m for _, m in self.plan["variants"]]
        sym = np.array([m != "nest_best" for m in modes])
        np.testing.assert_allclose(out["dbar"][sym], -self.out["dbar"][sym], rtol=1e-9, atol=1e-15)
        np.testing.assert_allclose(out["dbar"][~sym], self.out["dbar"][~sym], rtol=1e-9, atol=1e-15)
        for key in ("stats", "pb"):
            a, b = self.out[key], out[key]
            np.testing.assert_array_equal(b[sym][..., 2], a[sym][..., 3])        # upper and lower swap
            np.testing.assert_array_equal(b[sym][..., 3], a[sym][..., 2])
            np.testing.assert_allclose(b[sym][..., 4], -a[sym][..., 4], rtol=1e-7, atol=1e-9)
            np.testing.assert_allclose(b[~sym][..., 4], a[~sym][..., 4], rtol=1e-7, atol=1e-9)

    def test_counts_are_consistent_and_refusals_follow_the_design(self):
        st = self.out["stats"]
        self.assertTrue(((st[..., 0] + st[..., 1]) <= 1).all())
        self.assertTrue((st[..., 2] + st[..., 3] <= st[..., 0]).all())
        tests = list(self.plan["tests"])
        hi, ni = R.HORIZONS.index(90), R.BARS.index(365)
        self.assertTrue((st[:, :, hi, ni, tests.index("bm12"), 1] == 1).all())    # 275 rows, 180-bar batches
        self.assertTrue((st[:, :, 0, :, tests.index("bm12"), 0] == 1).all())
        self.assertTrue((self.out["ref_point"] > 0).all() and (self.out["ref_grid"] > 0).all())
        self.assertEqual(self.out["ref_point"].shape[0], len(R.PREFS))
        self.assertTrue((st[:, :, :, :, tests.index("bm4"), 0].sum(axis=(0, 1)) > 0).any())

    def test_chunks_merge_to_the_same_totals(self):
        whole = S.sim_chunk(("breaks", "breaks", {}, [31, 32], self.plan))[2]
        parts = S.empty_acc("breaks", self.plan)
        S.add_path(parts, self.out)
        S.add_path(parts, S.evaluate(W.path("breaks", 32, S.N_TOTAL), self.plan))
        self.assertEqual(whole["sims"], 2)
        for k in ("stats", "pb", "dbar", "ref_point", "ref_grid"):
            np.testing.assert_array_equal(whole[k], parts[k])

    def test_run_writes_a_complete_document_resumes_and_renders(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(S, "WORK", Path(tmp) / "work"):
            out = Path(tmp) / "report.json"
            doc = S.run("smoke", out, workers=1, scale=0.25, verbose=False)
            self.assertTrue(doc["complete"])
            self.assertEqual(doc["code_sha256"], S.code_sha256())
            self.assertEqual(set(doc["cells"]), {k for k, _, _ in S.CELLS})
            self.assertEqual(set(doc["conf9"]), {k for k, _ in S.CONF9_CELLS})
            cell = doc["cells"]["regime"]
            self.assertEqual(cell["sims"], 1)
            self.assertEqual(np.shape(cell["stats"]["eligible"]),
                             (13, len(R.TS), len(R.HORIZONS), len(R.BARS), len(R.TUNE_TESTS)))
            self.assertNotIn(["x_trend_z90", "sym_stress"], cell["variants"])
            self.assertIn(["x_trend_z90", "nest_best"], cell["variants"])
            self.assertEqual(np.shape(doc["cells"]["signal:k0.4"]["stats"]["upper"])[0], 1)
            self.assertEqual(doc["seed_ranges"]["regime"], [20_000, 20_000])
            first = json.loads(out.read_text(encoding="utf-8"))
            with mock.patch.object(S, "run_task", side_effect=AssertionError("recomputed")):
                again = S.run("smoke", out, workers=1, scale=0.25, verbose=False)
            self.assertEqual(again["runtime"]["sessions"], 2)
            for k in ("cells", "conf9", "grid", "seed_ranges", "code_sha256"):
                self.assertEqual(json.loads(json.dumps(again[k])), first[k])
            with mock.patch.object(S, "code_sha256", return_value="other"), self.assertRaises(SystemExit):
                S.run("smoke", out, workers=1, scale=0.25, verbose=False)
            # the same document through selection and rendering
            choice = Path(tmp) / "choice.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(T.main(["--select-refs", str(out), "--select-tests", str(out), "--choice", str(choice)]), 0)
            picked = json.loads(choice.read_text(encoding="utf-8"))
            self.assertEqual(set(picked["best"]), set(doc["cells"]))
            self.assertIn(picked["best"]["const"]["rv/qlike"][0], R.PREFS)
            self.assertIn(picked["best"]["const"]["min/crps"][3], R.DREFS)
            self.assertEqual(picked["tests"][:2], list(R.ALWAYS))
            self.assertEqual(len(picked["tests"]), 5)
            self.assertEqual(len(picked["pb_tests"]), 3)
            (Path(tmp) / "tuning.json").write_text(out.read_text(encoding="utf-8"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(T.main(["--render", tmp]), 0)
            text = (Path(tmp) / "tables.md").read_text(encoding="utf-8")
            for title in ("## T1. The VAL-01 mechanism, stated first", "## T2.", "## T3.", "## T4.", "## T5.",
                          "## T6.", "## T7.", "## T8.", "## T9."):
                self.assertIn(title, text)
            self.assertLess(text.index("## T1."), text.index("## T2."))
            combos = len(R.TS) * len(R.TUNE_TESTS) + len(R.PB_TUNE_TESTS)
            cells = len(R.HORIZONS) * len(R.BARS)
            meta = json.loads((Path(tmp) / "decisions.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["combinations"], combos * cells)
            self.assertEqual(meta["counts"]["upper"]["incomplete"], combos * cells)       # one path per cell
            lines = (Path(tmp) / "power.csv").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines) - 1, len(S.ALT_CELLS) * combos * cells)

    def test_partial_state_round_trip(self):
        acc = S.empty_acc("breaks", self.plan)
        S.add_path(acc, self.out)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.partial.npz"
            S.save_partial(path, {"cells": {"breaks": acc}, "conf9": {}}, {"done": 3})
            with np.load(path) as npz:
                meta, state = json.loads(str(npz["meta"])), S._unflatten(npz)
        self.assertEqual(meta, {"done": 3})
        self.assertEqual(state["cells"]["breaks"]["sims"], 1)
        np.testing.assert_array_equal(state["cells"]["breaks"]["stats"], acc["stats"])

    def test_conf9_null_cell_counts_and_refusals(self):
        _, key, acc = S.conf9_chunk(("ratio1:acc1", {"ratio": 1.0, "accuracy": 1.0}, list(range(40, 46))))
        st = acc["stats"]
        self.assertEqual(acc["sims"], 6)
        hi, ni = R.HORIZONS.index(90), R.BARS.index(365)
        self.assertTrue((st[hi, ni, :, 1] == 6).all())        # 4 windows: below the minimum of 12
        self.assertTrue((st[0, :, 0, 0] == 6).all())
        self.assertTrue((st[..., 2] <= st[..., 0]).all())

    def test_declaration_names_every_range_before_use(self):
        d = S.declaration()
        self.assertEqual(d["namespace"], 128)
        self.assertEqual(d["suites"]["report"]["ranges"]["const"], [50_000_000, 50_002_099])
        self.assertEqual(d["suites"]["tune"]["ranges"]["decline"], [10_500_000, 10_500_599])
        self.assertNotIn("signal:k0.2", d["suites"]["tune"]["ranges"])
        self.assertEqual(d["suites"]["refs"]["ranges"]["signal:k0.2"], [1_600_000, 1_600_199])
        self.assertEqual(d["suites"]["report"]["ranges"]["conf9/ratio1:acc1"], [52_000_000, 52_001_999])
        self.assertEqual(d["code_sha256"], S.code_sha256())


def _fake(tests=("nw1",), pb_tests=(), sims=2100):
    """A result document with one null world and four cells, every count at a passing value."""
    variants = [["x_ar98", "sym_best"], ["x_trend", "sym_best"], ["x_ar98", "nest_best"], ["x_ar98", "sym_stress"]]
    shape = (len(variants), len(R.TS), len(R.HORIZONS), len(R.BARS), len(tests))
    pshape = (len(variants), len(R.HORIZONS), len(R.BARS), len(pb_tests))
    base = {"eligible": 2000.0, "refused": 0.0, "upper": 100.0, "lower": 100.0, "sum_t": 0.0, "sum_t2": 2000.0}
    cell = {"null": True, "sims": sims, "variants": variants,
            "stats": {f: np.full(shape, v) for f, v in base.items()},
            "pb": {f: np.full(pshape, v) for f, v in base.items()}}
    return {"grid": {"tests": list(tests), "pb_tests": list(pb_tests)}, "cells": {"const": cell}}


@unittest.skipUnless(HAVE, NEED)
class DecisionTest(unittest.TestCase):
    def _one(self, doc, ni, **kw):
        return next(d for d in T.decide(doc, **kw) if d["ts"] == "rv/qlike" and d["horizon"] == 7
                    and d["bars"] == R.BARS[ni] and d["test"] == "nw1")

    def test_the_rule_cell_by_cell(self):
        doc = _fake()
        st = doc["cells"]["const"]["stats"]
        q = R.TS_NAMES.index("rv/qlike")
        st["upper"][0, q, 0, 0, 0] = 123          # Wilson upper 7.48%: passes
        st["upper"][1, q, 0, 1, 0] = 129          # trending feature above the bound
        st["lower"][2, q, 0, 2, 0] = 400          # nested candidate is worse: not an error of the upper tail
        st["eligible"][0, q, 0, 3, 0] = 1999      # one computed simulation short
        st["sum_t"][0, q, 0, 4, 0] = 201.0        # mean t = 0.1005
        st["upper"][3, q, 0, 0, 0] = 300          # the stress cell fails where the others pass
        a = self._one(doc, 0)
        self.assertEqual([a[k] for k in ("upper", "strict", "stress", "upper_d1", "stress_d1")],
                         ["valid", "valid", "failed", "valid", "failed"])
        self.assertAlmostEqual(a["worst_sym"], R.wilson(123, 2000)["hi"], places=12)
        self.assertEqual(a["worst_sym_cell"], "const/x_ar98")
        self.assertEqual(a["worst_stress_cell"], "const/x_ar98")
        b = self._one(doc, 1)
        self.assertEqual([b[k] for k in ("upper", "strict", "upper_d1", "strict_d1")],
                         ["failed", "failed", "valid", "valid"])
        self.assertEqual(b["worst_sym_cell"], "const/x_trend")
        c = self._one(doc, 2)
        self.assertEqual([c[k] for k in ("upper", "strict", "upper_d1", "strict_d1")],
                         ["valid", "failed", "valid", "failed"])
        d = self._one(doc, 3)
        self.assertEqual([d[k] for k in ("upper", "strict", "upper_d1")], ["incomplete"] * 3)
        self.assertEqual((d["cells_incomplete"], d["min_eligible"], d["cells"]), (1, 1999, 4))
        e = self._one(doc, 4)
        self.assertEqual([e[k] for k in ("upper", "strict", "upper_d1")], ["failed"] * 3)
        self.assertAlmostEqual(e["max_abs_mean_sym"], 0.1005, places=12)
        st["sum_t"][0, q, 0, 4, 0] = -199.0
        self.assertEqual(self._one(doc, 4)["upper"], "valid")
        st["upper"][0, q, 0, 3, 0] = 500          # a violation among complete cells outranks incompleteness
        st["eligible"][0, q, 0, 3, 0] = 2000
        st["eligible"][1, q, 0, 3, 0] = 0
        self.assertEqual(self._one(doc, 3)["upper"], "failed")
        others = [x for x in T.decide(doc) if x["ts"] != "rv/qlike"]
        self.assertTrue(all(x["upper"] == "valid" and x["strict"] == "valid" for x in others))
        self.assertEqual(len(T.decide(doc)), len(R.TS) * len(R.HORIZONS) * len(R.BARS))

    def test_wilson_bound_matches_the_scalar_form(self):
        for k, n in ((0, 2000), (123, 2000), (129, 2000), (57, 600)):
            self.assertAlmostEqual(float(T.wilson_hi(k, n)), R.wilson(k, n)["hi"], places=14)
        self.assertTrue(np.isnan(T.wilson_hi(0, 0)))

    def test_per_bar_tests_are_combinations_of_qlike_only(self):
        doc = _fake(tests=("nw1", "fb05"), pb_tests=("iid",))
        doc["cells"]["const"]["pb"]["upper"][0, 1, 2, 0] = 900
        rows = [d for d in T.decide(doc) if d["test"] == "pb_iid"]
        self.assertEqual({d["ts"] for d in rows}, {"rv/qlike"})
        self.assertEqual(len(rows), len(R.HORIZONS) * len(R.BARS))
        bad = [d for d in rows if d["upper"] == "failed"]
        self.assertEqual([(d["horizon"], d["bars"]) for d in bad], [(R.HORIZONS[1], R.BARS[2])])

    def test_family_choice_follows_the_declared_rule(self):
        doc = _fake(tests=R.TUNE_TESTS, pb_tests=R.PB_TUNE_TESTS, sims=600)
        cell = doc["cells"]["const"]
        for rec in (cell["stats"], cell["pb"]):
            rec["eligible"][:] = 600
            rec["upper"][:] = 30
            rec["lower"][:] = 30
        t = list(R.TUNE_TESTS)
        cell["stats"]["upper"][..., t.index("fb02")] = 200                 # the most powerful member fails
        cell["stats"]["upper"][:, :, :2, :, t.index("nw1")] = 200          # nw1 passes in half of the entries
        cell["stats"]["upper"][:, :, :2, :, t.index("nw3")] = 200
        cell["stats"]["upper"][0, 0, 2, 0, t.index("nw1")] = 200           # and in a few fewer: still a tie
        cell["stats"]["eligible"][..., t.index("bm12h1")] = 500            # computed in under 90% of paths
        cell["pb"]["upper"][..., list(R.PB_TUNE_TESTS).index("bm12")] = 200
        out = T.select_tests(doc)
        self.assertEqual(out["tests"], ["hln", "sub", "nw1", "fb05", "bm12"])
        self.assertEqual(out["pb_tests"], ["iid", "fb02", "bm8"])
        sh = out["tuning_shares"]
        self.assertEqual(sh["fb05"]["share"], 1.0)
        self.assertEqual(sh["fb02"]["share"], 0.0)
        self.assertEqual(sh["bm12h1"]["passed"], 0)
        self.assertAlmostEqual(sh["nw3"]["share"], 0.5)
        self.assertLess(sh["nw1"]["share"], 0.5)
        self.assertEqual(sh["nw1"]["entries"], 3 * len(R.TS) * len(R.HORIZONS) * len(R.BARS))   # stress cells excluded

    def test_best_reference_is_the_lowest_mean_at_the_longest_sample(self):
        point = np.ones((2, len(R.PREFS), len(R.POINT_SCORES), len(R.HORIZONS), len(R.BARS)))
        grid = np.ones((2, len(R.DREFS), len(R.TARGETS), len(R.GRID_SCORES), len(R.HORIZONS), len(R.BARS)))
        point[0, R.PREFS.index("c:garch"), 1, 2, -1] = 0.5
        point[0, R.PREFS.index("har"), 1, 2, 0] = 0.1                      # better only at the shortest sample
        grid[0, R.DREFS.index("fhs:ewma97"), R.TARGETS.index("min"), R.GRID_SCORES.index("brier"), 3, -1] = 0.2
        doc = {"cells": {"w": {"sims": 4, "ref_point": point.tolist(), "ref_grid": grid.tolist()}}}
        best = T.best_references(doc)["w"]
        self.assertEqual(best["rv/qlike"], ["uncond", "uncond", "c:garch", "uncond"])
        self.assertEqual(best["min/brier"], ["emp", "emp", "emp", "fhs:ewma97"])
        self.assertEqual(best["rv/mse_log"], ["uncond"] * 4)

    def test_power_verdicts(self):
        self.assertEqual(T.verdict(None), "no valid test")
        self.assertEqual(T.verdict(R.wilson(900, 1000)), "confirmable")
        self.assertEqual(T.verdict(R.wilson(810, 1000)), "marginal")
        self.assertEqual(T.verdict(R.wilson(400, 1000)), "not confirmable")
        rows = T.analytic()
        self.assertAlmostEqual(rows[0]["mean_log_bias"], special.digamma(3.5) + math.log(2 / 7), places=12)
        self.assertAlmostEqual(rows[0]["p_min_positive"], 3432 / 16384, places=12)
        self.assertAlmostEqual(rows[3]["windows"][365], 275 / 90, places=12)


@unittest.skipUnless(HAVE, NEED)
class ContractProposalTest(unittest.TestCase):
    def test_the_proposed_extension_is_ignored_by_contract_v1(self):
        from lab.spec import compute_id, normalize, spec_id
        root = Path(__file__).resolve().parents[1]
        spec = json.loads((root / "lab" / "examples" / "conditional_rule.json").read_text(encoding="utf-8"))
        text = (root / "docs" / "lab" / "results" / "risk01a" / "CONTRACT_PROPOSAL.md").read_text(encoding="utf-8")
        block = text[text.index('"extensions": {"RISK-01A": {'):]
        block = block[:block.index("```")]
        ext = json.loads("{" + block + "}")["extensions"]
        self.assertEqual(ext["RISK-01A"]["schema"], "btc-lab/risk-forecast/0")
        self.assertEqual(ext["RISK-01A"]["target"]["kind"], "realised_variance")
        carried = dict(spec, extensions=ext)
        self.assertEqual(compute_id(normalize(carried)), compute_id(normalize(spec)))    # the engine computes none of it
        self.assertNotEqual(spec_id(normalize(carried)), spec_id(normalize(spec)))       # but it is on record


RESULTS = Path(__file__).resolve().parents[1] / "docs" / "lab" / "results" / "risk01a"


@unittest.skipUnless(HAVE, NEED)
class CommittedResultTest(unittest.TestCase):
    """The committed files are the outputs of the committed code, by hash and by recomputation."""

    def test_declaration_is_what_the_code_declares(self):
        self.assertEqual(T.load(RESULTS / "declaration.json"), json.loads(json.dumps(S.declaration())))

    def test_tuning_files_and_the_choice_made_from_them(self):
        refs, tune, choice = (T.load(RESULTS / n) for n in ("refs.json", "tuning.json", "choice.json"))
        for doc, suite in ((refs, "refs"), (tune, "tune")):
            self.assertEqual(doc["code_sha256"], S.code_sha256())
            self.assertTrue(doc["complete"])
            self.assertEqual(doc["suite"], suite)
            self.assertEqual(doc["seed_ranges"], S.declaration()["suites"][suite]["ranges"])
            self.assertEqual(doc["runtime"]["done"], doc["runtime"]["tasks"])
        self.assertEqual({k: c["sims"] for k, c in refs["cells"].items()}, {k: 200 for k, _, _ in S.CELLS})
        self.assertEqual({k: c["sims"] for k, c in tune["cells"].items()}, {k: 600 for k in W.NULL_KINDS})
        self.assertEqual(choice["refs_sha256"], S.file_sha256(RESULTS / "refs.json"))
        self.assertEqual(choice["tuning_sha256"], S.file_sha256(RESULTS / "tuning.json"))
        self.assertEqual(tune["choice_sha256"] is not None, True)
        self.assertEqual(choice["best"], T.best_references(refs))
        picked = T.select_tests(tune)
        self.assertEqual(choice["tests"], picked["tests"])
        self.assertEqual(choice["pb_tests"], picked["pb_tests"])
        self.assertEqual(choice["tuning_shares"], json.loads(json.dumps(picked["tuning_shares"])))
        self.assertEqual(tune["grid"]["tests"], list(R.TUNE_TESTS))
        self.assertEqual(tune["grid"]["modes"], ["sym_best", "nest_best"])

    def test_report_is_the_single_run_of_the_frozen_code_and_choice(self):
        report, choice = T.load(RESULTS / "report.json"), T.load(RESULTS / "choice.json")
        self.assertEqual(report["code_sha256"], S.code_sha256())
        self.assertEqual(report["choice_sha256"], S.file_sha256(RESULTS / "choice.json"))
        self.assertTrue(report["complete"])
        self.assertEqual(report["suite"], "report")
        self.assertEqual(report["scale"], 1.0)
        self.assertEqual(report["runtime"]["done"], report["runtime"]["tasks"])
        self.assertEqual(report["seed_ranges"], S.declaration()["suites"]["report"]["ranges"])
        self.assertEqual(report["grid"]["tests"], choice["tests"])
        self.assertEqual(report["grid"]["pb_tests"], choice["pb_tests"])
        self.assertEqual(report["grid"]["modes"], list(S.MODES))
        want = {k: (2100 if kind in W.NULL_KINDS else 1000) for k, kind, _ in S.CELLS}
        self.assertEqual({k: c["sims"] for k, c in report["cells"].items()}, want)
        self.assertEqual({k: c["sims"] for k, c in report["conf9"].items()}, {k: 2000 for k, _ in S.CONF9_CELLS})
        for cell in report["cells"].values():
            e, r = np.asarray(cell["stats"]["eligible"]), np.asarray(cell["stats"]["refused"])
            self.assertTrue(((e + r) <= cell["sims"]).all())
            self.assertTrue((np.asarray(cell["stats"]["upper"]) + np.asarray(cell["stats"]["lower"]) <= e).all())

    def test_tables_and_decisions_are_rendered_from_the_report_by_the_frozen_script(self):
        meta = T.load(RESULTS / "decisions.json")
        self.assertEqual(meta["report_sha256"], S.file_sha256(RESULTS / "report.json"))
        self.assertEqual(meta["tables_sha256"], S.file_sha256(Path(T.__file__)))
        self.assertEqual((meta["bound"], meta["mean_bound"], meta["min_sims"]), (0.075, 0.1, 2000))
        text, decisions, power = T.render(RESULTS)
        self.assertEqual(text + "\n", (RESULTS / "tables.md").read_text(encoding="utf-8"))
        self.assertEqual(meta["combinations"], len(decisions))
        for key, counts in meta["counts"].items():
            for status, n in counts.items():
                self.assertEqual(n, sum(d[key] == status for d in decisions), (key, status))
        combos = (RESULTS / "combinations.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(combos) - 1, len(decisions))
        rows = (RESULTS / "power.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows) - 1, len(power))
        self.assertLess(text.index("## T1. The VAL-01 mechanism, stated first"), text.index("## T2."))
        # every reported combination has its three readings; none is omitted
        tests = T.load(RESULTS / "choice.json")
        expect = (len(R.TS) * len(tests["tests"]) + len(tests["pb_tests"])) * len(R.HORIZONS) * len(R.BARS)
        self.assertEqual(len(decisions), expect)
        self.assertTrue(all(d[k] in T.STATUSES for d in decisions for k in ("upper", "strict", "stress")))

    def test_protocol_quotes_the_frozen_hashes(self):
        text = (RESULTS / "PROTOCOL.md").read_text(encoding="utf-8")
        self.assertNotIn("@", text)
        for value in (S.code_sha256(), S.file_sha256(RESULTS / "choice.json"),
                      S.file_sha256(RESULTS / "refs.json"), S.file_sha256(RESULTS / "tuning.json"),
                      S.file_sha256(Path(T.__file__))):
            self.assertIn(value, text)


if __name__ == "__main__":
    unittest.main()
