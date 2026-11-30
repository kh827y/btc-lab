"""Inference registry, corrected statistic and size-map runner (STAT-01).

These tests establish that the code computes what docs/lab/INFERENCE_VALIDITY.md says it
computes: identities, exactness of the legacy kernels against the engine, determinism and the
schema of the committed results. Error rates are measured by `python -m lab.sizemap`, not here.
"""
import importlib.util
import unittest

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import benchmark as B
    from lab import engine as G
    from lab import evaluate as E
    from lab import inference as I
    from lab import sizemap as S
    from lab import stress_worlds as SW
    from lab import worlds
    from lab.access import Dataset


def head(ds, rows):
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class KernelTest(unittest.TestCase):
    def test_zero_sum_weights_are_forward_demeaning_and_known_in_advance(self):
        rng = np.random.default_rng(1)
        w, r = rng.standard_normal(300), rng.standard_normal(300)
        a = I.zero_sum(w)
        self.assertAlmostEqual(float(a.sum()), 0.0, places=10)
        direct = sum(w[s] * (r[s] - r[s + 1:].mean()) for s in range(299))
        self.assertAlmostEqual(float(a @ r), direct, places=9)
        self.assertAlmostEqual(float(a @ (r + 7.0)), direct, places=8)      # the mean of r is irrelevant
        changed = w.copy()
        changed[200:] += 1.0                                                # later weights change ...
        np.testing.assert_allclose(I.zero_sum(changed)[:200], a[:200])      # ... earlier ones do not

    def test_zero_sum_skips_unobserved_bars_and_works_per_row(self):
        rng = np.random.default_rng(2)
        w, ok = rng.standard_normal((3, 50)), rng.random((3, 50)) > 0.2
        a = I.zero_sum(w, ok)
        np.testing.assert_allclose(a.sum(axis=1), 0.0, atol=1e-10)
        self.assertTrue((a[~ok] == 0).all())
        for k in range(3):
            np.testing.assert_allclose(I.zero_sum(w[k][ok[k]]), a[k][ok[k]])
        r = rng.standard_normal((3, 50))
        x = I.forward_demean(r, ok)                                         # the same sum, per bar
        np.testing.assert_allclose((w * x).sum(axis=1), (a * np.where(ok, r, 0.0)).sum(axis=1), atol=1e-10)
        self.assertTrue((x[~ok] == 0).all())
        self.assertAlmostEqual(float(x[0][ok[0]][0]), float(r[0][ok[0]][0] - r[0][ok[0]][1:].mean()), places=12)

    def test_forward_demeaned_independent_returns_are_uncorrelated(self):
        rng = np.random.default_rng(7)
        x = I.forward_demean(rng.standard_normal((40000, 12)) + 3.0)[:, :11]
        self.assertLess(np.abs(x.mean(axis=0)).max(), 0.03)                 # the unknown mean is gone
        corr = np.corrcoef(x.T)
        self.assertLess(np.abs(corr - np.eye(11)).max(), 0.02)              # no coupling between bars
        np.testing.assert_allclose(x.var(axis=0), 1 + 1 / np.arange(11, 0, -1), rtol=0.05)

    def test_memory_of_known_processes(self):
        rng = np.random.default_rng(3)
        noise = rng.standard_normal(40000)
        self.assertLess(I.memory(noise), 1.5)
        for rho in (0.5, 0.9):
            x = np.zeros(40000)
            for t in range(1, len(x)):
                x[t] = rho * x[t - 1] + noise[t]
            self.assertAlmostEqual(I.memory(x), (1 + rho) / (1 - rho), delta=0.2 * (1 + rho) / (1 - rho))
        self.assertAlmostEqual(I.memory(np.convolve(noise, np.ones(30), "valid")), 30.0, delta=6.0)
        self.assertEqual(I.memory(np.zeros(100)), 1.0)

    def test_block_design_keeps_the_batch_rule_and_reaches_the_needed_length(self):
        self.assertEqual(I.block_design(2500, 10.0), (1, 40, 62))           # the rule of B1
        self.assertEqual(I.block_design(2500, 62.0), (1, 40, 62))
        block, q, length = I.block_design(2500, 100.0)
        self.assertEqual((block, q, length), (3, 20, 123))
        self.assertEqual(q, E.batches(2500 // block))
        for n_rows in (200, 700, 1234, 4000):
            for need in (1.0, 37.0, 90.0, 333.0, 2000.0):
                block, q, length = I.block_design(n_rows, need)
                if q:
                    self.assertEqual(q, E.batches(n_rows // block))
                    self.assertEqual(length, block * ((n_rows // block) // q))
        rng = np.random.default_rng(4)
        n, need = rng.integers(100, 4200, 500), rng.uniform(1, 1500, 500)
        vec = S.block_design_array(n, need)
        for i in range(500):
            self.assertEqual(tuple(int(v[i]) for v in vec), I.block_design(int(n[i]), float(need[i])))

    def test_batch_need_rules(self):
        self.assertEqual(I.batch_need(50.0, ("kappa", 2.0)), 100.0)
        need = [I.batch_need(t) for t in (10.0, 50.0, 100.0, 400.0)]
        self.assertTrue(all(b > a for a, b in zip(need, need[1:])))
        self.assertAlmostEqual(I.batch_need(100.0, ("stress", 0.01, 0.1)), 100 * 0.5 / 0.4)
        self.assertLess(I.batch_need(30.0), 30.0)                           # fast weights: B1 batches suffice

    def test_fast_batch_test_equals_evaluate_batch_means(self):
        rng = np.random.default_rng(5)
        for n, q, gap in ((2500, 40, 0), (700, 15, 0), (900, 6, 27), (163, 4, 0)):
            d = rng.standard_normal(n) + 0.05
            ours, ref = I._test(d, q, gap), E.batch_means(d, q, gap)
            self.assertAlmostEqual(ours["t"], ref["t"], places=12)
            self.assertAlmostEqual(ours["p_two"], ref["p_two"], places=12)

    def test_aggregate_sums_blocks(self):
        d = np.arange(10.0)
        np.testing.assert_array_equal(I.aggregate(d, 3), [3.0, 12.0, 21.0])
        np.testing.assert_array_equal(I.aggregate(d, 1), d)
        self.assertEqual(I.aggregate(np.ones((10, 2)), 5).shape, (2, 2))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class MethodTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds, _ = worlds.make_world("linear", 1000, 3200, 0.1)
        cls.specs = B.grid_specs()
        cache = {}
        cls.series = [G.compute(n, cls.ds, cache=cache) for n in cls.specs]

    def test_legacy_kernels_reproduce_the_b1_statistic(self):
        # Expected values were recorded from lab.engine at B1 (a818d4b), before the core patch.
        expected = {"f2 z90>0 h28": (1.0788451, 40), "f3 z90>0 h28": (0.4982648, 40),
                    "f0*f1 z90 product>0 h7": (0.1533334, 40)}
        for n, s in zip(self.specs, self.series):
            if n["title"] in expected:
                res = I.fullsample_batch_t(I.Trial(n, s))
                self.assertAlmostEqual(res["t"], expected[n["title"]][0], places=5)
                self.assertEqual(res["q"], expected[n["title"]][1])

    def test_causal_series_sums_to_the_forward_demeaned_statistic(self):
        n, s = self.specs[0], self.series[0]
        tr = I.Trial(n, s)
        e, w = I.causal_bars(tr), tr.weights()
        r = s["r"][tr.lo:tr.hi]
        direct = [w[k] * (r[k] - r[k + 1:].mean()) for k in range(len(r) - 1)] + [0.0]
        np.testing.assert_allclose(e, direct, atol=1e-12)
        a = I.zero_sum(w)
        self.assertAlmostEqual(float(a.sum()), 0.0, places=9)
        self.assertAlmostEqual(float(e.sum()), float(a @ r), places=10)

    def test_causal_weights_do_not_depend_on_later_data(self):
        n = self.specs[0]
        full = I.Trial(n, G.compute(n, self.ds))
        part = I.Trial(n, G.compute(n, head(self.ds, 2000)))
        k = part.hi - part.lo - n["target"]["horizon"] - 2      # bars whose tranches are complete in both
        np.testing.assert_allclose(full.weights()[:k], part.weights()[:k], atol=1e-12)
        self.assertFalse(np.allclose(full.weights("full")[:k], part.weights("full")[:k]))

    def test_adopted_method_reports_its_design_and_admission(self):
        n, s = self.specs[0], self.series[0]
        res = I.run("causal_block", n, s)
        self.assertEqual(res["method"], "causal_block")
        self.assertTrue(res["admitted"])
        self.assertGreaterEqual(res["batch_bars"], I.batch_need(res["tau"]))
        self.assertGreaterEqual(res["q"], I.Q_MIN)
        short = I.run("causal_block", n, G.compute(n, head(self.ds, 420)))
        slow = dict(s, p=np.where(np.arange(len(s["p"])) < 1600, 1.0, 0.0))     # one switch in the sample
        res = I.run("causal_block", n, slow)
        self.assertFalse(res["admitted"])
        self.assertIn("effective sample", res["reasons"][0])
        self.assertIn("admitted", short)
        self.assertFalse(I.run("fullsample_batch_t", n, s)["admitted"])         # legacy: never admitted

    def test_return_driven_rules_are_recognised_and_not_admitted(self):
        specs = {n["extensions"]["rule"]: n for n in S.stress_specs() if n["target"]["horizon"] == 28}
        ds, _ = SW.make("garch", 3, 2500)
        seen = {rule: I.return_driven(n, G.compute(n, ds)) for rule, n in specs.items()}
        for rule in ("trend_z200", "mom_ret90", "dip_rank365", "dip_ret30", "rvol_rank365"):
            self.assertIn("target price", seen[rule], rule)                 # known from the spec
        for rule in ("fb90_raw", "fb98_raw", "fb995_raw", "fb98_z90", "value_low"):
            self.assertIn("changes of the signal", seen[rule], rule)        # found in the data
        for rule in ("x50_raw", "x90_z90", "x999_raw", "vol_raw", "x90_z90_in_state"):
            self.assertIsNone(seen[rule], rule)
        res = I.run("causal_block", specs["trend_z200"], G.compute(specs["trend_z200"], ds))
        self.assertFalse(res["admitted"])
        self.assertEqual(res["block"], 1)                                   # no data-dependent batches
        self.assertTrue(np.isfinite(res["t"]))
        D, info = I.family_blocks([specs["trend_z200"], specs["x90_z90"]],
                                  [G.compute(specs[r], ds) for r in ("trend_z200", "x90_z90")])
        self.assertEqual(info["admitted"].tolist(), [False, True])
        self.assertTrue((D[:, 0] == 0).all())

    def test_return_driven_screen_computes_plain_correlations(self):
        rng = np.random.default_rng(8)
        r = 0.03 * rng.standard_normal(900)
        n = self.specs[0]
        for lag, strength in ((0, 0.5), (3, 0.3), (5, 0.2)):
            shock = strength * np.concatenate([np.zeros(lag), r[:900 - lag]]) / 0.03 + rng.standard_normal(900)
            sig = np.cumsum(shock)
            sig[100:110] = np.nan
            why = I.return_driven(n, {"signal": sig, "r": r})
            change = np.concatenate([[np.nan], np.diff(sig)])
            ok = np.isfinite(change)
            ok[:I.RESPONSE_LAGS] = False
            ref = np.corrcoef(change[ok], np.concatenate([np.zeros(lag), r[:900 - lag]])[ok])[0, 1]
            self.assertIn(f"{lag} bars earlier (correlation {ref:+.2f})", why)
        self.assertIsNone(I.return_driven(n, {"signal": np.cumsum(rng.standard_normal(900)), "r": r}))
        self.assertIsNone(I.return_driven(n, {"signal": np.zeros(900), "r": r}))

    def test_expanding_centre_uses_eligible_rows_before_the_first_valid_one(self):
        n = self.specs[0]
        s = dict(self.series[0])
        s["valid"] = s["valid"] & (np.arange(len(s["valid"])) >= 2000)
        tr = I.Trial(n, s)
        first = int(np.flatnonzero(s["valid"])[0])
        known = self.series[0]["eligible"][:first + 1] & np.isfinite(s["p"][:first + 1])
        expect = float(s["p"][first] - s["p"][:first + 1][known].mean())
        c = tr.weights()[0]                                                 # the first bar holds one decision
        self.assertAlmostEqual(float(c), expect, places=12)
        self.assertNotEqual(float(c), 0.0)

    def test_paths_that_are_not_admitted(self):
        specs = {n["extensions"]["rule"]: n for n in S.stress_specs() if n["target"]["horizon"] == 28}
        ds, _ = SW.make("garch", 3, 2500)
        for rule in ("x90_z90_minret", "x90_z90_controls", "x90x98_linear_wf"):
            n = specs[rule]
            res = I.run("causal_block", n, G.compute(n, ds))
            self.assertFalse(res["admitted"], rule)
            self.assertTrue(any(r.startswith(("path", "signal")) for r in res["reasons"]), rule)

    def test_missing_price_bar_is_local_and_explicit(self):
        n = next(s for s in self.specs if s["title"] == "f2 z90>0 h28")
        base = I.run("causal_block", n, G.compute(n, self.ds))
        cols = {k: v.copy() for k, v in self.ds.columns.items()}
        cols["close"][1500] = np.nan
        gap = Dataset(self.ds.id, self.ds.t, cols, self.ds.meta)
        tr = I.Trial(n, G.compute(n, gap))
        # 29 decisions hold bar 1500 or 1501; two of them already lack a label (entry or exit at 1500).
        self.assertEqual(tr.gap_rows, 27)
        res = I.causal_block(tr)
        self.assertTrue(np.isfinite(res["t"]))
        self.assertLess(abs(res["t"] - base["t"]), 0.25)
        e = I.causal_bars(tr)
        self.assertTrue(np.isfinite(e).all())
        self.assertEqual(float(e[1500 - tr.lo]), 0.0)
        self.assertEqual(float(e[1501 - tr.lo]), 0.0)

    def test_family_blocks_exclude_slow_members_and_share_one_block(self):
        D, info = I.family_blocks(self.specs, self.series)
        self.assertEqual(D.shape[1], len(self.specs))
        self.assertTrue(info["admitted"].all())
        self.assertEqual(len(D), info["rows"] // info["block"])
        slow = [dict(s) for s in self.series]
        slow[5] = dict(slow[5], p=np.where(np.arange(len(slow[5]["p"])) < 1600, 1.0, 0.0))
        D2, info2 = I.family_blocks(self.specs, slow)
        self.assertFalse(info2["admitted"][5])
        self.assertTrue((D2[:, 5] == 0).all())
        sf = E.sign_flip_max_t(E.batch_matrix(D2, E.batches(len(D2))), 199, 0)
        self.assertEqual(sf["p_adj"][5], 1.0)

    def test_legacy_family_matches_the_legacy_bars(self):
        trials = [I.Trial(n, s) for n, s in zip(self.specs, self.series)]
        D = I.legacy_family(self.specs, self.series, trials)
        k = 7
        tr = trials[k]
        col = np.zeros(len(self.ds.t))
        col[tr.lo:tr.hi] = I.legacy_bars(tr)
        first = min(t.lo for t in trials)
        np.testing.assert_allclose(D[:, k], col[first:first + len(D)], atol=0)

    def test_pooled_statistic(self):
        rng = np.random.default_rng(6)
        null = rng.standard_normal((40, 30))
        dense = null + 0.25
        self.assertGreater(I.sign_flip_pooled(null, 499, 0)["p_global"], 0.01)
        self.assertLessEqual(I.sign_flip_pooled(dense, 499, 0)["p_global"], 0.01)
        self.assertGreater(I.sign_flip_pooled(dense, 499, 0, sides=-np.ones(30))["p_global"], 0.5)
        zero = np.column_stack([null, np.zeros(40)])
        self.assertEqual(I.sign_flip_pooled(zero, 499, 0)["members"], 30)

    def test_registry_entries_are_complete(self):
        self.assertEqual([m.name for m in I.REGISTRY.values() if m.status == "adopted"], ["causal_block"])
        for m in I.REGISTRY.values():
            self.assertTrue(callable(m.fn) and callable(m.admissible) and m.requires and m.summary)
            self.assertIn(m.status, ("adopted", "legacy", "diagnostic", "rejected"))


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class SizeMapTest(unittest.TestCase):
    def test_stress_worlds_are_deterministic_and_use_their_own_stream(self):
        a, truth = SW.make("drift700", 5, 1500)
        b, _ = SW.make("drift700", 5, 1500)
        c, _ = SW.make("drift400", 5, 1500)
        self.assertEqual(a.content_sha256, b.content_sha256)
        self.assertNotEqual(a.content_sha256, c.content_sha256)
        self.assertEqual({"kind", "beta", "effect", "sources"} - set(truth), set())
        self.assertTrue(truth["returns_predictable"])
        self.assertTrue(np.isnan(SW.make("indep", 5, 800)[0].columns["vol"]).all())
        x = SW.make("garch", 6, 4000)[0].columns
        r = np.diff(np.log(x["close"]))
        self.assertGreater(np.corrcoef(np.diff(x["fb90"]), r)[0, 1], 0.3)       # responds to today's return
        self.assertLess(abs(np.corrcoef(np.diff(x["x90"]), r)[0, 1]), 0.08)     # exogenous
        dense, t = SW.make("dense", 7, 1000, beta=0.1)
        self.assertEqual(t["sources"], ["f0", "f1", "f2", "f3", "f4"])

    def test_seed_ranges_for_tuning_and_reporting_are_disjoint(self):
        for name, ranges in S.SEEDS.items():
            most = max(max(v) for v in S.PLAN.values()) * 4
            self.assertGreater(ranges["report"], ranges["tune"] + most)
        self.assertNotEqual(SW.NAMESPACE, worlds.VERSION)

    def test_series_cut_from_the_full_run_equals_compute_on_the_prefix(self):
        ds, _ = SW.make("drift400", 11, 2600)
        for n in S.stress_specs():
            if n["target"]["horizon"] not in (7, 90):
                continue
            full = G.compute(n, ds)
            for rows in (700, 1200):
                cut, ref = S.head_series(n, full, rows), G.compute(n, head(ds, rows))
                for key in ("p", "y", "signal", "r"):
                    np.testing.assert_allclose(cut[key], ref[key], rtol=1e-9, atol=1e-12, equal_nan=True,
                                               err_msg=f"{n['title']} {key}")
                self.assertTrue((cut["valid"] == ref["valid"]).all(), n["title"])
                self.assertEqual(cut["additive"], ref["additive"])

    def test_worker_is_deterministic_and_marks_unusable_cells(self):
        task = ("stress", "indep", [3, 4], 0.0, "report", "stress", (700, 2500), 2500, True)
        a, b = S.single_chunk(task), S.single_chunk(task)
        for x, y in zip(a, b):
            np.testing.assert_array_equal(x, y)
        specs = S.stress_specs()
        vol = next(i for i, n in enumerate(specs) if n["extensions"]["rule"] == "vol_raw")
        self.assertTrue(np.isnan(a[0][:, vol]).all())                       # no volatility feature in `indep`
        rank = next(i for i, n in enumerate(specs) if n["title"] == "dip_rank365 h90")
        self.assertTrue(np.isfinite(a[0][:, rank, 1, 0, 0]).all())
        cells, fams = S.summarise_single(specs, (700, 2500), [m[0] for m in S.methods("report")], "indep",
                                         dict(zip(("stats", "tau", "fam", "scan"), a)), S.MAP_DESIGNS["report"])
        cell = cells["indep|x90_z90|h28|rows2500"]
        self.assertTrue(cell["true_null"])
        self.assertEqual(len(cell["methods"]["causal_block"]), len(S.COMPACT))
        self.assertEqual(S.expand(cell["methods"]["causal_block"])["usable"], 2)
        self.assertIn("causal_block", fams["indep|rows2500"])
        self.assertIn("per_decision", cells["indep|x90_z90_minret|h28|rows2500"]["methods"])
        rep = {"suite": "report", "code_sha256": "x", "design": {"Q_MIN": I.Q_MIN, "Q_FAMILY": I.Q_FAMILY},
               "stress_map": {"cells": cells, "families": fams,
                              "seeds": {"first_seed": 3, "last_seed": 4, "sims": 2}}}
        matrix = S.admissibility(rep)
        entry = matrix["cells"]["indep|x90_z90|h28|rows2500"]["methods"]["causal_block"]
        self.assertEqual(entry["status"], "incomplete")                    # two simulations admit nothing
        self.assertEqual(matrix["cells"]["indep|vol_raw|h28|rows2500"]["methods"]["causal_block"]["status"],
                         "not_applicable")
        self.assertEqual(matrix["cells"]["indep|x90_z90_minret|h28|rows2500"]["methods"]["causal_block"],
                         {"status": "not_admitted", "predicate": "per-decision path"})
        self.assertEqual(matrix["families"], {})                            # this report has no family section
        self.assertIn("| x90_z90 | 28 |", S.tables(rep, "causal_block"))
        self.assertIn("exogenous_z90", S.summary(rep, "causal_block", min_sims=2))

    def test_criterion_b(self):
        ok = [3000, 3000, 0.02, 0.02, 40, 160, 150, 150]                  # 5.3% and 5.0%
        self.assertTrue(S.meets(ok))
        self.assertFalse(S.meets([3000, 3000, 0.02, 0.02, 40, 215, 150, 150]))   # 7.2%: bound above 7.5%
        self.assertFalse(S.meets([3000, 3000, 0.12, 0.02, 40, 160, 150, 150]))   # mean t
        self.assertFalse(S.meets([3000, 1500, 0.02, 0.02, 40, 80, 75, 75]))      # too few simulations
        cell = {"true_null": True, "methods": {"m": ok, "few": [3000, 100, 0.0, 0.02, 6, 5, 5, 5],
                                               "some": [3000, 900, 0.0, 0.02, 6, 45, 45, 45]}}
        self.assertEqual([S.cell_status(cell, m) for m in ("m", "few", "some", "none")],
                         ["admitted", "not_admitted", "incomplete", "not_applicable"])
        self.assertEqual(S.cell_status({**cell, "true_null": False}, "m"), "not_a_null")

    def test_family_cells_of_the_matrix(self):
        def design(k5, k10, n, adm):
            own = S.expand([n, adm, 0.01, 0.02, 12, int(0.05 * adm), int(0.05 * adm), int(0.05 * adm)])
            return {"any_false_at_0.05": S.rate(k5, n), "any_false_at_0.10": S.rate(k10, n), "mean_members": 10.0,
                    "median_batches": 12, "named_test_alone": own}
        cell = lambda designs, sims: {"designs": designs, "first_seed": 1, "last_seed": sims, "sims": sims}
        rep = {"probe_b": {"w": {"grid": cell({"causal_block": design(150, 300, 3000, 3000),
                                                 "present": design(150, 300, 3000, 3000)}, 3000),
                                 "level": cell({"causal_block": design(240, 300, 3000, 60)}, 3000)}},
               "family_null": {"null_iid": cell({"causal_block": design(50, 100, 1000, 1000)}, 1000)}}
        fam = S.family_cells(rep)
        self.assertEqual(sorted(fam), ["family_null|null_iid|grid", "probe_b|w|grid", "probe_b|w|level"])
        grid = fam["probe_b|w|grid"]["designs"]
        self.assertEqual((grid["causal_block"]["status"], grid["causal_block"]["named_single_test"]["status"]),
                         ("admitted", "admitted"))
        self.assertEqual(grid["present"]["status"], "meets_criterion_not_adopted")
        level = fam["probe_b|w|level"]["designs"]["causal_block"]            # 8.0% at a nominal 5%
        self.assertEqual((level["status"], level["named_single_test"]["status"]), ("failed", "not_admitted"))
        self.assertEqual(fam["family_null|null_iid|grid"]["designs"]["causal_block"]["status"], "incomplete")

    def test_tuning_scan_reproduces_the_adopted_statistic(self):
        task = ("stress", "garch", [8], 0.0, "tune", "stress", (2500,), 2500, False)
        stats_, tau, _, scan = S.single_chunk(task)
        specs = S.stress_specs()
        ds, _ = SW.make("garch", 8, 2500)
        for i, n in enumerate(specs):
            if n["target"]["horizon"] != 28 or not np.isfinite(tau[0, i, 0, 0]):
                continue
            ref = I.causal_block(I.Trial(n, G.compute(n, ds)))
            t, q, adm = S.scan_stats(scan[:, i, 0], tau[:, i, 0], I.RULE, I.Q_MIN)
            driven = I.return_driven(n, G.compute(n, ds))       # such rules keep the batch rule of B1
            if ref["block"] <= S.BLOCK_MAX and ref["q"] >= 2 and not driven:
                self.assertAlmostEqual(float(t[0]), ref["t"], places=4, msg=n["title"])
                self.assertEqual(int(q[0]), ref["q"])
                path_ok = n["signal"]["kind"] == "feature"
                self.assertEqual(bool(adm[0]) and path_ok, ref["admitted"], n["title"])
            if driven:
                self.assertEqual((ref["block"], ref["admitted"]), (1, False), n["title"])

    def test_rates_carry_counts_and_intervals(self):
        t = np.concatenate([np.full(90, 0.1), np.full(10, 5.0), [np.nan]])
        c = S.test_counts(t, np.full(101, 40.0), np.ones(101))
        self.assertEqual(c[:2], [100, 100])
        out = S.expand(c)
        self.assertEqual(out["reject_upper_5"]["k"], 10)
        self.assertEqual(out["reject_upper_5"]["n"], 100)
        lo, hi = out["reject_upper_5"]["ci95"]
        self.assertTrue(lo < 0.10 < hi)
        self.assertEqual(S.expand(S.test_counts(t, np.full(101, 40.0), np.zeros(101)))["admitted"], 0)

    def test_one_sided_t_test_bound(self):
        table = S.t_test_worst_case()
        self.assertEqual(sorted(map(int, table)), list(range(4, 41)))
        for q, row in table.items():
            self.assertGreaterEqual(row["worst_size"], 0.05 - 1e-9)        # equal variances give the nominal size
            self.assertLess(row["worst_size"], 0.0505)
        self.assertEqual(table["4"]["worst_k"], 4)

    def test_family_worker_shapes_and_labels(self):
        out = S.family_chunk(("lab", "linear", [1, 2], 0.12, "report", "grid", 2500, 3200))
        self.assertEqual(out.shape, (2, len(S.FAMILY_DESIGNS["report"]), 9))
        self.assertTrue(np.isfinite(out).all())
        res = S.summarise_family(out, S.FAMILY_DESIGNS["report"])
        self.assertEqual(res["present"]["any_true_at_0.10"]["n"], 2)
        self.assertEqual(res["causal_block"]["named_test_alone"]["usable"], 2)
        np.testing.assert_array_equal(out, S.family_chunk(("lab", "linear", [1, 2], 0.12, "report", "grid", 2500, 3200)))


if __name__ == "__main__":
    unittest.main()
