"""Worlds and simulation machinery of CONF-01A, on the TEST seed block only.

These tests check determinism, the separation of seed blocks, the agreement of the vectorised
statistics with the lab's own functions, and the analytical formulas of lab.conf01a against
small simulations. They report nothing: the measured rates of the task are in
docs/lab/results/conf01a/ and come from the reporting block.
"""
import importlib.util
import json
import math
import unittest
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import conf01a as C
    from lab import conf01a_choice
    from lab import conf01a_sim as S
    from lab import conf01a_worlds as W

RESULTS = Path(__file__).resolve().parents[1] / "docs" / "lab" / "results" / "conf01a"


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class SeedTest(unittest.TestCase):
    def test_blocks_are_disjoint_and_namespace_is_123(self):
        self.assertEqual(W.NAMESPACE, 123)
        spans = sorted(W.SEEDS.values())
        for (_, hi), (lo, _) in zip(spans, spans[1:]):
            self.assertLessEqual(hi, lo)
        self.assertEqual(W.SEEDS["test"], (0, 1000))

    def test_seed_requests_cannot_leave_a_block(self):
        self.assertEqual(list(W.seeds("test", 3)), [0, 1, 2])
        self.assertEqual(W.seeds("report", 5, 10)[0], 50_010)
        for suite, count, offset in (("test", 1001, 0), ("tune", 1, 10_000), ("report", 2, 49_999), ("test", 1, -1)):
            with self.assertRaises(ValueError):
                W.seeds(suite, count, offset)
        with self.assertRaises(ValueError):
            W.generator("signals", 1000)                       # between the test and the tuning block
        self.assertEqual(W.suite_of(10_000), "tune")

    def test_experiment_ranges_stay_inside_their_blocks_and_do_not_collide(self):
        for suite, plan in S.PLAN.items():
            block = {"report": "report", "smoke": "test"}.get(suite, "tune")
            sp, cmp_, search, null, alt, risk = plan
            spans = {"size_power": max(sp, cmp_), "search": search, "sequential": max(null, alt), "risk": risk}
            used = []
            for name, count in spans.items():
                if count:
                    r = W.seeds(block, count, S.OFFSET[block][name])
                    used.append((r[0], r[-1]))
            used.sort()
            for (_, last), (first, _) in zip(used, used[1:]):
                self.assertLess(last, first, suite)

    def test_streams_are_frozen_and_distinct(self):
        self.assertEqual(list(W._STREAM)[:5], [f"returns/{k}" for k in ("iid", "heavy", "garch", "regime", "heavy3")])
        self.assertEqual(len(set(W._STREAM.values())), len(W._STREAM))
        a = W.generator("signals", 7).standard_normal(4)
        b = W.generator("family", 7).standard_normal(4)
        self.assertFalse(np.allclose(a, b))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class WorldTest(unittest.TestCase):
    def test_deterministic_and_stacked_paths_equal_single_worlds(self):
        r, sig, reg = W.paths("regime", [3, 4, 5], 900, (0.9, 0.98))
        for i, seed in enumerate((3, 4, 5)):
            r1, g1 = W.returns("regime", seed, 900)
            np.testing.assert_array_equal(r[i], r1)
            np.testing.assert_array_equal(reg[i], g1)
            np.testing.assert_allclose(sig[0.98][i], W.signals(seed, 900, 0.98)[0], rtol=0, atol=1e-12)
        np.testing.assert_array_equal(W.returns("garch", 11, 500)[0], W.returns("garch", 11, 500)[0])
        self.assertFalse(np.allclose(W.returns("garch", 11, 500)[0], W.returns("heavy", 11, 500)[0]))

    def test_moments(self):
        r, sig, reg = W.paths("iid", W.seeds("test", 60), 3000, (0.9,))
        self.assertAlmostEqual(r.std(), W.DAILY_VOL, delta=0.0005)
        self.assertAlmostEqual(r.mean(), W.DRIFT, delta=0.0003)
        s = sig[0.9]
        self.assertAlmostEqual(s.var(), 1.0, delta=0.05)
        self.assertAlmostEqual(np.corrcoef(s[:, :-1].ravel(), s[:, 1:].ravel())[0, 1], 0.9, delta=0.01)
        self.assertFalse(reg.any())
        rr, _, reg = W.paths("regime", W.seeds("test", 60), 3000, (0.9,))
        self.assertEqual(set(np.unique(reg)), {-1.0, 1.0})
        runs = 3000 * 60 / (np.abs(np.diff(reg, axis=1)).sum() / 2 + 60)
        self.assertAlmostEqual(runs, W.REGIME_LENGTH, delta=80)
        for kind in ("heavy", "heavy3"):
            x = W.paths(kind, W.seeds("test", 60), 3000)[0]
            self.assertGreater(((x - x.mean()) ** 4).mean() / x.var() ** 2, 4.0)

    def test_families_share_a_factor(self):
        parts = W.signal_draws(5, 6000, 40, 20)
        x = W.signals(5, 6000, 0.5, 40, 20, 0.8, parts)
        f = W.family_factors(5, 6000, 0.5, 40, 20, parts)
        c = np.corrcoef(np.vstack([x, f]))
        self.assertAlmostEqual(c[0, 1:20].mean(), 0.8, delta=0.04)
        self.assertAlmostEqual(np.abs(c[0, 20:40]).mean(), 0.0, delta=0.05)
        self.assertAlmostEqual(c[0, 40], math.sqrt(0.8), delta=0.03)
        np.testing.assert_array_equal(W.signals(5, 6000, 0.5, 40, 20, 0.8), x)

    def test_planted_effect_timing_and_gains(self):
        r0, _ = W.returns("iid", 2, 400)
        s = W.signals(2, 400, 0.9)[0]
        r = W.plant(r0, s, 0.1)
        np.testing.assert_array_equal(r[:W.EFFECT_LAG], r0[:W.EFFECT_LAG])
        np.testing.assert_allclose(r[W.EFFECT_LAG:] - r0[W.EFFECT_LAG:], 0.1 * W.DAILY_VOL * s[:-W.EFFECT_LAG])
        np.testing.assert_array_equal(W.plant(r0, s, 0.0), r0)
        g = W.effect_gain("break", 2, 400, alive=250)
        self.assertTrue(g[:250].all() and not g[250:].any())
        g = W.gains("regime", W.seeds("test", 40), 4000)
        self.assertEqual(set(np.unique(g)), {0.0, 2.0})
        self.assertAlmostEqual(g.mean(), 1.0, delta=0.15)      # the same average slope as a stable effect

    def test_volatility_state_world(self):
        r, state, sig = W.volstate(4, 60_000 // 2, 2.0)
        hi, lo = r[state > 0].std(), r[state < 0].std()
        self.assertAlmostEqual(hi / lo, 2.0, delta=0.15)
        np.testing.assert_array_equal(state, sig)
        _, state, sig = W.volstate(4, 30_000, 2.0, accuracy=0.75)
        self.assertAlmostEqual((state == sig).mean(), 0.75, delta=0.01)

    def test_engine_world_follows_the_interface(self):
        ds, truth = W.make("garch", 9, 800, beta=0.06, rho=0.9)
        self.assertEqual(set(ds.columns), {"close", "x"})
        for key in ("kind", "beta", "effect", "sources"):
            self.assertIn(key, truth)
        np.testing.assert_allclose(np.diff(np.log(ds.columns["close"])),
                                   W.plant(W.returns("garch", 9, 800)[0], W.signals(9, 800, 0.9)[0], 0.06)[1:])


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class StatisticTest(unittest.TestCase):
    def test_tranche_is_the_labs(self):
        from lab import inference as I
        c = W.generator("signals", 1).standard_normal(300)
        for lag, h in ((1, 7), (1, 28), (0, 1)):
            np.testing.assert_allclose(S.tranche(c[None, :], h, lag)[0], I.tranche(c, lag, h))

    def test_batch_statistic_equals_the_frozen_b1_reference(self):
        # The vectorised statistic of this task is the B1 statistic for an exogenous sign rule.
        from lab import engine as G
        from lab import evaluate as E
        from lab.markets import b1_reference as B1
        for seed, h in ((3, 7), (4, 28), (5, 90)):
            ds, _ = W.make("garch", seed, 1500, beta=0.06, rho=0.9)
            n = S._spec(h)
            d, gap, _ = B1.differential(n, G.compute(n, ds))
            want = E.batch_means(d, E.batches(len(d), gap), gap)
            r = np.concatenate([[np.nan], np.diff(np.log(ds.columns["close"]))])[None, :]
            p = (ds.columns["x"] > 0).astype(float)[None, :]
            mine = S.bars(p, r, h)
            np.testing.assert_allclose(mine[0], d, rtol=1e-9, atol=1e-15)
            t, q = S.batch_t(mine)
            self.assertEqual(q, want["q"])
            self.assertAlmostEqual(float(t[0]), want["t"], places=8)

    def test_non_overlapping_and_overlapping_outcomes(self):
        r = np.arange(40, dtype=float)[None, :]
        y = S.outcomes(r, 5)
        self.assertEqual(y.shape, (1, 40 - 1 - 5))
        self.assertEqual(y[0, 0], r[0, 2:7].sum())             # decision 0 earns bars 2..6
        self.assertEqual(y[0, -1], r[0, 35:40].sum())

    def test_tally(self):
        t = np.array([2.0, -2.0, 0.5, np.nan])
        np.testing.assert_allclose(S.tally(t, 1.645), [4, 3, 1, 1, 0.5, 8.25])
        self.assertEqual(S.rate(0, 0)["rate"], None)
        r = S.rate(5, 100)
        self.assertTrue(r["lo"] < 0.05 < r["hi"])
        from lab import evaluate as E
        np.testing.assert_allclose((r["lo"], r["hi"]), E.wilson(5, 100), atol=1e-12)

    def test_mean_statistic_matches_the_analytic_noncentrality(self):
        # Independent Gaussian returns: E[t] = beta * capture(h, rho) * sqrt(bars).
        seeds = list(W.seeds("test", 300))
        rows, rho, beta = 2500, 0.9, 0.06
        arr = S.size_power_chunk(("iid", "stable", seeds, (rows,), (1, 7, 28), (rho,), (0.0, beta)))
        for e, h in enumerate((1, 7, 28)):
            v = arr[0, 1, 0, e, S.STATS.index("per_bar")]
            want = beta * C.capture(h, rho) * math.sqrt(rows - h - 2)
            self.assertAlmostEqual(v[4] / v[1], want, delta=4.0 / math.sqrt(300) + 0.03 * want)
        ideal = arr[0, 1, 0, 0, S.STATS.index("ideal")]
        self.assertAlmostEqual(ideal[4] / ideal[1], beta * math.sqrt(rows), delta=4.0 / math.sqrt(300))
        null = arr[0, 0, 0, :, S.STATS.index("overlap_naive")]
        self.assertGreater(null[2, 2] / null[2, 0], 0.20)      # rows are not observations: h = 28, true null

    def test_regime_design_effect_matches_simulation(self):
        seeds = list(W.seeds("test", 400))
        arr = S.size_power_chunk(("regime", "stable", seeds, (3652,), (28, 90), (0.98,), (0.0,)))
        for e, h in enumerate((28, 90)):
            v = arr[0, 0, 0, e, S.STATS.index("per_bar")]
            var = v[5] / v[1] - (v[4] / v[1]) ** 2
            self.assertAlmostEqual(var, C.regime_design_effect(h, 0.98, W.REGIME_LENGTH), delta=0.45)
            self.assertGreater(var, 1.4)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class SearchTest(unittest.TestCase):
    def test_series_is_linear_in_the_returns(self):
        # The search experiment builds every scenario from one decomposition; check it directly.
        n, K, fam, h, rho = 1400, 40, 20, 28, 0.9
        seed = 12
        r0, _ = W.returns("garch", seed, n)
        parts = W.signal_draws(seed, n, K, fam)
        P = (W.signals(seed, n, rho, K, fam, 0.8, parts) > 0).astype(float)
        fac = W.family_factors(seed, n, rho, K, fam, parts)
        G = np.zeros((2, n))
        G[:, W.EFFECT_LAG:] = W.DAILY_VOL * fac[:, :-W.EFFECT_LAG]
        base, eff, bars = S._period_matrices(P, r0, G, 300, 1400, h)
        beta = 0.12
        r = W.plant(r0, fac[1], beta)
        d = S.bars(P[:, 300:1400], np.broadcast_to(r[300:1400], (K, 1100)), h)
        self.assertEqual(d.shape[1], bars)
        want = S.batch_matrix(d, base.shape[1])
        np.testing.assert_allclose(base + beta * eff[:, :, 1], want, rtol=1e-9, atol=1e-15)

    def test_sign_flip_adjustment(self):
        bm = W.generator("truth", 3).standard_normal((30, 20))
        p = S.sign_flip_max(bm, 199, 3)
        self.assertTrue(np.all((p >= 1.0 / 200) & (p <= 1.0)))
        np.testing.assert_array_equal(p, S.sign_flip_max(bm, 199, 3))
        bm[0] += 5.0                                           # one overwhelming candidate
        self.assertLess(S.sign_flip_max(bm, 199, 3)[0], 0.02)

    def test_scenarios_and_accounting(self):
        scen = S.search_scenarios()
        self.assertEqual(scen[0], (0.0, 0.0, 1.0))
        self.assertEqual({p for p, _, _ in scen if p}, set(C.PRIORS))     # 1%, 5% and 20% of PLAN-01
        self.assertTrue(any(persist == 0.0 for _, _, persist in scen))
        out = S.search_chunk(("garch", [400, 401], False))
        f = {name: i for i, name in enumerate(S.SEARCH_FIELDS)}
        self.assertEqual(out.shape, (len(S.SEARCH_SPLITS), len(scen), len(S.SEARCH_RULES), len(S.SEARCH_FIELDS)))
        self.assertTrue(np.all(out[..., f["true_selected"]] <= out[..., f["selected"]]))
        self.assertTrue(np.all(out[..., f["true_replicated"]] <= out[..., f["true_selected"]]))
        top = out[:, :, S.SEARCH_RULES.index("top1")]
        np.testing.assert_array_equal(top[..., f["selected"]], top[..., f["worlds"]])
        null = out[:, 0]                                       # the global null has no true candidate
        self.assertFalse(null[..., f["true_selected"]].any())
        self.assertFalse(out[:, :, S.SEARCH_RULES.index("sign_flip_max"), f["worlds"]].any())
        np.testing.assert_array_equal(out, S.search_chunk(("garch", [400, 401], False)))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class SequentialTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seeds = list(W.seeds("test", 300, 500))
        cls.null = S.seq_stream("garch", 0.9, "stable", 0.0, seeds)
        cls.alt = S.seq_stream("garch", 0.9, "stable", S.seq_beta(1.5, 0.9), seeds)

    def test_stream_shapes_and_effect_size(self):
        pre, pro = self.null
        self.assertEqual(pro.shape, (300, S.SEQ["bars"]))
        self.assertEqual(pre.shape[1], S.SEQ["pre"] - S.SEQ["h"] - W.EXEC_LAG - 1)
        self.assertAlmostEqual(S.seq_beta(1.0, 0.9) * C.capture(28, 0.9) * math.sqrt(365.0), 1.0)
        z = self.alt[1].sum(axis=1) / np.sqrt((self.alt[1] ** 2).sum(axis=1))
        self.assertAlmostEqual(z.mean(), 1.5 * math.sqrt(5.0), delta=0.35)

    def test_designs_are_nested_as_theory_says(self):
        for pre, pro in (self.null, self.alt):
            fixed, _ = S.seq_run(("fixed", 28, "prospective"), pre, pro)
            naive, stop_naive = S.seq_run(("naive", 28, "prospective"), pre, pro)
            obf, stop_obf = S.seq_run(("gs_obf", 28, "prospective"), pre, pro)
            poc, _ = S.seq_run(("gs_pocock", 28, "prospective"), pre, pro)
            self.assertTrue(np.all(naive[fixed]))              # the last naive look is the fixed test
            self.assertTrue(np.all(naive[obf]) and np.all(naive[poc]))
            self.assertTrue(np.all(stop_naive <= stop_obf))
            self.assertTrue(np.all(stop_obf[obf] % S.SEQ["look"] == 0))
        self.assertGreater(S.seq_run(("naive", 28, "prospective"), *self.null)[0].mean(), 0.12)
        self.assertLess(S.seq_run(("gs_obf", 28, "prospective"), *self.null)[0].mean(), 0.10)

    def test_anytime_valid_designs_reject_true_effects_and_rarely_nulls(self):
        for name in ("mix_plugin", "mix_selfnorm"):
            hit0, stop0 = S.seq_run((name, 28, 0.08), *self.null)
            hit1, stop1 = S.seq_run((name, 28, 0.08), *self.alt)
            self.assertLess(hit0.mean(), 0.06)
            self.assertGreater(hit1.mean(), 0.5)
            self.assertTrue(np.all(stop1[hit1] % 28 == 0) and np.all(stop0[~hit0] == S.SEQ["bars"]))

    def test_coarse_batches_skip_looks_without_a_new_batch(self):
        hit, stop = S.seq_run(("gs_obf", 182, "pooled"), *self.alt)
        self.assertTrue(np.all((stop[hit] // 182) >= 4))
        self.assertEqual(len(S._bounds((728, 910, 1092), 1825, 0.05, "obf")), 3)

    def test_selection_rule(self):
        cells = []
        for fam, cands in S.SEQ_CANDIDATES.items():
            for i, cand in enumerate(cands):
                key = S.design_key(cand)
                cells.append({"design": key, "sharpe": 0.0, "rate": 0.04 if i else 0.20})
                cells.append({"design": key, "sharpe": 1.0, "rate": 0.5 + 0.01 * i})
        pick = S.select(cells, 3000)
        for fam, cands in S.SEQ_CANDIDATES.items():
            if len(cands) > 1:                                 # the first is oversized, the last is strongest
                self.assertEqual(tuple(pick[fam]["design"]), tuple(cands[-1]))
                self.assertTrue(pick[fam]["held_level"])
            else:
                self.assertFalse(pick[fam]["held_level"])
        self.assertAlmostEqual(pick["gs_obf"]["limit"], 0.05 + 2 * math.sqrt(0.05 * 0.95 / 3000))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class RiskTest(unittest.TestCase):
    def test_risk_target_is_far_easier_than_a_return_target(self):
        seeds = list(W.seeds("test", 100, 900))
        null = S.risk_chunk((1.0, 1.0, seeds))
        alt = S.risk_chunk((1.5, 1.0, seeds))
        a, b = S.RISK_ROWS.index(365), S.RISK_HORIZONS.index(7)
        self.assertLess(null[a, b, 0, 2] / null[a, b, 0, 0], 0.15)
        self.assertGreater(alt[a, b, 0, 2] / alt[a, b, 0, 0], 0.75)      # one year is enough for the risk state
        self.assertLess(C.power(C.sharpe_ncp(1.0, 1.0)), 0.3)            # and not for a return effect
        self.assertGreaterEqual(alt[a, b, 0, 2], alt[a, b, 1, 2])        # a binary event wastes information
        self.assertFalse(alt[S.RISK_ROWS.index(180), S.RISK_HORIZONS.index(90)].any())   # too few windows: no cell


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class RunnerTest(unittest.TestCase):
    def test_declaration_matches_the_code(self):
        d = S.declaration()
        self.assertEqual(d["namespace"], 123)
        self.assertEqual(d["seed_blocks"]["report"], {"first": 50_000, "last": 99_999})
        path = RESULTS / "declaration.json"
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            for key in ("namespace", "seed_blocks", "offsets", "simulations_per_cell", "tuning_rule", "streams"):
                self.assertEqual(saved[key], json.loads(json.dumps(d[key])), key)

    def test_smoke_suite_runs_on_test_seeds_only(self):
        out = S.run("smoke", workers=1, scale=0.25, sections=["risk"], verbose=False)
        self.assertEqual(out["seed_block_used"], "test")
        self.assertEqual(out["risk"]["seeds"]["block"], "test")
        self.assertEqual(out["code_sha256"], S.code_sha256())
        cell = out["risk"]["cells"][0]["stats"]["log_variance"]
        self.assertTrue(0.0 <= cell["upper"]["lo"] <= cell["upper"]["rate"] <= cell["upper"]["hi"] <= 1.0)

    def test_committed_results_belong_to_this_code_and_to_their_blocks(self):
        for name, block in (("tuning.json", "tune"), ("report.json", "report")):
            path = RESULTS / name
            if not path.exists():
                continue
            res = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(res["code_sha256"], S.code_sha256(), name)
            self.assertEqual(res["seed_block_used"], block)
            lo, hi = W.SEEDS[block]

            def walk(x):
                if isinstance(x, dict):
                    if {"block", "first", "last"} <= set(x):
                        self.assertEqual(x["block"], block)
                        self.assertTrue(lo <= x["first"] <= x["last"] < hi)
                    for v in x.values():
                        walk(v)
            walk(res)

    def test_frozen_choice_is_the_tuning_selection(self):
        path = RESULTS / "tuning.json"
        if conf01a_choice.SEQ_CHOICE is None or not path.exists():
            self.skipTest("the tuning suite has not been frozen yet")
        selected = json.loads(path.read_text(encoding="utf-8"))["selected"]
        self.assertEqual(set(conf01a_choice.SEQ_CHOICE), set(S.SEQ_CANDIDATES))
        for family, design in conf01a_choice.SEQ_CHOICE.items():
            self.assertEqual(list(design), selected[family]["design"])
            self.assertIn(tuple(design), [tuple(c) for c in S.SEQ_CANDIDATES[family]])


if __name__ == "__main__":
    unittest.main()
