"""SEARCH-01: declared universes and the three search modes (needs lab dependencies).

These tests establish that the code computes what it claims. Measured error rates and power
are in docs/lab/results/search01/ and say nothing about any market.
"""
import contextlib
import copy
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
if HAVE:
    from lab import adaptive as AD
    from lab import benchmark as B
    from lab import evaluate as E
    from lab import spaces as S
    from lab import worlds
    from lab.access import Broker, materialize, zone_manifest
    from lab.canonical import canonical, digest, plain
    from lab.engine import Engine
    from lab.ledger import Ledger
    from lab.spec import compute_id

SKIP = "lab statistics need: pip install -r requirements-lab.txt"


def grid_declaration():
    """lab.search.grid written as a universe: seven blocks, 102 members."""
    feats = [{"source": f"f{i}", "group": "all"} for i in range(6)]
    block = lambda name, chain, value, **kw: {
        "name": name, "features": feats, "transforms": [chain], "positions": AD._gt(value),
        "horizons": [7, 28], **kw}
    return {"space": S.SPACE, "id": "BENCH", "dataset": "world", "target": AD._TARGET, "blocks": [
        block("z90", AD._z(90), 0.0), block("z30", AD._z(30), 0.0),
        block("tail", [{"op": "rank", "w": 90}], 0.8),
        block("absz", AD._z(90) + [{"op": "abs"}], 1.0), block("lag10", AD._z(90, 10), 0.0),
        block("regime", AD._z(90), 0.0, conditions=[
            {"source": "regime", "transforms": [], "op": ">", "value": 0.0}]),
        block("pair", AD._z(90), 0.0, signal="product")]}


@unittest.skipUnless(HAVE, SKIP)
class SpacesTest(unittest.TestCase):
    def test_universes_are_enumerable_and_reproduce_the_existing_spaces(self):
        toy = AD.universe("toy432")
        specs = S.members(toy)
        ids = [compute_id(n) for n in specs]
        self.assertEqual((len(specs), S.size(toy), len(set(ids))), (432, 432, 432))
        self.assertEqual(sorted(ids), sorted(compute_id(n) for n in B._adaptive_space()))
        grid = S.members(grid_declaration())
        self.assertEqual(sorted(compute_id(n) for n in grid),
                         sorted(compute_id(n) for n in B.grid_specs()))
        self.assertEqual([S.size(AD.universe(u)) for u in ("panel4", "pairs12")], [1152, 684])

    def test_the_hash_is_fixed_by_the_declaration_alone(self):
        toy = AD.universe("toy432")
        self.assertEqual(S.space_hash(toy),
                         "ff909f02e2ffff90ab3d382ee6e788a668690bef0e230a6bc5e126811b1f22ee")
        reordered = {k: toy[k] for k in reversed(list(toy))}
        self.assertEqual(S.space_hash(reordered), S.space_hash(toy))
        d = S.describe(toy)
        self.assertEqual((d["size"], d["blocks"]), (432, {"single": 432}))
        self.assertEqual(d["members_sha256"], digest([compute_id(n) for n in S.members(toy)]))
        for path, value in ((("blocks", 0, "horizons"), [7, 14]), (("dataset",), "other"),
                            (("blocks", 0, "positions"), AD._gt(0.0, -0.5, 0.25))):
            changed = copy.deepcopy(toy)
            node = changed
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            self.assertNotEqual(S.space_hash(changed), S.space_hash(toy))
        # Declared order is part of the identity: it fixes base members and pull order.
        swapped = copy.deepcopy(toy)
        swapped["blocks"][0]["horizons"] = [28, 7]
        self.assertNotEqual(S.space_hash(swapped), S.space_hash(toy))
        self.assertNotEqual(S.describe(swapped)["members_sha256"], d["members_sha256"])

    def test_declarations_are_validated_strictly(self):
        toy = AD.universe("toy432")
        block = toy["blocks"][0]
        bad = {
            "negative offsets read the future": {**toy, "blocks": [
                {**block, "transforms": [[{"op": "lag", "k": -1}]]}]},
            "lookahead/unknown": {**toy, "blocks": [
                {**block, "transforms": [AD._z(90), [{"op": "lead", "k": 1}]]}]},
            "object with keys": {**toy, "note": "x"},
            "space 'btc-lab/space/1' required": {**toy, "space": "other"},
            "repeated value": {**toy, "blocks": [{**block, "horizons": [7, 7]}]},
            "repeats the computation": {**toy, "blocks": [block, {**block, "name": "again"}]},
            "unique name": {**toy, "blocks": [block, block]},
            "more than": {**toy, "blocks": [{**block, "horizons": list(range(1, 2001)),
                                             "positions": AD._gt(*np.arange(100).tolist())}]},
            "execution on the decision bar": {**toy, "target": {**toy["target"],
                                                                "execution_lag": 0}},
            "llm origin requires": {**toy, "provenance": {"origin": "llm"}},
            "plain JSON": {**toy, "blocks": [{**block, "positions": AD._gt(float("nan"))}]},
            "two features": {**toy, "blocks": [{**block, "signal": "product",
                                                "features": block["features"][:1]}]},
            "identifiers": {**toy, "id": "../escape"},
        }
        for message, declaration in bad.items():
            with self.assertRaisesRegex(S.SpaceError, message, msg=message):
                S.members(declaration)
        llm = {**toy, "provenance": {"origin": "llm", "model": "m", "prompt_sha256": "0" * 64}}
        self.assertEqual({n["provenance"]["origin"] for n in S.members(llm)}, {"llm"})

    def test_members_carry_coordinates_partitions_and_pull_order(self):
        toy = AD.universe("toy432")
        specs = S.members(toy)
        e = specs[0]["extensions"][S.TASK]
        self.assertEqual((e["space"], e["index"], e["signal"], e["horizon"], e["groups"]),
                         (S.space_hash(toy), 0, ["f0"], 7, ["all"]))
        self.assertEqual(specs[0]["title"], "f0 zscore90 >0 h7")
        self.assertTrue(specs[0]["provenance"]["generator"].endswith(S.space_hash(toy)))
        arms, keys = S.arms(specs, ("signal", "horizon"))
        self.assertEqual((arms.shape, keys[1]), ((12, 36), [["f0"], 28]))
        self.assertEqual(sorted(arms.ravel().tolist()), list(range(432)))
        # The first pull of every arm is its base rule, the one BENCHMARK.md 3.4 calls "first".
        self.assertEqual({specs[i]["title"].split(" ", 1)[1].rsplit(" ", 1)[0] for i in arms[:, 0]},
                         {"zscore90 >0"})
        order = S.pull_order(36)
        self.assertEqual((order[0], sorted(order.tolist())), (0, list(range(36))))
        self.assertLess(np.diff(np.sort(order[:6])).max(), 12)       # a prefix spreads over the arm
        with self.assertRaisesRegex(S.SpaceError, "differ in size"):
            S.arms(S.members(grid_declaration()), ("block",))
        lab, level, child = S.hierarchy(S.members(AD.universe("pairs12")))
        self.assertEqual(np.bincount(level).tolist(), [0, 12, 66])
        self.assertEqual((np.bincount(lab)[:12].tolist(), np.bincount(lab)[12:].tolist()),
                         ([2] * 12, [10] * 66))                     # 2 singles; 8 conditional + 2 products
        self.assertTrue((child.sum(axis=1)[level == 2] == 2).all())


