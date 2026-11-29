"""Level 0 measurement (lab.pit.measure) and the adapter interface (lab.pit.adapter).

Acceptance (f) of DATA-01: the measurement report contains no forward-looking quantity. Here
that is shown three ways: the report never reads a value, it is unchanged when every value is
replaced, and it is unchanged when everything knowable after `as_of` is removed.
"""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from lab.access import AccessError
from lab.canonical import canonical
from lab.pit import fixtures as X
from lab.pit.adapter import check_adapter, ingest
from lab.pit.build import build, calendar_times, zone_plan
from lab.pit.measure import STATES, measure
from lab.pit.selfcheck import OUTCOME_WORDS
from lab.pit.store import Store, StoreError


def keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys(v)


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.registry = X.registry()


class LiteralReportTest(Case):
    def setUp(self):
        super().setUp()
        self.store, self.spec, _ = X.literal_store(self.root / "store")

    def test_the_report_of_the_hand_written_store_is_what_reading_the_records_gives(self):
        report = measure(self.store, self.registry, self.spec, 95)
        self.assertEqual((report["bars"], report["first_bar"], report["last_bar"], report["as_of"]), (19, 5, 95, 95))
        level, v1, px = (report["columns"][k] for k in ("level", "level_v1", "px"))
        self.assertEqual(level["bars"], {"value": 17, "not_yet_known": 2, "stale": 0, "known_missing": 0, "below_min_grade": 0})
        self.assertEqual(v1["bars"], {"value": 6, "not_yet_known": 2, "stale": 11, "known_missing": 0, "below_min_grade": 0})
        self.assertEqual(px["bars"], {"value": 17, "not_yet_known": 0, "stale": 2, "known_missing": 0, "below_min_grade": 0})
        self.assertEqual((level["records"], level["observations"], level["expected_observations"]), (12, 9, 8))
        self.assertEqual((level["first_bar_with_value"], level["last_bar_with_value"]), (15, 95))
        self.assertEqual(level["empty_runs"], {"count": 1, "longest_bars": 2,
                                               "listed": [{"from": 5, "to": 10, "bars": 2, "state": "not_yet_known"}]})
        self.assertEqual(v1["empty_runs"]["listed"][1:], [{"from": 40, "to": 40, "bars": 1, "state": "stale"},
                                                           {"from": 50, "to": 95, "bars": 10, "state": "stale"}])
        self.assertEqual(level["definition_breaks"], {"count": 1, "listed": [{"bar": 55, "from": "v1", "to": "v2"}]})
        self.assertEqual({k: (v["records"], v["bars"], v["venues"]) for k, v in level["definitions"].items()},
                         {"v1": (7, 8, []), "v2": (5, 9, ["venue-a", "venue-b"])})
        self.assertEqual(level["vintages"], {"observations_revised": 3, "later": 3, "later_changed": 3,
                                             "most_per_observation": 2, "delay_after_first": {"min": 3, "median": 18, "max": 18}})
        self.assertEqual(level["release_lag"], {"min": 2, "median": 11, "max": 30, "zero": 0})
        self.assertEqual(px["release_lag"]["zero"], 17)              # a claim worth a reviewer's look
        self.assertEqual(level["grades"], {"synthetic": 17})
        # Age of the supplying observation at bars 15, 20, ..., 95:
        # 5 10 5 10 15 20 15 20 15 20 15 10 5 10 15 20 15.
        self.assertEqual(level["age_at_use"], {"min": 5, "median": 15, "max": 20})
        self.assertAlmostEqual(v1["coverage"], 6 / 19)
        self.assertEqual((level["unit"], level["licence"], level["domain"], px["role"]),
                         ("index points", "public", "macro", "price"))

    def test_a_withdrawn_value_is_reported_as_known_missing(self):
        spec = {**self.spec, "calendar": {"times": [5, 10, 15, 40, 41, 42, 45, 95]}, "columns": [self.spec["columns"][1]]}
        report = measure(self.store, self.registry, spec, 95)["columns"]["level"]
        self.assertEqual(report["bars"], {"value": 4, "not_yet_known": 2, "stale": 0, "known_missing": 2, "below_min_grade": 0})
        self.assertEqual(report["empty_runs"]["listed"][1], {"from": 41, "to": 42, "bars": 2, "state": "known_missing"})

    def test_an_empty_report_is_still_a_report(self):
        report = measure(self.store, self.registry, self.spec, 4)
        self.assertEqual((report["bars"], report["first_bar"]), (0, None))
        level = report["columns"]["level"]
        self.assertEqual((level["records"], level["coverage"], level["obs_time"], level["age_at_use"]), (0, None, None, None))
        self.assertEqual(level["release_lag"], {"zero": 0})


