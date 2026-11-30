"""STAT-03: seed blocks, worlds, classifier, statistics, family test and the ICD-H adapter.

Synthetic data only. Test seeds are 1-9 999 of block `test` (docs/lab/results/stat03/SEEDS.md);
no tuning or reporting seed is drawn here.
"""
import importlib.util
import unittest

HAVE_LAB = all(importlib.util.find_spec(m) for m in ("numpy", "scipy"))
if HAVE_LAB:
    import numpy as np

    from lab import engine as G
    from lab import inference as I
    from lab import sizemap as SZ
    from lab import stat02 as S2
    from lab import stat02_run as R2
    from lab import stat03 as S3
    from lab import stat03_engine as A
    from lab import stat03_run as R3
    from lab import stat03_worlds as W3
    from lab.access import Dataset


def _spec(rule, horizon, name="stress"):
    return next(n for n in R2.specset(name) if n["extensions"]["rule"] == rule and n["target"]["horizon"] == horizon)


def _with_gap(ds, bar):
    cols = dict(ds.columns)
    cols["close"] = cols["close"].copy()
    cols["close"][bar] = np.nan
    return Dataset(ds.id + "-gap", ds.t, cols, ds.meta)


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class SeedBlockTest(unittest.TestCase):
    def test_blocks_are_disjoint_and_ordered(self):
        spans = sorted(S3.BLOCKS.values())
        for (_, last), (first, _) in zip(spans, spans[1:]):
            self.assertLess(last, first)
        for first, last in spans:
            self.assertLessEqual(first, last)

    def test_blocks_respect_the_ranges_of_the_batch(self):
        for name, (first, last) in S3.BLOCKS.items():
            if name == "test":
                self.assertTrue(0 <= first and last <= 999_999)
            elif name.startswith("tune"):
                self.assertTrue(1_000_000 <= first and last <= 49_999_999)
            else:
                self.assertTrue(name.startswith("report") and first >= 50_000_000)

    def test_block_of_names_every_declared_seed_and_nothing_else(self):
        self.assertEqual(S3.block_of(5), "test")
        self.assertEqual(S3.block_of(2_000_000), "tune_suite")
        self.assertEqual(S3.block_of(50_000_000), "report_suite")
        self.assertIsNone(S3.block_of(5_000_000))
        self.assertIsNone(S3.block_of(53_000_000))

    def test_streams_are_distinct_and_seeded_in_namespace_124(self):
        self.assertEqual(S3.NAMESPACE, 124)
        self.assertEqual(len(set(S3.STREAMS.values())), len(S3.STREAMS))
        a = S3.rng("randomise", 7).random(4)
        b = np.random.default_rng([124, S3.STREAMS["randomise"], 7]).random(4)
        self.assertTrue(np.array_equal(a, b))
        self.assertFalse(np.array_equal(a, S3.rng("family", 7).random(4)))

    def test_world_seed_is_outside_every_earlier_range(self):
        self.assertEqual(S3.world_seed(0), 124_000_000_000)
        self.assertEqual(S3.world_seed(50_000_000), 124_050_000_000)
        self.assertGreater(S3.world_seed(0), 121_999_999)       # above every STAT-02 seed
        self.assertLess(S3.world_seed(999_999_999), 2 ** 52)    # below the protected seeds of lab.markets
        with self.assertRaises(ValueError):
            S3.world_seed(10 ** 9)


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class WorldTest(unittest.TestCase):
    def test_worlds_are_deterministic_and_carry_their_truth(self):
        for kind in W3.KINDS:
            a, truth = W3.make(kind, 11, 800)
            b, _ = W3.make(kind, 11, 800)
            self.assertEqual(sorted(a.columns), sorted(b.columns))
            for k in a.columns:
                self.assertTrue(np.array_equal(a.columns[k], b.columns[k], equal_nan=True), (kind, k))
            self.assertFalse(truth["returns_predictable"])
            self.assertEqual(set(truth["columns"]), set(a.columns) - {"close"})
            self.assertTrue((a.columns["close"] > 0).all())

    def test_response_panel_records_lag_strength_and_kind(self):
        _, truth = W3.make("resp", 12, 600)
        cols = truth["columns"]
        self.assertEqual(cols["l10_d40"], {"class": "responsive", "how": "linear", "lag": 10, "strength": 0.4})
        self.assertEqual(cols["size"]["how"], "size")
        self.assertEqual(cols["gate"]["how"], "mask")
        self.assertEqual(cols["e98"]["class"], "exogenous")
        self.assertEqual(len([c for c in cols.values() if c["how"] == "linear"]), len(W3.LAGS) * len(W3.STRENGTHS))

    def test_a_column_responds_at_the_lag_the_truth_names(self):
        ds, _ = W3.make("resp", 13, 4000)
        r = np.diff(np.log(ds.columns["close"]))
        change = np.diff(ds.columns["l10_d60"])
        corr = [abs(np.corrcoef(change[40:], r[40 - k:len(r) - k])[0, 1]) for k in range(20)]
        self.assertEqual(int(np.argmax(corr)), 10)

    def test_kinds_use_different_streams(self):
        a, _ = W3.make("skew", 14, 300)
        b, _ = W3.make("lev", 14, 300)
        self.assertFalse(np.array_equal(a.columns["close"], b.columns["close"]))


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class ClassifierTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds, _ = W3.make("resp", 21, 2500)
        cls.specs = {n["extensions"]["rule"]: n for n in R3.specs_of("resp") if n["target"]["horizon"] == 28}

    def classify(self, rule):
        n = self.specs[rule]
        s = G.compute(n, self.ds)
        return S3.classify(n, s, S2.sources(n, self.ds)), S2.classify(n, s, S2.sources(n, self.ds))

    def test_a_response_ten_bars_later_is_seen_only_by_the_extended_scan(self):
        new, old = self.classify("l10_d60_raw")
        self.assertEqual(old["class"], "exogenous")
        self.assertEqual((new["class"], new["how"], new["lag"], new["window"]), ("responsive", "linear", 10, 1))

    def test_a_response_to_the_size_of_a_return_is_seen(self):
        new, old = self.classify("size_raw")
        self.assertEqual(old["class"], "exogenous")
        self.assertEqual((new["class"], new["how"]), ("responsive", "size"))

    def test_a_response_spread_over_many_bars_is_seen_through_a_window(self):
        new, _ = self.classify("cum60_z90")
        self.assertEqual(new["class"], "responsive")

    def test_a_response_through_the_eligibility_mask_is_seen(self):
        new, _ = self.classify("e90_z90_in_gate")
        self.assertEqual(new["class"], "responsive")

    def test_an_exogenous_column_stays_exogenous(self):
        for rule in ("e50_z90", "e90_raw", "e98_raw", "e995_raw"):
            self.assertEqual(self.classify(rule)[0]["class"], "exogenous", rule)

    def test_everything_stat02_calls_responsive_or_price_path_keeps_its_class(self):
        new, old = self.classify("l0_d60_raw")
        self.assertEqual((old["class"], new["class"]), ("responsive", "responsive"))
        ds, _ = R3.world("stress", "garch", 22, 0.0, 1200)
        n = _spec("trend_z200", 28)
        self.assertEqual(S3.classify(n, G.compute(n, ds), S2.sources(n, ds))["class"], "price_path")

    def test_the_scan_uses_inputs_only(self):
        """Changing the last returns, which no decision of the sample could use, changes nothing
        the scan reads before them."""
        r = np.diff(np.log(self.ds.columns["close"]), prepend=np.nan)
        B, _, labels = S3.response_basis(r)[:3]
        r2 = r.copy()
        r2[-1] += 0.5
        B2 = S3.response_basis(r2)[0]
        self.assertTrue(np.array_equal(B[:-1], B2[:-1]))
        self.assertEqual(len(labels), 3 * (S3.RESPONSE_LAGS + len(S3.RESPONSE_WINDOWS)))


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class BatchStatisticTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds, _ = R3.world("stress", "garch", 31, 0.0, 2500)

    def trial(self, rule, horizon=28, ds=None):
        n = _spec(rule, horizon)
        return n, I.Trial(n, G.compute(n, self.ds if ds is None else ds))

    def test_causal_variance_never_uses_the_bar_itself_or_a_later_one(self):
        r = G.compute(_spec("x90_z90", 28), self.ds)["r"]
        v = S3.causal_variance(r)
        r2 = r.copy()
        r2[1500:] *= 3.0
        v2 = S3.causal_variance(r2)
        self.assertTrue(np.array_equal(v[:1501], v2[:1501]))
        self.assertFalse(np.allclose(v[1501:1600], v2[1501:1600]))
        self.assertTrue((v > 0).all())

    def test_rescaled_weights_are_known_before_the_bar(self):
        n, tr = self.trial("fb98_raw")
        b = S3.scaled_weights(tr, **S3.WEIGHTS)
        cols = dict(self.ds.columns)
        cols["close"] = cols["close"].copy()
        cols["close"][2000:] *= np.exp(np.cumsum(0.01 * np.sin(np.arange(500))))
        tr2 = I.Trial(n, G.compute(n, Dataset("x", self.ds.t, cols, self.ds.meta)))
        b2 = S3.scaled_weights(tr2, **S3.WEIGHTS)
        cut = 2000 - tr.lo            # weights of bars up to the first changed return are unchanged
        self.assertTrue(np.allclose(b[:cut + 1], b2[:cut + 1]))
        self.assertFalse(np.allclose(b[cut + 2:cut + 60], b2[cut + 2:cut + 60]))

    def test_batch_test_is_the_scaled_test_of_the_declared_weights_and_is_deterministic(self):
        _, tr = self.trial("x90_z90")
        a, b = S3.batch_test(tr), S3.scaled_test(tr, mode="norm", vol=True, lam_w=0.90, centre=True)
        self.assertEqual(a, b)
        self.assertTrue(a["eligible"])
        self.assertAlmostEqual(a["p_upper"] + a["p_lower"], 1.0, places=12)
        self.assertEqual(S3.WEIGHTS, {"mode": "norm", "vol": True, "lam": 0.94, "lam_w": 0.90, "centre": True})

    def test_the_sum_does_not_depend_on_the_mean_return(self):
        """Forward demeaning: adding a constant to every return leaves the statistic unchanged."""
        n, tr = self.trial("x98_raw")
        b = S3.scaled_weights(tr, mode="norm", vol=False, centre=True)
        r, ok, _ = tr.returns()
        a = I.zero_sum(b, ok)
        self.assertAlmostEqual(float(a.sum()), 0.0, places=8)
        self.assertAlmostEqual(float(a @ r), float(b @ tr.forward_returns()), places=10)

    def test_a_slow_rule_is_not_eligible_and_says_why(self):
        ds = SZ._head(self.ds, 700)
        n = _spec("x999_raw", 90)
        res = S3.batch_test(I.Trial(n, G.compute(n, ds)))
        self.assertFalse(res["eligible"])
        self.assertTrue(res["reasons"][0].startswith("effective sample"))

    def test_scaled_trial_gives_the_family_code_the_weights_of_the_candidate(self):
        n, tr = self.trial("fb98_raw")
        st = S3.ScaledTrial(n, tr.series)
        self.assertTrue(np.array_equal(st.weights(), S3.scaled_weights(tr, **S3.WEIGHTS)))
        self.assertTrue(np.array_equal(I.causal_bars(st), S3.scaled_weights(tr, **S3.WEIGHTS) * tr.forward_returns()))
        self.assertEqual(st.tau(), tr.tau())
        self.assertTrue(np.array_equal(st.weights("full"), tr.weights("full")))


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class RecursiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ds, _ = R3.world("stress", "garch", 41, 0.0, 1200)
        cls.ds = ds
        cls.specs = [_spec("trend_z200", 28), _spec("dip_ret30", 28), _spec("mom_ret90", 7)]

    def test_every_scheme_keeps_the_first_price_and_the_mean_return(self):
        price = self.ds.columns["close"]
        r = S3.price_returns(price)
        for scheme in S3.SCHEMES:
            steps = S3.random_steps(r, 5, S3.rng("randomise", 1), scheme)
            paths = S3.paths_from(price, steps)
            self.assertEqual(paths.shape, (5, len(price)))
            self.assertTrue(np.allclose(paths[:, 0], price[0]))
            self.assertTrue(np.isfinite(paths).all() and (paths > 0).all(), scheme)
        flips = S3.random_steps(r, 4, S3.rng("randomise", 2), "flip")
        self.assertTrue(np.allclose(np.abs(flips - r.mean()), np.abs(r - r.mean())))
        perm = S3.random_steps(r, 4, S3.rng("randomise", 2), "perm")
        sd = np.sqrt(S3.warm_variance(r - r.mean()))
        self.assertTrue(np.allclose(np.sort((perm - r.mean()) / sd, axis=1), np.sort((r - r.mean()) / sd)))

    def test_the_test_is_deterministic_in_spec_data_and_seed(self):
        a = S3.recursive_test(self.specs, self.ds, 5, 19, "flip", S3.PATH_STAT)
        b = S3.recursive_test(self.specs, self.ds, 5, 19, "flip", S3.PATH_STAT)
        c = S3.recursive_test(self.specs, self.ds, 6, 19, "flip", S3.PATH_STAT)
        self.assertEqual(a, b)
        self.assertNotEqual([x["t"] for x in a], [x["t"] for x in c])

    def test_paths_without_a_test_are_replaced_not_counted(self):
        """The reference law of a rule that has no test on some paths still holds `reps` paths,
        all of them paths on which the rule has a test."""
        res = S3.recursive_test(self.specs, self.ds, 7, 19, "flip", S3.PATH_STAT)
        for r in res:
            if r["eligible"]:
                self.assertEqual(r["paths"], 19)
                self.assertGreaterEqual(r["drawn"], 19)
                self.assertIn(round(r["p_upper"] * 20), range(1, 21))
            else:
                self.assertTrue(r["reasons"])
        calls = []

        def stat(tr):                 # a statistic with no test on about half of the paths
            calls.append(1)
            return float(len(calls)) if len(calls) % 2 else np.nan
        calls.clear()
        res = S3.recursive_test(self.specs[:1], self.ds, 8, 10, "flip", stat)
        self.assertTrue(res[0]["eligible"])
        self.assertEqual((res[0]["paths"], res[0]["drawn"]), (10, 20))

    def test_a_rule_without_a_test_on_enough_paths_is_not_eligible(self):
        seen = []

        def stat(tr):
            seen.append(1)
            return 1.0 if len(seen) == 1 else np.nan      # a test on the observed path only
        res = S3.recursive_test(self.specs[:1], self.ds, 9, 10, "flip", stat, rounds=2)
        self.assertFalse(res[0]["eligible"])
        self.assertTrue(res[0]["reasons"][0].startswith("reference"))
        self.assertEqual(res[0]["drawn"], 20)

    def test_a_missing_price_bar_fails_a_price_path_rule_loudly(self):
        res = S3.recursive_test(self.specs, _with_gap(self.ds, 600), 5, 19, "flip", S3.PATH_STAT)
        for r in res:
            self.assertFalse(r["eligible"])
            self.assertIn("a bar without a price", r["reasons"][0])

    def test_reference_p_counts_ties_against_the_observed_value(self):
        z, up, lo = S3.reference_p(1.0, np.array([0.0, 1.0, 2.0, 3.0]))
        self.assertEqual((up, lo), (4 / 5, 3 / 5))
        self.assertLess(z, 0)


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class FamilyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds, _ = R3.world("stress", "garch", 51, 0.0, 2500)
        cls.specs = R2._family_specs("pricemix")
        cache = {}
        cls.series = [G.compute(n, cls.ds, cache=cache) for n in cls.specs]

    def test_price_path_members_form_a_tier_of_their_own(self):
        res = S3.family_test(self.specs, self.series, self.ds, 199, 3, paths=39)
        classes = np.array(res["classes"])
        self.assertTrue((res["length"][(classes == "price_path") & res["admitted"]] == -1).all())
        self.assertTrue((res["length"][(classes != "price_path") & res["admitted"]] > 0).all())
        self.assertEqual(res["members"], int(res["admitted"].sum()))
        self.assertTrue(((res["p_adj"] > 0) & (res["p_adj"] <= 1)).all())
        self.assertTrue((res["p_adj"][~res["admitted"]] == 1).all())
        for k in np.flatnonzero(~res["admitted"]):
            self.assertTrue(res["reasons"][k])

    def test_the_level_is_shared_between_tiers_by_their_size(self):
        full = S3.family_test(self.specs, self.series, self.ds, 199, 3, paths=39)
        alone = S3.family_test(self.specs, self.series, self.ds, 199, 3, paths=39, exclude=("price_path",))
        batch = alone["admitted"]
        self.assertTrue((full["admitted"][batch]).all())
        ratio = full["members"] / alone["members"]
        self.assertGreater(ratio, 1.0)
        open_ = batch & (alone["p_adj"] * ratio < 1)
        self.assertTrue(open_.any())
        self.assertTrue(np.allclose(full["p_adj"][open_], alone["p_adj"][open_] * ratio))

    def test_family_is_deterministic_and_excluded_classes_take_no_part(self):
        a = S3.family_test(self.specs, self.series, self.ds, 199, 4, paths=19)
        b = S3.family_test(self.specs, self.series, self.ds, 199, 4, paths=19)
        self.assertTrue(np.array_equal(a["p_adj"], b["p_adj"]))
        c = S3.family_test(self.specs, self.series, self.ds, 199, 4, paths=19, exclude=("responsive",))
        classes = np.array(c["classes"])
        self.assertFalse(c["admitted"][classes == "responsive"].any())

    def test_a_missing_price_bar_refuses_the_price_path_tier_and_nothing_else(self):
        ds = _with_gap(self.ds, 1300)
        cache = {}
        series = [G.compute(n, ds, cache=cache) for n in self.specs]
        res = S3.family_test(self.specs, series, ds, 199, 3, paths=19)
        classes = np.array(res["classes"])
        self.assertFalse(res["admitted"][classes == "price_path"].any())
        self.assertTrue(res["admitted"][classes == "exogenous"].any())
        self.assertIn("a bar without a price", res["reasons"][int(np.flatnonzero(classes == "price_path")[0])])


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class AdapterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ds, _ = R3.world("stress", "garch", 61, 0.0, 2500)

    def single(self, rule, horizon=28, ds=None, **kw):
        ds = self.ds if ds is None else ds
        n = _spec(rule, horizon)
        return A.single_test(n, ds, G.compute(n, ds), **kw)

    def test_single_test_has_the_fields_of_the_interface_and_no_admission(self):
        for rule, method in (("x90_z90", "scaled_batch"), ("fb98_raw", "scaled_batch"),
                             ("trend_z200", "recursive_" + S3.SCHEME)):
            res = self.single(rule, reps=19)
            for key in ("class", "method", "t", "p_two", "p_upper", "p_lower", "eligible", "coords", "reasons"):
                self.assertIn(key, res)
            self.assertEqual(set(res["coords"]), {"horizon", "bars", "tau"})
            self.assertEqual(res["method"], method)
            self.assertIn(res["class"], S2.CLASSES)
            self.assertNotIn("admitted", res)
            self.assertNotIn("validated", res)

    def test_the_matrix_argument_is_not_read(self):
        a, b = self.single("fb98_raw"), self.single("fb98_raw", matrix={"anything": "validated"})
        self.assertEqual(a, b)

    def test_single_test_is_deterministic(self):
        self.assertEqual(self.single("dip_rank365", reps=19), self.single("dip_rank365", reps=19))

    def test_one_missing_price_bar_changes_a_batch_trial_only_locally(self):
        whole = self.single("x90_z90")
        gap = self.single("x90_z90", ds=_with_gap(self.ds, 1200))
        self.assertTrue(gap["eligible"])
        self.assertGreater(gap["gap_rows"], 0)
        self.assertLess(gap["gap_rows"], 3 * 28)
        self.assertTrue(np.isfinite(gap["t"]))
        self.assertLess(abs(gap["t"] - whole["t"]), 0.5)
        self.assertEqual(gap["coords"]["horizon"], 28)

    def test_one_missing_price_bar_fails_a_price_path_trial_loudly(self):
        res = self.single("trend_z200", ds=_with_gap(self.ds, 1200), reps=19)
        self.assertFalse(res["eligible"])
        self.assertEqual((res["t"], res["p_two"]), (0.0, 1.0))
        self.assertIn("a bar without a price", res["reasons"][0])

    def test_a_trial_that_is_not_per_bar_is_not_eligible(self):
        n = next(n for n in SZ.stress_specs() if n["extensions"]["rule"] == "x90_z90_minret"
                 and n["target"]["horizon"] == 7)
        res = A.single_test(n, self.ds, G.compute(n, self.ds))
        self.assertFalse(res["eligible"])
        self.assertTrue(res["reasons"][0].startswith("path"))

    def test_family_evaluation_reports_eligibility_per_member(self):
        specs = R2._family_specs("pricemix")
        cache = {}
        series = [G.compute(n, self.ds, cache=cache) for n in specs]
        rows, summary = A.family_evaluation(specs, series, self.ds, 199, 5)
        self.assertEqual(len(rows), len(specs))
        self.assertEqual(summary["members"], sum(r["eligible"] for r in rows))
        self.assertNotIn("admitted", rows[0])
        self.assertEqual(summary["p_global"], min(r["p_sign_flip"] for r in rows))
        one, _ = A.family_evaluation(specs, series, self.ds, 199, 5, sides=[1.0] * len(specs), two_sided=())
        self.assertEqual(len(one), len(rows))

    def test_method_id_changes_with_a_constant(self):
        self.assertTrue(A.METHOD_ID.startswith("stat03/"))
        self.assertEqual(A.CONSTANTS["weights"], S3.WEIGHTS)
        self.assertEqual(A.CONSTANTS["scheme"], S3.SCHEME)


