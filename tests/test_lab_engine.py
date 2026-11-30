"""Engine end to end: accounting, replay, restart, leakage and access (needs lab dependencies)."""
import copy
import importlib.util
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import engine as G
    from lab import policy as P
    from lab import search, worlds
    from lab.access import AccessError, Broker, materialize, zone_manifest
    from lab.demo import run_demo
    from lab.ledger import Ledger
    from lab.spec import normalize

N, EXPLORE = 2000, 1500
FEATURES = ("f1", "f2", "f5")


def _immature(features, y, maturity, params):
    """Deliberately wrong: averages labels up to the current bar, before they are known."""
    out = np.full(len(y), np.nan)
    for t in range(50, len(y)):
        out[t] = np.nanmean(y[:t])
    return out


def _honest(features, y, maturity, params):
    out = np.full(len(y), np.nan)
    for t in range(50 + maturity, len(y)):
        out[t] = np.nanmean(y[:t - maturity + 1])
    return out


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class EngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        # unittest cleanups run LIFO: close every ledger before deleting its files.
        self.addCleanup(self.tmp.cleanup)

    def world(self, kind, beta=0.0, seed=7):
        ds, _ = worlds.make_world(kind, seed, N, beta)
        zones = zone_manifest(ds.id, EXPLORE, N)
        materialize(ds, zones, "explore", self.root / "explore")
        materialize(ds, zones, "evaluate", self.root / "protected")
        return ds.id

    def engines(self, name="ledger.jsonl"):
        ledger = Ledger(self.root / name)
        self.addCleanup(ledger.close)
        return (G.Engine(ledger, Broker(self.root / "explore", "explore")),
                G.Engine(ledger, Broker(self.root / "protected", "evaluate")))

    def family(self, engine, ds_id, name="FAM", features=FEATURES, mode="fixed"):
        specs = search.grid(name, ds_id, features, (7,))
        engine.open_family(name, "test family", "q?", search.generator_descriptor(features, (7,)),
                           mode, specs if mode == "fixed" else None)
        return specs

    def test_every_attempt_is_accounted_for(self):
        ds_id = self.world("null_garch")
        explorer, _ = self.engines()
        specs = self.family(explorer, ds_id)
        self.assertEqual(explorer.run_all(specs), {"completed": len(specs)})
        bad = copy.deepcopy(specs[0])
        bad["target"]["execution_lag"] = 0
        outside = copy.deepcopy(specs[0])
        outside["position"]["value"] = 0.123
        relabel = copy.deepcopy(specs[0])
        relabel["title"] = "the same computation under another name"
        self.assertEqual([explorer.run(s)["status"] for s in (bad, outside, relabel)],
                         ["invalid", "invalid", "duplicate"])
        ledger = explorer.ledger
        self.assertEqual(ledger.family_counts("FAM"),
                         {"attempted": len(specs) + 2, "completed": len(specs), "failed": 0,
                          "invalid": 2, "interrupted": 0, "duplicate_requests": 1})
        kinds = Counter(r["kind"] for r in ledger.records())
        self.assertEqual(kinds["trial_reserved"], kinds["trial_completed"])
        reserved = ledger.records("trial_reserved")[0]["body"]
        for field in ("spec", "compute_id", "spec_id", "concept", "snapshot", "compute_fingerprint",
                      "policy", "engine"):
            self.assertIn(field, reserved)
        done = ledger.records("trial_completed")[0]["body"]
        self.assertEqual(done["evidence"], {"level": "exploratory", "grade": "E1",
                                            "independent_of_discovery": False})
        self.assertLess(done["data_scope"]["last_decision_t"], EXPLORE)
        ev = explorer.evaluate_family("FAM")
        self.assertTrue(ev["universe_complete"])
        self.assertEqual((ev["evaluated"], ev["counts"]["attempted"]), (len(specs), len(specs) + 2))
        ledger.verify()

    def test_results_replay_and_do_not_depend_on_the_run(self):
        ds_id = self.world("null_garch")
        a, _ = self.engines("a.jsonl")
        b, _ = self.engines("b.jsonl")
        specs = self.family(a, ds_id)
        self.family(b, ds_id)
        a.run_all(specs)
        b.run_all(list(reversed(specs)))                 # another order, another process state
        hashes = lambda e: {k: v["result"]["result_sha256"] for k, v in e.ledger.trials.items()}
        self.assertEqual(hashes(a), hashes(b))
        self.assertTrue(all(a.replay(k) for k in list(a.ledger.trials)[:5]))
        self.assertEqual(a.evaluate_family("FAM")["trials"], b.evaluate_family("FAM")["trials"])
        again = a.evaluate_family("FAM", seed=3)
        self.assertEqual(again["sign_flip"]["batches"], min(40, again["rows"] // 40))
        self.assertEqual(again["sign_flip"]["purge_gap"], 0)

    def test_interrupted_run_resumes_without_duplicates(self):
        ds_id = self.world("null_garch")
        clean, _ = self.engines("clean.jsonl")
        specs = self.family(clean, ds_id)
        clean.run_all(specs)
        crashed = Ledger(self.root / "crash.jsonl")
        self.addCleanup(crashed.close)
        engine = G.Engine(crashed, Broker(self.root / "explore", "explore"))
        self.family(engine, ds_id)
        original, calls = G.trial_statistics, {"n": 0}

        def dies(*args):
            calls["n"] += 1
            if calls["n"] == 5:
                raise KeyboardInterrupt
            return original(*args)
        G.trial_statistics = dies
        try:
            with self.assertRaises(KeyboardInterrupt):
                engine.run_all(specs)
        finally:
            G.trial_statistics = original
        crashed._handle.close()                           # the process is gone; its lock remains
        with self.assertRaises(Exception):
            Ledger(self.root / "crash.jsonl")
        (self.root / "crash.jsonl.lock").unlink()         # the documented manual step
        resumed = Ledger(self.root / "crash.jsonl")
        self.addCleanup(resumed.close)
        self.assertEqual(len(resumed.interrupted()), 1)
        engine = G.Engine(resumed, Broker(self.root / "explore", "explore"))
        self.assertEqual(engine.run_all(specs), {"already_done": 4, "completed": len(specs) - 4})
        kinds = Counter(r["kind"] for r in resumed.records())
        self.assertEqual((kinds["trial_resumed"], kinds["trial_duplicate"], kinds["trial_reserved"]),
                         (1, 0, len(specs)))
        self.assertEqual(resumed.interrupted(), [])
        self.assertEqual({k: v["result"]["result_sha256"] for k, v in resumed.trials.items()},
                         {k: v["result"]["result_sha256"] for k, v in clean.ledger.trials.items()})
        self.assertEqual(engine.run_all(specs), {"already_done": len(specs)})

    def test_strong_planted_effect_is_promoted_frozen_and_checked_once_per_budget(self):
        ds_id = self.world("linear", beta=0.2)
        explorer, evaluator = self.engines()
        explorer.run_all(self.family(explorer, ds_id))
        ev = explorer.evaluate_family("FAM")
        decision = explorer.decide("FAM")
        self.assertGreaterEqual(len(decision["promoted"]), 1)
        concepts = [explorer.ledger.trial(k)["spec"]["extensions"] for k in decision["promoted"]]
        self.assertTrue(all(c["sources"] == ["f2"] for c in concepts))
        self.assertEqual(len({c["variant"] == "regime" for c in concepts}), len(concepts))
        self.assertTrue(any("redundant" in h["reason"] for h in decision["held"]))
        key = decision["promoted"][0]
        other = next(r["trial_key"] for r in ev["trials"] if r["trial_key"] not in decision["promoted"])
        with self.assertRaises(ValueError):
            explorer.freeze(other)
        frozen = explorer.freeze(key)
        candidate = frozen["body"]["candidate"]
        self.assertEqual(frozen["body"]["ledger_head_before"]["seq"], frozen["seq"] - 1)
        with self.assertRaises(AccessError):               # exploration role has no reserve path
            explorer.reserve_check(candidate, self.root / "vault")
        first = evaluator.reserve_check(candidate, self.root / "vault")
        self.assertEqual((first["outcome"], first["grade"]), ("replicated", "R1"))
        self.assertEqual(set(first) - {"detail_sha256"},
                         {"candidate", "concept", "zones", "generation", "content_sha256", "grade",
                          "outcome"})                      # one word leaves the vault, no numbers
        evaluator.reserve_check(candidate, self.root / "vault")
        third = evaluator.reserve_check(candidate, self.root / "vault")
        self.assertEqual((third["outcome"], third["reason"]),
                         ("denied", "reserve query budget exhausted"))
        self.assertEqual(len(list((self.root / "vault").glob("reserve-*.json"))), 2)
        self.assertEqual(explorer.ledger.reserve_queries(1), 2)

    def test_adaptive_family_is_never_promoted_automatically(self):
        ds_id = self.world("linear", beta=0.2)
        explorer, _ = self.engines()
        explorer.run_all(self.family(explorer, ds_id, mode="adaptive"))
        ev = explorer.evaluate_family("FAM")
        self.assertFalse(ev["universe_complete"])
        decision = explorer.decide("FAM")
        self.assertEqual(decision["promoted"], [])
        self.assertTrue(decision["held"])
        self.assertTrue(all("not quantified" in h["reason"] for h in decision["held"]))

    def test_availability_lag_is_applied_and_planted_leak_is_quarantined(self):
        def leak_spec(ds_id):
            s = search.grid("LEAK", ds_id, ("f1",), (7,))[0]
            s["features"][0]["source"] = "leak"
            return s
        results = {}
        for kind in ("leak_declared", "leak_undeclared"):
            ds_id = self.world(kind)
            explorer, _ = self.engines(kind + ".jsonl")
            spec = leak_spec(ds_id)
            explorer.open_family("LEAK", "leak", "q?", {"kind": "human", "id": "t"}, "fixed", [spec])
            results[kind] = explorer.run(spec)["result"]["result"]
            if kind == "leak_undeclared":
                explorer.evaluate_family("LEAK")
                decision = explorer.decide("LEAK")
                self.assertEqual(decision["promoted"], [])
                self.assertIn("suspect_leak", decision["held"][0]["reason"])
        self.assertLess(abs(results["leak_declared"]["t"]), 4.0)
        self.assertLess(abs(results["leak_declared"]["correlation"]), 0.1)
        self.assertNotIn("suspect_leak", results["leak_declared"]["flags"])
        self.assertGreater(abs(results["leak_undeclared"]["correlation"]), 0.5)
        self.assertIn("suspect_leak", results["leak_undeclared"]["flags"])

    def test_immature_labels_and_full_sample_statistics_are_caught(self):
        ds_id = self.world("null_garch")
        explorer, _ = self.engines()
        base = search.grid("PLUG", ds_id, ("f1",), (7,))[0]
        specs = {}
        for name, fn in (("immature", _immature), ("honest", _honest)):
            sha = G.register_plugin(name, fn)
            s = copy.deepcopy(base)
            s["signal"] = {"kind": "plugin", "plugin": name, "sha256": sha, "features": ["x"]}
            specs[name] = s
        explorer.open_family("PLUG", "plugins", "q?", {"kind": "human", "id": "t"}, "fixed",
                             list(specs.values()))
        bad = explorer.run(specs["immature"])
        self.assertEqual(bad["status"], "invalid")
        self.assertIn("lookahead", bad["errors"][0])
        self.assertEqual(explorer.run(specs["honest"])["status"], "completed")
        forged = copy.deepcopy(specs["honest"])
        forged["signal"]["sha256"] = "0" * 64              # unreviewed code under a known name
        forged["position"]["value"] = 0.001
        self.assertEqual(explorer.run(forged)["status"], "invalid")

    def test_walk_forward_model_uses_matured_labels_only(self):
        rng = np.random.default_rng(3)
        n, maturity = 600, 8
        X = rng.standard_normal((n, 2))
        y = X @ np.array([0.5, -0.2]) + rng.standard_normal(n)
        full = G.walk_forward(X, y, maturity, 100, 10)
        for cut in (250, 400, 599):
            y_cut = y[:cut].copy()
            y_cut[cut - maturity:] = np.nan                 # labels not yet known at the cut
            part = G.walk_forward(X[:cut], y_cut, maturity, 100, 10)
            self.assertTrue(np.allclose(full[:cut], part, equal_nan=True))
        self.assertTrue(np.isnan(full[:100 + maturity - 1]).all())
        self.assertGreater(np.corrcoef(full[200:], y[200:])[0, 1], 0.3)
        ds_id = self.world("linear", beta=0.2)
        explorer, _ = self.engines()
        spec = search.grid("ML", ds_id, ("f2",), (7,))[0]
        spec["features"] = [{"name": f, "source": f, "transforms": [{"op": "zscore", "w": 90}]}
                            for f in ("f1", "f2")]
        spec["signal"] = {"kind": "linear_wf", "features": ["f1", "f2"],
                          "interactions": [["f1", "f2"]], "min_train": 300, "refit_every": 25}
        explorer.open_family("ML", "fitted model", "q?", {"kind": "human", "id": "t"}, "fixed", [spec])
        out = explorer.run(spec)
        self.assertEqual(out["status"], "completed")
        self.assertGreater(out["result"]["result"]["t"], 2.0)
        self.assertEqual(out["result"]["result"]["inference"], "per_bar_tranche_series")

    def test_per_bar_series_equals_the_overlapping_sum_and_is_uncorrelated(self):
        ds, _ = worlds.make_world("null_garch", 3, N)
        spec = normalize(search.grid("X", ds.id, ("f3",), (28,))[0])     # persistent, 28-bar labels
        series = G.compute(spec, ds)
        bars, gap, first = G.differential(spec, series)
        per_decision = G.decision_series(series)
        self.assertEqual(gap, 0)
        # STAT-01 core patch: causal centring. The sum is no longer the full-sample-centred
        # overlapping sum (that identity is what biased return-driven rules); it is the sum of
        # weights known in advance times forward-demeaned returns, which is still a combination
        # of the returns whose coefficients sum to zero. This rule has fast weights: one bar per block.
        from lab import inference as I
        weights = G.tranche_weights(spec, series)
        rows = np.flatnonzero(series["valid"])
        self.assertEqual(I.corrected_series(I.Trial(spec, series))[1]["block"], 1)
        r = series["r"][first:first + len(bars)]
        later = np.array([r[k + 1:].mean() for k in range(len(r) - 1)] + [r[-1]])
        self.assertAlmostEqual(bars.sum(), float((weights[first:first + len(bars)] * (r - later)).sum()),
                               delta=1e-9 * abs(per_decision).sum())
        coef = I.zero_sum(weights[first:first + len(bars)])
        self.assertAlmostEqual(coef.sum(), 0.0, delta=1e-9 * np.abs(coef).sum())
        self.assertAlmostEqual(bars.sum(), float(coef @ r), delta=1e-9 * abs(per_decision).sum())
        self.assertTrue((weights[:rows[0] + 2] == 0).all())               # nothing held before entry
        acf = lambda x: np.corrcoef(x[1:], x[:-1])[0, 1]
        self.assertGreater(acf(per_decision), 0.7)                        # overlap: heavy dependence
        self.assertLess(abs(acf(bars)), 0.1)                              # removed by construction
        low = normalize({**search.grid("X", ds.id, ("f3",), (28,))[0],
                         "target": {"source": "close", "kind": "forward_min_return",
                                    "horizon": 28, "execution_lag": 1}})
        d, gap, _ = G.differential(low, G.compute(low, ds))
        self.assertEqual(gap, 27)                                         # purged, not switchable
        D, family_gap = G.family_matrix([spec, low], [series, G.compute(low, ds)])
        self.assertEqual((family_gap, D.shape[1]), (0, 2))
        self.assertTrue((D[:, 1] == 0).all() and np.abs(D[:, 0]).sum() > 0)   # per-decision path: not admitted

    def test_target_definitions(self):
        price = np.array([100.0, 110.0, 99.0, 121.0, 108.9, 130.0])
        tgt = {"execution_lag": 1, "horizon": 2, "kind": "forward_log_return"}
        y = G.target(price, tgt)
        self.assertAlmostEqual(y[0], np.log(121.0 / 110.0))    # enter at close 1, exit at close 3
        self.assertTrue(np.isnan(y[3:]).all())                 # labels that have not matured
        low = G.target(price, {**tgt, "kind": "forward_min_return"})
        self.assertAlmostEqual(low[0], np.log(99.0 / 110.0))
        self.assertAlmostEqual(low[1], np.log(108.9 / 99.0))

    def test_exploration_worker_cannot_reach_protected_data(self):
        ds_id = self.world("null_garch")
        ledger = Ledger(self.root / "ledger.jsonl")
        self.addCleanup(ledger.close)
        wrong = G.Engine(ledger, Broker(self.root / "protected", "explore"))
        spec = self.family(wrong, ds_id)[0]
        out = wrong.run(spec)
        self.assertEqual(out["status"], "invalid")
        self.assertIn("access", out["errors"][0])
        with self.assertRaises(AccessError):
            wrong.measure(ds_id)
        late = copy.deepcopy(spec)
        late["data"].update(start=EXPLORE, end=N)             # asks for rows it does not hold
        explorer = G.Engine(ledger, Broker(self.root / "explore", "explore"))
        self.assertEqual(explorer.run(late)["status"], "invalid")   # not in the declared universe
        self.assertEqual(explorer.measure(ds_id)["body"]["t_max"], EXPLORE - 1)

    def test_demo_runs_end_to_end(self):
        target = self.root / "demo"
        report = run_demo(target)
        marker = target / "must-survive.txt"
        marker.write_text("preserve", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            run_demo(target)
        self.assertEqual(marker.read_text(encoding="utf-8"), "preserve")
        self.assertEqual(report["null_world"]["promoted"], [])
        self.assertGreater(report["null_world"]["naive_p_below_0.05"], 5)
        promoted = report["planted_world"]["promoted"]
        self.assertTrue(promoted and all("f2" in c["title"] for c in promoted))
        self.assertEqual(promoted[0]["reserve_outcome"], "replicated")
        self.assertTrue(report["replay_matches"])
        expected = dict.fromkeys(report["rejections"], "invalid")
        expected["duplicate_request"] = "duplicate"
        self.assertEqual({k: v[0] for k, v in report["rejections"].items()}, expected)
        self.assertEqual(P.load()["sha256"], P.load()["sha256"])
        self.assertTrue(normalize(search.grid("X", "world")[0]))


if __name__ == "__main__":
    unittest.main()
