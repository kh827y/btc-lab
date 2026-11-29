"""Decision evaluation (DEC-01): definitions, accounting and exact identities.

Synthetic prices only. These tests establish that the code computes what the document defines;
they say nothing about any market, and no parameter in them is an owner preference.
"""
import copy
import importlib.util
import unittest

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import decision as D
    from lab import engine as G
    from lab import policy as P
    from lab import worlds
    from lab.access import Dataset
    from lab.spec import compute_id, normalize

TOL = 1e-12


def paths(rng, n, length, drift=0.0005, vol=0.03):
    """Synthetic positive price paths starting at arbitrary levels."""
    r = drift + vol * rng.standard_normal((n, length))
    r[:, 0] = np.log(rng.uniform(20.0, 500.0, n))
    return np.exp(np.cumsum(r, axis=1))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class ProblemTest(unittest.TestCase):
    def test_the_pilot_problem_is_valid_and_normalisation_is_idempotent(self):
        prob = D.problem(D.PILOT_V1)
        self.assertEqual(D.problem(prob), prob)
        self.assertEqual(prob["schedules"]["split"], [[0, 0.5], [7, 0.5]])
        self.assertEqual(D.weights(prob, "split").tolist(), [0.5, 0, 0, 0, 0, 0, 0, 0.5])

    def test_defects_are_rejected_and_all_named(self):
        def bad(**change):
            obj = copy.deepcopy(D.PILOT_V1)
            obj.update(change)
            with self.assertRaises(ValueError) as cm:
                D.problem(obj)
            return str(cm.exception)

        self.assertIn("parameters", bad(parameters=None))                 # unlabelled numbers
        self.assertIn("parameters", bad(parameters="optimal"))
        self.assertIn("owner_dated", bad(parameters="owner"))              # owner values need a date
        self.assertIn("owner_dated", bad(owner_dated="2026-11-29"))        # and only owner values
        self.assertIn("unknown field", bad(risk_tolerance=0.2))
        self.assertIn("terminal", bad(terminal=[5]))                       # before the deadline
        self.assertIn("schedules.late", bad(schedules={"now": [[0, 1.0]], "late": [[8, 1.0]]}))
        self.assertIn("schedules.over", bad(schedules={"now": [[0, 1.0]], "over": [[0, 0.7], [7, 0.4]]}))
        self.assertIn("schedules.order", bad(schedules={"now": [[0, 1.0]], "order": [[7, 0.5], [0, 0.5]]}))
        self.assertIn("default", bad(default="hold"))
        self.assertIn("execution_lag", bad(execution_lag=0))               # same-bar execution
        both = bad(budget=-1, cash_yield=1.0)
        self.assertIn("budget", both)
        self.assertIn("cash_yield", both)
        dated = D.problem({**D.PILOT_V1, "parameters": "owner", "owner_dated": "2026-11-29"})
        self.assertEqual(dated["owner_dated"], "2026-11-29")

    def test_every_grid_is_labelled_illustrative(self):
        self.assertEqual(D.PILOT_V1["parameters"], "illustrative")
        self.assertEqual(D.deferral_problem(7)["parameters"], "illustrative")
        self.assertTrue(all(isinstance(v, (tuple, float)) for v in D.ILLUSTRATIVE.values()))
        prob = D.deferral_problem(7, terminal=(28,))
        M = paths(np.random.default_rng(0), 50, 29)
        self.assertTrue(D.path_risk(prob, D.weights(prob, "now"), M)["illustrative"])
        self.assertEqual(list(D.deployment(prob, M)), [f"{f:g}" for f in D.ILLUSTRATIVE["fractions"]])

    def test_proposed_graded_position_is_a_budget_share(self):
        s = np.array([-2.0, 0.0, 0.5, 1.0, 3.0, np.nan])
        np.testing.assert_array_equal(D.share(s, 0.0, 1.0), [0.0, 0.0, 0.5, 1.0, 1.0, np.nan])
        np.testing.assert_array_equal(D.share(s, 1.0, 0.0), [1.0, 1.0, 0.5, 0.0, 0.0, np.nan])
        with self.assertRaises(ValueError):
            D.share(s, 1.0, 1.0)
        # the drift cost of always waiting 7 bars at 0.05% a bar, net of a 0.01% cash yield
        self.assertAlmostEqual(D.hurdle(0.0, 7, 0.0005, 0.0001), 0.0028, delta=1e-15)
        self.assertEqual(D.hurdle(1.0, 7, 0.0005), 0.0)                  # never waits: no hurdle


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class PilotTest(unittest.TestCase):
    """DECISION_PILOT.md section 2: the normalised example, order now / wait / split."""

    def test_normalised_example_is_reproduced(self):
        fall, rise = D.pilot_v1(100, 80, 100), D.pilot_v1(100, 120, 100)
        order = ("now", "wait", "split")
        self.assertEqual([round(fall[k]["wealth"], 4) for k in order], [100.0, 125.0, 112.5])
        self.assertEqual([round(rise[k]["wealth"], 4) for k in order], [100.0, 83.3333, 91.6667])
        self.assertEqual([round(100 * fall[k]["worst_loss"], 4) for k in order], [-20.0, 0.0, -10.0])
        self.assertEqual([round(100 * rise[k]["max_drawdown"], 4) for k in order], [-16.6667] * 3)
        self.assertEqual([round(100 * rise[k]["worst_loss"], 4) for k in order], [0.0, -16.6667, -8.3333])

    def test_formulas_hold_on_synthetic_prices_with_fees(self):
        rng = np.random.default_rng(1)
        for _ in range(200):
            p0, p7, pt = rng.uniform(10, 1000, 3)
            b, f0, f7 = rng.uniform(1, 1e6), rng.uniform(0, 0.01), rng.uniform(0, 0.01)
            got = D.pilot_v1(p0, p7, pt, b, f0, f7)
            q0, q7 = b * (1 - f0) / p0, b * (1 - f7) / p7
            for name, q in (("now", q0), ("wait", q7), ("split", (q0 + q7) / 2)):
                self.assertAlmostEqual(got[name]["btc"], q, delta=TOL * q)
                self.assertAlmostEqual(got[name]["wealth"], q * pt, delta=TOL * q * pt)
            # marks: budget, after first entry, before and after second entry, terminal
            split = [b, b / 2 + q0 / 2 * p0, b / 2 + q0 / 2 * p7, (q0 + q7) / 2 * p7, (q0 + q7) / 2 * pt]
            self.assertAlmostEqual(got["split"]["worst_loss"], min(split) / b - 1, delta=1e-12)
            dd = min(x / max(split[:i + 1]) for i, x in enumerate(split)) - 1
            self.assertAlmostEqual(got["split"]["max_drawdown"], dd, delta=1e-12)

    def test_ranking_at_the_terminal_date_is_fixed_by_quantity_at_day_seven(self):
        # Policy v6: equal budgets, zero cash yield, same costs, common terminal price.
        rng = np.random.default_rng(2)
        for _ in range(100):
            p0, p7, pa, pb = rng.uniform(10, 1000, 4)
            a, b = D.pilot_v1(p0, p7, pa), D.pilot_v1(p0, p7, pb)
            rank = lambda r, key: sorted(r, key=lambda k: r[k][key])
            self.assertEqual(rank(a, "wealth"), rank(a, "btc"))
            self.assertEqual(rank(a, "wealth"), rank(b, "wealth"))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class IdentityTest(unittest.TestCase):
    def test_deferral_value_depends_only_on_prices_in_the_deferral_window(self):
        """I1: for schedules fully deployed by the deadline, wealth against buying now is
        sum_k w_k exp(c o_k) (1-f_k)/(1-f_0) P_0/P_{o_k}, whatever happens afterwards."""
        rng = np.random.default_rng(3)
        prob = D.problem({**D.PILOT_V1, "cash_yield": 0.0003, "fee_bps": 10.0,
                          "fee_bps_at": {"7": 25.0}, "terminal": [90],
                          "schedules": {"now": [[0, 1.0]], "wait": [[7, 1.0]],
                                        "thirds": [[0, 0.2], [3, 0.3], [7, 0.5]]}})
        M = paths(rng, 300, 91)
        late = M.copy()
        late[:, 8:] *= rng.uniform(0.2, 5.0, (300, 83))                 # a different future
        fee, now = D.fees(prob), D.terminal(prob, D.weights(prob, "now"), M)
        for name in ("wait", "thirds"):
            w = D.weights(prob, name)
            ratio = D.terminal(prob, w, M) / now
            other = D.terminal(prob, w, late) / D.terminal(prob, D.weights(prob, "now"), late)
            o = np.flatnonzero(w)
            closed = (w[o] * np.exp(0.0003 * o) * (1 - fee[o]) / (1 - fee[0]) * M[:, :1] / M[:, o]).sum(axis=1)
            np.testing.assert_allclose(ratio, closed, rtol=TOL)
            np.testing.assert_allclose(ratio, other, rtol=TOL)
            # the same ratio in BTC and in wealth, and independent of the budget
            s, s0 = D.settle(prob, w, M), D.settle(prob, D.weights(prob, "now"), M)
            np.testing.assert_allclose(s["quantity"] / s0["quantity"], ratio, rtol=TOL)
            big = D.problem({**prob, "budget": 12345.0})
            np.testing.assert_allclose(D.terminal(big, w, M) / D.terminal(big, D.weights(big, "now"), M),
                                       ratio, rtol=TOL)
        # a single deferral: log ratio = cash yield over the window minus the window's log return
        wait = np.log(D.terminal(prob, D.weights(prob, "wait"), M) / now)
        np.testing.assert_allclose(wait, 0.0003 * 7 - np.log(M[:, 7] / M[:, 0])
                                   + np.log((1 - 0.0025) / (1 - 0.001)), atol=TOL)

    def test_terminal_and_settle_agree_and_a_reserve_depends_on_the_terminal_price(self):
        rng = np.random.default_rng(4)
        prob = D.problem({**D.PILOT_V1, "cash_yield": 0.0002, "fee_bps": 5.0, "terminal": [28],
                          "schedules": {"now": [[0, 1.0]], "half": [[0, 0.5]], "cash": [],
                                        "ladder": [[0, 0.25], [7, 0.25]]}})
        M = paths(rng, 200, 29)
        for name in prob["schedules"]:
            w = D.weights(prob, name)
            np.testing.assert_allclose(D.settle(prob, w, M)["wealth"], D.terminal(prob, w, M), rtol=TOL)
        np.testing.assert_allclose(D.terminal(prob, D.weights(prob, "cash"), M),
                                   100.0 * np.exp(0.0002 * 28), rtol=TOL)
        up = M.copy()
        up[:, -1] *= 2.0
        half = D.weights(prob, "half")
        self.assertTrue((D.terminal(prob, half, up) > D.terminal(prob, half, M)).all())

    def test_value_is_skill_plus_static_plus_mix_exactly(self):
        """I2: the decomposition is an algebraic identity in both forms, for graded positions."""
        rng = np.random.default_rng(5)
        for trial in range(50):
            n = int(rng.integers(5, 400))
            on, off = np.exp(0.2 * rng.standard_normal((2, n)))
            for p in (rng.random(n), (rng.random(n) < 0.3).astype(float), np.full(n, 0.5)):
                for log in (False, True):
                    d = D.decompose(p, on, off, log)
                    self.assertAlmostEqual(d["value"], d["skill"] + d["static"] + d["mix"], delta=TOL)
                    x = np.log(p * on + (1 - p) * off) if log else p * on + (1 - p) * off - 1
                    self.assertAlmostEqual(d["value"], float(x.mean()), delta=TOL)
                    if not log or np.isin(p, (0.0, 1.0)).all():
                        self.assertAlmostEqual(d["mix"], 0.0, delta=TOL)
                    else:
                        self.assertGreaterEqual(d["mix"], 0.0)
                if p.std() == 0:
                    self.assertAlmostEqual(D.decompose(p, on, off)["skill"], 0.0, delta=TOL)
        with self.assertRaises(ValueError):
            D.decompose([1.2, 0.0], [1.0, 1.0], [1.0, 1.0])

    def test_log_value_is_antisymmetric_and_the_ratio_value_is_not(self):
        # Two equally likely outcomes of waiting: the price halves or doubles.
        ratio = np.array([2.0, 0.5])                                    # wait against now
        ones, wait, now = np.ones(2), np.zeros(2), np.ones(2)
        log_ab = D.decompose(wait, ones, ratio, log=True)["value"]
        log_ba = D.decompose(wait, ones, 1 / ratio, log=True)["value"]
        self.assertAlmostEqual(log_ab, -log_ba, delta=TOL)
        self.assertAlmostEqual(log_ab, 0.0, delta=TOL)
        # In ratio terms each schedule "beats" the other by 25%.
        self.assertAlmostEqual(D.decompose(wait, ones, ratio)["value"], 0.25, delta=TOL)
        self.assertAlmostEqual(D.decompose(wait, ones, 1 / ratio)["value"], 0.25, delta=TOL)
        self.assertEqual(D.decompose(now, ones, ratio)["value"], 0.0)

    def test_worst_loss_and_terminal_wealth_are_linear_in_the_deployed_fraction(self):
        """D2 with zero cash yield: a fraction scales the full-deployment loss; it adds no
        information of its own. Drawdown from the running peak is not linear."""
        rng = np.random.default_rng(6)
        prob = D.problem({**D.PILOT_V1, "budget": 1.0, "deadline": 0, "terminal": [90], "fee_bps": 20.0,
                          "schedules": {"now": [[0, 1.0]]}})
        M = paths(rng, 400, 91, drift=-0.002)
        full = D.settle(prob, np.array([1.0]), M)
        for f in D.ILLUSTRATIVE["fractions"]:
            part = D.settle(prob, np.array([f]), M)
            np.testing.assert_allclose(part["worst_loss"], f * full["worst_loss"], atol=TOL)
            np.testing.assert_allclose(part["wealth"] - 1.0, f * (full["wealth"] - 1.0), atol=TOL)
            self.assertTrue((part["max_drawdown"] >= full["max_drawdown"] - TOL).all())
        table = D.deployment(prob, M)
        self.assertEqual(table["0"]["worst_loss"], {"0.1": 0.0, "0.5": 0.0, "0.9": 0.0})


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class EngineBridgeTest(unittest.TestCase):
    def setUp(self):
        self.ds, _ = worlds.make_world("linear", 7, 2000, 0.06)
        self.policy = P.load()

    def read(self, k=7, **kw):
        prob = D.deferral_problem(k, **{a: kw.pop(a) for a in ("cash_yield", "fee_bps") if a in kw})
        n = normalize(D.deferral_spec(self.ds.id, "f2", prob, **kw))
        series = G.compute(n, self.ds)
        return n, series, D.reading(n, self.ds, series)

    def test_log_skill_is_the_engine_sample_covariance(self):
        """I2 on the engine's own arrays, for a threshold rule and for a graded position."""
        for k in (7, 28):
            n, series, r = self.read(k, cash_yield=0.0003, fee_bps=10.0)
            trial = G.trial_statistics(n, self.ds, series, self.policy)
            self.assertTrue(r["canonical_deferral"] and r["all_or_nothing"])
            self.assertAlmostEqual(r["log"]["skill"], trial["timing_cov_sample"], delta=1e-15)
            self.assertAlmostEqual(r["log"]["exposure"], trial["exposure"], delta=1e-15)
            self.assertEqual(r["origins"], trial["rows"])
            y = series["y"][series["valid"]]
            # value = timing_cov - (1 - exposure) * (mean k-bar log return - cash yield * k)
            drift_cost = (1 - trial["exposure"]) * (y.mean() - 0.0003 * k)
            self.assertAlmostEqual(r["log"]["static"], -drift_cost, delta=TOL)
            self.assertAlmostEqual(r["log"]["value"], trial["timing_cov_sample"] - drift_cost, delta=TOL)
            self.assertEqual(r["log"]["mix"], 0.0)
            self.assertAlmostEqual(r["sample_drift_per_bar"], y.mean() / k, delta=TOL)
            self.assertEqual(r["inference"]["inference"], "per_bar_tranche_series")
            self.assertEqual(r["inference"]["ci95"], trial["ci95"])
            self.assertEqual(r["inference"]["estimate"], trial["timing_cov"])
            self.assertFalse(r["inference"]["admitted_for_decision_skill"])
            self.assertNotIn("break_even_drift_ci95_per_bar", r["inference"])
        graded = D.deferral_spec(self.ds.id, "f2", D.deferral_problem(7), transforms=[{"op": "rank", "w": 250}])
        graded["position"] = {"kind": "score"}
        n = normalize(graded)
        series = G.compute(n, self.ds)
        r = D.reading(n, self.ds, series)
        self.assertFalse(r["all_or_nothing"])
        self.assertAlmostEqual(r["log"]["skill"], G.trial_statistics(n, self.ds, series, self.policy)["timing_cov_sample"],
                               delta=1e-15)
        self.assertGreater(r["log"]["mix"], 0.0)
        self.assertAlmostEqual(r["ratio"]["mix"], 0.0, delta=TOL)
        for form in ("log", "ratio"):
            d = r[form]
            self.assertAlmostEqual(d["value"], d["skill"] + d["static"] + d["mix"], delta=TOL)

    def test_inference_series_and_descriptive_skill_are_distinct(self):
        n, series, r = self.read(28)
        values, gap, kind = D.skill_series(n, self.ds, series)
        self.assertEqual((gap, kind), (0, "per_bar_tranche_series"))
        np.testing.assert_array_equal(values, G.differential(n, series)[0])
        self.assertAlmostEqual(values.sum() / r["origins"], r["inference"]["estimate"], delta=TOL)
        self.assertAlmostEqual(r["log"]["skill"], r["inference"]["sample_covariance"], delta=TOL)
        self.assertGreater(abs(r["inference"]["estimate"] - r["log"]["skill"]), TOL)
        n, series, r = self.read(28, off="split")                      # now or half-and-half
        values, gap, kind = D.skill_series(n, self.ds, series)
        self.assertEqual((gap, kind), (27, "per_decision_purged"))
        self.assertFalse(r["canonical_deferral"])
        self.assertAlmostEqual(values.mean(), r["log"]["skill"], delta=TOL)
        self.assertEqual(r["inference"]["inference"], "per_decision_purged")

    def test_break_even_drift(self):
        """Log form, all-or-nothing: break-even drift = cash yield + skill / (deferred share * k),
        whatever the sample's own drift; shifting the prices by the break-even shift gives zero."""
        for c in (0.0, 0.0004):
            n, series, r = self.read(7, cash_yield=c)
            lg = r["log"]
            self.assertAlmostEqual(lg["break_even_drift_per_bar"], c + lg["skill"] / ((1 - lg["exposure"]) * 7),
                                   delta=1e-11)
            self.assertNotIn("break_even_drift_ci95_per_bar", r["inference"])
            self.assertFalse(r["inference"]["admitted_for_decision_skill"])
            for form in ("log", "ratio"):
                shift = r[form]["break_even_shift_per_bar"]
                cols = dict(self.ds.columns)
                cols["close"] = cols["close"] * np.exp(shift * np.arange(len(self.ds.t)))
                moved = Dataset(self.ds.id, self.ds.t, cols, self.ds.meta)
                again = D.reading(n, moved)
                self.assertAlmostEqual(again[form]["value"], 0.0, delta=1e-10)
                self.assertAlmostEqual(again[form]["break_even_drift_per_bar"],
                                       r[form]["break_even_drift_per_bar"], delta=1e-10)
            self.assertAlmostEqual(D.reading(n, moved)["log"]["skill"], lg["skill"], delta=TOL)
        # a policy that never defers is the default: no break-even exists
        n, series, r = self.read(7, value=-1e9)
        self.assertEqual((r["log"]["value"], r["log"]["break_even_shift_per_bar"]), (0.0, None))

    def test_the_engine_ignores_the_extension_and_checks_are_enforced(self):
        prob = D.deferral_problem(7)
        spec = D.deferral_spec(self.ds.id, "f2", prob)
        bare = {k: v for k, v in spec.items() if k != "extensions"}
        self.assertEqual(compute_id(normalize(spec)), compute_id(normalize(bare)))
        with self.assertRaises(ValueError):
            D.reading(normalize(bare), self.ds)
        lagged = copy.deepcopy(spec)
        lagged["target"]["execution_lag"] = 2
        with self.assertRaises(ValueError):
            D.reading(normalize(lagged), self.ds)
        unbounded = copy.deepcopy(spec)
        unbounded["position"] = {"kind": "score"}                       # raw feature, not a share
        with self.assertRaises(ValueError):
            D.reading(normalize(unbounded), self.ds)

    def test_missing_prices_exclude_origins_and_are_never_filled(self):
        cols = dict(self.ds.columns)
        cols["close"] = cols["close"].copy()
        cols["close"][1000] = np.nan
        gap = Dataset(self.ds.id, self.ds.t, cols, self.ds.meta)
        prob = D.problem({**D.deferral_problem(7, terminal=(28,)), "schedules": {
            "now": [[0, 1.0]], "wait": [[7, 1.0]], "half": [[0, 0.5]]}})
        spec = D.deferral_spec(gap.id, "f2", prob, off="half")          # a reserve: needs day 28
        r = D.reading(normalize(spec), gap)
        f = D.frame(normalize(spec), gap)
        self.assertEqual(r["span_bars"], 28)
        self.assertGreater(r["excluded_missing_price"], 0)
        self.assertTrue(np.isfinite(f["M"][:, [0, 28]]).all())
        full = D.windows(gap.columns["close"], f["rows"] + 1, 29)
        self.assertLess(D.usable(full).sum(), len(full))                # path statistics need every bar


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class PathRiskTest(unittest.TestCase):
    def test_first_passage_and_censoring(self):
        nan = np.nan
        X = np.array([[1.0, 0.9, 1.0, 1.2],        # back at the level on bar 2
                      [1.0, 0.9, 0.8, 0.7],        # never: censored at the last bar
                      [1.0, 0.9, nan, nan],        # data end: censored at bar 1
                      [1.0, 0.9, nan, 1.5],        # a gap ends observation; nothing is bridged
                      [1.0, 1.1, 0.5, 0.5]])       # bar 0 itself does not count
        bars, reached = D.first_passage(X, np.ones(5))
        self.assertEqual(bars.tolist(), [2, 3, 1, 1, 1])
        self.assertEqual(reached.tolist(), [True, False, False, False, True])

    def test_kaplan_meier_matches_statsmodels(self):
        from statsmodels.duration.survfunc import SurvfuncRight
        rng = np.random.default_rng(7)
        bars = rng.integers(1, 60, 500)
        reached = rng.random(500) < 0.7
        ref = SurvfuncRight(bars, reached.astype(int))
        at = np.arange(0, 70)
        idx = np.searchsorted(ref.surv_times, at, side="right") - 1
        expect = np.where(idx >= 0, ref.surv_prob[np.clip(idx, 0, None)], 1.0)
        np.testing.assert_allclose(D.kaplan_meier(bars, reached, at), expect, rtol=1e-12)
        self.assertEqual(D.kaplan_meier(bars, np.zeros(500, bool), [10]).tolist(), [1.0])

    def test_worst_loss_of_buying_now_is_the_engine_forward_minimum(self):
        ds, _ = worlds.make_world("null_garch", 3, 800)
        price = ds.columns["close"]
        prob = D.problem({**D.PILOT_V1, "budget": 1.0, "deadline": 0, "terminal": [28],
                          "schedules": {"now": [[0, 1.0]]}})
        rows = np.arange(0, 700)
        M = D.windows(price, rows + 1, 29)
        worst = G.target(price, {"kind": "forward_min_return", "horizon": 28, "execution_lag": 1})[rows]
        s = D.settle(prob, np.array([1.0]), M)
        np.testing.assert_allclose(s["worst_loss"], np.expm1(np.minimum(worst, 0.0)), atol=TOL)
        risk = D.path_risk(prob, np.array([1.0]), M)
        self.assertEqual(risk["origins"], 700)
        self.assertGreaterEqual(risk["not_back_at_budget"]["7"], risk["not_back_at_budget"]["28"])
        self.assertLessEqual(risk["max_drawdown"]["0.5"], risk["worst_loss"]["0.5"] + TOL)


if __name__ == "__main__":
    unittest.main()
