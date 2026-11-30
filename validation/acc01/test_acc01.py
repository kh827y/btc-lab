"""Tests of the ACC-01 drivers. They test the arithmetic and the bookkeeping of this task, not
any imported method, and they draw only from the test block of namespace 127 (seeds 0-999).

    python -m unittest discover -s validation/acc01 -p 'test_*.py'
"""
import json
import math
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import acc01_common as K  # noqa: E402
import acc01_ownership as O  # noqa: E402
import acc01_seeds as S  # noqa: E402

D = K.declaration()
REVIEW = K.ROOT / "docs" / "lab" / "reviews" / "ACC-01.md"


class ArithmeticTest(unittest.TestCase):
    def test_wilson_interval_known_values(self):
        lo, hi = K.wilson(0, 500)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.00762434046155, places=12)      # DATA-01's committed bound
        lo, hi = K.wilson(102, 1000)
        self.assertAlmostEqual(lo, 0.0847, places=4)                 # MEM-01's committed interval
        self.assertAlmostEqual(hi, 0.1223, places=4)
        self.assertEqual(K.wilson(12, 12)[1], 1.0)

    def test_rate_z_is_pooled_and_zero_when_degenerate(self):
        self.assertEqual(K.z_rates(K.rate(0, 500), K.rate(0, 2000)), 0.0)
        self.assertEqual(K.z_rates(K.rate(200, 200), K.rate(200, 200)), 0.0)
        a, b = K.rate(102, 1000), K.rate(80, 1000)
        p = 182 / 2000
        self.assertAlmostEqual(K.z_rates(a, b), (0.102 - 0.080) / math.sqrt(p * (1 - p) * 2 / 1000), places=12)
        self.assertAlmostEqual(K.z_rates(a, b), -K.z_rates(b, a), places=12)

    def test_mean_z(self):
        a, b = K.mean(1.0, 0.3, 100), K.mean(0.0, 0.4, 100)
        self.assertAlmostEqual(K.z_means(a, b), 2.0, places=12)
        self.assertEqual(K.z_means(K.mean(1.0, 0.0, 5), K.mean(1.0, 0.0, 5)), 0.0)
        self.assertEqual(K.z_means(K.mean(1.0, 0.0, 5), K.mean(2.0, 0.0, 5)), -math.inf)

    def test_bonferroni_limit_keeps_the_level_of_three(self):
        self.assertAlmostEqual(K.z_limit(1), 3.0, places=9)
        self.assertGreater(K.z_limit(28), K.z_limit(22))
        from statistics import NormalDist
        for m in (22, 28, 72):
            self.assertAlmostEqual(2 * m * (1 - NormalDist().cdf(K.z_limit(m))), K.ALPHA_Z3, places=12)

    def test_compare_reports_both_readings(self):
        got = K.compare("rate", K.rate(100, 1000), K.rate(150, 1000), K.z_limit(72))
        self.assertTrue(3.0 < abs(got["z"]) < K.z_limit(72))
        self.assertEqual((got["within_3"], got["within_bonferroni"]), (False, True))


class DiffTest(unittest.TestCase):
    def test_equal_documents_and_volatile_keys(self):
        a = {"x": [1, 2.5, {"seconds": 3.0, "v": float("nan")}], "elapsed_s": 1}
        b = {"x": [1, 2.5, {"seconds": 9.0, "v": float("nan")}], "elapsed_s": 2}
        self.assertFalse(K.diff(a, b)["equal"])
        self.assertTrue(K.diff(K.strip(a, ["seconds", "elapsed_s"]), K.strip(b, ["seconds", "elapsed_s"]))["equal"])

    def test_differences_are_counted_and_sized(self):
        got = K.diff({"a": 1.0, "b": [1, 2], "c": "x", "only": 1}, {"a": 1.25, "b": [1, 3, 4], "c": "y", "new": 1})
        self.assertFalse(got["equal"])
        self.assertEqual(got["max_abs_numeric_diff"], 1.0)
        self.assertEqual((got["only_committed"], got["only_regenerated"]), (1, 1))
        self.assertEqual(got["differing"], 6)       # a, b/1, b/<length>, c, only, new
        self.assertFalse(K.diff({"a": True}, {"a": 1})["equal"])
        self.assertTrue(K.diff({"a": 1}, {"a": 1.0})["equal"])