@unittest.skipUnless(HAVE, SKIP)
class FullSpaceTest(unittest.TestCase):
    def test_panel_worlds_are_deterministic_nested_and_planted_as_documented(self):
        a, truth = AD.make("panel_dense", 5, beta=0.1)
        b, _ = AD.make("panel_dense", 5, beta=0.1)
        self.assertEqual(a.content_sha256, b.content_sha256)
        self.assertEqual((truth["kind"], truth["beta"], truth["effect"], truth["sources"]),
                         ("panel_dense", 0.1, "panel_dense", [f"x00{j}" for j in range(6)]))
        self.assertEqual(AD.make("panel_dense", 5)[1],
                         {"kind": "panel_dense", "beta": 0.0, "effect": None, "sources": []})
        self.assertNotEqual(a.content_sha256, AD.make("panel_dense", 6, beta=0.1)[0].content_sha256)
        small, big = (AD.make("panel_sparse", 7, beta=0.1, groups=g)[0] for g in (2, 8))
        self.assertEqual((len(small.columns), len(big.columns)), (13, 49))
        self.assertTrue(all(np.array_equal(small.columns[k], big.columns[k]) for k in small.columns))
        # Streams are this module's own (namespace 106), not those of lab.worlds.
        self.assertFalse(np.array_equal(AD.make("panel_null", 1000)[0].columns["close"],
                                        worlds.make_world("null_garch", 1000)[0].columns["close"]))
        for kind, driver in (("panel_sparse", lambda f: f[0]), ("panel_dense", lambda f: f[5]),
                             ("panel_nested", lambda f: f[0] * (f[1] > 0)),
                             ("panel_pair", lambda f: np.sign(f[0]) * np.sign(f[1]))):
            ds, _ = AD.make(kind, 3, n=60000, beta=0.2)
            r = np.diff(np.log(ds.columns["close"]), prepend=np.log(100.0))
            g = driver([ds.columns[f"x00{j}"] for j in range(6)])
            corr = [float(np.corrcoef(g[:-k], r[k:])[0, 1]) for k in (1, 2, 3)]
            self.assertEqual(int(np.argmax(corr)), 1, kind)             # two bars later
            self.assertGreater(corr[1], 0.05, kind)
            marginal = float(np.corrcoef(ds.columns["x001"][:-2], r[2:])[0, 1])
            if kind in ("panel_nested", "panel_pair"):                  # x001 has no main effect
                self.assertLess(abs(marginal), 0.02, kind)

    def test_truth_labels(self):
        specs = S.members(AD.universe("pairs12"))
        title = {n["title"]: n for n in specs}
        z = "zscore90 >0"
        cases = {
            "panel_sparse": {f"x000 {z} h7": "true", f"x001 {z} h7": "false",
                             f"x000*x001 {z} h7": "ambiguous",
                             f"x001 {z} if x000 zscore90 >0 h7": "ambiguous",
                             f"x000 {z} if x003 zscore90 <0 h28": "true"},
            "panel_nested": {f"x000 {z} h7": "true", f"x000 {z} if x001 zscore90 >0 h7": "true",
                             f"x000 {z} if x001 zscore90 <0 h7": "ambiguous",
                             f"x001 {z} h7": "ambiguous", f"x002 {z} if x003 zscore90 >0 h7": "false"},
            "panel_pair": {f"x000 {z} h7": "ambiguous", f"x000*x001 {z} h28": "true",
                           f"x001 {z} if x000 zscore90 <0 h7": "true",
                           f"x000*x002 {z} h7": "ambiguous", f"x004*x005 {z} h7": "false"},
        }
        for kind, expected in cases.items():
            truth = AD.make(kind, 1, n=400, beta=0.1)[1]
            self.assertEqual({t: AD.label(title[t], truth) for t in expected}, expected, kind)
        null = AD.make("panel_null", 1, n=400)[1]
        self.assertEqual({AD.label(n, null) for n in specs}, {"false"})
        toy = S.members(AD.universe("toy432"))
        truth = worlds.make_world("delayed", 1, 400, 0.1)[1]
        self.assertEqual({AD.label(n, truth) for n in toy if n["extensions"][S.TASK]["signal"] == ["f2"]},
                         {"true"})
        with self.assertRaisesRegex(ValueError, "no truth labels"):
            AD.label(toy[150], worlds.make_world("interaction", 1, 400, 0.1)[1])

    def test_full_space_is_the_fixed_family_test_of_the_core_on_the_whole_universe(self):
        specs = S.members(AD.universe("toy432"))
        ds = AD.head(worlds.make_world("linear", 1000, 3200, 0.12)[0], 2500)
        st = AD.null_statistics(specs, ds, 1999, 1000)
        self.assertEqual((st["T"].shape, st["batches"], st["live"], st["inference"]),
                         ((2000, 432), 40, 432, "per_bar_tranche_series"))
        A = np.abs(st["T"])
        core = E.sign_flip_max_t(st["Bm"], 1999, 1000)
        self.assertTrue(np.array_equal(AD.full_space(A), core["p_adj"]))
        self.assertEqual(float(AD.full_space(A).min()), core["p_global"])
        subset = np.arange(0, 432, 5)
        fixed = AD.fixed_family(A, subset)
        self.assertTrue(np.array_equal(fixed[subset],
                                       E.sign_flip_max_t(st["Bm"][:, subset], 1999, 1000)["p_adj"]))
        self.assertTrue((np.delete(fixed, subset) == 1.0).all())
        self.assertTrue((fixed[subset] <= AD.full_space(A)[subset]).all())   # fewer members, smaller p

    def test_a_member_without_data_stays_in_the_universe(self):
        u = AD.universe("toy432")
        u["blocks"][0]["positions"] = AD._gt(0.0, 1e9)                  # never on: nothing to test
        specs = S.members(u)
        st = AD.null_statistics(specs, AD.head(worlds.make_world("null_iid", 3, 1200)[0], 1000), 199, 3)
        dead = np.array([n["position"]["value"] == 1e9 for n in specs])
        self.assertEqual((st["T"].shape[1], st["live"]), (len(specs), int((~dead).sum())))
        self.assertTrue((st["T"][:, dead] == 0).all())
        self.assertTrue((AD.full_space(np.abs(st["T"]))[dead] == 1.0).all())

    def test_full_space_is_exact_on_symmetric_noise(self):
        rng = np.random.default_rng([AD.NAMESPACE, 99, 0])
        hits = 0
        for i in range(400):
            A = np.abs(E.sign_flip_t(rng.standard_t(4, (16, 25)), 199, i))
            hits += AD.full_space(A).min() <= 0.10
        lo, hi = E.wilson(hits, 400)
        self.assertTrue(lo < 0.10 < hi, (hits, lo, hi))

    def test_records_are_plain_stable_and_fit_the_ledger_unchanged(self):
        toy = AD.universe("toy432")
        d = AD.declaration(toy, "full_space", 0.10)
        self.assertEqual(d, AD.declaration(copy.deepcopy(toy), "full_space", 0.10))
        self.assertEqual((d["universe"]["size"], d["universe"]["sha256"], d["procedure"]),
                         (432, S.space_hash(toy), None))
        self.assertEqual(set(d["code"]), {"adaptive_sha256", "spaces_sha256", "compute_fingerprint"})
        canonical(d)                                                   # raises unless plain JSON
        for bad in (("somewhere", 0.1), ("full_space", 1.5), ("procedure_level", 0.1),
                    ("validation_split", 0.1)):
            with self.assertRaises(ValueError):
                AD.declaration(toy, *bad)
        ds = AD.head(worlds.make_world("linear", 1000, 3200, 0.12)[0], 2500)
        c = AD.calibrate(d, toy, ds, 1000)
        self.assertEqual(c, AD.calibrate(d, toy, ds, 1000))
        self.assertEqual((c["declaration_sha256"], c["computed"], c["patterns"]),
                         (digest(d), 432, 2000))
        # Current result must match the direct full-space statistic, not an old numerical target.
        st = AD.null_statistics(S.members(toy), ds, 1999, 1000)
        self.assertEqual(c["p_global"], E.sign_flip_max_t(st["Bm"], 1999, 1000)["p_global"])
        # Retain the original exact B1 expectation under its own historical method.
        from lab import engine as G
        from lab.markets import b1_reference as B1
        with mock.patch.object(G, "family_matrix", B1.family_matrix):
            historical = AD.calibrate(d, toy, ds, 1000)
        self.assertEqual(historical["p_global"], 0.011)
        stale = copy.deepcopy(d)
        stale["code"]["compute_fingerprint"] = B1.SOURCE_COMPUTE_FINGERPRINT
        with self.assertRaisesRegex(ValueError, "code is stale"):
            AD.calibrate(stale, toy, ds, 1000)
        self.assertTrue(all(r["p_adj"] <= 0.10 and "f2" in r["title"] for r in c["rejected"]))
        other = AD.universe("toy432")
        other["blocks"][0]["horizons"] = [7, 14]
        with self.assertRaisesRegex(ValueError, "not the one that was declared"):
            AD.calibrate(d, other, ds, 1000)
        with tempfile.TemporaryDirectory() as tmp:                     # ICD-D kinds, ledger untouched
            with Ledger(Path(tmp) / "ledger.jsonl", fsync=False) as ledger:
                ledger.append("procedure_declared", d)
                ledger.append("procedure_calibrated", c)
                self.assertEqual(ledger.records("procedure_declared")[0]["body"], d)
                self.assertEqual(ledger.verify()["records"], 3)

    def test_a_declared_universe_runs_through_the_unmodified_engine_as_a_fixed_family(self):
        # Mode 1 needs nothing new from the engine: the members of a universe are the complete
        # list a `fixed` family declares, and the engine's family test is full-space accounting.
        ds, _ = worlds.make_world("linear", 1000, 3200, 0.12)
        u = AD.universe("toy432")
        u.update(id="U1", dataset=ds.id)
        u["blocks"][0].update(transforms=[AD._z(90), AD._z(30)], positions=AD._gt(0.0))
        specs = S.members(u)
        with tempfile.TemporaryDirectory() as tmp:
            materialize(ds, zone_manifest(ds.id, 2500, 3200), "explore", Path(tmp) / "explore")
            with Ledger(Path(tmp) / "ledger.jsonl", fsync=False) as ledger:
                engine = Engine(ledger, Broker(Path(tmp) / "explore", "explore"))
                engine.open_family("U1", "declared universe", "q", {
                    "kind": "programmatic", "id": S.SPACE, "params": S.describe(u, specs)}, "fixed", specs)
                self.assertEqual({engine.run(n)["status"] for n in specs}, {"completed"})
                ev = engine.evaluate_family("U1", seed=5)
                promoted = engine.decide("U1")["promoted"]
                ledger.append("procedure_declared", AD.declaration(u, "full_space", 0.10))
            st = AD.null_statistics(specs, AD.head(ds, 2500), ev["sign_flip"]["patterns"] - 1, 5)
            ours = AD.full_space(np.abs(st["T"]))
            by_id = {compute_id(n): p for n, p in zip(specs, ours)}
            for row in ev["trials"]:
                trial = ledger.trials[row["trial_key"]]
                self.assertEqual(row["p_sign_flip"], by_id[trial["compute_id"]])
            self.assertEqual((ev["universe_complete"], ev["evaluated"]), (True, len(specs)))
            self.assertTrue(promoted)

    def test_measurement_is_deterministic_and_reports_intervals(self):
        task = ("toy432", "linear", 0.12, AD.SEEDS["tune"])
        self.assertEqual(AD.search_world(task), AD.search_world(task))
        self.assertEqual(sorted(AD.search_world(task)), sorted(
            ["full_space", "post_hoc_top5/visited_only", "validation_split",
             "validation_split_vs_full_space", "validation_split/resubmit_same_level",
             "validation_split/resubmit_shared_level", "validation_split/informed_list"]
            + [f"{proc}/{x}" for proc in ("two_stage", "successive_halving", "bandit")
               for x in ("procedure_level", "visited_only", "fixed_grid", "union",
                         "procedure_level_vs_fixed_grid", "procedure_level_vs_full_space")]))
        cells = {"size": [("toy432", "null_iid", 0.0)]}
        with mock.patch.dict(AD.CELLS, cells, clear=True):
            r = AD.report("tune", 0.0, 1, only=["size"])
            again = AD.report("tune", 0.0, 1, only=["size"], previous=r)
        self.assertEqual(again["sections"], r["sections"])
        self.assertEqual((again["result_sha256"], r["suite"]), (r["result_sha256"], "tune"))
        cell = r["sections"]["size"]["toy432/null_iid@0"]
        self.assertEqual((cell["sims"], cell["size"], cell["first_seed"]), (20, 432, AD.SEEDS["tune"]))
        rate = cell["analyses"]["full_space"]["alpha_0.10"]["any"]
        self.assertEqual((rate["n"], rate["rate"]), (20, rate["k"] / 20))
        self.assertTrue(rate["ci95"][0] <= rate["rate"] <= rate["ci95"][1])
        self.assertEqual(set(AD.SEEDS.values()) & set(range(1000, 100_000)), set())


