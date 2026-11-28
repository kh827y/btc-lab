"""Experiment contract, policy checks, causal transforms and evidence zones (numpy only)."""
import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np

from lab import features as F
from lab import policy as P
from lab import search
from lab.access import (AccessError, Broker, Dataset, legacy_exposure, load, materialize,
                        zone_manifest)
from lab.spec import compute_id, concept_key, normalize, overlap_rows, spec_id, validate


def base_spec():
    return copy.deepcopy(search.grid("FAM", "world")[0])


def toy_dataset(n=400, seed=0):
    rng = np.random.default_rng(seed)
    cols = {"close": 100 * np.exp(np.cumsum(0.01 * rng.standard_normal(n))),
            "f0": rng.standard_normal(n), "slow": rng.standard_normal(n)}
    meta = {"columns": {"close": {"availability_lag": 0, "pit": "synthetic", "role": "price"},
                        "f0": {"availability_lag": 0, "pit": "synthetic", "role": "feature"},
                        "slow": {"availability_lag": 3, "pit": "assumed", "role": "feature"}}}
    return Dataset("toy", np.arange(n, dtype=np.int64), cols, meta)


class ContractTest(unittest.TestCase):
    def test_grid_specs_are_valid_and_distinct(self):
        specs = search.grid("FAM", "world")
        self.assertEqual(len(specs), 102)
        ids = set()
        for s in specs:
            n, errors = validate(s)
            self.assertEqual(errors, [])
            ids.add(compute_id(n))
        self.assertEqual(len(ids), 102)

    def test_documented_examples_validate(self):
        import json
        folder = Path(search.__file__).resolve().parent / "examples"
        files = sorted(folder.glob("*.json"))
        self.assertEqual(len(files), 2)
        for path in files:
            n, errors = validate(json.loads(path.read_bytes()))
            self.assertEqual(errors, [], path.name)
            self.assertEqual(len(compute_id(n)), 64)

    def test_lookahead_is_not_expressible(self):
        cases = {
            "same-bar execution": lambda s: s["target"].update(execution_lag=0),
            "negative lag": lambda s: s["features"][0]["transforms"].append({"op": "lag", "k": -1}),
            "lead operator": lambda s: s["features"][0]["transforms"].append({"op": "lead", "k": 1}),
            "centred window": lambda s: s["features"][0]["transforms"].append(
                {"op": "rmean", "w": 5, "center": True}),
        }
        for name, change in cases.items():
            s = base_spec()
            change(s)
            errors = validate(s)[1]
            self.assertTrue(errors, name)
        s = base_spec()
        s["target"]["execution_lag"] = 0
        self.assertIn("lookahead", validate(s)[1][0])

    def test_unknown_fields_and_bad_references_are_rejected_without_raising(self):
        for change in (lambda s: s.update(notes="x"),
                       lambda s: s["signal"].update(feature="missing"),
                       lambda s: s["signal"].update(feature=["x"]),
                       lambda s: s["features"][0]["transforms"].append({"op": ["zscore"]}),
                       lambda s: s.update(condition={"feature": {"a": 1}, "op": ">", "value": 0}),
                       lambda s: s["data"].update(dataset="../secret"),
                       lambda s: s["data"].update(dataset="C:\\data\\x"),
                       lambda s: s["features"][0].update(source="close; rm -rf"),
                       lambda s: s["target"].update(horizon=0),
                       lambda s: s["position"].update(value=float("nan")),
                       lambda s: s.update(evaluation={"block_length": 1})):
            s = base_spec()
            change(s)
            self.assertTrue(validate(s)[1])
        self.assertTrue(validate("not a spec")[1])
        self.assertTrue(validate({})[1])

    def test_label_overlap_is_derived_not_configurable(self):
        s = base_spec()                       # horizon 7, daily decisions: overlap of 6 rows
        self.assertEqual(overlap_rows(normalize(s)), 6)
        s["data"]["step"] = 7                 # non-overlapping decisions
        self.assertEqual(overlap_rows(normalize(s)), 0)
        s["evaluation"] = {"purge_gap": 0}    # there is no switch to turn the purge off
        self.assertIn("unknown field", validate(s)[1][0])

    def test_llm_origin_requires_model_and_prompt_hash(self):
        s = base_spec()
        s["provenance"] = {"origin": "llm", "generator": "idea-batch-1"}
        self.assertTrue(validate(s)[1])
        s["provenance"].update(model="deepseek-v4.1-flash-1017", prompt_sha256="a" * 64)
        self.assertEqual(validate(s)[1], [])

    def test_compute_identity_ignores_labels_and_text(self):
        a, b = base_spec(), base_spec()
        b.update(title="another title", question="Asked differently?")
        b["provenance"] = {"origin": "human", "generator": "owner"}
        b["features"][0]["name"] = "renamed"
        b["signal"]["feature"] = "renamed"
        b["features"].append({"name": "unused", "source": "f5", "transforms": []})
        na, nb = normalize(a), normalize(b)
        self.assertNotEqual(spec_id(na), spec_id(nb))
        self.assertEqual(compute_id(na), compute_id(nb))
        self.assertEqual(concept_key(na), concept_key(nb))
        c = base_spec()
        c["position"]["value"] = 0.25         # a different computation, the same concept
        nc = normalize(c)
        self.assertNotEqual(compute_id(na), compute_id(nc))
        self.assertEqual(concept_key(na), concept_key(nc))

    def test_product_and_feature_order_do_not_change_identity(self):
        pair = next(s for s in search.grid("FAM", "world") if s["signal"]["kind"] == "product")
        swapped = copy.deepcopy(pair)
        swapped["signal"]["features"].reverse()
        swapped["features"].reverse()
        self.assertEqual(compute_id(normalize(pair)), compute_id(normalize(swapped)))


