"""VAL-01B tests: the decision rule, the adapters and the resumable runner. Synthetic data only.

    python -m unittest validation.val01b.test_val01b

Seeds 0-99 999 of namespace 126 (test block of seeds.json). Tests named `test_finding_*` pin a
behaviour of a candidate that the review reports; they describe BASE and repair nothing.
"""
import inspect
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from validation.val01b import HERE, NAMESPACE
from validation.val01b import adapters as A
from validation.val01b import attack_worlds as AW
from validation.val01b import attacks as AT
from validation.val01b import decide as D
from validation.val01b import xcheck as X

import harness as H1  # noqa: E402  (validation/val01)
import worlds as W1  # noqa: E402
from lab import engine as G  # noqa: E402
from lab import evaluate as E  # noqa: E402
from lab import markets as M  # noqa: E402
from lab import stat02 as S  # noqa: E402
from lab import stat02_engine as S2  # noqa: E402

REG = X.registry()
SIDES = lambda specs: [X.SIDE[n["hypothesis"]["expected_sign"]] for n in specs]      # noqa: E731


def world(cid, seed):
    return X.make_world(REG[cid], seed)[0]


def mds(seed, rows):
    """A plain VAL-01 world drawn in namespace 126 (never in VAL-01's own)."""
    with X.namespace(W1):
        return W1.make("mds", seed, rows)[0]


class DecisionRule(unittest.TestCase):
    def test_wilson_is_the_interval_of_the_lab(self):
        for k, n in ((0, 50), (7, 2000), (150, 2000), (2000, 2000)):
            for a, b in zip(D.wilson(k, n), E.wilson(k, n)):
                self.assertAlmostEqual(a, b, places=10)

    def test_exactly_one_status_from_counts(self):
        self.assertEqual(D.status("trends", "validated", 300, 2000, 0.05), "breaks_admitted")
        self.assertEqual(D.status("trends", "validated", 100, 2000, 0.05), "holds")
        self.assertEqual(D.status("trends", "validated", 160, 2000, 0.05), "inconclusive")      # straddles 7.5%
        self.assertEqual(D.status("trends", "validated", 300, 1999, 0.05), "inconclusive")      # too few
        self.assertEqual(D.status("trends", "validated", 0, 0, 0.05), "refused")
        self.assertEqual(D.status("trends", "eligibility", 300, 2000, 0.05), "refused")         # I1: no admission
        self.assertEqual(D.status("trends", "none", 300, 2000, 0.05), "breaks_admitted")        # B1: judged = admitted
        for cls in ("post_hoc_family", "plugins", "pipeline"):
            self.assertEqual(D.status(cls, "validated", 300, 2000, 0.05), "not_applicable")

    def test_holds_needs_the_upper_bound_at_or_below_the_limit(self):
        k = next(k for k in range(200) if D.wilson(k, 2000)[1] > 0.075)
        self.assertEqual(D.status("trends", "validated", k - 1, 2000, 0.05), "holds")
        self.assertEqual(D.status("trends", "validated", k, 2000, 0.05), "inconclusive")

    def test_bonferroni_is_stricter(self):
        k = next(k for k in range(2000) if D.wilson(k, 2000)[0] > 0.075)
        self.assertTrue(D.bonferroni(k, 2000, 0.05, 1)[1])
        self.assertFalse(D.bonferroni(k, 2000, 0.05, 50)[1])

    def test_check_recomputes_every_status(self):
        rec = {"id": "x", "system": "s", "class": "trends", "nominal": 0.05, "status": "holds",
               "admission": {"mode": "validated"},
               "tiers": {t: D.rate(300, 2000, 0.05) for t in D.TIERS}}
        self.assertEqual(len(D.check({"records": [rec]})), 1)
        rec["status"] = "breaks_admitted"
        self.assertEqual(D.check({"records": [rec]}), [])