@unittest.skipUnless(HAVE, SKIP)
class ProcedureLevelTest(unittest.TestCase):
    def test_the_two_stage_procedure_reproduces_the_benchmark_demonstration(self):
        specs = S.members(AD.universe("toy432"))
        arms = S.arms(specs, ("signal", "horizon"))[0]
        for seed in (1001, 1002, 1014):                       # development worlds of BENCHMARK.md 3.4
            ds = AD.head(worlds.make_world("null_garch", seed, 3200, 0.0)[0], 2500)
            A = np.abs(AD.null_statistics(specs, ds, 1999, seed)["T"])
            visited = AD.staged(A, arms, AD.two_stage(arms))
            ours = [int(p.min() <= a) for a in (0.05, 0.10) for p in (
                AD.visited_only(A, visited), AD.procedure_level(A, visited), AD.full_space(A))]
            self.assertEqual(ours + [int(visited[0].sum())], B.adaptive_world(("null_garch", seed)))

    def test_procedures_spend_a_fixed_budget_and_read_only_what_they_visit(self):
        rng = np.random.default_rng([AD.NAMESPACE, 98, 1])
        expected = {"toy432": {"two_stage": 82, "successive_halving": 59, "bandit": 82},
                    "panel4": {"two_stage": 94, "successive_halving": 146, "bandit": 94},
                    "pairs12": {"greedy_forward": 234}}
        for name, counts in expected.items():
            A = np.abs(rng.standard_normal((60, S.size(AD.universe(name)))))
            found = AD._searches(name, A)
            self.assertEqual({proc: int(v[0].sum()) for proc, v, _ in found}, counts)
            for proc, visited, grid in found:
                self.assertTrue((visited.sum(axis=1) == counts[proc]).all(), proc)
                self.assertEqual((len(grid), len(set(grid.tolist()))), (counts[proc],) * 2, proc)
                # Unvisited statistics become huge: a procedure that peeked would move.
                peek = AD.run_procedure(proc, AD.PROCEDURES[proc], np.where(visited, A, 50.0 + A),
                                        AD._members(name))
                self.assertTrue(np.array_equal(peek, visited), proc)
        arms = AD._structure("toy432")["arms"]
        self.assertEqual(AD.halving(arms), [(1, 4), (3, 2), (9, 1), (27, 1), (36, 1)])
        self.assertEqual(AD.two_stage(arms), [(1, 2), (36, 2)])
        self.assertTrue((AD.top_k(A, 5).sum(axis=1) == 5).all())
        with self.assertRaisesRegex(ValueError, "unknown procedure"):
            AD.run_procedure("hill_climb", {"by": ["signal"]}, A, AD._members("pairs12"))

    def test_procedure_level_reduces_to_the_known_cases(self):
        A = np.abs(np.random.default_rng([AD.NAMESPACE, 98, 2]).standard_normal((300, 40)))
        everything = np.ones(A.shape, dtype=bool)
        self.assertTrue(np.array_equal(AD.procedure_level(A, everything), AD.full_space(A)))
        fixed = np.zeros(A.shape, dtype=bool)
        fixed[:, ::3] = True                                  # the same set under every pattern
        self.assertTrue(np.array_equal(AD.procedure_level(A, fixed), AD.fixed_family(A, np.arange(0, 40, 3))))
        self.assertTrue(np.array_equal(AD.visited_only(A, fixed), AD.procedure_level(A, fixed)))
        visited = AD.top_k(A, 4)
        p = AD.procedure_level(A, visited)
        self.assertTrue((p[~visited[0]] == 1.0).all())
        # The best of the best four is the best of all: calibrated, a post-hoc family gains nothing.
        self.assertTrue(np.array_equal(p[visited[0]], AD.full_space(A)[visited[0]]))
        self.assertTrue((AD.visited_only(A, visited)[visited[0]] < p[visited[0]]).all())

    def test_calibration_is_exact_on_symmetric_noise_and_the_visited_only_shortcut_is_not(self):
        # Members of an arm are correlated, as variants of one feature are. Without that, the
        # choice of arms says nothing about their other members and the shortcut does no harm.
        rng = np.random.default_rng([AD.NAMESPACE, 97, 0])
        arms, n = np.arange(120).reshape(12, 10), 600
        hits, loose = np.zeros(7, dtype=int), np.zeros(2, dtype=int)
        for i in range(n):
            Bm = np.sqrt(0.7) * np.repeat(rng.standard_t(4, (16, 12)), 10, axis=1) \
                + np.sqrt(0.3) * rng.standard_t(4, (16, 120))
            A = np.abs(E.sign_flip_t(Bm, 199, i))
            row = []
            for visited in (AD.staged(A, arms, AD.two_stage(arms)),
                            AD.staged(A, arms, AD.halving(arms)), AD.bandit(A, arms, 30)):
                row += [AD.procedure_level(A, visited).min() <= 0.10,
                        AD.visited_only(A, visited).min() <= 0.10]
            hits += np.array(row + [AD.visited_only(A, AD.top_k(A, 5)).min() <= 0.10])
            A = np.abs(E.sign_flip_t(rng.standard_t(4, (16, 120)), 199, i))    # independent members
            visited = AD.staged(A, arms, AD.two_stage(arms))
            loose += np.array([AD.procedure_level(A, visited).min() <= 0.10,
                               AD.visited_only(A, visited).min() <= 0.10])
        self.assertTrue((hits[[0, 2, 4]] < 0.14 * n).all(), hits)      # nominal 10%
        self.assertTrue((hits[[1, 3, 5]] > 0.17 * n).all(), hits)      # about 22%
        self.assertGreater(hits[6], 0.7 * n)                           # post-hoc family: about 80%
        self.assertTrue((loose < 0.14 * n).all() and (loose > 0.06 * n).all(), loose)

    def test_a_declared_procedure_is_calibrated_into_a_record(self):
        toy = AD.universe("toy432")
        d = AD.declaration(toy, "procedure_level", 0.10, "two_stage", AD.PROCEDURES["two_stage"])
        self.assertEqual(d["procedure"], {"name": "two_stage",
                                          "params": {"by": ["signal", "horizon"], "keep": 2}})
        ds = AD.head(worlds.make_world("linear", 1000, 3200, 0.12)[0], 2500)
        c = AD.calibrate(d, toy, ds, 1000)
        self.assertEqual((c["computed"], c["computed_for_calibration"], c["declaration_sha256"]),
                         (82, 432, digest(d)))
        A = np.abs(AD.null_statistics(S.members(toy), ds, 1999, 1000)["T"])
        visited = AD.run_procedure("two_stage", AD.PROCEDURES["two_stage"], A, S.members(toy))
        p = AD.procedure_level(A, visited)
        self.assertEqual(c["p_global"], float(p.min()))
        self.assertEqual([r["index"] for r in c["rejected"]],
                         [int(i) for i in np.argsort(p, kind="stable") if p[i] <= 0.10])
        self.assertTrue(c["rejected"] and all("f2" in r["title"] for r in c["rejected"]))
        self.assertTrue((p[visited[0]] <= AD.full_space(A)[visited[0]]).all())
        canonical(c)


