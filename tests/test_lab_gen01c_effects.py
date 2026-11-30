"""GEN-01C M5: the detectable effect per owner theme (needs lab dependencies).

Every number these tests look at is a planning value: it assumes a valid test of the stated
kind, which does not exist yet for price-derived and return-responsive rules. Nothing is
simulated, no random number is drawn, and nothing says anything about any market.
"""
import ast
import importlib.util
import io
import json
import math
import unittest
from contextlib import redirect_stdout
from pathlib import Path

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import conf01a as C
    from lab import gen01a_generators as S
    from lab import gen01c_effects as E

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "docs" / "lab" / "results" / "gen01c"
ONE = "one prespecified member"


@unittest.skipUnless(HAVE, "lab dependencies are not installed")
class EffectsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = E.build()
        cls.themes = {t["theme"]: t for t in cls.result["themes"]}

    def test_six_themes_each_with_a_universe_its_size_and_four_lengths(self):
        self.assertEqual(list(self.themes), ["trend confirmation", "corrections within a trend", "deep drawdowns",
                                             "overheating", "regime transition", "risk"])
        self.assertEqual(self.result["bars"], [700, 1200, 2500, 4000])
        for name, t in self.themes.items():
            self.assertGreaterEqual(len(t["universes"]), 1, name)
            for u in t["universes"]:
                info = S.describe(u["declaration"])
                self.assertEqual((u["size"], u["sha256"], u["members_sha256"]),
                                 (info["size"], info["sha256"], info["members_sha256"]))
                self.assertEqual(u["size"], S.size(u["declaration"]))
                self.assertEqual(u["declaration"]["params"]["themes"], [t["taxonomy_theme"]])
                self.assertGreater(u["size"], 0)
                self.assertTrue(1.0 <= u["effective_tests"] <= u["size"], u)
                self.assertEqual(sum(u["classes"].values()), u["size"])
            self.assertTrue(t["tables"], name)
            for key, table in t["tables"].items():
                if key == "episodes":
                    continue
                self.assertEqual(len(table["rows"]), 1 + len(t["universes"]), (name, key))
                self.assertIn(ONE, table["rows"])
                for rows in table["rows"].values():        # one member and every searched universe
                    self.assertEqual([r["bars"] for r in rows], [700, 1200, 2500, 4000], (name, key))
            verdict = t["verdict"]
            self.assertIsInstance(verdict["testable_at_a_plausible_effect"], bool)
            self.assertTrue(verdict["reason"], name)

    def test_the_numbers_are_those_of_conf01a_on_the_effective_tests_of_search01(self):
        self.assertIs(E.C, C)
        tree = ast.parse((ROOT / "lab" / "gen01c_effects.py").read_text(encoding="utf-8"))
        imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        self.assertEqual(imported & {"numpy", "scipy", "random", "statsmodels"}, set())   # no arithmetic of its own
        table = E.search01()
        for name, t in self.themes.items():
            if "timing_sharpe" not in t["tables"]:
                continue
            rows = t["tables"]["timing_sharpe"]["rows"]
            h = t["tables"]["timing_sharpe"]["horizon"]
            for r in rows[ONE]:
                mde = C.sharpe_mde(r["bars"] / C.DAYS)
                self.assertEqual(r["mde_timing_sharpe"], round(mde, 4))
                self.assertEqual(r[f"mde_gap_h{h}_on_0.5"], round(C.state_gap(mde, h, 0.5), 4))
                self.assertEqual(r["critical_z"], round(C.zq(0.05), 4))
            for u in t["universes"]:
                for r in rows[f"searched universe {u['id']}"]:
                    crit = C.max_critical(u["effective_tests"], 0.05)
                    self.assertEqual(r["mde_timing_sharpe"], round(C.sharpe_mde(r["bars"] / C.DAYS, crit=crit), 4))
                    want = "confirmable" if C.power(C.sharpe_ncp(1.0, r["bars"] / C.DAYS), crit=crit) >= 0.8 else None
                    self.assertEqual(r["class"] == "confirmable", want == "confirmable")
        # At SEARCH-01's own sample length the single rule is SEARCH-01's own simulated value.
        at = next(r for r in self.themes["overheating"]["tables"]["timing_sharpe"]["rows"][ONE] if r["bars"] == 2500)
        self.assertEqual(at["search01_daily_ratio"], round(table["ratio"][(1, 1)], 4))
        self.assertEqual(at["search01_batches"], 40)
        risk = self.themes["risk"]["tables"]
        r = risk["volatility_ratio"]["rows"][ONE][0]
        need = C.ncp_needed()
        self.assertEqual(r["mde_vol_ratio_on_0.5_kurtosis_3"], round(math.exp(need / C.variance_ratio_ncp(math.e, 700)), 4))
        self.assertAlmostEqual(C.power(C.variance_ratio_ncp(r["mde_vol_ratio_on_0.5_kurtosis_3"], 700)), 0.8, places=2)
        d = risk["decline_probability"]["rows"][ONE][-1]
        base = C.drawdown_probability(E.DECLINE["depth"], d["horizon"])
        self.assertEqual(d["mde_probability_increase_on_0.5"], round(C.proportion_mde(4000 // d["horizon"], 0.5, base), 4))

    def test_the_size_effect_table_is_read_not_retyped_and_never_extrapolated(self):
        table = E.search01()
        report = json.loads(E.SEARCH01.read_text(encoding="utf-8"))
        self.assertEqual(table["result_sha256"], report["result_sha256"])
        self.assertEqual(len(table["effective_tests"]), 12)
        for (f, v), x in table["effective_tests"].items():
            self.assertAlmostEqual(E.interpolate(table["effective_tests"], f, v), x, places=9)
        grid = table["effective_tests"]
        self.assertTrue(grid[(6, 1)] < E.interpolate(grid, 12, 1) < grid[(24, 1)])
        self.assertTrue(grid[(6, 1)] < E.interpolate(grid, 6, 3) < grid[(6, 6)])
        self.assertAlmostEqual(E.interpolate(grid, 500, 500), grid[(96, 48)], places=9)     # the nearest edge
        self.assertAlmostEqual(E.interpolate(grid, 0.5, 0.5), grid[(1, 1)], places=9)

    def test_a_search_costs_power_and_more_bars_buy_it_back(self):
        for name, t in self.themes.items():
            for key in ("timing_sharpe", "timing_sharpe_persistent_state", "volatility_ratio"):
                if key not in t["tables"]:
                    continue
                field = "mde_timing_sharpe" if key.startswith("timing") else "mde_vol_ratio_on_0.5_kurtosis_9"
                rows = t["tables"][key]["rows"]
                for what, cells in rows.items():
                    values = [c[field] for c in cells]
                    self.assertEqual(values, sorted(values, reverse=True), (name, key, what))
                    for one, searched in zip(rows[ONE], cells):
                        self.assertGreaterEqual(searched[field], one[field], (name, key, what))
            if "timing_sharpe" in t["tables"]:              # a persistent state is harder, never easier
                for what, cells in t["tables"]["timing_sharpe"]["rows"].items():
                    for plain, slow in zip(cells, t["tables"]["timing_sharpe_persistent_state"]["rows"][what]):
                        self.assertGreater(slow["mde_timing_sharpe"], plain["mde_timing_sharpe"])

    def test_every_number_carries_the_planning_label(self):
        self.assertIn("assumes a valid test of the stated kind", E.LABEL)
        self.assertIn("does not exist yet for price-derived and return-responsive rules", E.LABEL)
        self.assertEqual(self.result["label"], E.LABEL)
        tables = 0
        for t in self.themes.values():
            self.assertEqual(t["label"], E.LABEL)
            self.assertEqual(t["verdict"]["label"], E.LABEL)
            for table in t["tables"].values():
                self.assertEqual(table["label"], E.LABEL)
                tables += 1
            for u in t["universes"]:
                self.assertEqual(u["no_valid_test_yet"]["of"], u["size"])
        text = E.document(self.result)
        self.assertGreaterEqual(text.count(E.LABEL), tables + 1)        # the head and every table
        self.assertNotIn("nan", text.lower().replace("n/a", ""))

    def test_themes_that_cannot_be_tested_are_marked(self):
        deep = self.themes["deep drawdowns"]
        self.assertIs(deep["verdict"]["testable_at_a_plausible_effect"], False)
        self.assertIn("episodes", deep["verdict"]["reason"])
        for row in deep["tables"]["episodes"]["rows"]:
            self.assertLess(row["expected_episodes"], C.TRIAGE["min_episodes"])
            self.assertEqual(row["class"], "descriptive")
        for name in ("trend confirmation", "corrections within a trend"):
            self.assertIs(self.themes[name]["verdict"]["best_case_only"], True, name)
        for name in ("overheating", "regime transition", "risk"):
            verdict = self.themes[name]["verdict"]
            self.assertIs(verdict["testable_at_a_plausible_effect"], True, name)
            self.assertIs(verdict["best_case_only"], False, name)
            self.assertEqual(verdict["first_length"]["volatility_ratio"]["first_bars"][ONE], 700)
        text = E.document(self.result)
        self.assertEqual(text.count("**NOT TESTABLE at a plausible effect size.**"), 1)
        self.assertEqual(text.count("in the best case only (no variance inflation"), 2)

    def test_the_committed_files_are_what_the_code_computes(self):
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(E.main(["--check", str(RESULTS)]), 0)
        self.assertIn("effects match", out.getvalue())
        committed = json.loads((RESULTS / "effects.json").read_text(encoding="utf-8"))
        self.assertEqual(committed["code"]["sha256"], E.code_sha256()["sha256"])


if __name__ == "__main__":
    unittest.main()