class Registry(unittest.TestCase):
    def test_every_failure_record_and_class_is_covered(self):
        fails = X.failures()
        self.assertEqual(len(fails), 237)
        classes = {r["class"] for r in fails}
        self.assertEqual(len(classes), 12)
        covered = {(c["id"], t, s) for c in REG.values() if c["source"] == "val01" for t, s, _, _ in X.targets(c)}
        self.assertEqual(covered, {(r["id"].split("/")[0], r["target"], r["statistic"]) for r in fails})
        self.assertEqual({c["class"] for c in REG.values() if c["source"] == "val01"}, classes)
        for c in REG.values():                               # every record's target is something the cell runs
            if c["source"] != "val01":
                continue
            for r in c["records"]:
                kind = "single" if r["statistic"] in D.SINGLE else "family" if r["statistic"] in D.FAMILY else None
                if kind:
                    self.assertIn(r["target"], c[kind])
                elif c["class"] not in D.NOT_APPLICABLE:
                    self.assertIn(r["target"], {f"{k}:replicated" for k, _, _ in c["reserve"]})

    def test_bench_trap_and_control_cells(self):
        groups = [c["class"] for c in REG.values() if c["source"] == "bench01"]
        self.assertEqual(sorted(set(groups)), ["bench_boundary", "bench_control", "bench_trap"])
        self.assertEqual(len(groups), 10)

    def test_seed_blocks_are_declared_and_disjoint(self):
        decl = json.loads((HERE / "seeds.json").read_text(encoding="utf-8"))
        self.assertEqual(decl["namespace"], NAMESPACE)
        blocks = decl["blocks"]
        self.assertEqual(blocks["cross_check_report"]["first"], X.SEED0["report"])
        self.assertEqual(blocks["cross_check_report"]["seeds_per_cell"], X.CELL_BLOCK)
        spans = sorted((b["first"], b["last"]) for b in blocks.values())
        for (_, last), (first, _) in zip(spans, spans[1:]):
            self.assertLess(last, first)
        test_lo, test_hi = decl["ranges"]["test_and_development"]
        tune_lo, tune_hi = decl["ranges"]["tuning"]
        self.assertTrue(test_hi < tune_lo and tune_hi < decl["ranges"]["reporting"][0])
        for c in REG.values():
            self.assertLessEqual(c["sims"], X.CELL_BLOCK)
            first = X.seed0(c)
            self.assertGreaterEqual(first, blocks["cross_check_report"]["first"])
            self.assertLessEqual(first + c["sims"] - 1, blocks["cross_check_report"]["last"])
            self.assertLessEqual(X.seed0(c, "dev") + X.CELL_BLOCK - 1, test_hi)

    def test_worlds_are_drawn_in_namespace_126_and_the_generators_are_left_alone(self):
        """No seed of namespace 102 or 103 is drawn: the streams are checked against generators built
        here from [126, ...], and the constants of the two modules are as found afterwards."""
        a, b = world("B.len400.rho0.995", 3), world("B.len400.rho0.995", 3)
        np.testing.assert_array_equal(a.columns["close"], b.columns["close"])
        used, original = [], W1._rng

        def spy(kind, seed, component):
            used.append(W1.NAMESPACE)
            return original(kind, seed, component)
        W1._rng = spy
        try:
            world("B.len400.rho0.995", 4)
        finally:
            W1._rng = original
        self.assertEqual(set(used), {NAMESPACE})
        self.assertEqual((W1.NAMESPACE, M.NAMESPACE), (102, 103))
        t = world("bench:trap/A/price@700", 3)
        from lab.markets import traps
        mine = np.random.default_rng([NAMESPACE, M._STREAM["trap_price"], 3])
        r = traps.W1.DRIFT + traps.garch_noise(mine, 700)
        np.testing.assert_allclose(t.columns["close"], 100.0 * np.exp(np.cumsum(r)))