@unittest.skipUnless(HAVE_LAB, "lab dependencies are not installed")
class RunnerTest(unittest.TestCase):
    def test_every_simulation_is_seen_once_and_is_eligible_or_dropped(self):
        records = R3.measure_single("stress", "garch", 71, 6, ("stress", ("x90_z90", "fb98_raw", "x999_raw"), (28, 90)),
                                    (700, 2500), ("b1", "s2", "s3"), n_total=2500)
        cells = {}
        for r in records:
            self.assertEqual(r["seen"], r["eligible"] + sum(r["dropped"].values()))
            self.assertGreaterEqual(r["eligible"], max(r["upper"], r["lower"], r["two_sided"]))
            key = (r["rule"], r["horizon"], r["bars"], r["method"])
            cells[key] = cells.get(key, 0) + r["seen"]
        self.assertTrue(cells)
        self.assertEqual(set(cells.values()), {6})        # classes split a cell; together they hold every simulation

    def test_compare_cells_counts_shared_numbers_only(self):
        want = {"c": {"class": "x", "methods": {"b1": [1, 2, 3], "old": [9]}}}
        got = {"c": {"class": "x", "extra": 1, "methods": {"b1": [1, 2, 4], "new": [0]}}}
        cmp = R3.compare_cells(want, got)
        self.assertEqual((cmp["compared"], cmp["equal"]), (4, 3))
        self.assertEqual(cmp["only_run"], ["extra", "methods.new"])
        self.assertEqual(cmp["only_file"], ["methods.old"])
        self.assertEqual(list(cmp["different"]), ["methods.b1." + R2.FIELDS[2]])


if __name__ == "__main__":
    unittest.main()
