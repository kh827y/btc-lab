"""BENCH-01 worlds, rule families and the tournament harness (needs lab dependencies).

These tests establish that the benchmark instrument does what its document says: worlds follow
ICD-C and are deterministic, the harness reproduces the committed v1 benchmark and the PLAN-01
probes on the same seeds, and the trap cells catch the two known defects of the B1 engine.
Statistical assertions use the tuning seed block only; committed tables use other seeds.
"""
import importlib.util
import unittest
from pathlib import Path

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from scipy import stats

    from lab import benchmark as B
    from lab import engine as G
    from lab.markets import b1_reference as B1
    from lab import markets as M
    from lab import policy as P
    from lab import tournament as T
    from lab.access import Dataset
    from lab.markets import families as F

ROOT = Path(__file__).resolve().parents[1]
PROBES = ROOT / "docs" / "lab" / "plan01" / "probes.py"


def cell(cid, suite="dev"):
    return next(c for c in T.SUITES[suite]() if c["id"] == cid)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class WorldInterfaceTest(unittest.TestCase):
    def test_icd_c_contract_and_determinism(self):
        for kind, params in (("trap_price", {}), ("trap_slow", {"regime_len": 400, "rho": 0.98})):
            ds, truth = M.make(kind, 7, 900, **params)
            again, _ = M.make(kind, 7, 900, **params)
            other, _ = M.make(kind, 8, 900, **params)
            self.assertIsInstance(ds, Dataset)
            self.assertEqual(len(ds.t), 900)
            self.assertTrue({"kind", "beta", "effect", "sources"} <= set(truth))
            self.assertEqual((truth["kind"], truth["beta"], truth["effect"], truth["sources"]),
                             (kind, 0.0, None, []))
            self.assertEqual(ds.content_sha256, again.content_sha256)
            self.assertNotEqual(ds.content_sha256, other.content_sha256)
            self.assertTrue(all(c["pit"] == "synthetic" for c in ds.meta["columns"].values()))
        with self.assertRaises(ValueError):
            M.make("no_such_world", 1, 100)

    def test_streams_are_frozen_and_use_namespace_103(self):
        self.assertEqual(M.NAMESPACE, 103)
        self.assertEqual([M._STREAM[k] for k in ("trap_price", "trap_slow", "market.regime",
                                                 "decoy.returns", "bootstrap")], [0, 1, 2, 14, 16])
        a = M.rng("trap_slow", 5).random(3)
        self.assertTrue(np.array_equal(a, np.random.default_rng([103, 1, 5]).random(3)))

    def test_seed_blocks_are_disjoint(self):
        tune, dev, oracle = (set(M.seeds(s, 1000)) for s in ("tune", "dev", "oracle"))
        self.assertFalse(tune & dev or dev & oracle or tune & oracle)
        self.assertEqual(M.seeds("dev", 3), [1000, 1001, 1002])
        with self.assertRaises(ValueError):
            M.seeds("tune", 1001)

    def test_trap_price_is_the_v1_null_law(self):
        r = np.concatenate([np.diff(np.log(M.make("trap_price", s, 3200)[0].columns["close"]))
                            for s in M.seeds("tune", 60)])
        self.assertAlmostEqual(r.std(), 0.03, delta=0.003)
        self.assertAlmostEqual(r.mean(), 0.0005, delta=0.0003)
        self.assertLess(abs(np.corrcoef(r[1:], r[:-1])[0, 1]), 0.02)
        self.assertEqual(list(M.make("trap_price", 1, 100)[0].columns), ["close"])

    def test_trap_slow_structure(self):
        ds, truth = M.make("trap_slow", 3, 4000, regime_len=400, drift=0.003, rho=0.995)
        regime = truth["hidden"]["regime"]
        self.assertTrue(np.array_equal(regime, ds.columns["regime"]))
        self.assertTrue(set(np.unique(regime)) <= {-1.0, 1.0})
        r = np.diff(np.log(ds.columns["close"]))
        self.assertGreater(r[regime[1:] > 0].mean() - r[regime[1:] < 0].mean(), 0.003)
        f = ds.columns["f3"]
        self.assertGreater(np.corrcoef(f[1:], f[:-1])[0, 1], 0.98)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class FamilyTest(unittest.TestCase):
    def test_family_sizes_and_sources(self):
        self.assertEqual([len(F.family(k)) for k in ("price", "level", "grid")], [12, 48, 102])
        self.assertTrue(all(s["features"][0]["source"] == "close" for s in F.family("price")))
        self.assertEqual({s["extensions"]["group"] for s in F.family("price")}, {"dip", "trend"})
        self.assertEqual(len({T._cid(s) for k in ("price", "level", "grid") for s in F.family(k)}), 162)

    def test_grid_family_is_the_lab_grid(self):
        self.assertEqual([T._cid(s) for s in F.family("grid")],
                         [T.compute_id(dict(s, family="BENCH01", data=dict(s["data"], dataset="world")))
                          for s in B.grid_specs()])


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class HarnessEquivalenceTest(unittest.TestCase):
    def test_baseline_equals_the_v1_benchmark_world_by_world(self):
        for cid, kind, beta in (("equiv/null_garch", "null_garch", 0.0),
                                ("equiv/linear@0.12", "linear", 0.12),
                                ("equiv/ushape@0.12", "ushape", 0.12)):
            for seed in (1000, 1001):
                from unittest.mock import patch
                with patch.object(G, "family_matrix", B1.family_matrix), \
                     patch.object(G, "differential", B1.differential):
                    ref = B.one_world((kind, seed, beta, 19, 19))
                s = T.score_family([T.one_world((cell(cid), "baseline", seed))], {}, seed)
                for level, name in (("0.05", "sign_flip"), ("0.1", "sign_flip_at_0.10")):
                    got = (s["levels"][level]["mean_false"], s["levels"][level]["mean_true"])
                    self.assertEqual(got, tuple(float(x) for x in ref[name]), (cid, seed, level))

    @unittest.skipUnless(PROBES.is_file(), "PLAN-01 probes are not in this checkout")
    def test_baseline_equals_probe_a_world_by_world(self):
        spec = importlib.util.spec_from_file_location("plan01_probes", PROBES)
        probes = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(probes)
        rules = F.family("price")
        for seed in (50000, 50001, 50002):
            from unittest.mock import patch
            with patch.object(G, "differential", B1.differential):
                ref = probes.probe_a_world(("null_garch", seed, 700))
            res = T.one_world((cell("probe/A/null_garch@700"), "baseline", seed))
            self.assertEqual(len(res["rows"]), sum(v is not None for v in ref.values()))
            for row in res["rows"]:
                t, q = ref[rules[row[0]]["title"].replace(" h", "_h")]
                self.assertEqual(row[1] is not None, abs(t) > stats.t.ppf(0.95, q - 1))
                self.assertEqual(row[8], np.sign(t))

    def test_historical_fingerprint_and_candidate_are_distinct(self):
        saved = __import__("json").loads((ROOT / "docs/lab/benchmark_dev.json").read_text("utf-8"))
        self.assertEqual(B1.SOURCE_COMPUTE_FINGERPRINT, saved["compute_fingerprint"])
        self.assertNotEqual(P.compute_fingerprint(), saved["compute_fingerprint"])
        self.assertEqual(T.pipeline("baseline").version, "b1")
        self.assertEqual(T.pipeline("i1_candidate").version, "stat01-diagnostic")


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class TrapCellTest(unittest.TestCase):
    """The B1 engine must fail the trap cells and pass their controls (tuning seeds)."""

    def scores(self, cid, sims):
        return T.run_cell(dict(cell(cid, "tune"), sims=sims), "baseline", "tune")[0]

    def test_probe_a_defect_is_detected(self):
        rules = self.scores("trap/A/price@700", 400)["rules"]
        dip, trend = rules["dip_rank365 h90"], rules["trend_z200 h90"]
        self.assertGreater(dip["favourable"]["rate"], 0.12)      # nominal 0.05 in each tail
        self.assertLess(dip["unfavourable"]["rate"], 0.03)
        self.assertGreater(trend["unfavourable"]["rate"], 0.09)
        self.assertLess(trend["favourable"]["rate"], 0.03)
        for r in rules.values():
            for tail in ("favourable", "unfavourable", "two_sided_0.05"):
                self.assertEqual(r[tail]["n"], r["usable"])
                self.assertLessEqual(r[tail]["ci95"][0], r[tail]["rate"])

    def test_probe_b_defect_is_detected_and_the_control_holds(self):
        key = "rows2500_regime700_drift{}_rho{}"
        trap = self.scores("trap/B/level@" + key.format(0.003, 0.995), 150)
        control = self.scores("control/B/level@" + key.format(0.0, 0.999), 150)
        self.assertGreater(trap["levels"]["0.05"]["any_false"]["rate"], 0.15)
        self.assertLess(control["levels"]["0.05"]["any_false"]["rate"], 0.12)
        self.assertEqual(trap["levels"]["0.05"]["any_true"]["k"], 0)


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class TournamentRunTest(unittest.TestCase):
    def test_scores_are_deterministic_and_carry_intervals(self):
        only = ["trap/A/price@700", "control/B/grid"]
        a = T.run("tune", "baseline", workers=1, only=only, scale=0.03)
        # The CI test launcher is a Python stdin script; multiprocessing spawn
        # cannot import <stdin>. Exercise the actual file-backed CLI instead.
        import json
        import subprocess
        import sys
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "parallel.json"
            proc = subprocess.run([sys.executable, "-m", "lab.tournament",
                                   "--suite", "tune", "--pipeline", "baseline",
                                   "--workers", "2", "--scale", "0.03",
                                   "--out", str(out), "--cells", *only],
                                  capture_output=True, text=True, timeout=180)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            b = json.loads(out.read_text("utf-8"))
        self.assertEqual(a["scores_sha256"], b["scores_sha256"])
        self.assertEqual(a["code_sha256"], T.code_sha256())
        self.assertEqual(sorted(a["cells"]), ["control/B/grid@rows2500_regime700_drift0.003_rho0.995",
                                              "trap/A/price@700"])
        self.assertEqual(a["cost"]["worlds"], 60)
        self.assertGreater(a["cost"]["cpu_s"], 0)

        def rates(node):
            if isinstance(node, dict):
                if "rate" in node:
                    yield node
                else:
                    for v in node.values():
                        yield from rates(v)
        found = list(rates(a["cells"]))
        self.assertGreater(len(found), 40)
        for r in found:
            self.assertEqual(len(r["ci95"]), 2)
            self.assertIn("n", r)

    def test_checks_compare_with_committed_references(self):
        fake = {"scores": {"levels": {lv: {w: {"k": 1, "n": 2000, "rate": 0.0005, "ci95": [0, 0.01]}
                                           for w in ("any_false", "any_true")}
                                      for lv in ("0.05", "0.1")}}, "cell": cell("equiv/null_garch")}
        out = T.checks({"equiv/null_garch": fake})
        self.assertEqual([c["kind"] for c in out], ["exact"] * 4)
        self.assertFalse(any(c["pass"] for c in out if c["id"].endswith("any_false@0.05")))
        saved = T._reference(("benchmark", "null_garch@0"))["procedures"]["sign_flip"]["any_false"]
        self.assertEqual(out[0]["reference"], [saved["k"], saved["n"]])
        self.assertAlmostEqual(T._z(50, 1000, 50, 1000), 0.0)
        self.assertGreater(T._z(150, 1000, 50, 1000), 7.0)


if __name__ == "__main__":
    unittest.main()