class B1PositiveControl(unittest.TestCase):
    """The generic path of the harness gives VAL-01's own numbers when both judge with the B1 reference."""

    def test_single_family_and_reserve_equal_val01_lab_on_the_reference(self):
        b1 = A.load("b1")
        c = REG["T.break0.002.trend3"]
        for seed in (11, 12):
            ds = world(c["id"], seed)
            sim = A.Sim(ds)
            for n in c["single"].values():
                mine = b1.single(sim, n)
                with X.b1_shim():
                    ref = H1.Lab.single(n, ds)
                self.assertAlmostEqual(mine["t"], ref[0], places=10)
                self.assertEqual(mine["q"], ref[1])
                self.assertEqual(mine["p_two"] <= 0.05, ref[2] == "unadjusted_signal")
            specs = c["family"]["level48"]
            mine = b1.family(sim, specs, SIDES(specs), A.FLIPS, 0)
            with X.b1_shim():
                ref = H1.Lab.family(specs, ds, 0)
            self.assertAlmostEqual(float(mine["p"][mine["eligible"]].min()), ref["p_global"], places=12)
            promoted = bool(((mine["p"] <= A.ALPHA) & ~mine["blocked"] & mine["eligible"]).any())
            self.assertEqual(promoted, ref["promoted"])
        c = REG["P.reserve"]
        ds = world(c["id"], 13)
        sim = A.Sim(ds)
        for key, n, direction in c["reserve"]:
            mine = X.reserve(b1, sim, n, c["explore_end"], direction, True)
            with X.b1_shim():
                ref = H1.Lab.reserve(n, ds, c["explore_end"], direction)[0]
            self.assertEqual(bool(mine and mine["hit"]), ref == "replicated", key)
        self.assertIs(H1.G, G)                                # the shim is gone


class I1AtBase(unittest.TestCase):
    def test_adapter_reports_the_engine_and_never_admits(self):
        i1 = A.load("i1")
        c = REG["B.len400.rho0.995"]
        ds = world(c["id"], 21)
        sim = A.Sim(ds)
        n = c["single"]["f3_raw_h28"]
        st = G.trial_statistics(n, ds, G.compute(n, ds), A.POLICY)
        mine = i1.single(sim, n)
        self.assertAlmostEqual(mine["t"], st["t"], places=12)
        self.assertEqual(mine["eligible"], st["admitted"])
        self.assertEqual(mine["validated"], (False, False))
        specs = c["family"]["level48"]
        fam = i1.family(sim, specs, SIDES(specs), A.FLIPS, 0)
        ref = H1.Lab.family(specs, ds, 0)                     # VAL-01's Lab on lab.engine at BASE
        self.assertAlmostEqual(float(fam["p"].min()), ref["p_global"], places=12)
        self.assertFalse(fam["validated"].any())
        self.assertTrue((fam["blocked"] | fam["eligible"]).all())