class NoOutcomeTest(Case):
    """Acceptance (f)."""

    def setUp(self):
        super().setUp()
        self.days = 200
        self.store = X.market_store(self.root / "m", 2, self.days)
        self.spec = X.market_spec(self.days)
        self.times = calendar_times(self.spec["calendar"])
        self.as_of = int(self.times[140]) + 5 * X.HOUR

    def test_measurement_never_reads_a_value(self):
        class NoValues(Store):
            def rows(self, series_id):
                raise AssertionError("measurement asked for values")

            def timeline(self, series_id, definitions=None):
                rows = Store.rows(self, series_id)
                return (rows if definitions is None else rows.only(definitions)).timeline()

        blind = NoValues(self.root / "m")
        self.assertEqual(measure(blind, self.registry, self.spec, self.as_of),
                         measure(self.store, self.registry, self.spec, self.as_of))
        with self.assertRaisesRegex(AssertionError, "asked for values"):
            build(blind, self.registry, self.spec, X.market_plan(self.days), "explore")

    def test_replacing_every_value_leaves_the_report_unchanged(self):
        g, table = X.rng(X.STREAM_TEST, 77), {}

        def relabel(sid, value):
            return table.setdefault((sid, value), -5e5 * (len(table) + 1) + float(g.integers(0, 100)))

        other = X.copy_store(self.store, self.root / "relabelled", relabel=relabel)
        self.assertNotEqual(self.store.rows("px.close.1d").digest(), other.rows("px.close.1d").digest())
        self.assertEqual(canonical(measure(other, self.registry, self.spec, self.as_of)),
                         canonical(measure(self.store, self.registry, self.spec, self.as_of)))

    def test_nothing_knowable_after_as_of_enters_the_report(self):
        report = measure(self.store, self.registry, self.spec, self.as_of)
        self.assertEqual((report["bars"], report["last_bar"]), (141, int(self.times[140])))
        cut = X.copy_store(self.store, self.root / "cut", cut=self.as_of)
        self.assertLess(len(cut.rows("flow.net.1h")), len(self.store.rows("flow.net.1h")))
        self.assertEqual(canonical(measure(cut, self.registry, self.spec, self.as_of)), canonical(report))
        for column in report["columns"].values():
            self.assertLessEqual(column["known_at"]["max"], self.as_of)
            self.assertLessEqual(column["last_bar_with_value"], self.as_of)
        later = measure(self.store, self.registry, self.spec, int(self.times[-1]))
        self.assertGreater(later["columns"]["macro"]["vintages"]["later"], report["columns"]["macro"]["vintages"]["later"])
        for clock in (None, 1.5, True, "now"):
            with self.assertRaisesRegex(ValueError, "no clock of its own"):
                measure(self.store, self.registry, self.spec, clock)

    def test_the_report_names_no_outcome_and_treats_the_price_like_any_column(self):
        report = measure(self.store, self.registry, self.spec, self.as_of)
        self.assertFalse([k for k in keys(report) if any(w in k.lower() for w in OUTCOME_WORDS)])
        shapes = {name: set(keys(column)) - {"v1", "v2", "synthetic"} for name, column in report["columns"].items()}
        self.assertEqual(shapes["close"], shapes["chain"])
        self.assertEqual(shapes["close"], shapes["macro"])

    def test_the_report_counts_exactly_the_cells_of_the_panel(self):
        as_of = int(self.times[-1])
        report = measure(self.store, self.registry, self.spec, as_of)
        plan = zone_plan("pit-market", {d: (as_of + 1, None) for d in ("price", "flow", "macro", "onchain")})
        ds = build(self.store, self.registry, self.spec, plan, "explore")[0]
        for name, cells in ds.columns.items():
            column = report["columns"][name]
            self.assertEqual(column["bars"]["value"], int(np.isfinite(cells).sum()), name)
            self.assertEqual(sum(column["bars"].values()), len(cells))
            self.assertEqual(column["first_bar_with_value"], int(ds.t[np.isfinite(cells)][0]))
            self.assertEqual(sum(d["bars"] for d in column["definitions"].values()), column["bars"]["value"])
        self.assertEqual(report["columns"]["close"]["bars"]["known_missing"], 1)
        self.assertEqual(report["columns"]["close"]["bars"]["stale"], 3)
        self.assertEqual(set(report["columns"]["close"]["bars"]), set(STATES))

    def test_measurement_needs_its_own_permission(self):
        def spec(series):
            return {**self.spec, "columns": [X.column("extra", series)]}

        with self.assertRaises(AccessError):
            measure(self.store, self.registry, spec("held.rate.1d"), self.as_of)
        unchecked = measure(self.store, self.registry, spec("unchecked.gauge.1d"), self.as_of)
        self.assertEqual(unchecked["columns"]["extra"]["licence"], "unverified")
        with self.assertRaises(AccessError):
            build(self.store, self.registry, spec("unchecked.gauge.1d"),
                  zone_plan("pit-market", {"macro": (self.as_of, None)}), "explore")
        with self.assertRaises(AccessError):
            measure(self.store, None, self.spec, self.as_of)


