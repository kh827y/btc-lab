"""Analytical part of CONF-01A: identities, published constants and limits.

Every expected value is either an algebraic identity, a published constant or a number
measured elsewhere in the repository; none comes from the reporting seeds of this task.
"""
import datetime as dt
import importlib.util
import math
import unittest

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from scipy import integrate, stats

    from lab import conf01a as C


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class PowerTest(unittest.TestCase):
    def test_z_power_and_its_inverse(self):
        self.assertAlmostEqual(C.power(0.0), 0.05, places=12)
        self.assertAlmostEqual(C.power(C.ncp_needed()), 0.80, places=12)
        self.assertAlmostEqual(C.ncp_needed(), 1.6448536 + 0.8416212, places=6)
        self.assertAlmostEqual(C.power(C.ncp_needed(0.025, 0.9), 0.025), 0.9, places=12)
        self.assertAlmostEqual(C.power(C.ncp_needed(crit=4.0), crit=4.0), 0.80, places=12)

    def test_t_power_needs_more_than_z_and_converges(self):
        for df in (3, 5, 11, 39):
            self.assertAlmostEqual(C.power(0.0, df=df), 0.05, places=9)
            self.assertAlmostEqual(C.power(C.ncp_needed(df=df), df=df), 0.80, places=6)
            self.assertGreater(C.ncp_needed(df=df), C.ncp_needed())
        self.assertLess(C.ncp_needed(df=39) - C.ncp_needed(), 0.05)
        self.assertGreater(C.ncp_needed(df=3) - C.ncp_needed(), 0.5)

    def test_sharpe_time_identity(self):
        # t = Sharpe * sqrt(years): duration and minimum detectable effect are inverses.
        for years in (1.0, 2.9, 10.0):
            mde = C.sharpe_mde(years)
            self.assertAlmostEqual(C.years_needed(mde), years, places=9)
            self.assertAlmostEqual(C.power(C.sharpe_ncp(mde, years)), 0.80, places=12)
        self.assertAlmostEqual(C.years_needed(0.5), (2.4864749 / 0.5) ** 2, places=4)
        self.assertAlmostEqual(C.years_needed(0.5, design_effect=3.0), 3.0 * C.years_needed(0.5), places=9)

    def test_lab_batch_rule(self):
        from lab import evaluate as E
        for n in (100, 365, 700, 1600, 2500, 4717):
            self.assertEqual(C.lab_batches(n), E.batches(n))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class EffectiveSampleTest(unittest.TestCase):
    def test_overlap_inflation_limits(self):
        self.assertEqual(C.tau_overlap(28, 0.0), 1.0)          # a new signal every bar: all rows count
        self.assertAlmostEqual(C.tau_overlap(28, 1.0), 28.0)   # a constant signal: only windows count
        self.assertAlmostEqual(C.ess_overlap(2800, 28, 1.0), 100.0)
        vals = [C.tau_overlap(28, r) for r in (0.0, 0.5, 0.9, 0.98, 1.0)]
        self.assertEqual(vals, sorted(vals))

    def test_capture_of_the_ideal_rule(self):
        for rho in (0.0, 0.5, 0.98):
            self.assertAlmostEqual(C.capture(1, rho), math.sqrt(2.0 / math.pi))
            self.assertAlmostEqual(C.capture(1, rho, "linear"), 1.0)
        self.assertAlmostEqual(C.capture(28, 0.0, "linear"), 1.0 / math.sqrt(28.0))   # dilution of a one-bar signal
        self.assertAlmostEqual(C.capture(28, 1.0, "linear"), 1.0)
        self.assertLess(C.capture(90, 0.5), C.capture(28, 0.5))
        self.assertLess(C.capture(28, 0.5), C.capture(28, 0.98))

    def test_weight_autocorrelation(self):
        a = C.weight_acf(1, 0.9, "linear", lags=5)
        np.testing.assert_allclose(a, 0.9 ** np.arange(6))
        a = C.weight_acf(4, 0.0, "linear", lags=6)             # moving sum of four independent positions
        np.testing.assert_allclose(a, [1.0, 0.75, 0.5, 0.25, 0.0, 0.0, 0.0], atol=1e-12)

    def test_regime_design_effect(self):
        self.assertAlmostEqual(C.regime_design_effect(28, 0.98, 400, stress=0.0), 1.0)
        # h = 1, linear position: closed form 1 + s (1 + rho phi) / (1 - rho phi).
        phi = C.regime_phi(400)
        want = 1.0 + 0.01 * C.tau_ar1(0.98, phi)
        self.assertAlmostEqual(C.regime_design_effect(1, 0.98, 400, position="linear"), want, places=4)
        self.assertGreater(C.regime_design_effect(90, 0.995, 400), C.regime_design_effect(7, 0.9, 400))
        self.assertAlmostEqual(C.naive_size(1.0), 0.05)
        self.assertGreater(C.naive_size(3.0), 0.15)

    def test_variance_information_and_drift(self):
        self.assertAlmostEqual(C.ess_variance(1000), 1000.0)                # Gaussian
        self.assertAlmostEqual(C.ess_variance(1000, 9.0), 250.0)            # Student-t(5)
        self.assertAlmostEqual(C.drift_se(12.0), 0.03 * math.sqrt(365.0 / 12.0))
        # DEC-01 section 7.1: 28.7%, 20.3% and 16.5% a year from four, eight and twelve years.
        for years, want in ((4, 0.287), (8, 0.203), (12, 0.165)):
            self.assertAlmostEqual(C.drift_se(years), want, places=3)
        self.assertAlmostEqual(C.variance_ratio_ncp(1.0, 365), 0.0)

    def test_missing_bars_and_episodes(self):
        self.assertAlmostEqual(C.retained_decisions(0.01, 28), 0.99 ** 28)
        self.assertGreater(C.retained_decisions(0.01, 28, cluster=5), C.retained_decisions(0.01, 28))
        self.assertEqual(C.binomial_min_episodes(), 5)            # 0.5**4 = 0.0625 > 0.05 > 0.5**5
        self.assertGreater(C.episode_mde(4, 90), 0.4)             # four episodes: no usable test
        self.assertAlmostEqual(C.regime_se(10.0, 4, 0.0), math.sqrt(0.1))
        self.assertGreater(C.regime_se(1e9, 4, 0.5), 0.2499)      # more rows cannot beat tau / sqrt(regimes)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class MultiplicityTest(unittest.TestCase):
    def test_independent_maximum_is_sidak(self):
        for K in (1, 10, 1000, 10 ** 6):
            want = stats.norm.isf(1.0 - 0.9 ** (1.0 / K))
            self.assertAlmostEqual(C.max_critical(K, 0.10), want, places=6)
            self.assertAlmostEqual(C.m_eff(K, 0.0), K, delta=1e-4 * K)

    def test_correlation_lowers_the_bar(self):
        self.assertAlmostEqual(C.max_critical(1000, 0.10, 1.0), C.zq(0.10), places=6)
        crit = [C.max_critical(1000, 0.10, r) for r in (0.0, 0.3, 0.8, 0.99)]
        self.assertEqual(crit, sorted(crit, reverse=True))
        self.assertLess(C.m_eff(1000, 0.8), 100)

    def test_expected_maximum(self):
        self.assertAlmostEqual(C.expected_max(1), 0.0, places=6)
        self.assertAlmostEqual(C.expected_max(2), 1.0 / math.sqrt(math.pi), places=6)
        self.assertAlmostEqual(C.expected_max(100), 2.50759, places=4)
        self.assertAlmostEqual(C.expected_max(100, 0.75), 0.5 * C.expected_max(100), places=9)

    def test_uncounted_configurations(self):
        self.assertAlmostEqual(C.uncounted_fwer(0.05, 100, 1), 1.0 - (1.0 - 0.0005) ** 100)
        self.assertGreater(C.uncounted_fwer(0.05, 100, 10), 0.39)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class DiscoveryTest(unittest.TestCase):
    def test_ppv_and_ladder(self):
        self.assertAlmostEqual(C.ppv(0.01, 0.8, 0.05), 0.008 / (0.008 + 0.0495))
        self.assertAlmostEqual(C.ppv(0.5, 0.05, 0.05), 0.5)       # no power: a rejection carries no information
        steps = C.ladder(0.05, [("a", 0.2, 0.001), ("b", 0.4, 0.05)])
        odds = 0.05 / 0.95 * 200.0
        self.assertAlmostEqual(steps[0]["ppv"], odds / (1 + odds))
        self.assertAlmostEqual(steps[1]["ppv"], odds * 8 / (1 + odds * 8))

    def test_winners_curse(self):
        self.assertGreater(C.selected_mean(0.0, 3.0), 3.0)
        self.assertAlmostEqual(C.selected_mean(0.0, 0.0), math.sqrt(2.0 / math.pi))
        ex = [C.exaggeration(ncp, 3.0) for ncp in (0.5, 1.0, 2.0, 4.0, 8.0)]
        self.assertEqual(ex, sorted(ex, reverse=True))
        self.assertAlmostEqual(ex[-1], 1.0, places=5)
        self.assertAlmostEqual(C.shrinkage(0.2, 10.0), 0.04 / 0.14)

    def test_discovery_counts(self):
        d = C.discovery(1000, 0.05, 1.0, 10.0)
        self.assertAlmostEqual(d["expected_true"], 50 * d["power"])
        self.assertAlmostEqual(d["expected_false"], 950 * d["per_test_alpha"])
        self.assertAlmostEqual(d["ppv"], d["expected_true"] / (d["expected_true"] + d["expected_false"]))
        self.assertLess(d["expected_false"], 0.11)                # family-wise 10% bounds the expected count
        un = C.discovery(1000, 0.05, 1.0, 10.0, alpha=0.05)
        self.assertAlmostEqual(un["expected_false"], 47.5)
        self.assertGreater(d["exaggeration"], 1.2)

    def test_replication(self):
        r = C.replication(0.05, 1.0, 10.0, 2.9, 1000)
        self.assertAlmostEqual(r["reserve_power_true"], C.power(math.sqrt(2.9)))
        self.assertGreater(r["reserve_power_if_estimate_believed"], r["reserve_power_true"])
        gone = C.replication(0.05, 1.0, 10.0, 2.9, 1000, persistence=0.0)
        self.assertAlmostEqual(gone["reserve_power_true"], 0.05)  # an effect that ended replicates at the level
        self.assertAlmostEqual(gone["likelihood_ratio_reserve"], 1.0)
        shared = C.replication(0.05, 1.0, 10.0, 2.9, 1000, bias_z=1.0)
        self.assertGreater(shared["reserve_false_rate"], 0.25)    # a shared defect replicates

    def test_prevalence_modes(self):
        self.assertEqual(C.prevalence(10 ** 6, 0.05), 0.05)
        self.assertAlmostEqual(C.prevalence(10 ** 6, 0.05, "count"), 0.05 * 100 / 10 ** 6)
        self.assertAlmostEqual(C.prevalence(10 ** 4, 0.05, "decay"), 0.005)
        self.assertEqual(C.prevalence(50, 0.05, "count"), 0.05)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class ReserveTest(unittest.TestCase):
    def test_split_and_best_split(self):
        s = C.split(1.0, 12.9, 0.25, 1000)
        self.assertAlmostEqual(s["p_true_found_and_replicated"], s["power"] * s["reserve_power_true"])
        share, p = C.best_split(1.0, 12.9, 1000)
        self.assertTrue(0.02 < share < 0.98)
        for other in (0.05, 0.5, 0.9):
            self.assertGreaterEqual(p + 1e-9, C.split(1.0, 12.9, other, 1000)["p_true_found_and_replicated"])
        # With one prespecified hypothesis the two stages are symmetric up to their levels.
        self.assertAlmostEqual(C.best_split(1.0, 12.9, 1, fwer=0.05)[0], 0.5, places=3)

    def test_pooled_condition(self):
        # theta * sqrt(m / (1 + (m - 1) rbar)) > 1 is the condition for the pooled test to gain.
        self.assertAlmostEqual(C.pooled_ncp(1.0, 0.5, 2.0, 1), 0.5 * math.sqrt(2.0))
        self.assertAlmostEqual(C.pooled_ncp(0.5, 0.5, 2.0, 4), 0.5 * math.sqrt(2.0))
        self.assertLess(C.pooled_ncp(0.3, 0.5, 2.0, 10 ** 6, 0.1), 0.5 * math.sqrt(2.0))
        v = C.pooled_versus_single(0.5, 1.0, 2.9, 16)
        self.assertGreater(v["pooled_power"], v["p_any_true_confirmed"])
        self.assertAlmostEqual(v["expected_false_confirmed"], 8 * 0.05 / 16)

    def test_count_test_and_budget(self):
        c = C.count_test(0.0, 0.5, 2.9, 20)
        self.assertLessEqual(c["size"], 0.05)
        self.assertAlmostEqual(c["power"], c["size"])
        self.assertGreater(C.count_test(0.5, 1.0, 2.9, 20)["power"], 0.9)
        b = C.budget(30)
        self.assertAlmostEqual(b["expected_false"], 1.5)
        self.assertAlmostEqual(b["p_any_false"], 1.0 - 0.95 ** 30)
        self.assertAlmostEqual(b["bits_ternary"], 30 * math.log2(3))
        self.assertGreater(b["best_of_budget_z"], C.zq(0.05))     # the best of thirty nulls looks replicated
        self.assertAlmostEqual(C.budget(30, fwer=0.10)["alpha_each"], 0.10 / 30)

    def test_domains(self):
        rows = dict((name, C.domain_rows(start)) for name, start in C.DOMAINS)
        self.assertEqual(rows["spot price, daily (Bitstamp BTC/USD)"], (3652, 1065))
        self.assertEqual(rows["spot ETF flows"][0], 0)            # unexplorable under the proposed boundary
        self.assertEqual(C.domain_rows(dt.date(2024, 1, 11), boundary=dt.date(2025, 6, 1))[0], 507)
        self.assertEqual(sum(C.domain_rows(dt.date(2020, 1, 1))), (C.ACTIVATION - dt.date(2020, 1, 1)).days)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class SequentialTest(unittest.TestCase):
    def test_spending_functions(self):
        for kind in ("obf", "pocock", "linear"):
            self.assertAlmostEqual(float(C.spending(kind, 1.0)), 0.05, places=12)
            self.assertAlmostEqual(float(C.spending(kind, 0.0)), 0.0, places=12)
            s = C.spending(kind, np.linspace(0.05, 1, 20))
            self.assertTrue(np.all(np.diff(s) > 0))
        self.assertLess(float(C.spending("obf", 0.25)), float(C.spending("pocock", 0.25)) / 50)

    def test_published_boundaries(self):
        # Lan-DeMets O'Brien-Fleming-type spending, five equal looks, one-sided 0.025
        # (Jennison and Turnbull, 2000; also the default of standard group-sequential software).
        t = np.arange(1, 6) / 5.0
        np.testing.assert_allclose(C.gs_bounds(t, 0.025, "obf"), [4.8769, 3.3569, 2.6803, 2.2898, 2.0310], atol=2e-3)
        # Pocock's constant for five looks at two-sided 0.05 is 2.413; O'Brien-Fleming's is 2.040.
        self.assertAlmostEqual(C._gs([2.413] * 5, t)[1].sum(), 0.025, delta=3e-4)
        self.assertAlmostEqual(C._gs([2.040 * math.sqrt(5.0 / k) for k in range(1, 6)], t)[1].sum(), 0.025, delta=3e-4)

    def test_boundaries_spend_exactly_alpha(self):
        t = np.arange(1, 21) / 20.0
        for kind in ("obf", "pocock"):
            b = C.gs_bounds(t, 0.05, kind)
            exits = C._gs(b, t)[1]
            np.testing.assert_allclose(np.cumsum(exits), C.spending(kind, t), atol=2e-6)
            op = C.gs_operating(b, t, 0.0)
            self.assertAlmostEqual(op["power"], 0.05, places=5)
            self.assertGreaterEqual(b[-1], C.zq(0.05))            # the last look pays for the earlier ones

    def test_optional_stopping_inflates_an_unadjusted_test(self):
        self.assertAlmostEqual(C.repeated_size(1), 0.05, places=9)
        # Armitage, McPherson and Rowe (1969): five looks at two-sided 5% give 14.2% overall.
        self.assertAlmostEqual(2.0 * C.repeated_size(5, 0.025), 0.142, delta=2e-3)
        self.assertGreater(C.repeated_size(20), 0.20)

    def test_sequential_power_and_duration(self):
        t = np.arange(1, 6) / 5.0
        b = C.gs_bounds(t, 0.05, "obf")
        op = C.gs_operating(b, t, 3.0)
        self.assertLess(op["power"], C.power(3.0))                # the price of looking
        self.assertGreater(op["power"], C.power(3.0) - 0.03)
        self.assertLess(op["expected_information"], 1.0)
        self.assertAlmostEqual(sum(op["exit"]), op["power"])

    def test_mixture_is_a_unit_mean_martingale(self):
        self.assertAlmostEqual(float(C.mixture_log_e(0.0, 0.0, 0.1)), 0.0)
        for t in (5.0, 50.0, 500.0):
            for tau2 in (0.02, 0.3):
                sd, wide = math.sqrt(t), 12.0 * math.sqrt(t + tau2 * t * t)
                f = lambda s: math.exp(float(C.mixture_log_e(s, t, tau2)) + stats.norm.logpdf(s, scale=sd))
                mean = integrate.quad(f, -wide, wide, limit=400, points=[-6 * sd, 0.0, 6 * sd])[0]
                self.assertAlmostEqual(mean, 1.0, places=6)
        # The price of anytime validity: its boundary is above the fixed-sample critical value.
        for t in (10, 100, 1000):
            self.assertGreater(C.mixture_bound(t, 0.05, 0.1), C.zq(0.05))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class EconomicsTest(unittest.TestCase):
    def test_break_even_drift_matches_dec01(self):
        # DEC-01 section 7.3: signal-to-noise 0.02 / 0.03 / 0.06 at k = 7 are worth 13% / 20% / 39% a year.
        for beta, want in ((0.02, 0.13), (0.03, 0.20), (0.06, 0.39)):
            gap = C.signal_gap(beta, 7, 0.9)
            self.assertAlmostEqual(C.break_even_drift(gap, 7), want, delta=0.006)

    def test_state_rule_identities(self):
        gap = C.state_gap(0.5, 28)
        # At half exposure the break-even drift is the timing Sharpe times the annual volatility.
        self.assertAlmostEqual(C.break_even_drift(gap, 28), 0.5 * 0.03 * math.sqrt(365.0))
        self.assertAlmostEqual(C.skill(gap), 0.25 * gap)
        self.assertAlmostEqual(C.entry_improvement(gap, 28, drift=C.break_even_drift(gap, 28)), 0.0)
        self.assertAlmostEqual(C.state_gap(0.5, 56), 2.0 * gap)

    def test_risk_translation(self):
        self.assertAlmostEqual(C.drawdown_probability(0.03 * math.sqrt(28), 28), 2.0 * stats.norm.sf(1.0))
        d = C.proportion_mde(130, 0.3, 0.2)
        self.assertTrue(0.15 < d < 0.30)
        self.assertTrue(math.isnan(C.proportion_mde(6, 0.5, 0.2)))
        self.assertLess(C.proportion_mde(1300, 0.3, 0.2), d)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class TriageTest(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(C.triage(10.0)["class"], "confirmable")
        self.assertEqual(C.triage(2.9)["class"], "pooled")
        self.assertEqual(C.triage(0.5)["class"], "descriptive")
        self.assertEqual(C.triage(10.0, episodes=4)["class"], "descriptive")
        self.assertEqual(C.triage(10.0, K=100)["class"], "pooled")
        self.assertEqual(C.triage(10.0, K=10 ** 4)["class"], "descriptive")

    def test_monotone_in_every_cost(self):
        base = C.triage(10.0)["mde_sharpe"]
        self.assertGreater(C.triage(10.0, design_effect=3.0)["mde_sharpe"], base)
        self.assertGreater(C.triage(10.0, K=1000)["mde_sharpe"], base)
        self.assertGreater(C.triage(10.0, regimes=4, regime_tau=0.5)["mde_sharpe"], base)
        self.assertLess(C.triage(10.0, K=1000, r=0.8)["mde_sharpe"], C.triage(10.0, K=1000)["mde_sharpe"])
        self.assertEqual(C.triage(10.0, regimes=4, regime_tau=1.0)["years_for_confirm_power_at_top"], float("inf"))
        self.assertAlmostEqual(C.triage(10.0)["years_for_confirm_power_at_top"], C.years_needed(1.0))


if __name__ == "__main__":
    unittest.main()