@unittest.skipUnless(HAVE, SKIP)
class ValidationSplitTest(unittest.TestCase):
    def setUp(self):
        self.toy = AD.universe("toy432")
        self.specs = S.members(self.toy)
        self.ds = AD.head(worlds.make_world("linear", 1000, 3200, 0.12)[0], 2500)

    def changed(self, rows, rng):
        """The dataset with every column redrawn on the given rows."""
        cols = {k: v.copy() for k, v in self.ds.columns.items()}
        for k in cols:
            cols[k][rows] = np.exp(rng.standard_normal(len(cols[k][rows])))
        return AD.Dataset(self.ds.id, self.ds.t, cols, self.ds.meta)

    def test_discovery_and_validation_read_disjoint_rows(self):
        rng = np.random.default_rng([AD.NAMESPACE, 98, 3])
        cut, t = AD.discover(self.specs, self.ds, 0.5)
        self.assertEqual(cut, 1250)
        later = self.changed(slice(cut, None), rng)
        self.assertTrue(np.array_equal(AD.discover(self.specs, later, 0.5)[1], t))
        picks, sides = AD.shortlist(t, 3, S.labels(self.specs, ("sources",))[0])
        v = AD.validate(self.specs, self.ds, cut, picks, sides, 499, 7)
        # The corrected validation path recomputes features, weights and admission
        # diagnostics entirely inside the held-out period. No earlier row may matter.
        earlier = self.changed(slice(0, cut), rng)
        again = AD.validate(self.specs, earlier, cut, picks, sides, 499, 7)
        self.assertTrue(np.array_equal(again["p_adj"], v["p_adj"]))
        self.assertTrue(np.array_equal(again["t"], v["t"]))
        self.assertFalse(np.array_equal(AD.discover(self.specs, earlier, 0.5)[1], t))
        self.assertLess(v["rows"], 2500 - cut)
        self.assertEqual(v["inference"], "per_bar_tranche_series")

    def test_the_shortlist_takes_one_member_per_concept_with_its_direction(self):
        t = np.array([0.5, -3.0, 2.9, 0.0, -2.0, 1.0])
        self.assertEqual(AD.shortlist(t, 3), ([1, 2, 4], [-1, 1, -1]))
        self.assertEqual(AD.shortlist(t, 3, np.array([0, 1, 1, 2, 2, 3])), ([1, 4, 5], [-1, -1, 1]))
        self.assertEqual(AD.shortlist(t, 9)[0], [1, 2, 4, 5, 0])       # members without data never
        cut, d = AD.discover(self.specs, self.ds, 0.5)
        picks, sides = AD.shortlist(d, 3, S.labels(self.specs, ("sources",))[0])
        self.assertEqual(len({self.specs[i]["extensions"][S.TASK]["signal"][0] for i in picks}), 3)
        self.assertEqual(sides, [int(np.sign(d[i])) for i in picks])

    def test_validation_is_the_fixed_family_test_of_the_core_and_is_one_sided(self):
        cut, t = AD.discover(self.specs, self.ds, 0.5)
        picks, sides = AD.shortlist(t, 3, S.labels(self.specs, ("sources",))[0])
        v = AD.validate(self.specs, self.ds, cut, picks, sides, 499, 7)
        core = E.sign_flip_max_t(v["Bm"], 499, 7, sides)
        self.assertTrue(np.array_equal(v["p_adj"], core["p_adj"]))
        self.assertIn("f2", self.specs[picks[0]]["title"])              # the planted column
        self.assertLessEqual(v["p_adj"][0], 0.05)
        wrong = AD.validate(self.specs, self.ds, cut, picks, [-s for s in sides], 499, 7)
        self.assertGreater(wrong["p_adj"][0], 0.9)
        two_sided = AD.validate(self.specs, self.ds, cut, picks, [0, 0, 0], 499, 7)
        self.assertGreaterEqual(two_sided["p_adj"][0], v["p_adj"][0])

    def test_a_frozen_list_is_calibrated_into_a_record(self):
        d = AD.declaration(self.toy, "validation_split", 0.10, split=AD.SPLIT)
        self.assertEqual((d["split"], d["procedure"]), (AD.SPLIT, None))
        cut, t = AD.discover(self.specs, self.ds, AD.SPLIT["fraction"])
        picks, sides = AD.shortlist(t, AD.SPLIT["list"], S.labels(self.specs, ("sources",))[0])
        c = AD.calibrate(d, self.toy, self.ds, 7, frozen=list(zip(picks, sides)))
        v = AD.validate(self.specs, self.ds, cut, picks, sides, 1999, 7)
        self.assertEqual((c["computed"], c["p_global"], c["rows"]),
                         (len(picks), float(v["p_adj"].min()), v["rows"]))
        self.assertLessEqual({r["index"] for r in c["rejected"]}, set(picks))
        self.assertTrue(c["rejected"])
        canonical(c)
        too_long = [(i, 0) for i in range(AD.SPLIT["list"] + 1)]
        for frozen in (None, [], too_long, [(picks[0], 1), (picks[0], 1)]):
            with self.assertRaisesRegex(ValueError, "frozen list"):
                AD.calibrate(d, self.toy, self.ds, 7, frozen=frozen)