class GradedReportTest(Case):
    def test_grades_and_min_grade_are_counted_per_bar(self):
        store = Store.create(self.root / "real")
        registry = X.registry([{"id": "agency", "title": "Stand-in for a real agency", "licence": "public",
                                "licence_note": "test double", "uses": X.ALL_USES, "synthetic": False}])
        cap = store.add_capture({"sha256": "01" * 32, "source": "agency", "retrieved_at": 1000, "url": "test://bulk"})
        store.add_series(X.series_entry("a.level", "agency", "macro", "index", 10, 30, "release stamps", synthetic=False))
        store.append("a.level", [{"obs_time": o, "known_at": o + 2, "value": 1.0, "grade": g, "definition": "v1", "capture": cap}
                                 for o, g in ((10, "verified"), (20, "assumed"), (30, "unknown"), (40, "verified"))])
        spec = {"dataset": "graded", "calendar": {"times": [15, 25, 35, 45, 55]}, "columns": [X.column("level", "a.level")]}
        report = measure(store, registry, spec, 60)["columns"]["level"]
        self.assertEqual(report["grades"], {"unknown": 1, "assumed": 1, "verified": 3})
        strict = {**spec, "columns": [X.column("level", "a.level", min_grade="verified")]}
        self.assertEqual(measure(store, registry, strict, 60)["columns"]["level"]["bars"],
                         {"value": 3, "not_yet_known": 0, "stale": 0, "known_missing": 0, "below_min_grade": 2})


class TwoSeriesAdapter:
    source = "syn-agency"

    def __init__(self, rows):
        self.rows = rows
        self.series = [X.series_entry(sid, "syn-agency", "macro", "index points", 10, 30, "generated")
                       for sid in ("first.series", "second.series")]

    def records(self, raw, receipt):
        return [dict(r) for r in self.rows]


def fact(series, obs, known, value=1.0):
    return {"series": series, "obs_time": obs, "known_at": known, "value": value, "grade": "synthetic", "definition": "v1"}


