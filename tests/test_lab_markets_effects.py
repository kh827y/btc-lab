"""BENCH-01 planted effects, oracle rule, decoys, truth labels and protected-suite governance.

Statistical assertions use the tuning seed block. Nothing here is evidence about any market.
"""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import engine as G
    from lab import markets as M
    from lab import tournament as T
    from lab.markets import decoys, effects, governance
    from lab.markets import families as F
    from lab.spec import ID


def cell(cid, suite="tune"):
    return next(c for c in T.SUITES[suite]() if c["id"] == cid)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class EffectLibraryTest(unittest.TestCase):
    def test_scaling_from_the_ideal_sharpe_ratio(self):
        p = M.make("market", 1, 100)[1]["params"]
        k = effects.kappa(1.0, 3.0, p)
        v = p["daily_vol"] ** 2 + p["drift"] ** 2
        self.assertAlmostEqual(k / np.sqrt(v + 2 * k * k), 1 / np.sqrt(365), places=12)
        self.assertAlmostEqual(effects.kappa(0.2, 1.0, p), 0.2 * np.sqrt(v / 365), places=12)
        with self.assertRaises(ValueError):
            effects.kappa(30.0, 6.0, p)

    def test_every_type_plants_a_unit_variance_driver_two_bars_ahead(self):
        for kind in effects.TYPES:
            var = []
            # Drivers gated by a slow state (a monthly series, a slow feature, the regime) have
            # few independent episodes per path: unit variance holds across paths, not within one.
            slow = kind in ("threshold", "conditional", "single_regime")
            for seed in M.seeds("tune", 300 if slow else 40):
                ds, truth = M.make("market", seed, 3200, effect=kind, sharpe=0.5)
                h, k = truth["hidden"], truth["beta"] * truth["params"]["daily_vol"]
                self.assertTrue(np.allclose(h["planted_mean"][2:], k * h["signal"][:-2], atol=1e-15))
                var.append((h["signal"] ** 2).mean())
            self.assertAlmostEqual(np.mean(var), 1.0, delta=0.12 if slow else 0.06, msg=kind)
            self.assertEqual(truth["effect"], kind)
            self.assertEqual(truth["sharpe"], 0.5)
            self.assertEqual(truth["sources"], effects.SOURCES[kind])
            self.assertFalse(set(truth["sources"]) & set(truth["null_columns"]))
        with self.assertRaises(ValueError):
            M.make("market", 1, 500, effect="no_such_effect", sharpe=0.5)

    def test_planting_leaves_noise_and_features_unchanged(self):
        null, _ = M.make("market", 4, 1000)
        planted, truth = M.make("market", 4, 1000, effect="linear", sharpe=1.0)
        self.assertTrue(np.array_equal(null.columns["flow"], planted.columns["flow"]))
        gap = np.diff(np.log(planted.columns["close"])) - np.diff(np.log(null.columns["close"]))
        self.assertTrue(np.allclose(gap, truth["hidden"]["planted_mean"][1:], atol=1e-12))

    def test_decay_profile_and_single_regime(self):
        _, truth = M.make("market", 2, 2000, effect="decaying", sharpe=1.0)
        s = truth["hidden"]["signal"]
        self.assertGreater((s[:500] ** 2).mean(), 2.5 * (s[-500:] ** 2).mean())
        _, truth = M.make("market", 2, 3000, effect="single_regime", sharpe=1.0)
        self.assertFalse(truth["hidden"]["signal"][truth["hidden"]["regime"] < 0].any())

    def test_oracle_rule_earns_the_specified_sharpe_through_the_engine(self):
        rows = effects.verify("tune", paths=300, effects=("linear", "interaction"), levels=(1.0,))
        for r in rows:
            self.assertAlmostEqual(r["realised_sharpe"], 1.0, delta=0.08)
            self.assertLess(r["ci95"][0], r["realised_sharpe"])
            self.assertEqual(r["bars"], 300 * 3198)
        big = effects.verify("tune", paths=40, effects=("linear",), levels=(3.0,))[0]
        self.assertAlmostEqual(big["realised_sharpe"], 3.0, delta=0.25)
        self.assertEqual(big["state"], "fail")          # 40 paths cannot resolve 0.04

    def test_oracle_earns_nothing_when_the_effect_is_one_bar_off(self):
        """If the planted mean did not sit on the bar the engine's label measures, the oracle
        would show it. A serially independent driver makes the check sharp."""
        good, late = [], []
        for seed in M.seeds("tune", 40):
            ds, truth = M.make("market", seed, 3200, effect="linear", sharpe=3.0, flow_rho=0.0)
            good.append(effects.oracle_pnl(ds, truth))
            shifted = dict(truth, hidden=dict(truth["hidden"], planted_mean=np.roll(
                truth["hidden"]["planted_mean"], 1)))
            late.append(effects.oracle_pnl(ds, shifted))
        sharpe = lambda x: np.sqrt(365) * np.concatenate(x).mean() / np.concatenate(x).std()
        self.assertGreater(sharpe(good), 2.5)
        self.assertLess(abs(sharpe(late)), 0.3)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class TruthLabelTest(unittest.TestCase):
    def test_window_sum_is_the_engine_label_of_a_noiseless_price(self):
        m = np.random.default_rng(0).standard_normal(300) * 0.01
        price = 100 * np.exp(np.cumsum(m))
        for lag, h in ((1, 1), (1, 7), (2, 28)):
            y = G.target(price, {"execution_lag": lag, "horizon": h, "kind": "forward_log_return"})
            w = T.window_sum(m, lag, h)
            self.assertTrue(np.array_equal(np.isfinite(y), np.isfinite(w)))
            self.assertTrue(np.allclose(y[np.isfinite(y)], w[np.isfinite(w)]))

    def test_capture_separates_related_from_unrelated_rules(self):
        specs = {s["title"]: s for s in F.family("market_grid")}
        related, unrelated, single = specs["flow z90>0 h7"], specs["slow z90>0 h7"], []
        got = {"related": [], "unrelated": []}
        for seed in M.seeds("tune", 30):
            ds, truth = M.make("market", seed, 3200, effect="linear", sharpe=1.0)
            ex, planted = M.head(ds, 2500), truth["hidden"]["planted_mean"][:2500]
            cov, cap = T.oracle(related, G.compute(related, ex), planted)
            self.assertGreater(cov, 0)
            got["related"].append(cap)
            got["unrelated"].append(T.oracle(unrelated, G.compute(unrelated, ex), planted)[1])
        self.assertTrue(0.45 < np.mean(got["related"]) < 0.75)
        self.assertLess(abs(np.mean(got["unrelated"])), 0.05)
        # On one path an unrelated rule often "captures" more than the false threshold by chance:
        # this is why truth is the average over oracle worlds and not the realised value.
        self.assertGreater(np.max(np.abs(got["unrelated"])), T.FALSE_CAPTURE)

    def test_label_rules(self):
        row = lambda k, direction, tag=None: (k, "E2", 0.01 * direction, 0.01, None, None, None, tag,
                                              direction)
        capture = {0: 0.40, 1: 0.07, 2: 0.01, 3: -0.30}
        self.assertEqual([T._label(row(k, 1), capture) for k in range(4)],
                         ["true", "weak", "false", "false"])
        self.assertEqual(T._label(row(3, -1), capture), "true")       # correct sign of a negative effect
        self.assertEqual(T._label(row(0, -1), capture), "false")      # right rule, wrong direction
        self.assertEqual(T._label(row(0, 1, "excluded"), capture), "excluded")
        self.assertEqual(T._label(row("unknown", 1), capture), "false")

    def test_positive_control_is_found_and_claims_are_scored_against_truth(self):
        scores = T.run_cell(dict(cell("effect/linear@3"), sims=40), "baseline", "tune")[0]
        own = scores["levels"]["own"]
        self.assertGreater(own["any_true"]["rate"], 0.8)
        self.assertGreaterEqual(scores["true_hypotheses"], 8)
        self.assertGreater(scores["best_capture"], 0.45)
        cal = scores["calibration"]["true"]
        self.assertGreater(cal["claims"], 40)
        self.assertTrue(0.8 < cal["claimed_over_true"]["ratio"] < 2.0)
        self.assertEqual(len(cal["claimed_over_true"]["ci95"]), 2)
        self.assertGreater(cal["ci95_covers_truth"]["n"], 0)
        self.assertGreater(scores["top_claim"]["true"]["rate"], 0.8)

    def test_i1_candidate_positive_control_still_requires_power(self):
        # Same pre-existing scientific threshold and tuning worlds, not a new
        # favourable seed or a substituted historical result.
        scores = T.run_cell(dict(cell("effect/linear@3"), sims=40), "i1_candidate", "tune")[0]
        # Diagnostic only: use the first three existing tuning worlds; no new
        # favourable seed selection and no change to thresholds or inference.
        from lab import inference as I
        from collections import Counter
        diagnostic = []
        c = dict(cell("effect/linear@3"), sims=40)
        for seed in T.cell_seeds(c, "tune")[:3]:
            ds, truth = T.build_world(c["world"], seed)
            ex = M.head(ds, c["explore"])
            specs = T._specs(c) or T.default_generator(ex)
            cache = {}
            series = [G.compute(n, ex, cache=cache) for n in specs]
            keep = T.live(series)
            ns, ss = [specs[i] for i in keep], [series[i] for i in keep]
            trials = [I.Trial(n, s) for n, s in zip(ns, ss)]
            _, info = I.family_blocks(ns, ss, trials=trials)
            src = set(truth["sources"])
            planted = [i for i, n in enumerate(ns) if T._sources(n) == src]
            reasons = Counter()
            for i in planted:
                res = I.run("causal_block", ns[i], ss[i])
                reasons.update(reason.split(":", 1)[0] for reason in res["reasons"])
            diagnostic.append({"seed": int(seed), "live": len(ns), "planted_source_rules": len(planted),
                               "family_admitted": int(info["admitted"].sum()),
                               "planted_family_admitted": int(info["admitted"][planted].sum()),
                               "planted_single_refusals": dict(reasons)})
        self.assertGreater(scores["levels"]["own"]["any_true"]["rate"], 0.8, json.dumps(diagnostic))

    def test_pipeline_with_its_own_search_scores_as_the_declared_family(self):
        declared = T.run_cell(dict(cell("effect/linear@1"), sims=12), "baseline", "tune")[0]
        own = T.run_cell(dict(cell("open/linear@1"), sims=12), "baseline", "tune")[0]
        self.assertEqual(declared["levels"], own["levels"])
        self.assertEqual(declared["calibration"], own["calibration"])
        rec = T.pipeline("baseline")(M.head(M.make("market", 1, 3200)[0], 2500), {"trials": 30}, 1)
        self.assertLessEqual(len(rec), 30)
        self.assertTrue(all("spec" in r and r["compute_id"] == T.compute_id(r["spec"]) for r in rec))

    def test_entangled_columns_are_excluded_in_a_regime_world(self):
        c = dict(cell("market/regime/grid_exogenous"), family="market_class", mode="family", sims=6)
        res = [T.one_world((c, "baseline", s)) for s in M.seeds("tune", 6)]
        tags = {F.family("market_class")[row[0]]["extensions"]["group"]: row[7]
                for r in res for row in r["rows"]}
        self.assertTrue(tags)
        for group, tag in tags.items():
            self.assertEqual(tag, "excluded" if group in ("lev", "val", "rvol", "trend", "dip")
                             else "false", group)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class DecoyTest(unittest.TestCase):
    def setUp(self):
        self.ds, self.truth = M.make("market", 21, 3200, effect="linear", sharpe=3.0)

    def test_surrogate_returns_keep_features_and_sizes(self):
        r = np.diff(np.log(self.ds.columns["close"]))
        sign = decoys.surrogate_returns(self.ds, 5, "sign")
        new = np.diff(np.log(sign.columns["close"]))
        self.assertTrue(np.allclose(np.abs(new - np.median(r)), np.abs(r - np.median(r)), atol=1e-12))
        self.assertTrue(0.4 < (np.sign(new - np.median(r)) != np.sign(r - np.median(r))).mean() < 0.6)
        shift = decoys.surrogate_returns(self.ds, 5, "shift")
        self.assertTrue(np.allclose(np.sort(np.diff(np.log(shift.columns["close"]))), np.sort(r)))
        for d in (sign, shift):
            self.assertTrue(ID.match(d.id))
            self.assertNotEqual(d.id, self.ds.id)
            self.assertEqual(d.meta["columns"], self.ds.meta["columns"])
            for name in self.ds.columns:
                if name != "close":
                    self.assertTrue(np.array_equal(d.columns[name], self.ds.columns[name],
                                                   equal_nan=True))
        self.assertEqual(sign.content_sha256, decoys.surrogate_returns(self.ds, 5, "sign").content_sha256)
        self.assertNotEqual(sign.content_sha256, decoys.surrogate_returns(self.ds, 6, "sign").content_sha256)

    def test_surrogate_features_keep_the_price_and_rotate_the_panel_together(self):
        d = decoys.surrogate_features(self.ds, 5)
        self.assertTrue(np.array_equal(d.columns["close"], self.ds.columns["close"]))
        k = next(k for k in range(800, 2401)
                 if np.array_equal(np.roll(self.ds.columns["flow"], k), d.columns["flow"]))
        for name in ("slow", "macro", "late", "event"):
            self.assertTrue(np.array_equal(np.roll(self.ds.columns[name], k), d.columns[name],
                                           equal_nan=True))
        self.assertEqual(d.meta["decoy"][0]["kind"], "features")

    def test_rebuilt_price_features_and_refusal_of_a_gapped_price(self):
        dd = lambda c: c / np.maximum.accumulate(c) - 1.0
        d = decoys.surrogate_returns(self.ds, 5, "sign", derived={"val": dd})
        self.assertTrue(np.allclose(d.columns["val"], dd(d.columns["close"])))
        cols = dict(self.ds.columns, close=self.ds.columns["close"].copy())
        cols["close"][100] = np.nan
        with self.assertRaises(ValueError):
            decoys.surrogate_returns(M.dataset("gap", cols, "test"), 1)
        with self.assertRaises(ValueError):
            decoys.surrogate_returns(self.ds, 1, "no_such_method")

    def test_decoys_remove_what_was_planted(self):
        """The oracle of the original world earns its Sharpe ratio on the world and nothing on
        any decoy of it."""
        pnl = {"world": [], "returns sign": [], "returns shift": [], "features shift": []}
        for seed in M.seeds("tune", 30):
            ds, truth = M.make("market", seed, 3200, effect="linear", sharpe=3.0)
            pnl["world"].append(effects.oracle_pnl(ds, truth))
            for kind, method in (("returns", "sign"), ("returns", "shift"), ("features", "shift")):
                d, t = decoys.apply(ds, truth, seed, kind, method)
                self.assertEqual((t["effect"], t["sources"], t["sharpe"], t["beta"]), (None, [], 0.0, 0.0))
                self.assertFalse(t["hidden"]["planted_mean"].any())
                # Features of a feature decoy were rotated; the planted mean must follow them.
                moved = truth if kind == "returns" else dict(truth, hidden=dict(
                    truth["hidden"], planted_mean=np.concatenate(
                        [[0.0, 0.0], d.columns["flow"][:-2]]) * truth["beta"] * 0.03))
                pnl[f"{kind} {method}"].append(effects.oracle_pnl(d, moved))
        sharpe = {k: np.sqrt(365) * np.concatenate(v).mean() / np.concatenate(v).std()
                  for k, v in pnl.items()}
        self.assertGreater(sharpe["world"], 2.5)
        for name in ("returns sign", "returns shift", "features shift"):
            self.assertLess(abs(sharpe[name]), 0.3, name)

    def test_decoy_cells_have_no_true_claims(self):
        for cid in ("decoy/returns_sign/linear@3", "decoy/features_shift/linear@3"):
            scores = T.run_cell(dict(cell(cid), sims=25), "baseline", "tune")[0]
            self.assertEqual(scores["levels"]["0.1"]["any_true"]["k"], 0)
            self.assertLess(scores["levels"]["0.1"]["any_false"]["rate"], 0.5)

    def test_price_stays_entangled_only_when_its_own_dependence_survives(self):
        ds, truth = M.make("market", 3, 1200, regime_drift=0.003)
        self.assertEqual(decoys.apply(ds, truth, 1, "returns", "sign")[1]["entangled"], [])
        self.assertEqual(decoys.apply(ds, truth, 1, "returns", "shift")[1]["entangled"], ["close"])
        self.assertEqual(decoys.apply(ds, truth, 1, "features", "shift")[1]["entangled"], ["close"])


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class GovernanceTest(unittest.TestCase):
    KEY = b"unit-test-key-not-a-secret-0123456789"

    def test_protected_seeds_need_the_key_and_avoid_public_blocks(self):
        a = governance.protected_seeds(self.KEY, "market/null/grid", 50)
        self.assertEqual(a, M.seeds("protected", 50, self.KEY, "market/null/grid"))
        self.assertEqual(len(set(a)), 50)
        self.assertTrue(all(s >= 2 ** 52 for s in a))
        self.assertFalse(set(a) & set(governance.protected_seeds(self.KEY, "market/null/level", 50)))
        self.assertFalse(set(a) & set(governance.protected_seeds(self.KEY + b"x", "market/null/grid", 50)))
        for bad in (None, b"", b"short"):
            with self.assertRaises(PermissionError):
                governance.protected_seeds(bad, "c", 1)
        self.assertNotIn(self.KEY.decode(), governance.key_id(self.KEY))
        ds, _ = M.make("market", a[0], 300)
        self.assertEqual(len(ds.t), 300)

    def test_register_enforces_the_budget_and_detects_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            reg = governance.Register(Path(tmp) / "owner" / "register.jsonl")
            first = reg.open("m1", "k", 2, {"cells": "all"})
            reg.close(first, "0" * 64)
            reg.open("m1", "k", 2, {"cells": "all"})          # never closed: still counts
            with self.assertRaises(governance.BudgetExhausted):
                reg.open("m1", "k", 2, {"cells": "all"})
            self.assertEqual((reg.used("m1", "k"), reg.used("m2", "k")), (2, 0))
            reg.open("m2", "k", 2, {"cells": "all"})          # a new method version has its own budget
            with self.assertRaises(governance.BudgetExhausted):   # but not an unlimited one per key
                reg.open("m3", "k", 2, {"cells": "all"}, key_budget=3)
            self.assertEqual([r["kind"] for r in reg.records()],
                             ["opened", "completed", "opened", "opened"])
            lines = reg.path.read_text("utf-8").splitlines()
            lines[1] = lines[1].replace('"completed"', '"opened"')
            reg.path.write_text("\n".join(lines) + "\n", "utf-8")
            with self.assertRaises(ValueError):
                reg.records()

    def test_protected_run_is_budgeted_and_reports_aggregates_only(self):
        only = ["trap/A/price@700"]
        with self.assertRaises(PermissionError):
            T.run("protected", "baseline", self.KEY, only=only, scale=0.01)
        with tempfile.TemporaryDirectory() as tmp:
            reg = Path(tmp) / "register.jsonl"
            with self.assertRaises(PermissionError):
                T.run("protected", "baseline", None, only=only, scale=0.01, register=reg)
            a = T.run("protected", "baseline", self.KEY, only=only, scale=0.01, register=reg, budget=2,
                      cache=tmp)
            b = T.run("protected", "baseline", self.KEY, only=only, scale=0.01, register=reg, budget=2)
            self.assertEqual(a["scores_sha256"], b["scores_sha256"])
            self.assertEqual((a["protected"]["use"], b["protected"]["use"]), (1, 2))
            with self.assertRaises(governance.BudgetExhausted):
                T.run("protected", "baseline", self.KEY, only=only, scale=0.01, register=reg, budget=2)
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["register.jsonl"])
            text = json.dumps(a)
            self.assertIsNone(a["instrument"])
            for seed in governance.protected_seeds(self.KEY, "trap/A/price@700", 40):
                self.assertNotIn(str(seed), text)
            self.assertNotIn(self.KEY.decode(), text + reg.read_text("utf-8"))
            dev = T.run("tune", "baseline", only=only, scale=0.04)
            self.assertNotEqual(dev["cells"]["trap/A/price@700"]["scores"],
                                a["cells"]["trap/A/price@700"]["scores"])
        self.assertFalse([c for c in T.protected_cells() if c["seed0"] is not None])

    def test_cells_and_families_kept_outside_the_tournament_can_be_run(self):
        """How the coordinator registers another task's worlds and how blind families are run."""
        suite, fam = "tests.test_lab_markets_effects:outside_cells", \
            "tests.test_lab_markets_effects:outside_family"
        import json
        import subprocess
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "parallel.json"
            proc = subprocess.run([sys.executable, "-m", "lab.tournament",
                                   "--suite", suite, "--pipeline", "baseline",
                                   "--workers", "2", "--out", str(out)],
                                  capture_output=True, text=True, timeout=180)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            a = json.loads(out.read_text("utf-8"))
        self.assertEqual(sorted(a["cells"]), ["outside/level", "outside/own_family"])
        self.assertEqual(a["cost"]["worlds"], 24)
        self.assertEqual(len(F.family(fam)), 2)
        self.assertIsNone(a["instrument"])
        self.assertEqual(T.seed_block(suite), "dev")
        self.assertEqual(T.seed_block(suite, self.KEY), "protected")
        with tempfile.TemporaryDirectory() as tmp:
            b = T.run(suite, "baseline", self.KEY, register=Path(tmp) / "r.jsonl")
            self.assertEqual(b["protected"]["use"], 1)
            self.assertNotEqual(a["scores_sha256"], b["scores_sha256"])


def outside_family():
    from lab.markets.families import rule
    gt = {"kind": "threshold", "op": ">", "value": 0.0}
    return [rule(f"slow raw>0 h{h}", "slow", [], gt, h, "raw>0", "outside") for h in (7, 28)]


def outside_cells():
    world = {"module": "lab.markets", "kind": "market", "n": 900, "params": {}}
    return [T.cell("outside/level", "outside", world, 900, "market_level_exogenous", sims=12,
                   labeller="null"),
            T.cell("outside/own_family", "outside", world, 900,
                   "tests.test_lab_markets_effects:outside_family", sims=12, labeller="null")]


if __name__ == "__main__":
    unittest.main()