class PolicyTest(unittest.TestCase):
    def test_policy_is_proposed_and_names_existing_protected_files(self):
        policy = P.load()
        self.assertIn("PROPOSED", policy["status"])
        root = Path(P.__file__).resolve().parent.parent
        for path in policy["protected_paths"] + policy["optimizable_paths"]:
            self.assertTrue((root / path).is_file(), path)
        self.assertEqual(len(P.protected_fingerprint(policy)), 64)
        self.assertEqual(len(P.compute_fingerprint()), 64)

    def test_levels_bind_zones_and_confirmation_needs_preregistration(self):
        policy = P.load()
        n = normalize(base_spec())
        self.assertEqual(P.check(n, policy, "explore"), [])
        s = base_spec()
        s["data"]["zone"] = "reserve"
        self.assertTrue(any("may not use zone" in e for e in P.check(normalize(s), policy, "explore")))
        s["evidence_level"] = "confirmatory"
        errors = P.check(normalize(s), policy, "evaluate")
        self.assertTrue(any("preregistration" in e for e in errors))
        s["preregistration"] = {"candidate": "b" * 64, "alpha": 0.4, "readout": "one readout"}
        self.assertTrue(any("alpha" in e for e in P.check(normalize(s), policy, "evaluate")))

    def test_reserve_grade_depends_on_origin(self):
        self.assertEqual(P.reserve_grade("programmatic", "fixed"), "R1")
        for origin, mode in (("llm", "fixed"), ("human", "fixed"), ("programmatic", "adaptive")):
            self.assertEqual(P.reserve_grade(origin, mode), "R0")


class LegacyExposureTest(unittest.TestCase):
    def test_every_registered_study_has_an_exposure_entry(self):
        import json
        root = Path(P.__file__).resolve().parent.parent
        registry = json.loads((root / "RESEARCH_REGISTRY.json").read_bytes())
        ids = ({s["id"] for s in registry["studies"]}
               | {s["id"] for s in registry["new_study_policy"]["new_studies"]}
               | {s["id"] for s in registry["prospective"]})
        exposure = legacy_exposure()
        known = {e["id"] for e in exposure["entries"]}
        self.assertEqual(ids - known, set(), "add an exposure entry for every new registry id")
        for e in exposure["entries"]:
            self.assertIn(e["late_block"], exposure["late_block_codes"])
        late = {e["id"] for e in exposure["entries"] if e["late_block"] == "outcomes_scored"}
        self.assertEqual(late, {"CPI-001", "BUY-001", "public-knowledge"})
        by_id = {s["id"]: s for s in registry["studies"]}
        for e in exposure["entries"]:
            if e["kind"] == "legacy_family":           # quoted, not paraphrased
                self.assertEqual(e["outcome_period"], by_id[e["id"]]["evaluation_period"])
                self.assertEqual(e["enumerated"], len(by_id[e["id"]]["comparison_families"]))