class DeclarationTest(unittest.TestCase):
    def test_blocks_are_disjoint_and_inside_the_assignment(self):
        seeds = D["seeds"]
        lo, hi = seeds["coordinator_block"]["integers"]
        self.assertEqual((lo, hi), (127_000_000, 127_099_999))
        used = []
        for task, alloc in seeds["coordinator_block"]["allocation"].items():
            ranges = [alloc] if isinstance(alloc, list) else [v for v in alloc.values() if isinstance(v, list)]
            for a, b in ranges:
                self.assertTrue(lo <= a <= b <= hi, (task, a, b))
                used.append((a, b, task))
        used.sort()
        for (a0, b0, t0), (a1, b1, t1) in zip(used, used[1:]):
            self.assertLess(b0, a1, (t0, t1))
        t_lo, t_hi = seeds["driver_test_block"]["integers"]
        self.assertTrue(t_lo > hi or t_hi < lo)
        own = seeds["own_blocks"]
        self.assertLess(own["test"]["seeds"][1], 1_000_000)
        self.assertGreaterEqual(own["report"]["seeds"][0], 50_000_000)
        self.assertEqual(len(set(own["report"]["streams"].values())), len(own["report"]["streams"]))

    def test_tasks_commits_and_statuses(self):
        self.assertEqual(D["statuses"], ["agrees", "disagrees", "not reproduced", "not verifiable here"])
        self.assertEqual(set(D["tasks"]), set(D["ownership"]["tasks"]))
        self.assertEqual({t for t, v in D["tasks"].items() if v["part"] == "A"}, {"DATA-01", "DEC-01", "MEM-01"})
        self.assertEqual(set(D["sampling"]["tasks"]), set(D["seeds"]["own_blocks"]["report"]["streams"]))
        for v in D["tasks"].values():
            self.assertRegex(v["commit"], r"^[0-9a-f]{40}$")
            self.assertTrue((K.ROOT / v["handoff"]).is_file())

    def test_declared_numbers_of_comparisons(self):
        c = D["agreement"]["comparisons"]
        self.assertEqual(c["DATA-01"]["m"], 2 * len(c["DATA-01"]["rates"]))
        self.assertEqual(c["DEC-01"]["m"], 47 + 2 + 6 + 11 + 6)
        self.assertEqual(c["MEM-01"]["m"], 1 + 9 + 3 + 4 + 1 + 2 + 2)


class SamplerTest(unittest.TestCase):
    UNITS = {f"u{i:02d}": float(10 + 7 * (i % 5)) for i in range(40)}

    def test_draw_is_deterministic_within_budget_and_order_follows_the_generator(self):
        import numpy as np
        a, b = K.draw(self.UNITS, 9, 100, seed=3), K.draw(self.UNITS, 9, 100, seed=3)
        self.assertEqual(a, b)
        self.assertLessEqual(a["sample_cost_s"], 100)
        ids = sorted(self.UNITS)
        want = [ids[i] for i in np.random.default_rng([127, 9, 3]).permutation(len(ids))]
        self.assertEqual(a["order"], want)
        self.assertEqual(a["sample"], [u for u in a["order"] if u in set(a["sample"])])
        self.assertEqual(a["determinism_unit"], a["sample"][0])
        self.assertNotEqual(K.draw(self.UNITS, 9, 100, seed=4)["order"], a["order"])

    def test_greedy_pass_skips_what_does_not_fit_and_lists_what_never_can(self):
        units = dict(self.UNITS, big=1000.0)
        got = K.draw(units, 9, 100, seed=5)
        self.assertEqual(got["excluded_by_cost"], ["big"])
        self.assertNotIn("big", got["sample"])
        total = 0.0
        for u in got["order"]:
            took = u in got["sample"]
            self.assertEqual(took, total + units[u] <= 100)
            total += units[u] if took else 0.0

    def test_committed_samples_are_what_the_rule_draws(self):
        path = K.RESULTS / "samples.json"
        if not path.is_file():
            self.skipTest("samples.json not drawn yet")
        import acc01_sample
        saved = K.load(path)
        for task in D["sampling"]["tasks"]:
            self.assertEqual(json.loads(json.dumps(acc01_sample.sample(task))), saved["tasks"][task], task)


