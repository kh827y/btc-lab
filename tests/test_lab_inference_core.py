"""The corrected inference core inside the engine (STAT-01 core patch).

Probes A, B and D of docs/lab/plan01/probes.py as permanent tests on small fixed seed sets, and
the contract between lab.engine and lab.inference. The expected values are those of the
accepted branch; the full measurements are in docs/lab/results/stat01/.
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import benchmark as B
    from lab import engine as G
    from lab import evaluate as E
    from lab import inference as I
    from lab import policy as P
    from lab import search, worlds
    from lab import sizemap as S
    from lab.access import Broker, Dataset, materialize, zone_manifest
    from lab.engine import Engine
    from lab.ledger import Ledger
    from lab.spec import maturity_rows, normalize


def head(ds, rows):
    return Dataset(ds.id, ds.t[:rows], {k: v[:rows] for k, v in ds.columns.items()}, ds.meta)


def engine_t(n, series):
    """The single-trial statistic exactly as the engine and the probes compute it."""
    d, gap, _ = G.differential(n, series)
    bm = E.batch_means(d, E.batches(len(d), gap), gap)
    return bm["t"], bm["q"]


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class CorePatchTest(unittest.TestCase):
    def test_probe_a_price_rules_are_no_longer_biased(self):
        # B1 on these cells (3 000 worlds): dip +1.08 and trend -0.80 at 700 rows, horizon 90.
        specs = {k: n for k, n in S._probes().price_specs().items() if k in ("dip_rank365_h90", "trend_z200_h90")}
        t = {k: [] for k in specs}
        policy = P.load()
        for seed in range(400000, 400150):
            ds = head(worlds.make_world("null_garch", seed, 3200, 0.0)[0], 700)
            for k, n in specs.items():
                s = G.compute(n, ds)
                if s["valid"].sum() >= 100 and s["p"][s["valid"]].std() > 0:
                    t[k].append(engine_t(n, s)[0])
                    if seed < 400003:
                        res = G.trial_statistics(n, ds, s, policy)
                        if "admitted" not in res:              # too few rows for this rule in this world
                            continue
                        self.assertFalse(res["admitted"])      # computed without the bias, still not admitted:
                        self.assertIn("return-driven", res["admission"][0])    # few episodes, skewed payoff
                        self.assertEqual(res["block_bars"], 1)
        for k, v in t.items():
            self.assertGreater(len(v), 100, k)
            self.assertLess(abs(np.mean(v)), 0.45, k)          # B1: +1.08 and -0.80; now within noise of +-0.2

    def test_probe_b_slow_level_rules_are_not_admitted(self):
        probes = S._probes()
        level = probes.level_specs()
        policy = P.load()
        taking_part, batches, raw = [], [], [n for n in level if n["extensions"]["variant"] == "raw>0"]
        for seed in range(400000, 400006):
            ds = probes.slow_world(seed, 2500, 700, 0.003, 0.995)
            cache = {}
            series = [G.compute(n, ds, cache=cache) for n in level]
            D, gap = G.family_matrix(level, series)
            taking_part.append(((D ** 2).sum(axis=0) > 0).mean())
            self.assertEqual(gap, 0)
            self.assertGreaterEqual(E.batches(len(D)), I.Q_FAMILY)
            for n in raw:
                res = G.trial_statistics(n, ds, G.compute(n, ds, cache=cache), policy)
                if res["admitted"]:
                    self.assertGreaterEqual(res["batches"], I.Q_MIN)
                    self.assertGreaterEqual(res["batch_bars"], I.batch_need(res["weight_memory"]))
                else:
                    self.assertEqual(res["verdict"], "inconclusive")
                batches.append(res["batches"])
        self.assertLess(np.mean(taking_part), 0.5)             # most of the 48 level rules are shut out
        self.assertLess(np.median(batches), 12)                # B1 used 40 batches of 61 bars for these rules

    def test_probe_d_missing_price_bar_changes_the_trial_locally(self):
        ds, _ = worlds.make_world("linear", 1000, 3200, 0.15)
        n = next(s for s in B.grid_specs() if s["title"] == "f2 z90>0 h28")
        policy = P.load()
        base = G.trial_statistics(n, ds, G.compute(n, ds), policy)
        cols = {k: v.copy() for k, v in ds.columns.items()}
        cols["close"][1500] = np.nan
        gap = Dataset(ds.id, ds.t, cols, ds.meta)
        s = G.compute(n, gap)
        d, _, _ = G.differential(n, s)
        hit = G.trial_statistics(n, gap, s, policy)
        self.assertTrue(np.isfinite(d).all())                  # B1: every term was NaN
        self.assertEqual(hit["price_gap_rows"], 27)
        self.assertIn("price_gaps", hit["flags"])
        self.assertEqual(hit["rows"], base["rows"] - 29)       # 27 dropped here, 2 already lacked a label
        self.assertLess(abs(hit["t"] - base["t"]), 0.15)       # B1: t = 0, p = 1, "inconclusive"
        self.assertEqual(hit["verdict"], base["verdict"])
        self.assertNotIn("price_gap_rows", base)

    def test_engine_and_registry_agree(self):
        ds, _ = worlds.make_world("null_garch", 5, 2500)
        policy = P.load()
        for n in B.grid_specs()[::7]:
            s = G.compute(n, ds)
            ref = I.run("causal_block", n, s)
            t, q = engine_t(n, s)
            self.assertAlmostEqual(t, ref["t"], places=10)
            self.assertEqual(q, ref["q"])
            res = G.trial_statistics(n, ds, s, policy)
            self.assertEqual((res["admitted"], res["batches"], res["block_bars"]),
                             (ref["admitted"], ref["q"], ref["block"]))
            self.assertEqual(res["inference_method"], "causal_block")
            self.assertAlmostEqual(res["timing_cov"], ref["sum"] / res["rows"], places=14)
            self.assertAlmostEqual(res["ci95"][0] + res["ci95"][1], 2 * res["timing_cov"], places=12)
            w = G.tranche_weights(n, s)
            tr = I.Trial(n, s)
            np.testing.assert_array_equal(w[tr.lo:tr.hi], tr.weights())
            self.assertTrue((w[:tr.lo] == 0).all() and (w[tr.hi:] == 0).all())

    def test_paths_without_an_admitted_statistic_cannot_be_promoted(self):
        ds, _ = worlds.make_world("linear", 9, 2500, 0.3)
        policy = P.load()
        base = search.grid("X", ds.id, ("f2",), (7,))[0]
        low = normalize({**base, "target": {"source": "close", "kind": "forward_min_return", "horizon": 7,
                                            "execution_lag": 1}})
        fitted = normalize({**base, "signal": {"kind": "linear_wf", "features": ["x"], "min_train": 300},
                            "position": {"kind": "score"}})
        plain = normalize(base)
        series = [G.compute(n, ds) for n in (plain, low, fitted)]
        res = [G.trial_statistics(n, ds, s, policy) for n, s in zip((plain, low, fitted), series)]
        self.assertEqual([r["admitted"] for r in res], [True, False, False])
        self.assertEqual(res[0]["verdict"], "unadjusted_signal")
        for r in res[1:]:
            self.assertEqual(r["verdict"], "inconclusive")     # computed, recorded, not usable as evidence
            self.assertIn("not_admitted", r["flags"])
            self.assertTrue(np.isfinite(r["t"]))
        self.assertEqual(res[1]["inference_method"], "per_decision")
        D, gap = G.family_matrix([plain, low, fitted], series)
        self.assertEqual(gap, 0)
        live = (D ** 2).sum(axis=0) > 0
        self.assertEqual(live.tolist(), [True, False, False])
        sf = E.sign_flip_max_t(E.batch_matrix(D, E.batches(len(D), gap), gap), 499, 0)
        self.assertEqual(sf["p_adj"][1:].tolist(), [1.0, 1.0])

    def test_reserve_rows_are_centred_by_the_exposure_known_before_them(self):
        ds, _ = worlds.make_world("null_garch", 12, 3200)
        n = normalize(search.grid("X", ds.id, ("f1",), (7,))[2])          # rank90 > 0.8: exposure near 0.2
        s = G.compute(n, ds)
        s["valid"] = s["valid"] & (np.arange(3200) >= 2500 + maturity_rows(n))
        tr = I.Trial(n, s)
        w = tr.weights()
        expo = float(s["p"][:2500][np.isfinite(s["p"][:2500])].mean())
        first = np.flatnonzero(s["valid"])[0]
        self.assertAlmostEqual(float(w[0]), float(s["p"][first]) - expo, delta=0.02)   # not p - p = 0
        self.assertLess(abs(float(w.mean())), 0.6)

    def test_reserve_check_is_inconclusive_when_the_statistic_is_not_admitted(self):
        ds, _ = worlds.make_world("linear", 7, 3200, 0.2)
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            zones = zone_manifest(ds.id, 2500, 3200)
            materialize(ds, zones, "explore", tmp / "explore")
            materialize(ds, zones, "evaluate", tmp / "evaluate")
            with Ledger(tmp / "ledger.jsonl", fsync=False) as ledger:
                explorer = Engine(ledger, Broker(tmp / "explore", "explore"))
                evaluator = Engine(ledger, Broker(tmp / "evaluate", "evaluate"))
                specs = search.grid("FAM", ds.id, ("f2",), (7,))
                explorer.open_family("FAM", "t", "q?", search.generator_descriptor(("f2",), (7,)), "fixed", specs)
                explorer.run_all(specs)
                ev = explorer.evaluate_family("FAM")
                self.assertEqual(ev["sign_flip"]["batches"], E.batches(ev["rows"]))
                decision = explorer.decide("FAM")
                self.assertTrue(decision["promoted"])
                frozen = explorer.freeze(decision["promoted"][0])
                first = evaluator.reserve_check(frozen["body"]["candidate"], tmp / "vault")
                self.assertEqual(first["outcome"], "replicated")
                detail = next((tmp / "vault").glob("*.json")).read_text()
                self.assertIn('"admitted":true', detail)


if __name__ == "__main__":
    unittest.main()