class TransformTest(unittest.TestCase):
    def test_every_transform_is_causal_and_never_fills_gaps(self):
        rng = np.random.default_rng(1)
        x = np.abs(rng.standard_normal(300)) + 0.5
        x[40:45] = np.nan
        params = {"k": 3, "w": 20, "lo": -0.5, "hi": 0.5}
        for op, spec in F.REGISTRY.items():
            t = {"op": op, **{name: params[name] for name, *_ in spec}}
            full = F.apply(x, t)
            for cut in (60, 150, 299):
                part = F.apply(x[:cut], t)
                self.assertTrue(np.array_equal(full[:cut], part, equal_nan=True), (op, cut))
            self.assertGreaterEqual(int(np.isnan(full).sum()), 5 + F.lookback(t), op)
            self.assertTrue(np.isnan(full[:F.lookback(t)]).all(), op)

    def test_rolling_statistics_match_definitions(self):
        x = np.arange(1.0, 11.0)
        self.assertTrue(np.allclose(F.apply(x, {"op": "rmean", "w": 3})[2:], x[2:] - 1))
        self.assertTrue(np.allclose(F.apply(x, {"op": "zscore", "w": 5})[4:], 2 / np.std(x[:5], ddof=1)))
        self.assertTrue(np.allclose(F.apply(x, {"op": "rank", "w": 5})[4:], 1.0))
        self.assertTrue(np.isnan(F.apply(np.ones(10), {"op": "zscore", "w": 5})).all())
        self.assertTrue(np.allclose(F.apply(x, {"op": "logret", "k": 1})[1:], np.log(x[1:] / x[:-1])))


class ZoneTest(unittest.TestCase):
    def test_explore_snapshot_physically_lacks_protected_rows(self):
        ds = toy_dataset()
        zones = zone_manifest("toy", 300, 380)
        with tempfile.TemporaryDirectory() as tmp:
            materialize(ds, zones, "explore", Path(tmp) / "explore")
            materialize(ds, zones, "evaluate", Path(tmp) / "protected")
            with np.load(Path(tmp) / "explore" / "toy" / "data.npz") as z:
                self.assertEqual(int(z["t"].max()), 299)
                self.assertEqual({len(z[k]) for k in z.files}, {300})
            part, manifest = Broker(Path(tmp) / "explore", "explore").dataset("toy")
            self.assertEqual((len(part.t), manifest["view"], manifest["zones"]["id"]),
                             (300, "explore", zones["id"]))
            self.assertEqual(len(Broker(Path(tmp) / "protected", "evaluate").dataset("toy")[0].t), 380)
            with self.assertRaises(AccessError):      # safeguard: wrong snapshot for the role
                Broker(Path(tmp) / "protected", "explore").dataset("toy")
            with self.assertRaises(AccessError):
                Broker(Path(tmp) / "explore", "explore").dataset("other")
            with self.assertRaises(AccessError):
                Broker(Path(tmp) / "explore", "explore").dataset("../protected/toy")

    def test_tampered_snapshot_is_refused(self):
        ds = toy_dataset()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "toy"
            materialize(ds, zone_manifest("toy", 300), "explore", tmp)
            with np.load(folder / "data.npz") as z:
                arrays = {k: z[k].copy() for k in z.files}
            arrays["c_close"][10] *= 1.01
            np.savez(folder / "data.npz", **arrays)
            with self.assertRaises(AccessError):
                load(folder)

    def test_dataset_requires_declared_availability(self):
        ds = toy_dataset()
        meta = copy.deepcopy(ds.meta)
        del meta["columns"]["f0"]["availability_lag"]
        with self.assertRaises(ValueError):
            Dataset("toy", ds.t, ds.columns, meta)
        with self.assertRaises(ValueError):
            Dataset("toy", ds.t[::-1].copy(), ds.columns, ds.meta)
        self.assertEqual(ds.content_sha256, toy_dataset().content_sha256)
        with self.assertRaises(ValueError):
            zone_manifest("toy", 300, 300)


if __name__ == "__main__":
    unittest.main()