class OwnershipTest(unittest.TestCase):
    SRC = ("import x\n\n\ndef a():\n    def inner():\n        return 1\n    return inner\n\n\n"
           "class E:\n    k = 1\n\n    def run(self):\n        return 2\n\n    @staticmethod\n    def s():\n        return 3\n")

    def test_lines_are_attributed_to_the_innermost_named_definition(self):
        t = O.scopes(self.SRC)
        self.assertEqual(O.owner(t, 1), "<module>")
        self.assertEqual(O.owner(t, 4), "a")
        self.assertEqual(O.owner(t, 6), "a")                 # nested function counts as its parent
        self.assertEqual(O.owner(t, 11), "E.<body>")
        self.assertEqual(O.owner(t, 14), "E.run")
        self.assertEqual(O.owner(t, 16), "E.s")              # the decorator line belongs to the method

    def test_path_patterns(self):
        own = D["ownership"]["tasks"]["DATA-01"]["owns"]
        self.assertTrue(K.inside("lab/pit/selfcheck_result.json", own))
        self.assertTrue(K.inside("tests/test_lab_pit_store.py", own))
        self.assertFalse(K.inside("lab/access.py", own))
        self.assertFalse(K.inside("docs/lab/results/dec01/x.json", D["ownership"]["tasks"]["DEC-01"]["owns"]))


class SeedScanTest(unittest.TestCase):
    def test_block_integers_are_found_in_every_grouping_and_nothing_else_is(self):
        hit = ["seed 127000000", "127 000 001", "127,050,123", "127_099_999", "[127\u202f010\u202f000]"]
        miss = ["127100000", "1270000000", "0.127000000", "127000000.5", "12700000", "126999999", "x1270000001"]
        for s in hit:
            self.assertTrue(S.NUMBER.search(s), s)
        for s in miss:
            self.assertFalse(S.NUMBER.search(s), s)

    def test_every_transcribed_range_has_evidence_and_misses_the_block(self):
        self.assertEqual(set(S.DECLARED), set(D["tasks"]))
        for task, ranges in S.DECLARED.items():
            for r in ranges:
                for f, p in r["evidence"]:
                    self.assertRegex((K.ROOT / f).read_text("utf-8", errors="replace"), p, (task, f))
                if r["integers"]:
                    self.assertTrue(r["integers"][1] < 127_000_000 or r["integers"][0] > 127_099_999, task)


class DecisionRuleTest(unittest.TestCase):
    """acc01_decide applies the declared rule to a Part A result file."""

    @staticmethod
    def doc(coordinator_k, exact_holds=True, coordinator=True):
        import acc01_parta as A
        comps = [A.comparison(f"a/r{i}", "a", "rate", "k / n", "file: key", A.rate(100, 1000), A.rate(100, 1000),
                              A.rate(104, 1000), A.rate(k, 1000) if coordinator else None)
                 for i, k in enumerate(coordinator_k)]
        comps.append(A.comparison("b/exact", "b", "exact", "statement", "file", A.exact(True), None, None,
                                  A.exact(exact_holds)))
        return {"driver_sha256": "x", "comparisons": comps}

    def test_statuses_and_both_readings(self):
        import acc01_decide as G
        m = 3
        limit = K.z_limit(m)
        k_between = 148                      # |z| between 3 and the corrected limit for m = 3
        z = abs(K.z_rates(K.rate(100, 1000), K.rate(k_between, 1000)))
        self.assertTrue(3.0 < z < limit, (z, limit))
        got = G.decide("MEM-01", self.doc([100, 110, k_between]), {"m": m})
        a, b = got["criteria"]
        self.assertEqual((a["criterion"], a["status"], a["beyond_3"], a["beyond_bonferroni"]), ("a", "agrees", 1, 0))
        self.assertEqual((b["criterion"], b["status"]), ("b", "agrees"))
        self.assertTrue(got["m_matches_declaration"])
        r = got["comparisons"][0]
        self.assertEqual(r["z"], 0.0)
        self.assertTrue(r["task_commit_reproduces_worker"])
        self.assertFalse(r["base_reproduces_worker"])
        self.assertAlmostEqual(r["change_at_base"], 0.004, places=12)
        self.assertAlmostEqual(r["worker"]["ci95"][0], K.wilson(100, 1000)[0], places=15)
        got = G.decide("MEM-01", self.doc([100, 110, 200], exact_holds=False), {"m": m})
        self.assertEqual([c["status"] for c in got["criteria"]], ["disagrees", "disagrees"])
        got = G.decide("MEM-01", self.doc([100, 110, 120], coordinator=False), {"m": m})
        self.assertEqual(got["criteria"][0]["status"], "not reproduced")

    def test_dec01_extraction_finds_the_declared_comparisons_in_the_committed_files(self):
        import acc01_dec01 as X
        rep = K.load(K.ROOT / X.FILES["evaluation_report"][0])
        ceil = K.load(K.ROOT / X.FILES["claim_ceilings"][0])
        got = X.extract(rep, ceil)
        self.assertEqual(len(got), D["agreement"]["comparisons"]["DEC-01"]["m"])
        self.assertEqual(sum("truth" in m for c in rep["cells"] + rep["risk"] for m in c["measured"].values()), 47)
        price = sorted(k for k, v in got.items() if v["reads"] == "price")
        self.assertEqual(len(price), 12)
        self.assertTrue(all(k.startswith(("d1/null_garch_k7_dip/", "state/trend/", "state/deep_drawdown/")) for k in price))
        self.assertEqual({v["criterion"] for k, v in got.items() if v["reads"] == "price"}, {"c"})
        self.assertEqual(got["d1/null_garch_k7_dip/reject_skill"]["rec"], {"k": 163, "n": 2000})


    def test_mem01_extraction_finds_the_declared_comparisons_in_the_committed_file(self):
        import acc01_mem01 as X
        got = X.extract(K.load(K.ROOT / X.ACCEPTANCE))
        self.assertEqual(sum(v["kind"] != "exact" for v in got.values()), D["agreement"]["comparisons"]["MEM-01"]["m"])
        self.assertEqual(got["a/honest_family_declared_first"]["rec"], {"k": 102, "n": 1000})
        self.assertEqual(sum(k.startswith("a/redeclared.") for k in got), 9)
        self.assertTrue(got["a/exact"]["rec"]["holds"] and got["d/exact"]["rec"]["holds"])
        self.assertEqual(got["e/pair_recall"]["rec"], {"k": 75600, "n": 75600})
        self.assertEqual(got["f/canaries_found_in_a_pack"]["rec"], {"k": 0, "n": 3564})