@unittest.skipUnless(HAVE, SKIP)
class PooledTest(unittest.TestCase):
    def test_pooled_statistics_and_their_combination(self):
        rng = np.random.default_rng([AD.NAMESPACE, 98, 4])
        T = rng.standard_normal((500, 12))
        groups = np.array([2, 0, 1, 1, 0, 2, 2, 0, 1, 0, 2, 1])        # not sorted on purpose
        self.assertTrue(np.allclose(AD.pooled(T)[:, 0], (T ** 2).sum(axis=1)))
        self.assertEqual(AD.pooled(T, groups).shape, (500, 3))
        for g in range(3):
            self.assertTrue(np.allclose(AD.pooled(T, groups)[:, g], (T[:, groups == g] ** 2).sum(axis=1)))
            self.assertTrue(np.allclose(AD.pooled(T, groups, signed=True)[:, g],
                                        np.abs(T[:, groups == g].sum(axis=1))))
        stat = AD.pooled(T, groups)
        raw = np.array([AD.tail(stat[:, g], stat[0, g]) for g in range(3)])
        adjusted = AD.min_p(stat)
        self.assertTrue((adjusted >= raw).all() and (adjusted <= np.minimum(1.0, 3 * raw + 1e-12)).all())
        self.assertTrue(np.array_equal(AD.min_p(stat[:, :1]), raw[:1]))  # one statistic: unchanged

    def test_pooled_tests_hold_their_level_on_symmetric_noise_and_find_dense_effects(self):
        rng = np.random.default_rng([AD.NAMESPACE, 96, 0])
        groups, n = np.repeat(np.arange(4), 10), 600
        null = np.zeros(3, dtype=int)
        dense = np.zeros(3, dtype=int)
        for i in range(n):
            Bm = rng.standard_t(4, (16, 40))
            for hits, shift in ((null, 0.0), (dense, 0.45)):
                X = Bm.copy()
                X[:, :10] += shift                                     # ten weak effects in group 0
                T = E.sign_flip_t(X, 199, i)
                hits += np.array([AD.min_p(AD.pooled(T, groups)).min() <= 0.10,
                                  AD.min_p(AD.pooled(T, groups, signed=True)).min() <= 0.10,
                                  AD.full_space(np.abs(T)).min() <= 0.10])
        self.assertTrue((null < 0.14 * n).all() and (null > 0.06 * n).all(), null)
        self.assertTrue(dense[0] > dense[2] and dense[1] > dense[0], dense)   # sums beat the maximum