class Stat02Adapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s2 = A.load("stat02")
        cls.tmp = Path(tempfile.mkdtemp(prefix="val01b-"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_fast_refusal_equals_the_full_single_test(self):
        c = REG["A.gauss.rows700"]
        sim = A.Sim(world(c["id"], 31))
        for key in ("dip_ret30_h28", "mom_ret90_h28"):
            n = c["single"][key]
            fast, full = self.s2.single(sim, n, full=False), self.s2.single(sim, n, full=True)
            self.assertFalse(fast["computed"])
            self.assertTrue(full["computed"])
            for field in ("cls", "validated", "cell"):
                self.assertEqual(fast[field], full[field], (key, field))
            self.assertTrue(fast["eligible"] or not full["eligible"])
            self.assertFalse(full["disagree"])

    def test_dotted_module_loader_gives_the_same_answers(self):
        generic = A.load("lab.stat02_engine", matrix=S.MATRIX_FILE)
        self.assertEqual(generic.describe()["icd_h"], {"classify": False, "single_test": True,
                                                       "family_evaluation": True})
        self.assertFalse(generic.describe()["method_id_declared_by_module"])
        sim = A.Sim(mds(41, 700))
        n = H1.rule("f0_raw", 7)
        a, b = generic.single(sim, n), self.s2.single(sim, n)
        for field in ("t", "p_two", "p_upper", "p_lower", "cls", "eligible", "validated", "cell"):
            self.assertEqual(a[field], b[field], field)
        specs = H1.raw_family("forward_log_return", 1, (7,))
        fa, fb = generic.family(sim, specs, SIDES(specs)), self.s2.family(sim, specs, SIDES(specs))
        for field in ("p", "eligible", "validated"):
            np.testing.assert_array_equal(fa[field], fb[field])

    def test_icd_h_module_with_raw_coordinates_and_no_admission_of_its_own(self):
        """A later candidate (COMMON.md, ICD-H) returns `eligible` and `coords` and never reads a matrix:
        the harness applies the lookup, and reaches the flags lab.stat02_engine sets for itself."""
        mod = A.load("validation.val01b.icdh_example", matrix=S.MATRIX_FILE)
        d = mod.describe()
        self.assertTrue(d["method_id_declared_by_module"] and all(d["icd_h"].values()))
        self.assertEqual(d["matrix"]["validated"], {"one_sided": 8, "two_sided": 8})
        seen = set()
        for seed in range(50, 58):
            sim = A.Sim(mds(seed, 700 + 150 * (seed % 5)))
            for name, h in (("f0_raw", 7), ("f5_raw", 28), ("f3_raw", 28)):
                a, b = mod.single(sim, H1.rule(name, h)), self.s2.single(sim, H1.rule(name, h))
                for field in ("t", "p_two", "cls", "eligible", "validated", "cell"):
                    self.assertEqual(a[field], b[field], (seed, name, field))
                seen.add(a["validated"])
        self.assertEqual(seen, {(True, True), (False, False)})
        self.assertEqual(A.load("validation.val01b.icdh_example").single(sim, H1.rule("f0_raw", 7))["validated"],
                         (False, False))                       # no matrix given: nothing is validated
        specs = H1.raw_family("forward_log_return", 1, (7,))
        fa, fb = mod.family(sim, specs, SIDES(specs)), self.s2.family(sim, specs, SIDES(specs))
        for field in ("p", "eligible", "validated"):
            np.testing.assert_array_equal(fa[field], fb[field])

    def test_harness_lookup_agrees_with_the_candidate_own_admission(self):
        seen = set()
        for seed in range(50, 62):
            ds = mds(seed, 700 + 150 * (seed % 5))
            sim = A.Sim(ds)
            for name, h in (("f0_raw", 7), ("f5_raw", 28), ("f1_raw", 28), ("f3_raw", 28)):
                r = self.s2.single(sim, H1.rule(name, h))
                self.assertFalse(r["disagree"])
                seen.add(r["validated"])
        self.assertIn((True, True), seen)
        self.assertIn((False, False), seen)

    def test_refusals_of_the_per_decision_path_and_of_fitted_signals(self):
        c = REG["M.volrule"]
        sim = A.Sim(world(c["id"], 71))
        r = self.s2.single(sim, c["single"]["vol_h28_min"], full=False)
        self.assertEqual((r["eligible"], r["validated"]), (False, (False, False)))
        self.assertIn("forward_min_return", r["reason"])
        c = REG["W.mds"]
        sim = A.Sim(world(c["id"], 72))
        r = self.s2.single(sim, next(iter(c["single"].values())))
        self.assertIn("linear_wf", r["reason"])
        plugin = REG["Y.plugin.gauss"]["val01"]["plugins"]["select_1_of_6"]
        sim = A.Sim(world("Y.plugin.gauss", 73))
        r = self.s2.single(sim, plugin)
        self.assertEqual(r["validated"], (False, False))
        self.assertIn("plugin", r["reason"])

    # -- the admission lookup (Part B, class 8) ---------------------------------------------------------
    def _trial(self):
        """An exogenous trial that the declared matrix admits (cell exogenous|h7|bars500|tau16)."""
        ds = mds(41, 700)
        n = H1.rule("f0_raw", 7)
        return n, ds, G.compute(n, ds)

    def test_absent_truncated_and_empty_matrix_admit_nothing(self):
        n, ds, series = self._trial()
        self.assertTrue(S2.single_test(n, ds, series)["admitted"]["one_sided"])
        declared = S.MATRIX_FILE.read_text(encoding="utf-8")
        cut = self.tmp / "truncated.json"
        cut.write_text(declared[:len(declared) // 2], encoding="utf-8")
        empty = self.tmp / "empty.json"
        empty.write_text("{}", encoding="utf-8")
        for path in (self.tmp / "absent.json", cut, empty):
            self.assertEqual(S.load_matrix(path), {})
            out = S2.single_test(n, ds, series, S.load_matrix(path))
            self.assertTrue(out["eligible"])
            self.assertEqual(out["admitted"], {"one_sided": False, "two_sided": False})
            sys = A.load("stat02", matrix=path)
            self.assertEqual(sys.cells, {})
            self.assertEqual(sys.single(A.Sim(ds), n)["validated"], (False, False))

    def test_finding_matrix_is_trusted_without_identity_or_method_check(self):
        """An altered file, or a file that says it belongs to another method and code, is used as is."""
        doc = json.loads(S.MATRIX_FILE.read_text(encoding="utf-8"))
        ds = mds(42, 2500)
        n = H1.rule("f3_raw", 28)                              # slow rule: its cell is not validated
        series = G.compute(n, ds)
        before = S2.single_test(n, ds, series)
        self.assertEqual(before["admitted"], {"one_sided": False, "two_sided": False})
        self.assertTrue(before["eligible"])
        doc["cells"].setdefault(before["cell"], {}).update(one_sided="validated", two_sided="validated")
        doc["format"], doc["source"] = "some-other-method/9", {"code_sha256": "0" * 64}
        for cell in doc["cells"].values():
            cell["method"] = "another_method"
        other = self.tmp / "other.json"
        other.write_text(json.dumps(doc), encoding="utf-8")
        after = S2.single_test(n, ds, series, S.load_matrix(other))
        self.assertEqual(after["admitted"], {"one_sided": True, "two_sided": True})

    def test_finding_matrix_cache_is_not_refreshed_and_none_means_the_default_file(self):
        path = self.tmp / "cached.json"
        path.write_text(json.dumps({"cells": {"a": {"one_sided": "validated"}}}), encoding="utf-8")
        self.assertEqual(set(S.load_matrix(path)), {"a"})
        path.write_text(json.dumps({"cells": {}}), encoding="utf-8")
        self.assertEqual(set(S.load_matrix(path)), {"a"})       # the withdrawn cell is still served
        n, ds, series = self._trial()
        self.assertEqual(S2.single_test(n, ds, series, None)["admitted"], S2.single_test(n, ds, series)["admitted"])

    def test_finding_family_and_tournament_paths_use_eligibility_without_the_matrix(self):
        """family_evaluation, lab.stat02.procedure and lab.stat02.single take no matrix; their
        `admitted` and `promoted` are runtime eligibility."""
        self.assertNotIn("matrix", inspect.signature(S2.family_evaluation).parameters)
        self.assertNotIn("matrix", inspect.signature(S.family_test).parameters)
        for fn in (S.procedure, S.single):
            self.assertNotIn("matrix", inspect.getsource(fn))
        c = REG["bench:control/B/grid@rows2500_regime700_drift0.003_rho0.995"]
        specs = c["family"]["grid"]
        found = False
        for seed in range(80, 84):
            fam = self.s2.family(A.Sim(world(c["id"], seed)), specs, SIDES(specs))
            found = found or bool((fam["eligible"] & ~fam["validated"]).any())
        self.assertTrue(found)                                 # runtime-admitted members outside validated cells


class AttackWorlds(unittest.TestCase):
    def test_deterministic_labelled_and_strict_about_parameters(self):
        a, ta = AW.make("regime", 5, 900, a_slow=1.0, weekend=6.0)
        b, _ = AW.make("regime", 5, 900, a_slow=1.0, weekend=6.0)
        for k in a.columns:
            np.testing.assert_array_equal(a.columns[k], b.columns[k])
        self.assertEqual((ta["null"], AW.make("n1", 5, 400)[1]["null"], AW.make("planted", 5, 400)[1]["null"]),
                         ("N2", "N1", None))
        self.assertEqual(ta["class"]["x0"], "exogenous")
        self.assertNotIn("late", ta["null_columns"])            # a function of the returns is not null under N2
        self.assertIn("late", AW.make("n1", 5, 400)[1]["null_columns"])
        with self.assertRaises(ValueError):
            AW.make("n1", 5, 400, no_such_parameter=1)

    def test_exogenous_columns_do_not_depend_on_the_return_law(self):
        a = AW.make("n1", 7, 600, innov="gauss", vol="const")[0]
        b = AW.make("n1", 7, 600, innov="jump", gjr=0.1, garch_a=0.03)[0]
        np.testing.assert_array_equal(a.columns["x3"], b.columns["x3"])
        self.assertFalse(np.array_equal(a.columns["close"], b.columns["close"]))

    def test_schedule_and_missing_bars(self):
        ds = AW.make("n1", 9, 700, weekend=8.0, period=30, on_days=1, price_gaps=7, late_start=0.5)[0]
        x = ds.columns["x1"]
        self.assertTrue(np.isnan(x[:350]).all())
        on = np.flatnonzero(x[350:] > -4.0) + 350
        self.assertTrue((on % 30 == 0).all())
        self.assertEqual(int(np.isnan(ds.columns["close"]).sum()), 7)

    def test_finding_a_response_six_bars_late_is_classified_exogenous(self):
        """The classifier inspects lags 0 to 5 of the changes of an input; lag 6 is not seen."""
        seen = {}
        for lag in (1, 6):
            ds = AW.make("n1", 11, 2500, late_lag=lag, late_rho=0.0, late_mix=0.9)[0]
            n = AT.rule("late", 7)
            series = G.compute(n, ds)
            r = np.diff(np.log(ds.columns["close"]))
            change = np.diff(ds.columns["late"])
            self.assertGreater(abs(np.corrcoef(change[lag:], r[:len(r) - lag])[0, 1]), 0.5)
            seen[lag] = S.classify(n, series, S.sources(n, ds))["class"]
        self.assertEqual(seen, {1: "responsive", 6: "exogenous"})

    def test_finding_a_release_schedule_hides_a_slow_state_from_the_memory_estimate(self):
        """Weights of a rule that is on for h bars after a release never overlap themselves h bars later,
        so the autocorrelation sum of lab.inference.memory stops at h whatever the slow state does."""
        s2 = A.load("stat02")
        tau = {}
        for name, params in (("plain", {"rho_fast": 0.0, "a_slow": 2.5}), ("release", AT.sched(7))):
            got = []
            for seed in range(20, 26):
                r = s2.single(A.Sim(AW.make("regime", seed, 2500, **params)[0]), AT.rule("x0", 3))
                got.append((r["tau"], r["validated"][0]))
            tau[name] = got
        self.assertTrue(all(t < 4.0 and ok for t, ok in tau["release"]))        # admitted: h7 | bars2000 | tau16
        self.assertGreater(float(np.median([t for t, _ in tau["plain"]])), 64.0)
        self.assertFalse(any(ok for _, ok in tau["plain"]))


class Attacks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not any(c["stage"] == "tune" for c in AT.CELLS.values()):
            AT.tuning()
        if not any(c["stage"] == "report" for c in AT.CELLS.values()):
            AT.reporting()

    def test_reporting_cells_are_the_ones_of_the_protocol(self):
        report = [c for c in AT.CELLS.values() if c["stage"] == "report"]
        self.assertEqual(len(report), 82)
        self.assertEqual(sum(c["sims"] for c in report), 234_200)
        by = {}
        for c in report:
            by[c["attack_class"]] = by.get(c["attack_class"], 0) + 1
        self.assertEqual(by, {1: 9, 2: 3, 3: 6, 4: 31, 5: 13, 6: 4, 7: 10, 9: 6})
        for c in report:                                      # a null cell reads null columns only
            if c["attack_class"] == 9:
                self.assertEqual((c["block"], c["null"]), ("power", None))
                continue
            self.assertIn(c["null"], ("N1", "N2"))
            null = set(AW.make(c["kind"], 0, 400, **{k: v for k, v in c["params"].items()
                                                     if k != "price_gaps"})[1]["null_columns"])
            specs = list(c["single"].values()) + [n for f in c["family"].values() for n in f] + c.get("pool", [])
            for n in specs:
                for f in n["features"]:
                    self.assertTrue(f["source"] in null or (f["source"] == "close" and c["null"] == "N1"),
                                    (c["id"], f["source"]))
        self.assertEqual(AT.CELLS["r.c6.posthoc"]["class"], "post_hoc_family")

    def test_cells_stay_inside_their_declared_seed_blocks(self):
        decl = json.loads((HERE / "seeds.json").read_text(encoding="utf-8"))["blocks"]
        names = {"tune": "attacks_tune", "report": "attacks_report", "power": "power_report"}
        seen = {}
        for c in AT.CELLS.values():
            block = decl[names[c["block"]]]
            first = c["seed0"]["report" if c["stage"] == "report" else "tune"]
            self.assertGreaterEqual(first, block["first"])
            self.assertLessEqual(first + c["sims"] - 1, block["last"])
            self.assertLessEqual(c["sims"], block["seeds_per_cell"])
            self.assertNotIn((c["block"], first), seen)
            seen[(c["block"], first)] = c["id"]
            self.assertGreaterEqual(c["seed0"]["dev"], decl["attacks_dev"]["first"])
            self.assertLessEqual(c["seed0"]["dev"] + AT.SEEDS["dev"][1] - 1, decl["attacks_dev"]["last"])
        self.assertEqual(set(range(1, 10)) - {8}, {c["attack_class"] for c in AT.CELLS.values()} - {8})

    def test_lookup_checks_report_what_the_lookup_does(self):
        checks = {c["check"]: c for c in AT.lookup_checks()}
        self.assertEqual(len(checks), 7)
        sites = checks["call sites: which of them consult the matrix"]
        self.assertEqual(sites["severity"], "major")
        self.assertEqual([k for k, v in sites["observed"]["consults_matrix"].items() if v],
                         ["lab.stat02_engine.single_test"])
        self.assertTrue(checks["altered matrix: one failed cell rewritten to validated"]["finding"])
        closed = checks["absent, truncated, empty or malformed matrix file"]["observed"]["admitted_with"]
        for name in ("absent.json", "truncated.json", "empty.json"):
            self.assertEqual(closed[name], {"one_sided": False, "two_sided": False})


class Runner(unittest.TestCase):
    CELLS = ["T.break0.002.trend3.gauss", "M.volrule"]

    def setUp(self):
        self.tag = "unittest-runner"
        shutil.rmtree(X.WORK / self.tag, ignore_errors=True)

    def tearDown(self):
        shutil.rmtree(X.WORK / self.tag, ignore_errors=True)

    def test_run_resumes_and_decides_by_the_committed_rule(self):
        wanted = [("b1", None, None), ("i1", None, None), ("stat02", None, None)]
        logs = []
        first = X.run(self.CELLS, wanted[:1], workers=1, stage="dev", sims=60, tag=self.tag, log=logs.append)
        full = X.run(self.CELLS, wanted, workers=1, stage="dev", sims=60, tag=self.tag, log=logs.append)
        again = X.run(self.CELLS, wanted, workers=1, stage="dev", sims=60, tag=self.tag, log=logs.append)
        self.assertTrue(logs[-1].startswith("0 chunks to run"))
        for cid in self.CELLS:
            self.assertEqual(first[cid]["systems"]["b1"], full[cid]["systems"]["b1"])     # B1 chunks were reused
            self.assertEqual(full[cid]["systems"], again[cid]["systems"])
        recs = X.records(full, wanted, "dev")
        self.assertEqual(len(recs), 3 * sum(len(X.targets(REG[c])) for c in self.CELLS))
        self.assertEqual(D.check({"records": recs}), [])
        self.assertEqual({r["status"] for r in recs if r["system"] == "i1"}, {"refused"})
        for r in recs:
            t = r["tiers"]
            self.assertLessEqual(t["admitted"]["n"], t["computed"]["n"])
            self.assertLessEqual(t["eligible"]["n"], t["computed"]["n"])
            self.assertEqual(r["seeds"], [X.seed0(REG[r["cell"]], "dev"), X.seed0(REG[r["cell"]], "dev") + 59])
            if r["system"] == "b1":
                self.assertEqual(t["admitted"], t["computed"])
                self.assertIn("reference", r)
        doc = X.measurements(full, "stat02", "m", "c", (0, 1))
        self.assertEqual(doc["schema"], "btc-lab/measurement/1")
        self.assertTrue(doc["single"])
        for rec in doc["single"]:
            self.assertEqual(rec["seen"], rec["eligible"] + sum(rec["dropped"].values()))


if __name__ == "__main__":
    unittest.main()