class ResultFilesTest(unittest.TestCase):
    """Committed result files name their driver and carry the hash of that driver as it is now."""

    def test_driver_hashes(self):
        files = sorted(K.RESULTS.glob("*.json")) if K.RESULTS.is_dir() else []
        for path in files:
            doc = K.load(path)
            driver = K.ROOT / doc["driver"]
            self.assertEqual(doc["driver_sha256"], K.sha256_file(driver), path.name)
            self.assertEqual(doc["base"], D["base"], path.name)

    def test_no_clock_or_absolute_path_in_a_result_file(self):
        for path in sorted(K.RESULTS.glob("*.json")) if K.RESULTS.is_dir() else []:
            text = path.read_text("utf-8")
            self.assertNotIn(str(K.ROOT), text, path.name)
            self.assertNotRegex(text, r'"(seconds|elapsed_s|wall_s|timestamp|finished_utc)":', path.name)


class ReviewWordingTest(unittest.TestCase):
    def test_the_review_is_what_the_template_renders_from_the_result_files(self):
        template = HERE / "review_template.md"
        if not (REVIEW.is_file() and template.is_file()):
            self.skipTest("review not written yet")
        import acc01_tables as T
        self.assertEqual(T.build(template, T.blocks(K.RESULTS)), REVIEW.read_text("utf-8"))

    def test_every_criterion_of_part_a_has_a_status_from_the_declared_list(self):
        path = K.RESULTS / "agreement.json"
        if not path.is_file():
            self.skipTest("agreement.json not written yet")
        tasks = K.load(path)["tasks"]
        for task in ("DATA-01", "DEC-01", "MEM-01"):
            if task not in tasks:
                continue
            got = tasks[task]
            self.assertTrue(got["m_matches_declaration"], task)
            seen = {c["criterion"] for c in got["criteria"]} | {o["criterion"] for o in got["other"]}
            self.assertEqual(seen, set("abcdef"), task)
            for c in got["criteria"] + got["other"]:
                self.assertIn(c["status"], D["statuses"], (task, c["criterion"]))

    def test_no_acceptance_statement(self):
        if not REVIEW.is_file():
            self.skipTest("review not written yet")
        text = REVIEW.read_text("utf-8").lower()
        for word in (r"\baccepted\b", r"\bvalid\b", r"\bg1 met\b", r"\bg1 is met\b"):
            self.assertIsNone(re.search(word, text), word)


if __name__ == "__main__":
    unittest.main()