class AdapterTest(Case):
    def setUp(self):
        super().setUp()
        self.store = Store.create(self.root / "store")
        self.adapter = X.ExampleReleaseAdapter()
        self.raw = X.example_release_file(1)
        self.at, self.url = X.T0 + 900 * X.DAY, "synthetic://agency/releases.csv"

    def test_ingestion_is_repeatable_and_links_records_to_the_capture(self):
        raw = b"period_end,released_at,value\n100,110,1.5\n100,150,1.75\n200,215,\n300,310,2.0\n"
        out = ingest(self.store, self.adapter, raw, self.at, self.url)
        self.assertEqual(out["appended"], {"example.index.1m": 4})
        self.assertEqual(ingest(self.store, self.adapter, raw, self.at, self.url)["appended"], {"example.index.1m": 0})
        receipt = self.store.capture(out["capture"])
        self.assertEqual((receipt["source"], receipt["retrieved_at"], receipt["url"]), ("syn-agency", self.at, self.url))
        rows = Store(self.root / "store").rows("example.index.1m")
        self.assertEqual(rows.captures, (out["capture"],))
        self.assertEqual([(r["obs_time"], r["known_at"], r["value"]) for r in rows.records()],
                         [(100, 110, 1.5), (100, 150, 1.75), (200, 215, None), (300, 310, 2.0)])   # withheld stays missing
        seeded = ingest(Store.create(self.root / "seeded"), self.adapter, self.raw, self.at, self.url)
        self.assertEqual(seeded["appended"], {"example.index.1m": len(self.raw.decode().strip().split("\n")) - 1})

    def test_a_later_capture_adds_only_what_is_new_and_may_not_rewrite_history(self):
        ingest(self.store, self.adapter, self.raw, self.at, self.url)
        last = self.raw.decode().strip().split("\n")[-1].split(",")
        revision = f"{last[0]},{int(last[1]) + 40 * X.DAY},{float(last[2] or 1.0) + 0.5!r}\n".encode()
        out = ingest(self.store, self.adapter, self.raw + revision, self.at + X.DAY, self.url)
        self.assertEqual(out["appended"], {"example.index.1m": 1})
        self.assertEqual(len(self.store.rows("example.index.1m").captures), 2)
        rewritten = self.raw.replace((",".join(last)).encode(), f"{last[0]},{last[1]},12345.0".encode())
        self.assertNotEqual(rewritten, self.raw)
        before = (self.root / "store" / "records" / "s-example.index.1m.jsonl").read_bytes()
        with self.assertRaisesRegex(StoreError, "different record"):
            ingest(self.store, self.adapter, rewritten, self.at + 2 * X.DAY, self.url)
        self.assertEqual((self.root / "store" / "records" / "s-example.index.1m.jsonl").read_bytes(), before)

    def test_one_bad_record_keeps_every_series_of_the_capture_out(self):
        bad = TwoSeriesAdapter([fact("first.series", 10, 12), fact("second.series", 20, 19)])
        with self.assertRaisesRegex(StoreError, "precedes obs_time"):
            ingest(self.store, bad, b"raw", 100, self.url)
        self.assertEqual(list((self.root / "store" / "records").iterdir()), [])
        good = TwoSeriesAdapter([fact("first.series", 10, 12), fact("second.series", 20, 22)])
        self.assertEqual(ingest(self.store, good, b"raw", 100, self.url)["appended"], {"first.series": 1, "second.series": 1})

    def test_adapters_that_break_the_interface_are_refused(self):
        class Unstable(TwoSeriesAdapter):
            calls = 0

            def records(self, raw, receipt):
                self.calls += 1
                return [fact("first.series", 10, 12, float(self.calls))]

        cases = [(Unstable([]), "differs between two runs"),
                 (TwoSeriesAdapter([fact("third.series", 10, 12)]), "did not declare"),
                 (TwoSeriesAdapter([{**fact("first.series", 10, 12), "capture": "ab" * 32}]), "exactly the keys"),
                 (TwoSeriesAdapter([fact("first.series", np.int64(10), 12)]), "not plain data"),
                 (TwoSeriesAdapter([fact("first.series", 10, 12, float("nan"))]), "not plain data"),
                 (TwoSeriesAdapter([fact("first.series", 10, 12, 1)]), "finite float or null")]
        for adapter, message in cases:
            with self.assertRaisesRegex(StoreError, message):
                ingest(self.store, adapter, b"raw", 100, self.url)
        with self.assertRaisesRegex(StoreError, "bytes"):
            ingest(self.store, self.adapter, "text", self.at, self.url)
        self.assertEqual(list((self.root / "store" / "records").iterdir()), [])

    def test_an_adapter_declares_one_source_and_its_series(self):
        self.assertEqual(sorted(check_adapter(self.adapter)), ["example.index.1m"])
        foreign = TwoSeriesAdapter([])
        foreign.series = [X.series_entry("x.y", "syn-vendor", "macro", "u", 10, 30, "generated")]
        nameless = TwoSeriesAdapter([])
        nameless.source = None
        silent = TwoSeriesAdapter([])
        silent.series = []
        twice = TwoSeriesAdapter([])
        twice.series = twice.series[:1] * 2
        for adapter in (foreign, nameless, silent, twice, object()):
            with self.assertRaises(StoreError):
                check_adapter(adapter)

    def test_an_ingested_file_passes_the_truncation_property_through_the_builder(self):
        ingest(self.store, self.adapter, self.raw, self.at, self.url)
        spec = {"dataset": "pit-example", "calendar": {"start": X.T0 + X.DAY, "step": X.DAY, "n": 520},
                "columns": [X.column("index", "example.index.1m")]}
        plan = zone_plan("pit-example", {"macro": (X.T0 + 600 * X.DAY, None)})
        full = build(self.store, self.registry, spec, plan, "explore")[0]
        self.assertGreater(int(np.isfinite(full.columns["index"]).sum()), 200)
        for cut in full.t[::37].tolist():
            part = build(self.store.truncated(cut), self.registry, spec, plan, "explore")[0]
            upto = full.t <= cut
            self.assertTrue(np.array_equal(full.columns["index"][upto], part.columns["index"][upto], equal_nan=True))


if __name__ == "__main__":
    unittest.main()
