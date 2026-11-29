"""Decision evaluation (DEC-01): scoring rules, reference forecasts, synthetic worlds, self-check.

Synthetic data only. A passing test shows that the code recovers a truth that was planted in a
synthetic world; it is not evidence about any market.
"""
import contextlib
import importlib.util
import io
import math
import unittest

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from scipy import stats

    from lab import decision as D
    from lab import engine as G
    from lab import policy as P
    from lab import worlds
    from lab.spec import normalize


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class ScoringTest(unittest.TestCase):
    def test_pinball_loss_is_minimised_at_the_quantile(self):
        y = np.random.default_rng(0).standard_t(4, 5001)
        grid = np.linspace(-4, 4, 1601)
        for tau in (0.1, 0.5, 0.9):
            loss = D.pinball(grid[:, None], y[None, :], tau).mean(axis=1)
            self.assertAlmostEqual(grid[loss.argmin()], np.quantile(y, tau), delta=0.01)
        self.assertEqual(D.pinball(1.0, 3.0, 0.9), 1.8)                 # under-forecast
        self.assertAlmostEqual(float(D.pinball(3.0, 1.0, 0.9)), 0.2)    # over-forecast

    def test_brier_and_log_scores_are_proper(self):
        grid = np.linspace(0.001, 0.999, 999)
        for p in (0.1, 0.3, 0.7):
            for score in (D.brier, D.log_score):
                expected = p * score(grid, 1.0) + (1 - p) * score(grid, 0.0)
                self.assertAlmostEqual(grid[expected.argmin()], p, delta=1e-9)
        self.assertEqual(float(D.log_score(1.0, 0.0)), math.inf)        # certainty that fails
        self.assertEqual(float(D.log_score(1.0, 1.0)), 0.0)

    def test_crps_of_a_sample_forecast(self):
        rng = np.random.default_rng(1)
        x, y = rng.standard_normal(40), rng.standard_normal(7)
        brute = np.abs(x[None, :] - y[:, None]).mean(axis=1) - 0.5 * np.abs(x[:, None] - x[None, :]).mean()
        np.testing.assert_allclose(D.crps_sample(x, y), brute, rtol=1e-12)
        # against the closed form for a standard normal forecast
        big = stats.norm.ppf((np.arange(4000) + 0.5) / 4000)
        closed = y * (2 * stats.norm.cdf(y) - 1) + 2 * stats.norm.pdf(y) - 1 / math.sqrt(math.pi)
        np.testing.assert_allclose(D.crps_sample(big, y), closed, atol=2e-4)
        # proper: the true law scores better on average than a shifted or a narrowed one
        truth = rng.standard_normal(3000)
        self.assertLess(D.crps_sample(big, truth).mean(), D.crps_sample(big + 0.5, truth).mean())
        self.assertLess(D.crps_sample(big, truth).mean(), D.crps_sample(0.5 * big, truth).mean())

    def test_murphy_decomposition_is_exact(self):
        rng = np.random.default_rng(2)
        p = rng.choice([0.05, 0.2, 0.5, 0.9], 2000)
        event = (rng.random(2000) < np.clip(p + 0.1, 0, 1)).astype(float)   # miscalibrated on purpose
        m = D.murphy(p, event)
        self.assertAlmostEqual(m["brier"], m["reliability"] - m["resolution"] + m["uncertainty"], delta=1e-12)
        self.assertGreater(m["reliability"], 0.0)
        base = D.murphy(np.full(2000, event.mean()), event)             # the base rate: no resolution
        self.assertAlmostEqual(base["resolution"], 0.0, delta=1e-12)
        self.assertAlmostEqual(base["reliability"], 0.0, delta=1e-12)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class ForecastTest(unittest.TestCase):
    def test_expanding_forecasts_use_only_matured_labels(self):
        rng = np.random.default_rng(3)
        label, state = rng.standard_normal(900), (rng.random(900) < 0.3).astype(float)
        rows, maturity, cuts = np.arange(0, 880, 5), 29, (-0.5,)
        for st in (None, state):
            Q, C = D.expanding(label, maturity, rows, st, cuts=cuts, min_train=100)
            cut = 600
            later = label.copy()
            later[cut - maturity + 1:] = 99.0                   # everything not yet known at `cut`
            Q2, C2 = D.expanding(later, maturity, rows, st, cuts=cuts, min_train=100)
            before = rows <= cut
            np.testing.assert_array_equal(Q[before], Q2[before])
            np.testing.assert_array_equal(C[before], C2[before])
            self.assertFalse(np.array_equal(Q[~before], Q2[~before]))
            self.assertTrue(np.isnan(Q[rows < 100 + maturity - 1]).all())       # no forecast yet
            self.assertTrue(((C[np.isfinite(C)] > 0) & (C[np.isfinite(C)] < 1)).all())
        # one row by hand: same-state labels known at the decision bar
        r = 700
        Q, C = D.expanding(label, maturity, [r], state, cuts=cuts, min_train=100)
        pool = label[:r - maturity + 1][state[:r - maturity + 1] == state[r]]
        np.testing.assert_allclose(Q[0], np.quantile(pool, D.ILLUSTRATIVE["quantiles"]))
        self.assertAlmostEqual(C[0, 0], ((pool <= -0.5).sum() + 0.5) / (len(pool) + 1))
        # a state seen too rarely falls back to the reference pool
        rare = np.zeros(900)
        rare[r] = 1.0
        np.testing.assert_array_equal(D.expanding(label, maturity, [r], rare, min_train=100)[0],
                                      D.expanding(label, maturity, [r], None, min_train=100)[0])


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class WorldTest(unittest.TestCase):
    def test_worlds_follow_the_world_interface_and_are_deterministic(self):
        ds, truth = D.make("regime", 5, 600)
        again, _ = D.make("regime", 5, 600)
        self.assertEqual(ds.content_sha256, again.content_sha256)
        self.assertNotEqual(ds.content_sha256, D.make("regime", 6, 600)[0].content_sha256)
        self.assertNotEqual(ds.content_sha256, D.make("regime_null", 5, 600)[0].content_sha256)
        for key in ("kind", "beta", "effect", "sources"):               # ICD-C
            self.assertIn(key, truth)
        self.assertEqual((truth["effect"], truth["sources"]), ("regime", ["regime"]))
        null = D.make("regime_null", 5, 600)[1]
        self.assertEqual((null["beta"], null["effect"], null["sources"]), (0.0, None, []))
        self.assertAlmostEqual(null["drift_per_bar"], truth["drift_per_bar"], delta=1e-15)
        # random stream [104, stream, seed]
        first = np.random.default_rng([104, 0, 5]).random() < truth["stationary"][1]
        self.assertEqual(ds.columns["regime"][0], float(first))
        self.assertEqual(set(ds.columns), {"close", "regime", "x"})
        self.assertFalse(set(D.seeds("dev", 10 ** 5)) & set(D.seeds("report", 10 ** 5)))
        extra = D.with_columns(ds, depth=np.zeros(600))
        self.assertEqual(extra.meta["columns"]["depth"]["pit"], "synthetic")
        self.assertNotIn("depth", ds.columns)

    def test_regime_world_matches_its_closed_forms(self):
        ds, truth = D.make("regime", D.SEEDS["dev"], 400_000)
        s = ds.columns["regime"]
        r = np.diff(np.log(ds.columns["close"]))
        pi1 = truth["stationary"][1]
        self.assertAlmostEqual(s.mean(), pi1, delta=0.02)
        self.assertAlmostEqual(r.mean(), truth["drift_per_bar"], delta=4 * r.std() / math.sqrt(len(r)))
        for h in (1, 7, 28):
            for now in (0.0, 1.0):
                got = s[h:][s[:-h] == now].mean()
                self.assertAlmostEqual(got, float(D.regime_probability(truth, now, h)), delta=0.02)
        for state, (m, v) in enumerate(zip(truth["params"]["drift"], truth["params"]["vol"])):
            part = r[s[1:] == state]
            self.assertAlmostEqual(part.std(), v, delta=0.02 * v)
            self.assertAlmostEqual(part.mean(), m, delta=5 * v / math.sqrt(len(part)))
        null_ds, null = D.make("regime_null", D.SEEDS["dev"], 400_000)
        rn, sn = np.diff(np.log(null_ds.columns["close"])), null_ds.columns["regime"][1:]
        self.assertAlmostEqual(rn[sn == 0].std(), rn[sn == 1].std(), delta=0.02 * rn.std())
        self.assertEqual(null["params"]["drift"][0], null["params"]["drift"][1])

    def test_true_model_forecast_matches_the_closed_form_mean(self):
        """The simulated conditional law starts at the entry bar: its mean is the sum of the
        expected returns of bars lag+1 .. lag+h given the regime at the decision bar."""
        truth = D.make("regime", 0, 8)[1]
        m0, m1 = truth["params"]["drift"]
        for h in (7, 28):
            law = D.oracle(truth, 1, h)
            for state in (0, 1):
                ahead = D.regime_probability(truth, float(state), np.arange(2, h + 2))
                expect = float((m0 + (m1 - m0) * ahead).sum())
                sample = law[state][0]
                self.assertAlmostEqual(sample.mean(), expect, delta=4 * sample.std() / math.sqrt(len(sample)))
                self.assertTrue((law[state][1] <= sample.max()).all())
                self.assertLessEqual(np.median(law[state][1]), 0.0)

    def test_expected_sample_covariance_formula(self):
        cross = D.planted_cross(0.002, 0.9, 7, -1)
        self.assertAlmostEqual(float(cross(0)), 0.002 * sum(0.9 ** j for j in range(7)), delta=1e-15)
        n = 60
        brute = float(cross(0)) - sum(float(cross(s - t)) for t in range(n) for s in range(n)) / n ** 2
        self.assertAlmostEqual(D.expected_sample_cov(cross, n), brute, delta=1e-14)
        self.assertLess(D.expected_sample_cov(cross, 3000), float(cross(0)))   # centring costs skill

    def test_planted_truths_include_skill_without_value(self):
        """PLAN-01 failure mode 11: a real relationship that does not improve the purchase."""
        cells = {c["cell"]: c for c in D.D1_CELLS}
        weak, strong = D.d1_truth(cells["linear_b02_k7"], 3200), D.d1_truth(cells["linear_b06_k7"], 3200)
        self.assertGreater(weak["skill"], 0.0)
        self.assertLess(weak["value"], 0.0)
        self.assertGreater(strong["value"], 0.0)
        self.assertLess(weak["break_even_drift"], worlds.DRIFT)         # the world drifts faster
        self.assertGreater(strong["break_even_drift"], worlds.DRIFT)
        null = D.d1_truth(cells["null_iid_k7"], 3200)
        self.assertEqual(null["skill"], 0.0)
        self.assertAlmostEqual(null["value"], -0.5 * worlds.DRIFT * 7, delta=1e-15)   # minus the drift cost
        # the three summaries of a no-skill deferral differ, and here two disagree in sign
        var = worlds.DAILY_VOL ** 2
        self.assertGreater(null["ratio_value"], null["value"])
        self.assertLess(null["wealth_value"], null["value"])
        with_yield = D.d1_truth({**cells["null_iid_k7"], "cash_yield": worlds.DRIFT + var / 4}, 3200)
        self.assertGreater(with_yield["value"], 0.0)
        self.assertLess(with_yield["wealth_value"], 0.0)

    def test_hurdle_moves_the_null_of_the_engine_test(self):
        ds, _ = worlds.make_world("linear", 11, 2500, 0.06)
        n = normalize(D.deferral_spec(ds.id, "f2", D.deferral_problem(7)))
        series = G.compute(n, ds)
        trial = G.trial_statistics(n, ds, series, P.load())
        base = D.skill_test(n, series)
        self.assertAlmostEqual(base["t"], trial["t"], delta=1e-12)
        self.assertEqual(base["batches"], trial["batches"])
        ts = [D.skill_test(n, series, h)["t"] for h in (0.0, trial["timing_cov"], 2 * trial["timing_cov"])]
        self.assertTrue(ts[0] > ts[1] > ts[2])
        self.assertLess(abs(ts[1]), 0.2 * abs(ts[0]))                   # at its own estimate: about zero

    def test_selfcheck_passes_on_development_seeds(self):
        result = D.selfcheck(sims=40, risk_sims=12)
        failed = [k for k, c in result["checks"].items() if not c["passed"]]
        self.assertEqual(failed, [])
        self.assertTrue(result["passed"])
        rep = result["report"]
        self.assertEqual(rep["suite"], "dev")
        self.assertTrue(rep["illustrative"] and rep["synthetic_only"])
        self.assertEqual(rep["code_sha256"], D.code_sha256())
        self.assertEqual(rep["compute_fingerprint"], P.compute_fingerprint())
        for cell in rep["cells"] + rep["risk"]:
            for m in cell["measured"].values():
                self.assertLessEqual(m["ci95"][0], m["ci95"][1])
                self.assertEqual(m["n"], 40 if "k" in cell else 12)

    def test_command_line_selfcheck(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = D.main(["--selfcheck", "--sims", "30", "--risk-sims", "8"])
        self.assertEqual(code, 0)
        self.assertIn('"passed": true', out.getvalue())


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class CeilingTest(unittest.TestCase):
    def test_drawdown_depth_and_distinct_episodes(self):
        price = np.array([100.0, 120, 90, 60, 80, 130, 100, 60, 65, 140])
        depth, peak = D.drawdown(price)
        np.testing.assert_allclose(depth, [0, 0, 0.25, 0.5, 1 / 3, 0, 3 / 13, 7 / 13, 0.5, 0])
        self.assertEqual(peak.tolist(), [0, 1, 1, 1, 1, 5, 5, 5, 5, 9])
        # three rows at or below half the peak, but only two drawdowns
        self.assertEqual(D.episodes(depth >= 0.5, peak), {"rows": 3, "entries": 2, "distinct": 2})
        self.assertEqual(D.episodes(depth >= 0.2), {"rows": 6, "entries": 2})
        with self.assertRaises(ValueError):                              # a gap is not bridged
            D.drawdown(np.array([100.0, np.nan, 90.0]))

    def test_drift_uncertainty_is_the_textbook_standard_error(self):
        self.assertAlmostEqual(D.drift_se_per_year(0.03, 4380), 0.03 * 365 / math.sqrt(4380), delta=1e-15)
        self.assertGreater(D.drift_se_per_year(0.03, 4380), 0.16)       # twelve years: +-16% a year

    def test_ceiling_and_evaluation_tables_run_and_render(self):
        c = D.ceilings("dev", sims=6, risk_sims=3)
        self.assertTrue(c["illustrative"] and c["synthetic_only"])
        self.assertEqual(c["code_sha256"], D.code_sha256())
        self.assertEqual(len(c["timing_power"]), 2 * 4 * 2)
        self.assertEqual(len(c["state_power"]), 2 * 3)
        self.assertEqual(len(c["risk_track"]), 2 * 3)
        for row in c["timing_power"]:
            for r in row["reject"].values():
                self.assertEqual(r["n"], 6)
                self.assertTrue(0.0 <= r["ci95"][0] <= r["rate"] <= r["ci95"][1] <= 1.0)
        null = next(r for r in c["timing_power"] if r["signal_to_noise"] == 0.0)
        self.assertEqual(null["break_even_drift_per_year"], 0.0)
        text = D.tables(c)
        for head in ("Drift uncertainty", "Episodes", "Timing power", "State rules", "Risk track"):
            self.assertIn(head, text)
        text = D.tables(D.report("dev", sims=6, risk_sims=3))
        self.assertIn("`null_iid_k7` | value", text)
        self.assertIn("`regime_h28` | regime_brier_skill", text)


if __name__ == "__main__":
    unittest.main()
