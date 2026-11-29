"""Snapshot builder (lab.pit.build): zones, permissions and DATA-01 acceptance (a) to (e).

(a) a snapshot built from data truncated at a cut equals the full snapshot up to the cut;
(b) on revised data the latest-value panel differs from the as-of panel and fails (a);
(c) a restricted source cannot enter an exploration snapshot;
(d) snapshot hashes do not depend on the platform (anchored here by fixed hashes);
(e) gaps and late starts remain NaN.
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from lab.access import AccessError, Broker, load, zone_manifest
from lab.canonical import canonical
from lab.pit import fixtures as X
from lab.pit.build import build, calendar_times, check_plan, check_spec, write, zone_plan
from lab.pit.registry import Registry
from lab.pit.selfcheck import ANCHORS
from lab.pit.store import Store, StoreError

HAVE = all(importlib.util.find_spec(m) for m in ("scipy", "statsmodels"))
REPO = Path(__file__).resolve().parents[1]
NAN = float("nan")
# Anchors of acceptance (d). Produced on Linux; every platform that runs this file must agree.
LITERAL_EXPLORE, LITERAL_EVALUATE = ANCHORS["literal_explore"], ANCHORS["literal_evaluate"]
MARKET_EVALUATE = ANCHORS["market_evaluate"]


def same(a, b):
    return bool(np.array_equal(a, b, equal_nan=True))


def truncated_copy(store, folder, cut):
    """A physically separate store holding only what was knowable at `cut`."""
    return X.copy_store(store, folder, cut=cut)


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.registry = X.registry()


class LiteralPanelTest(Case):
    """The hand-written store: every cell is predicted by reading the records."""

    def setUp(self):
        super().setUp()
        self.store, self.spec, self.plan = X.literal_store(self.root / "store")

    def test_the_whole_panel_is_what_reading_the_records_by_hand_gives(self):
        ds, zones = build(self.store, self.registry, self.spec, self.plan, "evaluate")
        self.assertEqual(ds.t.tolist(), list(range(5, 100, 5)))
        self.assertEqual((zones["explore_end"], zones["reserve_end"]), (60, 100))
        px = [100.0 + t / 8.0 for t in range(5, 100, 5)]
        px[7] = px[8] = NAN                                   # bars 40 and 45 were never recorded
        level = [NAN, NAN, 1.0, 1.0, 2.0, 2.0, 2.0, 2.0, 0.1, -0.30000000000000004, 1e-300, 1e-300,
                 123456789.12345679, -0.0, 5e-324, 5e-324, 5e-324, 5e-324, 1.7976931348623157e308]
        level_v1 = [NAN, NAN, 1.0, 1.0, 2.0, 2.0, 2.0, NAN, 0.1] + [NAN] * 10
        for name, expected in (("px", px), ("level", level), ("level_v1", level_v1)):
            self.assertEqual(ds.columns[name].tobytes(), np.array(expected, dtype="<f8").tobytes(), name)
        self.assertEqual(ds.meta["columns"], {
            "px": {"availability_lag": 0, "pit": "synthetic", "role": "price"},
            "level": {"availability_lag": 0, "pit": "synthetic", "role": "feature"},
            "level_v1": {"availability_lag": 0, "pit": "synthetic", "role": "feature"}})

    def test_snapshot_hashes_are_the_recorded_ones(self):
        explore = build(self.store, self.registry, self.spec, self.plan, "explore")[0]
        evaluate = build(self.store, self.registry, self.spec, self.plan, "evaluate")[0]
        self.assertEqual(explore.t.tolist(), list(range(5, 60, 5)))
        self.assertEqual((explore.content_sha256, evaluate.content_sha256), (LITERAL_EXPLORE, LITERAL_EVALUATE))

    def test_a_written_snapshot_is_an_ordinary_lab_snapshot(self):
        for view, folder in (("explore", "explore"), ("evaluate", "protected")):
            manifest = write(self.store, self.registry, self.spec, self.plan, view, self.root / folder)
            ds, loaded = load(self.root / folder / "pit-literal")
            self.assertEqual(loaded, json.loads(canonical(manifest)))
            self.assertEqual((manifest["view"], manifest["zones"]), (view, self.plan["effective"]))
            self.assertEqual(ds.content_sha256, manifest["content_sha256"])
        explorer = Broker(self.root / "explore", "explore").dataset("pit-literal")[0]
        self.assertEqual(int(explorer.t[-1]), 55)
        with self.assertRaises(AccessError):
            Broker(self.root / "protected", "explore").dataset("pit-literal")
        evaluator = Broker(self.root / "protected", "evaluate").dataset("pit-literal")[0]
        for name, col in explorer.columns.items():
            self.assertEqual(col.tobytes(), evaluator.columns[name][:len(col)].tobytes())

    def test_the_explore_snapshot_cannot_be_changed_by_anything_knowable_later(self):
        before = build(self.store, self.registry, self.spec, self.plan, "explore")[0].content_sha256
        cap = self.store.add_capture({"sha256": "cd" * 32, "source": "syn-agency", "retrieved_at": 900,
                                      "url": "synthetic://later"})
        late = [{"obs_time": o, "known_at": k, "value": v, "grade": "synthetic", "definition": "v1", "capture": cap}
                for o, k, v in ((10, 56, 99.0), (30, 56, 99.0), (40, 57, 99.0), (55, 59, 99.0), (1, 500, 99.0))]
        self.store.append("lit.level", late)
        self.store.add_definition("lit.level", "v3", "a later redefinition", [])
        self.assertEqual(build(self.store, self.registry, self.spec, self.plan, "explore")[0].content_sha256, before)
        self.store.append("lit.level", [{**late[0], "known_at": 55}])       # knowable at the last bar
        self.assertNotEqual(build(self.store, self.registry, self.spec, self.plan, "explore")[0].content_sha256, before)

    def test_metadata_records_provenance_and_the_zone_plan(self):
        ds = build(self.store, self.registry, self.spec, self.plan, "explore")[0]
        pit = ds.meta["pit"]
        self.assertEqual((pit["clock"], pit["spec"], pit["zones"]), ("utc_seconds", self.spec, self.plan))
        level = pit["columns"]["level"]
        self.assertEqual((level["series"], level["source"], level["domain"], level["licence"], level["unit"]),
                         ("lit.level", "syn-agency", "macro", "public", "index points"))
        self.assertEqual(level["definitions"]["v2"]["venues"], ["venue-a", "venue-b"])
        self.assertEqual((level["records"], pit["columns"]["level_v1"]["records"]), (8, 7))
        self.assertEqual(level["records_sha256"], self.store.truncated(55).rows("lit.level").digest())


class TruncationTest(Case):
    """Acceptance (a) and (b) through the builder."""

    def test_a_snapshot_from_truncated_data_equals_the_full_snapshot_up_to_the_cut(self):
        compared = 0
        for seed in range(120):
            store, spec, plan = X.random_store(self.root / f"s{seed}", seed)
            g = X.rng(X.STREAM_TEST, 10_000 + seed)
            calendar = calendar_times(spec["calendar"])
            full = build(store, self.registry, spec, plan, "evaluate")[0]
            for cut in g.integers(int(calendar[0]), int(calendar[-1]) + 30, size=3).tolist():
                part = build(store.truncated(cut), self.registry, spec, plan, "evaluate")[0]
                self.assertEqual(part.t.tobytes(), full.t.tobytes())
                upto = full.t <= cut
                for name in full.columns:
                    self.assertTrue(same(full.columns[name][upto], part.columns[name][upto]), (seed, cut, name))
                compared += int(upto.sum()) * len(full.columns)
                # The stronger form: on the bars up to the cut the two snapshots are the same
                # object, metadata and hash included.
                n = int((calendar <= cut).sum())
                if n:
                    prefix = {**spec, "calendar": {**spec["calendar"], "n": n}}
                    a = build(store, self.registry, prefix, plan, "evaluate")[0]
                    b = build(store.truncated(cut), self.registry, prefix, plan, "evaluate")[0]
                    self.assertEqual(a.content_sha256, b.content_sha256)
                    self.assertEqual(a.meta, b.meta)
        self.assertGreater(compared, 20000)

    def test_a_physically_truncated_store_gives_the_same_snapshot(self):
        for seed in range(20):
            store, spec, plan = X.random_store(self.root / f"s{seed}", seed)
            calendar = calendar_times(spec["calendar"])
            cut = int(calendar[len(calendar) // 2]) + seed % 3
            prefix = {**spec, "calendar": {**spec["calendar"], "n": int((calendar <= cut).sum())}}
            copy = truncated_copy(store, self.root / f"t{seed}", cut)
            self.assertEqual(build(copy, self.registry, prefix, plan, "evaluate")[0].content_sha256,
                             build(store, self.registry, prefix, plan, "evaluate")[0].content_sha256)

    def test_each_view_is_the_same_bars_of_every_wider_view(self):
        for seed in range(40):
            store, spec, plan = X.random_store(self.root / f"s{seed}", seed)
            explore = build(store, self.registry, spec, plan, "explore")[0]
            evaluate = build(store, self.registry, spec, plan, "evaluate")[0]
            self.assertTrue((explore.t < plan["effective"]["explore_end"]).all())
            if plan["effective"]["reserve_end"] is not None:
                self.assertTrue((evaluate.t < plan["effective"]["reserve_end"]).all())
            n = len(explore.t)
            self.assertEqual(evaluate.t[:n].tobytes(), explore.t.tobytes())
            for name, col in explore.columns.items():
                self.assertTrue(same(col, evaluate.columns[name][:n]))

    def test_on_revised_data_only_the_as_of_panel_survives_truncation(self):
        """Acceptance (b): the monthly series of the market fixture is revised and rebased."""
        days = 240
        store = X.market_store(self.root / "m", 3, days)
        spec, plan = X.market_spec(days), X.market_plan(days)
        calendar = calendar_times(spec["calendar"])
        full = build(store, self.registry, spec, plan, "evaluate")[0]
        rows = store.rows("macro.index.1m")
        max_age = store.series("macro.index.1m")["max_age"]

        def naive(r, times):
            idx = X.naive_latest_index(r.known_at, r.obs_time, times, max_age)
            out = np.full(len(times), np.nan)
            out[idx >= 0] = r.value[idx[idx >= 0]]
            return out

        times = full.t
        self.assertFalse(same(naive(rows, times), full.columns["macro"]))
        asof_fails = naive_fails = 0
        cuts = calendar[20:len(times):7].tolist()
        for cut in cuts:
            part = build(store.truncated(cut), self.registry, spec, plan, "evaluate")[0]
            upto = times <= cut
            asof_fails += not same(part.columns["macro"][upto], full.columns["macro"][upto])
            naive_fails += not same(naive(rows.known_by(cut), times)[upto], naive(rows, times)[upto])
        self.assertEqual(asof_fails, 0)
        self.assertGreater(naive_fails, len(cuts) // 2)


class GapTest(Case):
    """Acceptance (e): nothing is filled."""

    def setUp(self):
        super().setUp()
        self.days = 240
        self.store = X.market_store(self.root / "m", 5, self.days)
        self.spec, self.plan = X.market_spec(self.days), X.market_plan(self.days)
        self.ds = build(self.store, self.registry, self.spec, self.plan, "evaluate")[0]

    def test_late_starts_gaps_and_withdrawn_values_stay_empty(self):
        t, chain, close = self.ds.t, self.ds.columns["chain"], self.ds.columns["close"]
        rows = self.store.rows("chain.metric.1w")
        self.assertTrue(np.isnan(chain[t < rows.known_at.min()]).all())
        self.assertGreater(int((t < rows.known_at.min()).sum()), 60)             # a late start
        after = t >= rows.known_at.min()
        self.assertTrue(np.isnan(chain[after]).any() and np.isfinite(chain[after]).any())
        price = self.store.rows("px.close.1d")
        recorded = set(price.obs_time[~np.isnan(price.value)].tolist())
        withdrawn = set(price.obs_time[np.isnan(price.value)].tolist())
        self.assertEqual(len(withdrawn), 1)
        for bar, value in zip(t.tolist(), close.tolist()):
            self.assertEqual(np.isfinite(value), bar in recorded and bar not in withdrawn, bar)
        self.assertEqual(int(np.isnan(close).sum()), 4)                         # 3 outage days, 1 withdrawn

    def test_a_weekly_value_is_never_stretched_over_a_hole(self):
        t, chain = self.ds.t, self.ds.columns["chain"]
        rows = self.store.rows("chain.metric.1w")
        max_age = self.store.series("chain.metric.1w")["max_age"]
        for bar, value in zip(t.tolist(), chain.tolist()):
            known = rows.obs_time[rows.known_at <= bar]
            self.assertEqual(np.isfinite(value), bool(len(known)) and bar - int(known.max()) <= max_age)
        runs = np.diff(np.flatnonzero(np.diff(np.concatenate([[0], np.isnan(chain[t >= rows.known_at.min()]), [0]]))))[::2]
        # Four missing weeks: the value before the hole is valid for 10 days, the one after it is
        # 35 days younger and known 2.25 days after its week, so bars 11 to 37 are empty.
        self.assertEqual(int(runs.max()), 27)

    def test_every_cell_is_a_copy_of_a_stored_value(self):
        for c in self.spec["columns"]:
            stored = self.store.rows(c["series"]).value
            cells = self.ds.columns[c["name"]]
            self.assertLessEqual(set(cells[~np.isnan(cells)].tolist()), set(stored[~np.isnan(stored)].tolist()))

    def test_a_definition_that_is_not_accepted_never_enters_a_column(self):
        both, v1 = self.ds.columns["macro"], self.ds.columns["macro_v1"]
        rows = self.store.rows("macro.index.1m")
        v2_values = set(rows.only(["v2"]).value.tolist())
        v1_values = set(rows.only(["v1"]).value.tolist())
        self.assertFalse(v2_values & v1_values)
        self.assertLessEqual(set(v1[~np.isnan(v1)].tolist()), v1_values)
        self.assertTrue(set(both[~np.isnan(both)].tolist()) & v2_values)
        last_v1 = int(rows.only(["v1"]).obs_time.max())
        stale = self.ds.t > last_v1 + self.store.series("macro.index.1m")["max_age"]
        self.assertTrue(stale.any() and np.isnan(v1[stale]).all() and np.isfinite(both[stale]).any())
        with self.assertRaisesRegex(ValueError, "unknown definitions"):
            build(self.store, self.registry, {**self.spec, "columns": [X.column("m", "macro.index.1m", definitions=("v9",))]},
                  zone_plan("pit-market", {"macro": (1, None)}), "evaluate")

    def test_a_price_is_never_carried_into_a_later_bar(self):
        spec = {**self.spec, "columns": [X.column("close", "px.close.1d", "price", max_age=None)]}
        plan = zone_plan("pit-market", {"price": (X.T0 + 100 * X.DAY, None)})
        build(self.store, self.registry, spec, plan, "explore")
        wide = Store.create(self.root / "wide")
        cap = wide.add_capture({"sha256": "ef" * 32, "source": "syn-exchange", "retrieved_at": 1, "url": "synthetic://w"})
        wide.add_series(X.series_entry("px.close.1d", "syn-exchange", "price", "USD per BTC", X.DAY, X.DAY, "generated"))
        wide.append("px.close.1d", [{"obs_time": X.T0 + X.DAY, "known_at": X.T0 + X.DAY, "value": 1.0,
                                     "grade": "synthetic", "definition": "v1", "capture": cap}])
        with self.assertRaisesRegex(ValueError, "below the bar spacing"):
            build(wide, self.registry, spec, plan, "explore")
        feature = {**spec, "columns": [X.column("close", "px.close.1d", "feature")]}
        self.assertEqual(int(np.isfinite(build(wide, self.registry, feature, plan, "explore")[0].columns["close"]).sum()), 2)
        with self.assertRaisesRegex(ValueError, "not extend"):
            build(wide, self.registry, {**spec, "columns": [X.column("close", "px.close.1d", max_age=X.DAY + 1)]}, plan, "explore")


class PermissionTest(Case):
    """Acceptance (c)."""

    def setUp(self):
        super().setUp()
        self.days = 60
        self.store = X.market_store(self.root / "m", 7, self.days, hourly=False)
        self.plan = zone_plan("pit-market", {"price": (X.T0 + 40 * X.DAY, X.T0 + 55 * X.DAY),
                                             "macro": (X.T0 + 40 * X.DAY, X.T0 + 55 * X.DAY)})

    def spec(self, series):
        return {"dataset": "pit-market", "calendar": {"start": X.T0 + X.DAY, "step": X.DAY, "n": self.days},
                "columns": [X.column("close", "px.close.1d", "price"), X.column("extra", series)]}

    def test_a_restricted_source_cannot_enter_a_snapshot(self):
        for series in ("held.rate.1d", "unchecked.gauge.1d"):
            for view in ("explore", "evaluate"):
                with self.assertRaises(AccessError, msg=(series, view)):
                    build(self.store, self.registry, self.spec(series), self.plan, view)
                with self.assertRaises(AccessError):
                    write(self.store, self.registry, self.spec(series), self.plan, view, self.root / "out")
        self.assertFalse((self.root / "out").exists())
        build(self.store, self.registry, self.spec("macro.index.1m"), self.plan, "explore")

    def test_the_refusal_comes_before_any_record_is_read(self):
        class Watched(Store):
            def rows(self, series_id):
                raise AssertionError(f"records of {series_id} were read")

            def truncated(self, cut):
                raise AssertionError("the store was opened for reading")

        watched = Watched(self.root / "m")
        with self.assertRaises(AccessError):
            build(watched, self.registry, self.spec("held.rate.1d"), self.plan, "explore")
        with self.assertRaisesRegex(AssertionError, "opened for reading"):
            build(watched, self.registry, self.spec("macro.index.1m"), self.plan, "explore")

    def test_permission_is_per_use_and_an_unknown_source_has_none(self):
        def with_uses(uses, licence="public"):
            entries = [dict(e) for e in X.SOURCES_SYNTHETIC]
            entries[1] = {**entries[1], "uses": uses, "licence": licence}
            return Registry(entries)

        spec = self.spec("macro.index.1m")
        build(self.store, with_uses(["explore"]), spec, self.plan, "explore")
        with self.assertRaises(AccessError):
            build(self.store, with_uses(["explore"]), spec, self.plan, "evaluate")
        with self.assertRaises(AccessError):
            build(self.store, with_uses(["evaluate", "measure", "model_context"]), spec, self.plan, "explore")
        with self.assertRaises(AccessError):
            build(self.store, Registry([e for e in X.SOURCES_SYNTHETIC if e["id"] != "syn-agency"]), spec, self.plan, "explore")
        for no_registry in (None, {}, X.SOURCES_SYNTHETIC):
            with self.assertRaises(AccessError):
                build(self.store, no_registry, spec, self.plan, "explore")
        real = [dict(e, synthetic=e["id"] != "syn-agency") for e in X.SOURCES_SYNTHETIC]
        with self.assertRaisesRegex(AccessError, "synthetic"):
            build(self.store, Registry(real), spec, self.plan, "explore")

    def test_the_licence_flag_limits_what_a_registry_may_grant(self):
        base = dict(X.SOURCES_SYNTHETIC[0])
        for change in ({"licence": "hold", "uses": ["measure"]}, {"licence": "unverified", "uses": ["explore", "measure"]},
                       {"licence": "unverified", "uses": ["model_context"]}, {"licence": "free"},
                       {"uses": ["explore", "evaluate"]}, {"uses": ["trade"]}, {"uses": "explore"},
                       {"licence_note": " "}, {"id": "Syn"}, {"synthetic": 1}):
            with self.assertRaises(ValueError, msg=str(change)):
                Registry([{**base, **change}])
        with self.assertRaises(ValueError):
            Registry([base, base])
        with self.assertRaises(ValueError):
            Registry([{**base, "note": "extra"}])
        registry = Registry([{**base, "licence": "unverified", "uses": ["measure"]}])
        self.assertEqual(registry.require("syn-exchange", "measure")["licence"], "unverified")
        for source, use in (("syn-exchange", "explore"), ("syn-exchange", "anything"), ("other", "measure"),
                            (None, "measure"), (["syn-exchange"], "measure")):
            with self.assertRaises(AccessError):
                registry.require(source, use)

    def test_a_registry_file_round_trips(self):
        path = self.root / "sources.json"
        path.write_bytes(canonical(self.registry.body()))
        self.assertEqual(Registry.load(path).id, self.registry.id)
        path.write_bytes(canonical({"registry": "other", "sources": []}))
        with self.assertRaises(ValueError):
            Registry.load(path)


class ZoneTest(Case):
    def test_domain_manifests_are_ordinary_zone_manifests_and_the_dataset_takes_the_earliest(self):
        plan = zone_plan("panel", {"price": (100, 200), "etf": (150, None), "macro": (120, 180)}, generation=2, note="n")
        self.assertEqual(plan["domains"]["macro"], zone_manifest("panel", 120, 180, 2, "domain:macro"))
        self.assertEqual(plan["effective"], zone_manifest("panel", 100, 180, 2, f"pit-zones:{plan['id']}"))
        self.assertIsNone(zone_plan("panel", {"a": (5, None), "b": (7, None)})["effective"]["reserve_end"])
        self.assertNotEqual(plan["id"], zone_plan("panel", {"price": (100, 200), "etf": (150, None), "macro": (121, 180)},
                                                  generation=2, note="n")["id"])
        self.assertEqual(check_plan(json.loads(canonical(plan))), plan)

    def test_malformed_and_altered_plans_are_refused(self):
        for args in (("panel", {}), ("panel", {"a": (5, 5)}), ("panel", {"a": (5, 4)}), ("panel", {"a": (5.0, None)}),
                     ("panel", {"a-b": (5, None)}), ("pa/nel", {"a": (5, None)}), ("panel", {"a": 5}),
                     ("panel", {"a": (True, None)})):
            with self.assertRaises(ValueError, msg=str(args)):
                zone_plan(*args)
        with self.assertRaises(ValueError):
            zone_plan("panel", {"a": (5, None)}, generation=0)
        plan = zone_plan("panel", {"price": (100, 200), "macro": (120, 180)})
        moved = json.loads(canonical(plan))
        moved["effective"]["explore_end"] = 150
        with self.assertRaisesRegex(ValueError, "does not match"):
            check_plan(moved)
        moved = json.loads(canonical(plan))
        moved["domains"]["price"]["explore_end"] = 150
        with self.assertRaisesRegex(ValueError, "does not match"):
            check_plan(moved)
        for broken in (None, {}, {"domains": {"a": 1}}):
            with self.assertRaises(ValueError):
                check_plan(broken)

    def test_a_plan_must_cover_exactly_the_domains_of_its_dataset(self):
        store, spec, plan = X.literal_store(self.root / "store")
        for domains in ({"price": (60, None)}, {"price": (60, None), "macro": (65, 100), "flow": (60, None)}):
            with self.assertRaisesRegex(ValueError, "exactly the data domains"):
                build(store, self.registry, spec, zone_plan("pit-literal", domains), "explore")
        with self.assertRaisesRegex(ValueError, "another dataset"):
            build(store, self.registry, spec, zone_plan("other", {"price": (60, None), "macro": (65, 100)}), "explore")
        with self.assertRaises(ValueError):
            build(store, self.registry, spec, None, "explore")
        with self.assertRaises(ValueError):
            build(store, self.registry, spec, plan, "prospective")
        with self.assertRaisesRegex(ValueError, "empty"):
            build(store, self.registry, spec, zone_plan("pit-literal", {"price": (5, None), "macro": (65, 100)}), "explore")

    def test_an_earlier_boundary_in_one_domain_shortens_every_column(self):
        store, spec, _ = X.literal_store(self.root / "store")
        ds, zones = build(store, self.registry, spec, zone_plan("pit-literal", {"price": (60, None), "macro": (30, 100)}), "explore")
        self.assertEqual((zones["explore_end"], ds.t.tolist()), (30, [5, 10, 15, 20, 25]))
        self.assertEqual(ds.meta["pit"]["columns"]["px"]["records"], 5)


class SpecTest(Case):
    def test_panel_specs_are_strict(self):
        store, spec, plan = X.literal_store(self.root / "store")
        self.assertEqual(check_spec(spec), spec)
        col = spec["columns"][0]
        bad = [{**spec, "extra": 1}, {**spec, "dataset": "a/b"}, {**spec, "columns": []},
               {**spec, "columns": [col, col]}, {**spec, "columns": [{**col, "definitions": []}]},
               {**spec, "columns": [{**col, "definitions": ["v2", "v1"]}]}, {**spec, "columns": [{**col, "role": "target"}]},
               {**spec, "columns": [{**col, "name": "has space"}]}, {**spec, "columns": [{**col, "max_age": -1}]},
               {**spec, "columns": [{**col, "min_grade": "unknown"}]}, {**spec, "columns": [{**col, "lag": 0}]},
               {**spec, "calendar": {"start": 0, "step": 0, "n": 5}}, {**spec, "calendar": {"start": 0, "step": 1, "n": 0}},
               {**spec, "calendar": {"times": [3, 3]}}, {**spec, "calendar": {"times": []}},
               {**spec, "calendar": {"start": 0.0, "step": 1, "n": 5}}, {**spec, "calendar": [1, 2, 3]}]
        for s in bad:
            with self.assertRaises(ValueError, msg=str(s)[:120]):
                check_spec(s)
        with self.assertRaises(StoreError):
            build(store, self.registry, {**spec, "columns": [{**col, "series": "no.such"}]}, plan, "explore")
        self.assertEqual(calendar_times({"times": [1, 4, 9]}).tolist(), [1, 4, 9])
        self.assertEqual(calendar_times({"start": -5, "step": 5, "n": 3}).dtype, np.int64)

    def test_an_irregular_calendar_is_served_as_of_each_of_its_bars(self):
        store, spec, plan = X.literal_store(self.root / "store")
        irregular = {**spec, "calendar": {"times": [11, 12, 23, 29, 30, 41, 47, 96]}, "columns": [spec["columns"][1]]}
        ds = build(store, self.registry, irregular, zone_plan("pit-literal", {"macro": (200, None)}), "explore")[0]
        self.assertEqual(ds.columns["level"].tobytes(),
                         np.array([NAN, 1.0, 2.0, 2.0, 2.0, NAN, -0.30000000000000004, 1.7976931348623157e308], "<f8").tobytes())


class GradeTest(Case):
    """Columns of real sources carry the weakest grade that supplied a cell."""

    def setUp(self):
        super().setUp()
        self.store = Store.create(self.root / "real")
        self.registry = Registry([{"id": "agency", "title": "Stand-in for a real agency", "licence": "public",
                                   "licence_note": "test double", "uses": X.ALL_USES, "synthetic": False}])
        self.old = self.store.add_capture({"sha256": "01" * 32, "source": "agency", "retrieved_at": 1000, "url": "test://bulk"})
        self.store.add_series(X.series_entry("a.level", "agency", "macro", "index", 10, 30, "release stamps", synthetic=False))
        self.plan = zone_plan("graded", {"macro": (1000, None)})

    def add(self, obs, known, grade, value=1.0):
        self.store.append("a.level", [{"obs_time": obs, "known_at": known, "value": value, "grade": grade,
                                       "definition": "v1", "capture": self.old}])

    def panel(self, min_grade=None, times=(15, 25, 35, 45)):
        spec = {"dataset": "graded", "calendar": {"times": list(times)},
                "columns": [X.column("level", "a.level", min_grade=min_grade)]}
        ds = build(self.store, self.registry, spec, self.plan, "explore")[0]
        return ds.columns["level"], ds.meta["columns"]["level"]["pit"]

    def test_the_column_grade_is_the_weakest_grade_in_use(self):
        self.assertEqual(self.panel()[1], "unknown")                     # an empty column proves nothing
        self.add(10, 12, "verified")
        self.assertEqual(self.panel()[1], "verified")
        self.add(20, 22, "assumed")
        self.assertEqual(self.panel()[1], "assumed")
        self.add(30, 32, "unknown")
        self.assertEqual(self.panel()[1], "unknown")
        self.assertEqual(self.panel(times=(15,))[1], "verified")        # later, weaker rows do not count
        self.add(40, 42, "verified", value=None)
        self.assertEqual(self.panel(times=(45,))[1], "unknown")         # a missing cell proves nothing either

    def test_min_grade_blanks_cells_and_never_substitutes_an_older_stronger_value(self):
        self.add(10, 12, "verified", 1.0)
        self.add(20, 22, "assumed", 2.0)
        self.add(30, 32, "verified", 3.0)
        cells, grade = self.panel("verified")
        self.assertEqual(grade, "verified")
        self.assertEqual(cells.tobytes(), np.array([1.0, NAN, 3.0, 3.0], "<f8").tobytes())
        cells, grade = self.panel("assumed")
        self.assertEqual((cells.tolist(), grade), ([1.0, 2.0, 3.0, 3.0], "assumed"))


class PortabilityTest(Case):
    """Acceptance (d), as far as one machine can show it."""

    def test_the_seeded_market_snapshot_has_the_recorded_hash(self):
        # Unlike the literal anchor this one also depends on numpy's integer stream.
        store = X.market_store(self.root / "m", 0, 240)
        ds = build(store, self.registry, X.market_spec(240), X.market_plan(240), "evaluate")[0]
        self.assertEqual(ds.content_sha256, MARKET_EVALUATE)

    def test_the_hash_does_not_depend_on_hash_seed_time_zone_or_directory(self):
        code = ("import sys, tempfile; from pathlib import Path; from lab.pit import fixtures as X; "
                "from lab.pit.build import build; d = tempfile.TemporaryDirectory(); "
                "s, spec, plan = X.literal_store(Path(d.name) / sys.argv[1]); "
                "print(build(s, X.registry(), spec, plan, 'evaluate')[0].content_sha256); d.cleanup()")
        seen = set()
        for hash_seed, zone, folder in (("0", "UTC", "a"), ("1", "Asia/Tokyo", "b"), ("4242", "America/New_York", "nested")):
            env = {**os.environ, "PYTHONHASHSEED": hash_seed, "TZ": zone, "PYTHONPATH": str(REPO)}
            out = subprocess.run([sys.executable, "-c", code, folder], cwd=self.root, env=env, capture_output=True,
                                 text=True, check=True)
            seen.add(out.stdout.strip())
        self.assertEqual(seen, {LITERAL_EVALUATE})

    def test_the_hash_does_not_depend_on_how_the_store_files_were_written(self):
        store, spec, plan = X.literal_store(self.root / "a")
        other = Store.create(self.root / "b")
        for sid in reversed(store.series_ids()):
            entry = store.series(sid)
            other.add_series({**entry, "definitions": {"v1": entry["definitions"]["v1"]}})
            for name, d in entry["definitions"].items():
                other.add_definition(sid, name, d["note"], d["venues"])
            for r in reversed(store.rows(sid).records()):
                other.add_capture(store.capture(r["capture"]))
                other.append(sid, [r])
        self.assertNotEqual((self.root / "a" / "records" / "s-lit.level.jsonl").read_bytes(),
                            (self.root / "b" / "records" / "s-lit.level.jsonl").read_bytes())
        self.assertEqual(build(other, self.registry, spec, plan, "evaluate")[0].content_sha256, LITERAL_EVALUATE)

    def test_no_wall_clock_or_local_time_enters_the_package(self):
        for path in sorted((REPO / "lab" / "pit").glob("*.py")):
            source = path.read_text(encoding="utf-8")
            for word in ("datetime", "import time", "localtime", "getlocale", "os.listdir", "glob("):
                self.assertNotIn(word, source, f"{path.name} uses {word}")


@unittest.skipUnless(HAVE, "lab statistics need: pip install -r requirements-lab.txt")
class EngineRoundTripTest(Case):
    """ICD-A unchanged: a synthetic world sent through the store and the builder is the same panel."""

    def test_a_world_passed_through_the_store_computes_identically(self):
        from lab import engine as G
        from lab import search, worlds
        from lab.spec import normalize

        world, _ = worlds.make_world("missing", 4, 700, 0.1)
        store = Store.create(self.root / "w")
        cap = store.add_capture({"sha256": "aa" * 32, "source": "syn-exchange", "retrieved_at": 10_000,
                                 "url": "synthetic://lab.worlds"})
        columns = []
        for name, col in world.columns.items():
            store.add_series(X.series_entry(f"w.{name}", "syn-exchange", "world", "units", 1, 0,
                                            "generated: known at its own bar"))
            store.append(f"w.{name}", [{"obs_time": int(t), "known_at": int(t), "value": float(v), "grade": "synthetic",
                                        "definition": "v1", "capture": cap}
                                       for t, v in zip(world.t, col) if np.isfinite(v)])
            columns.append(X.column(name, f"w.{name}", world.meta["columns"][name]["role"]))
        spec = {"dataset": "pit-world", "calendar": {"start": 0, "step": 1, "n": len(world.t)}, "columns": columns}
        plan = zone_plan("pit-world", {"world": (500, None)})
        manifest = write(store, self.registry, spec, plan, "evaluate", self.root / "protected")
        built = Broker(self.root / "protected", "evaluate").dataset("pit-world")[0]
        self.assertEqual(manifest["n_rows"], 700)
        self.assertEqual(built.meta["columns"], world.meta["columns"])
        self.assertTrue(np.isnan(world.columns["f0"]).any())
        for name, col in world.columns.items():
            self.assertEqual(built.columns[name].tobytes(),
                             np.where(np.isnan(col), np.nan, col).astype("<f8").tobytes(), name)
        for raw in search.grid("FAM", "pit-world")[:6]:
            n = normalize(raw)
            a, b = G.compute(n, world), G.compute(n, built)
            self.assertEqual(sorted(a), sorted(b))
            for key, value in a.items():
                if isinstance(value, np.ndarray):
                    self.assertTrue(same(value, b[key]), key)
                else:
                    self.assertEqual(value, b[key], key)

    def test_the_engine_runs_a_family_on_a_built_snapshot_as_on_a_plain_one(self):
        from lab import engine as G
        from lab import search, worlds
        from lab.access import Dataset, materialize
        from lab.ledger import Ledger

        world, _ = worlds.make_world("linear", 9, 900, 0.15)
        store = Store.create(self.root / "w")
        cap = store.add_capture({"sha256": "bb" * 32, "source": "syn-exchange", "retrieved_at": 10_000,
                                 "url": "synthetic://lab.worlds"})
        columns = []
        for name, col in world.columns.items():                 # daily bars on the UTC-seconds clock
            store.add_series(X.series_entry(f"w.{name}", "syn-exchange", "world", "units", X.DAY, 0,
                                            "generated: known at its own bar"))
            store.append(f"w.{name}", [{"obs_time": X.T0 + int(t) * X.DAY, "known_at": X.T0 + int(t) * X.DAY,
                                        "value": float(v), "grade": "synthetic", "definition": "v1", "capture": cap}
                                       for t, v in zip(world.t, col)])
            columns.append(X.column(name, f"w.{name}", world.meta["columns"][name]["role"]))
        spec = {"dataset": "pit-world", "calendar": {"start": X.T0, "step": X.DAY, "n": len(world.t)}, "columns": columns}
        end = X.T0 + 700 * X.DAY
        write(store, self.registry, spec, zone_plan("pit-world", {"world": (end, None)}), "explore", self.root / "built")
        plain = Dataset("pit-world", X.T0 + world.t * X.DAY, world.columns, world.meta)
        materialize(plain, zone_manifest("pit-world", end), "explore", self.root / "plain")
        specs = search.grid("PIT", "pit-world", ("f2", "f4"), (7,))
        outcomes = {}
        for name in ("built", "plain"):
            ledger = Ledger(self.root / f"{name}.jsonl")
            self.addCleanup(ledger.close)
            engine = G.Engine(ledger, Broker(self.root / name, "explore"))
            engine.open_family("PIT", "round trip", "q?", search.generator_descriptor(("f2", "f4"), (7,)), "fixed", specs)
            runs = [engine.run(s) for s in specs]
            self.assertEqual({r["status"] for r in runs}, {"completed"})
            outcomes[name] = [r["result"]["result"] for r in runs]
        self.assertEqual(outcomes["built"], outcomes["plain"])
        self.assertTrue(all("pit_unverified" not in r["flags"] for r in outcomes["built"]))


if __name__ == "__main__":
    unittest.main()