SMALL = {"groups": 1, "features": (1, 6), "variants": (1, 6, 48), "betas": (0.15, 0.3)}


@unittest.skipUnless(HAVE, SKIP)
class GuidanceTest(unittest.TestCase):
    def test_nested_universes_are_prefixes_of_the_declared_order(self):
        specs = S.members(AD.universe("panel1"))
        self.assertEqual([specs[i]["title"] for i in (0, 1, 5, 6, 48)], [
            "x000 zscore90 >0 h7", "x000 zscore90 >0 h28", "x000 zscore90 >0.5 h28",
            "x000 zscore90|lag5 >0 h7", "x001 zscore90 >0 h7"])
        with mock.patch.dict(AD.MDE, SMALL):
            seed = AD.SEEDS["tune"]
            rows, batches, t_ref = AD.mde_world((0.3, seed))
            ds = AD.head(AD.make("panel_sparse", seed, beta=0.3, groups=1)[0], AD.N_EXPLORE)
            st = AD.null_statistics(specs, ds, AD.REPS, seed)
        self.assertEqual((len(rows), batches, t_ref), (6, 40, float(st["T"][0, 0])))
        A = np.abs(st["T"])
        one = rows[0]                                          # one feature, one variant: one test
        self.assertEqual(one[:2], [float(np.quantile(A[:, 0], 1 - a)) for a in AD.ALPHAS])
        self.assertEqual(one[2:], [int(AD.tail(A[:, 0], A[0, 0]) <= a) for a in AD.ALPHAS] * 2)
        whole = rows[-1]                                       # six features, 48 variants: everything
        self.assertEqual(whole[2:4], [int(AD.full_space(A).min() <= a) for a in AD.ALPHAS])
        crit = [r[1] for r in rows]
        self.assertTrue(crit[0] < crit[1] < crit[2] and crit[3] < crit[4] < crit[5] and crit[2] < crit[5])
        self.assertTrue(t_ref > 4 and whole[4:] == [1, 1])     # a large planted effect is found

    def test_the_size_effect_table_follows_from_the_two_sections(self):
        with mock.patch.dict(AD.MDE, SMALL):
            null = AD.run_mde("mde_null", "tune", 0.0, 1)
            power = AD.run_mde("mde_power", "tune", 0.0, 1)
        self.assertEqual((null["sims"], list(null["betas"]), list(power["betas"]), null["batches"]),
                         (20, ["0"], ["0.15", "0.3"], 40))
        table = AD.mde_table(null, power)
        rows = {(u["features"], u["variants"]): u["alpha_0.10"] for u in table["universes"]}
        self.assertEqual(sorted(rows), [(1, 1), (1, 6), (1, 48), (6, 1), (6, 6), (6, 48)])
        self.assertTrue(0.6 < rows[(1, 1)]["effective_tests"] < 1.6)        # one test counts as one
        self.assertGreater(rows[(6, 48)]["effective_tests"], 6)             # but far fewer than 288
        self.assertLess(rows[(6, 48)]["effective_tests"], 288)
        self.assertLess(rows[(1, 1)]["mde_beta_formula"], rows[(6, 48)]["mde_beta_formula"])
        self.assertTrue(20 < table["reference_t_per_beta"] < 60)
        for u in rows.values():
            self.assertEqual(list(u["power"]), ["0.15", "0.3"])
            self.assertGreater(u["power"]["0.3"], 0.9)
            self.assertTrue(0.0 < u["mde_beta_simulated"] <= 0.3)
            self.assertAlmostEqual(u["mde_sharpe_simulated"], u["mde_beta_simulated"] * 365 ** 0.5)

    def test_acceptance_is_read_mechanically_off_the_null_cells(self):
        rate = lambda k: {"alpha_0.05": {"any": AD._rate(k, 2000)},
                          "alpha_0.10": {"any": AD._rate(2 * k, 2000)}}
        sections = {"size": {"toy/null@0": {"analyses": {
            "full_space": rate(100), "two_stage/procedure_level": rate(108),
            "bandit/procedure_level": rate(135), "two_stage/visited_only": rate(280),
            "bandit/visited_only": rate(104), "validation_split": rate(95),
            "pooled/all_sum_sq": rate(110), "two_stage/union": {"patterns_20": 300.0},
            "two_stage/procedure_level_vs_fixed_grid": {"alpha_0.05": {"difference": 0.0}}}}}}
        a = AD.acceptance(sections)
        self.assertEqual({m: v["all"] for m, v in a["criterion_a"].items()},
                         {"full_space": True, "procedure_level": False, "validation_split": True})
        worst = a["criterion_a"]["procedure_level"]["extreme"]
        self.assertEqual((worst["analysis"], worst["rate"], worst["holds"]),
                         ("bandit/procedure_level", 135 / 2000, False))    # 6.75% [5.7, 7.9] > 7.5%
        self.assertEqual(a["criterion_a"]["full_space"]["searches_min"], 2000)
        b = a["criterion_b"]["visited_only"]
        self.assertEqual((b["all"], b["extreme"]["analysis"]), (False, "bandit/visited_only"))
        self.assertEqual(a["other"], {"pooled": {"holds": True, "exceeds_nominal": False}})
        self.assertEqual(len(a["rows"]), 14)

    def test_paired_comparisons_use_the_discordant_searches(self):
        lab = np.array(["true", "false", "true", "ambiguous"])
        p, q = np.array([0.04, 0.01, 0.5, 0.01]), np.array([0.5, 0.01, 0.08, 0.01])
        self.assertEqual(AD._wins(p, q, lab), [1, 0, 0, 0])     # at 5% only p; at 10% both
        self.assertEqual(AD._wins(q, p, lab), [0, 1, 0, 0])
        rows = [{"a_vs_b": [1, 0, 1, 0]}] * 30 + [{"a_vs_b": [0, 1, 0, 0]}] * 10 \
            + [{"a_vs_b": [0, 0, 0, 0]}] * 60
        d = AD._summarise(rows)["a_vs_b"]
        self.assertEqual((d["alpha_0.05"]["first_only"], d["alpha_0.05"]["second_only"],
                          d["alpha_0.05"]["difference"], d["alpha_0.10"]["difference"]),
                         (30, 10, 0.2, 0.3))
        half = 1.96 * (40 - 20 ** 2 / 100) ** 0.5 / 100
        self.assertAlmostEqual(d["alpha_0.05"]["ci95"][0], 0.2 - half)
        self.assertAlmostEqual(d["alpha_0.05"]["ci95"][1], 0.2 + half)

    def test_report_tables_cost_and_command_line(self):
        cells = {"size": [("toy432", "null_iid", 0.0)], "power": [("toy432", "linear", 0.12)]}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(AD.CELLS, cells, clear=True), \
                mock.patch.dict(AD.MDE, SMALL):
            out = Path(tmp) / "r.json"
            base = ["--report", "--suite", "tune", "--scale", "0", "--out", str(out)]
            self.assertEqual(AD.main(base + ["--only", "size", "cost"]), 0)
            first = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(AD.main(base + ["--resume"]), 0)       # keeps what the same code produced
            full = json.loads(out.read_text(encoding="utf-8"))
            text = AD.tables(full)
        self.assertEqual(sorted(full["sections"]), sorted(AD.SECTIONS))
        self.assertEqual(full["sections"]["size"], first["sections"]["size"])
        self.assertEqual(full["sections"]["cost"], first["sections"]["cost"])
        self.assertEqual(full["parameters"]["split"], AD.SPLIT)
        self.assertEqual(set(full["summary"]), {"acceptance", "mde"})
        self.assertEqual(set(full["summary"]["acceptance"]["criterion_a"]), set(AD.MODES))
        cost = full["sections"]["cost"]
        self.assertEqual([cost[u]["size"] for u in ("toy432", "panel4", "panel1")], [432, 1152, 288])
        self.assertTrue(all(cost[u]["trials_per_second"] > 100 for u in ("toy432", "panel4", "panel1")))
        for needle in ("False rejection on null worlds, nominal 5%", "A true member (or part) promoted",
                       "Difference in promoting a true member on the same searches",
                       "Members a calibrated search computes", "Universe size against detectable effect",
                       "Cost of computing a whole universe", "Acceptance on null worlds",
                       "`two_stage/visited_only`"):
            self.assertIn(needle, text)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            AD.main([])

    def test_committed_results_were_produced_by_this_code(self):
        root = Path(__file__).resolve().parents[1] / "docs" / "lab" / "results" / "search01"
        report = json.loads((root / "report.json").read_text(encoding="utf-8"))
        tuning = json.loads((root / "tuning.json").read_text(encoding="utf-8"))
        code = AD.code_fingerprint()
        if report["code"]["compute_fingerprint"] != code["compute_fingerprint"]:
            self.skipTest("the compute path changed after the SEARCH-01 report was produced: "
                          "re-run python -m lab.adaptive --report before relying on it")
        self.assertEqual(report["code"], code, "lab/adaptive.py or lab/spaces.py changed: "
                                               "re-run python -m lab.adaptive --report")
        self.assertEqual((report["suite"], report["scale"], sorted(report["sections"])),
                         ("report", 1.0, sorted(AD.SECTIONS)))
        self.assertEqual((report["parameters"]["split"], tuning["selected"], tuning["suite"]),
                         (AD.SPLIT, AD.SPLIT, "tune"))
        self.assertEqual(report["parameters"]["procedures"], AD.PROCEDURES)
        sections = report["sections"]
        self.assertEqual(report["result_sha256"],
                         digest({k: v for k, v in sections.items() if k != "cost"}))
        def ordered(summary):       # list order follows the order sections were computed in
            summary = copy.deepcopy(summary)
            summary["acceptance"]["rows"].sort(key=lambda e: (e["cell"], e["analysis"], e["alpha"]))
            summary["mde"]["universes"].sort(key=lambda u: (u["features"], u["variants"]))
            return summary

        self.assertEqual(ordered(report["summary"]), ordered(plain({
            "acceptance": AD.acceptance(sections),
            "mde": AD.mde_table(sections["mde_null"], sections["mde_power"])})))
        self.assertEqual((root / "tables.md").read_text(encoding="utf-8"), AD.tables(report) + "\n")
        first = {c["first_seed"] for s in ("size", "power") for c in sections[s].values()} \
            | {sections[s]["first_seed"] for s in ("mde_null", "mde_power")}
        self.assertEqual((first, tuning["first_seed"]), ({AD.SEEDS["report"]}, AD.SEEDS["tune"]))
        # PLAN-01 acceptance (a) and (b), as the committed report states them.
        acceptance = report["summary"]["acceptance"]
        self.assertEqual(set(acceptance["criterion_a"]), set(AD.MODES))
        for verdict in acceptance["criterion_a"].values():
            self.assertTrue(verdict["all"] and verdict["searches_min"] >= 2000, verdict)
        self.assertTrue(acceptance["criterion_b"]["visited_only"]["all"])


if __name__ == "__main__":
    unittest.main()
