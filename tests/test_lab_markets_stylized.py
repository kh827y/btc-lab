"""BENCH-01 market generator: structure, point-in-time columns and stylized-fact targets.

Targets are assumptions (lab/markets/params_v1.json); these tests show that generated paths
meet them, on the tuning seed block. They say nothing about how close the assumptions are to
any market.
"""
import importlib.util
import json
import unittest

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import features as LF
    from lab import markets as M
    from lab.markets import process, stylized


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class MarketWorldTest(unittest.TestCase):
    def test_icd_c_contract_columns_and_determinism(self):
        ds, truth = M.make("market", 11, 1500)
        again, _ = M.make("market", 11, 1500)
        self.assertEqual(ds.content_sha256, again.content_sha256)
        self.assertNotEqual(ds.content_sha256, M.make("market", 12, 1500)[0].content_sha256)
        self.assertEqual(list(ds.columns), ["close", "regime", "flow", "lev", "val", "slow", "macro",
                                            "late", "brk", "event", "rvol", "macro_r1"])
        self.assertEqual((truth["kind"], truth["beta"], truth["effect"], truth["sources"]),
                         ("market", 0.0, None, []))
        self.assertEqual(truth["entangled"], [])
        self.assertEqual(sorted(truth["null_columns"]), sorted(ds.columns))
        self.assertTrue(all(len(v) == 1500 for k, v in truth["hidden"].items() if k != "break_at"))
        self.assertFalse(truth["hidden"]["planted_mean"].any())
        lags = {k: c["availability_lag"] for k, c in ds.meta["columns"].items()}
        self.assertEqual((lags["macro"], lags["macro_r1"], lags["flow"]), (43, 73, 0))
        with self.assertRaises(ValueError):
            M.make("market", 1, 500, no_such_parameter=1)

    def test_drift_regimes_entangle_price_driven_columns(self):
        _, truth = M.make("market", 3, 1200, regime_drift=0.003)
        self.assertEqual(sorted(truth["entangled"]), sorted(process.PRICE_DRIVEN))
        self.assertEqual(sorted(truth["null_columns"]), sorted(process.EXOGENOUS))
        self.assertEqual(truth["params"]["regime_drift"], 0.003)

    def test_noise_is_shared_between_a_null_world_and_its_regime_twin(self):
        a, ta = M.make("market", 5, 800)
        b, tb = M.make("market", 5, 800, regime_drift=0.003)
        self.assertTrue(np.array_equal(a.columns["flow"], b.columns["flow"]))
        self.assertTrue(np.array_equal(ta["hidden"]["vol"], tb["hidden"]["vol"]))
        gap = np.diff(np.log(b.columns["close"])) - np.diff(np.log(a.columns["close"]))
        self.assertTrue(np.allclose(gap, 0.003 * tb["hidden"]["regime"][1:], atol=1e-12))

    def test_macro_is_point_in_time(self):
        ds, truth = M.make("market", 7, 900)
        macro, lag = ds.columns["macro"], ds.meta["columns"]["macro"]["availability_lag"]
        self.assertTrue(all(len(set(macro[k:k + 30])) == 1 for k in range(0, 900, 30)))
        # What the engine may use at bar t is exactly what had been published by bar t.
        seen, known = LF.lag(macro, lag), truth["hidden"]["macro_known"]
        self.assertTrue(np.array_equal(seen[lag:], known[lag:]))
        # A month's first print becomes visible 14 bars after the month's last bar, not before.
        self.assertEqual(seen[30 + 29 + 14], macro[30])
        self.assertEqual(seen[30 + 29 + 13], macro[0])
        self.assertFalse(np.array_equal(ds.columns["macro_r1"], macro))

    def test_price_derived_columns_are_causal_functions_of_the_visible_price(self):
        ds, truth = M.make("market", 9, 1500)
        c, p = ds.columns, truth["params"]
        r = np.diff(np.log(c["close"]))
        t = 700
        self.assertAlmostEqual(c["rvol"][t], 0.5 * np.log((r[t - 30:t] ** 2).mean()) - np.log(0.03),
                               places=10)
        self.assertEqual(c["regime"][t], 1.0 if c["close"][t] > c["close"][t - 199:t + 1].mean() else -1.0)
        keep = 1 - 1 / p["val_span"]
        unit = p["daily_vol"] * keep / np.sqrt(1 - keep * keep)
        self.assertTrue(np.allclose(c["val"][1:] - keep * c["val"][:-1], keep * r / unit, atol=1e-9))
        step = c["lev"][2:] - p["lev_rho"] * c["lev"][1:-1]     # innovation of bar t
        self.assertGreater(np.corrcoef(step, r[:-1])[0, 1], 0.5)   # driven by the return of bar t-1
        self.assertLess(abs(np.corrcoef(step, r[1:])[0, 1]), 0.08)  # not by the return of bar t

    def test_late_start_and_definition_break(self):
        ds, truth = M.make("market", 2, 2000)
        late, brk, at = ds.columns["late"], ds.columns["brk"], truth["hidden"]["break_at"]
        self.assertTrue(np.isnan(late[:800]).all() and np.isfinite(late[800:]).all())
        self.assertEqual(at, 1000)
        self.assertGreater(brk[at:].mean() - brk[:at].mean(), 1.0)
        self.assertEqual(set(np.unique(ds.columns["event"])), {0.0, 1.0})

    def test_volatility_normalisation_is_exact(self):
        p = process.defaults()
        vol2 = np.mean([(M.make("market", s, 20000)[1]["hidden"]["vol"] ** 2).mean()
                        for s in M.seeds("tune", 30)])
        self.assertAlmostEqual(vol2 / (p["daily_vol"] ** 2 - process.jump_variance(p)), 1.0, delta=0.04)
        self.assertAlmostEqual(process.log_vol_variance(dict(p, leverage=0.0)), 1.0, places=12)
        self.assertGreater(process.log_vol_variance(p), 1.0)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class StylizedFactTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r["id"]: r for r in stylized.check("tune")}

    def test_parameter_file_states_every_target_as_an_assumption(self):
        saved = json.loads(process.PARAMS_FILE.read_text("utf-8"))
        self.assertEqual((saved["status"], saved["calibrated_to"]), ("assumed", None))
        self.assertEqual(sorted(t["id"] for t in saved["targets"]), sorted(stylized.STATISTICS))
        for t in saved["targets"]:
            self.assertEqual(t["basis"], "assumption")
            self.assertGreater(len(t["reasoning"]), 30)
            self.assertLess(t["low"], t["high"])

    def test_every_target_is_met_within_its_band(self):
        for t in stylized.targets():
            row = self.rows[t["id"]]
            self.assertTrue(t["low"] <= row["estimate"] <= t["high"], row)
            self.assertLessEqual(row["ci95"][0], row["estimate"])
        states = [r["state"] for r in self.rows.values()]
        self.assertEqual(states.count("fail"), 0)
        self.assertGreaterEqual(states.count("pass"), 21)

    def test_volatility_memory_is_longer_than_in_the_v1_worlds(self):
        new, old = self.rows["abs_acf250"], self.rows["v1_abs_acf250"]
        self.assertGreater(new["ci95"][0], 0.02)
        self.assertLess(old["ci95"][1], 0.02)
        self.assertGreater(self.rows["abs_acf_decay"]["ci95"][0], self.rows["v1_abs_acf_decay"]["ci95"][1])

    def test_jackknife_matches_a_known_case(self):
        rng = np.random.default_rng(0)
        rows = [{"n": 100.0, "x": float(rng.standard_normal(100).sum())} for _ in range(400)]
        est, ci = stylized.jackknife(rows, lambda s: s["x"] / s["n"])
        self.assertAlmostEqual((ci[1] - ci[0]) / 2, 1.96 * 0.1 / 20, delta=0.002)
        self.assertTrue(ci[0] < est < ci[1])


if __name__ == "__main__":
    unittest.main()
