"""Tables of CONF-01A: the analytical tables are reproducible and the committed files match the code."""
import importlib.util
import json
import math
import unittest
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from scipy import stats

    from lab import conf01a as C
    from lab import conf01a_tables as T

RESULTS = Path(__file__).resolve().parents[1] / "docs" / "lab" / "results" / "conf01a"
FAST = ("information", "ess_overlap", "capture", "power_sharpe", "mde_sharpe", "effect_units", "duration",
        "episodes", "missing", "uncounted", "shrinkage", "budgets", "prospective", "triage_examples")


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class AnalyticTablesTest(unittest.TestCase):
    def test_required_cases_are_present(self):
        self.assertEqual(C.PRIORS, (0.01, 0.05, 0.20))                    # PLAN-01, CONF-01 criterion (d)
        for h in (7, 14, 28, 56, 90):
            self.assertIn(h, T.HORIZONS)
        self.assertEqual({r["prior"] for r in T.ladder()}, set(C.PRIORS))
        self.assertEqual({r["prior_at_100"] for r in T.discovery()}, set(C.PRIORS))
        self.assertEqual({r["prior"] for r in T.replication()}, set(C.PRIORS))

    def test_tables_are_deterministic_and_strict_json(self):
        for name in FAST:
            a, b = T._clean(T.TABLES[name]()), T._clean(T.TABLES[name]())
            self.assertEqual(a, b, name)
            json.dumps(a, allow_nan=False)
        self.assertEqual(T._clean({"x": float("nan"), "y": float("inf"), 3: [1.5]}), {"x": None, "y": "inf", "3": [1.5]})

    def test_power_table_is_the_sharpe_identity(self):
        for r in T.power_sharpe():
            self.assertAlmostEqual(r["ncp"], r["sharpe"] * math.sqrt(r["rows"] / 365.0))
            self.assertAlmostEqual(r["ideal_z"], float(stats.norm.sf(1.6448536269514722 - r["ncp"])))
            self.assertLess(r["six_batches"], r["ideal_z"])
            self.assertLess(r["design_effect_3"], r["design_effect_2"])
        mde = {r["rows"]: r for r in T.mde_sharpe()}
        self.assertAlmostEqual(mde[3652]["ideal_z_80"], 2.4864749 / math.sqrt(3652 / 365.0), places=5)
        # At half exposure the break-even drift is the Sharpe times the annual volatility.
        self.assertAlmostEqual(mde[3652]["economic_at_ideal_z_80"]["break_even_drift_per_year"],
                               mde[3652]["ideal_z_80"] * 0.03 * math.sqrt(365.0))

    def test_economic_units_scale_with_volatility_and_horizon(self):
        e = T.economics(0.5)
        self.assertAlmostEqual(e["on_minus_off_gap"]["56"], 2.0 * e["on_minus_off_gap"]["28"])
        self.assertAlmostEqual(T.economics(0.5, vol=0.04)["break_even_drift_per_year"],
                               e["break_even_drift_per_year"] * 4.0 / 3.0)
        self.assertLess(e["entry_improvement_drift_20pct"]["28"], e["entry_improvement_no_drift"]["28"])

    def test_probit_interpolation(self):
        crit, slope = 1.645, 40.0
        pts = [(b, float(stats.norm.cdf(slope * b - crit))) for b in (0.02, 0.03, 0.06, 0.12)]
        mde, beyond = T.probit_mde(pts)
        self.assertAlmostEqual(mde, (crit + 0.8416212) / slope, places=6)
        self.assertFalse(beyond)
        mde, beyond = T.probit_mde([(b, float(stats.norm.cdf(5.0 * b - crit))) for b in (0.02, 0.03, 0.06, 0.12)])
        self.assertTrue(beyond)
        self.assertEqual(T.probit_mde([(0.02, 0.0), (0.03, 1.0)]), (None, False))

    def test_formatting(self):
        self.assertEqual(T.big(1000000), "1 000 000")
        self.assertEqual(T.pct(0.1234), "12.3%")
        self.assertEqual(T.num("inf"), "∞")
        self.assertEqual(T.ci({"rate": 0.05, "lo": 0.04, "hi": 0.06}), "5.0% [4.0, 6.0]")
        self.assertEqual(T.table(["a"], [[1]]), "| a |\n|---|\n| 1 |\n")

    def test_committed_analytic_tables_match_the_code(self):
        path = RESULTS / "analytic.json"
        if not path.exists():
            self.skipTest("analytic.json has not been written yet")
        saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(saved["code_sha256"], T.code_sha256())
        self.assertEqual(set(T.TABLES) <= set(saved), True)
        for name in FAST:
            self.assertEqual(saved[name], json.loads(json.dumps(T._clean(T.TABLES[name]()))), name)

    def test_committed_markdown_is_the_rendering_of_the_committed_results(self):
        path = RESULTS / "tables.md"
        if not path.exists():
            self.skipTest("tables.md has not been written yet")
        self.assertEqual(path.read_text(encoding="utf-8"), T.render(RESULTS))


if __name__ == "__main__":
    unittest.main()
