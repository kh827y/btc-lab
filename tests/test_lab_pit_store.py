"""Bitemporal store (lab.pit.store): schema, append-only rules, evidence grades, strict files."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from lab.canonical import canonical
from lab.pit.fixtures import STREAM_TEST, random_records, rng
from lab.pit.store import Rows, Store, StoreError, capture_id

RECEIPT = {"sha256": "ab" * 32, "source": "syn-agency", "retrieved_at": 1000, "url": "synthetic://agency/1"}


def entry(**changes):
    base = {"id": "macro.index", "source": "syn-agency", "domain": "macro", "unit": "index points",
            "cadence": 10, "max_age": 25, "revisions": "tracked", "release_timestamps": True,
            "synthetic": True, "knowledge_rule": "generated release times",
            "definitions": {"v1": {"note": "first basis", "venues": []}}}
    return {**base, **changes}


def record(obs, known, value=1.0, grade="synthetic", definition="v1", capture=None):
    return {"obs_time": obs, "known_at": known, "value": value, "grade": grade,
            "definition": definition, "capture": capture or capture_id(RECEIPT)}


class StoreCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.store = Store.create(self.root / "store")
        self.cid = self.store.add_capture(RECEIPT)
        self.store.add_series(entry())
        self.file = self.root / "store" / "records" / "s-macro.index.jsonl"


class SchemaTest(StoreCase):
    def test_a_store_is_never_created_over_another_and_only_a_store_opens(self):
        with self.assertRaises(FileExistsError):
            Store.create(self.root / "store")
        with self.assertRaises(StoreError):
            Store(self.root)
        self.assertEqual(Store(self.root / "store").clock, "utc_seconds")

    def test_a_value_cannot_be_known_before_the_period_it_describes_ends(self):
        with self.assertRaisesRegex(StoreError, "precedes obs_time"):
            self.store.append("macro.index", [record(20, 19)])
        self.assertEqual(self.store.append("macro.index", [record(20, 20)]), 1)

    def test_malformed_records_are_refused(self):
        bad = [record(10, 12, value=float("nan")), record(10, 12, value=float("inf")),
               record(10, 12, value=1), record(10, 12, value="1.0"), record(10, 12, value=True),
               record(True, 12), record(10, 12.0), record(10, 2 ** 62), record(10, 12, grade="exact"),
               record(10, 12, definition="v9"), record(10, 12, capture="cd" * 32),
               {**record(10, 12), "note": "extra"}, {k: v for k, v in record(10, 12).items() if k != "grade"}]
        for r in bad:
            with self.assertRaises(StoreError, msg=str(r)):
                self.store.append("macro.index", [r])
        with self.assertRaises(StoreError):
            self.store.append("no.such.series", [record(10, 12)])
        self.assertFalse(self.file.exists())

    def test_a_missing_value_is_recorded_as_missing(self):
        self.store.append("macro.index", [record(10, 12, value=None), record(20, 22, value=np.float64(2.5))])
        rows = Store(self.root / "store").rows("macro.index")
        self.assertTrue(np.isnan(rows.value[0]))
        self.assertEqual(rows.records()[1]["value"], 2.5)
        self.assertIs(type(rows.records()[1]["value"]), float)

    def test_a_record_must_come_from_a_capture_of_its_own_source(self):
        other = self.store.add_capture({**RECEIPT, "source": "syn-vendor"})
        with self.assertRaisesRegex(StoreError, "different sources"):
            self.store.append("macro.index", [record(10, 12, capture=other)])

    def test_the_same_bytes_retrieved_twice_are_two_captures(self):
        again = self.store.add_capture({**RECEIPT, "retrieved_at": 2000})
        self.assertNotEqual(again, self.cid)
        self.assertEqual(self.store.add_capture(RECEIPT), self.cid)
        self.assertEqual(len((self.root / "store" / "captures.jsonl").read_bytes().splitlines()), 2)
        for bad in ({**RECEIPT, "sha256": "AB" * 32}, {**RECEIPT, "retrieved_at": "1000"},
                    {**RECEIPT, "url": ""}, {**RECEIPT, "source": "Syn Agency"}):
            with self.assertRaises(StoreError):
                self.store.add_capture(bad)

    def test_series_entries_are_validated_and_immutable(self):
        for change in ({"max_age": None}, {"max_age": -1}, {"max_age": 1.5}, {"cadence": 0},
                       {"unit": " "}, {"revisions": "sometimes"}, {"synthetic": "yes"},
                       {"definitions": {}}, {"id": "Macro"}, {"id": "../x"}, {"domain": "has-dash"},
                       {"definitions": {"v1": {"note": "x", "venues": ["b", "a"]}}}, {"knowledge_rule": ""}):
            with self.assertRaises(StoreError, msg=str(change)):
                self.store.add_series(entry(id="other", **change) if "id" not in change else entry(**change))
        self.store.add_series(entry())                                   # identical: harmless
        with self.assertRaisesRegex(StoreError, "different entry"):
            self.store.add_series(entry(max_age=26))
        self.assertEqual(len((self.root / "store" / "series.jsonl").read_bytes().splitlines()), 1)

    def test_a_redefinition_is_a_new_definition_version(self):
        self.store.add_definition("macro.index", "v2", "rebased", ["venue-a"])
        self.store.add_definition("macro.index", "v2", "rebased", ["venue-a"])
        with self.assertRaises(StoreError):
            self.store.add_definition("macro.index", "v2", "something else", [])
        self.store.append("macro.index", [record(10, 12, definition="v2")])
        self.store.add_series(entry())                # the original entry still matches
        reopened = Store(self.root / "store")
        self.assertEqual(sorted(reopened.series("macro.index")["definitions"]), ["v1", "v2"])
        self.assertEqual(reopened.rows("macro.index").definitions, ("v2",))


class AppendOnlyTest(StoreCase):
    def test_a_revision_is_a_new_record_and_nothing_is_overwritten(self):
        self.store.append("macro.index", [record(10, 12, 1.0), record(20, 23, 2.0)])
        before = self.file.read_bytes()
        self.assertEqual(self.store.append("macro.index", [record(10, 30, 1.5)]), 1)
        after = self.file.read_bytes()
        self.assertTrue(after.startswith(before))
        self.assertEqual(after.count(b"\n"), 3)
        self.assertEqual([r["value"] for r in self.store.rows("macro.index").records()], [1.0, 1.5, 2.0])

    def test_repeating_a_record_is_harmless_and_contradicting_it_is_refused(self):
        self.store.append("macro.index", [record(10, 12, 1.0)])
        before = self.file.read_bytes()
        self.assertEqual(self.store.append("macro.index", [record(10, 12, 1.0)]), 0)
        # The same fact delivered again by a later capture is a repeat; the first capture stays.
        later = self.store.add_capture({**RECEIPT, "retrieved_at": 5000})
        self.assertEqual(self.store.append("macro.index", [record(10, 12, 1.0, capture=later)]), 0)
        self.assertEqual(self.store.rows("macro.index").captures, (self.cid,))
        for other in (record(10, 12, 9.0), record(10, 12, None), record(10, 12, 9.0, capture=later)):
            with self.assertRaisesRegex(StoreError, "different record"):
                self.store.append("macro.index", [other])
        self.store.add_definition("macro.index", "v2", "rebased", [])
        with self.assertRaisesRegex(StoreError, "different record"):
            self.store.append("macro.index", [record(10, 12, 1.0, definition="v2")])
        self.assertEqual(self.file.read_bytes(), before)

    def test_a_batch_with_one_bad_record_writes_nothing(self):
        with self.assertRaises(StoreError):
            self.store.append("macro.index", [record(10, 12), record(20, 23), record(30, 29)])
        self.assertFalse(self.file.exists())
        with self.assertRaises(StoreError):
            self.store.append("macro.index", [record(10, 12, 1.0), record(10, 12, 2.0)])
        self.assertFalse(self.file.exists())

    def test_a_series_declared_as_never_revised_refuses_a_second_vintage(self):
        self.store.add_series(entry(id="flow.net", revisions="none"))
        self.store.append("flow.net", [record(10, 12, 1.0)])
        with self.assertRaisesRegex(StoreError, "never revised"):
            self.store.append("flow.net", [record(10, 30, 1.5)])
        with self.assertRaisesRegex(StoreError, "never revised"):
            self.store.append("flow.net", [record(20, 22, 1.0), record(20, 23, 1.0)])
        self.assertEqual(self.store.append("flow.net", [record(10, 12, 1.0), record(20, 22, 2.0)]), 1)
        path = self.root / "store" / "records" / "s-flow.net.jsonl"
        path.write_bytes(path.read_bytes() + canonical(record(10, 30, 1.5)) + b"\n")
        with self.assertRaisesRegex(StoreError, "never revised"):
            Store(self.root / "store").rows("flow.net")

    def test_the_interface_has_no_way_to_change_or_remove_a_record(self):
        public = {name for name in dir(Store) if not name.startswith("_")}
        self.assertEqual(public, {"add_capture", "add_definition", "add_series", "append", "capture", "create",
                                  "rows", "series", "series_ids", "timeline", "truncated"})

    def test_a_truncated_view_is_read_only_and_holds_what_was_knowable(self):
        self.store.append("macro.index", [record(10, 12), record(20, 23), record(10, 30, 1.5)])
        view = self.store.truncated(23)
        self.assertEqual([(r["obs_time"], r["known_at"]) for r in view.rows("macro.index").records()],
                         [(10, 12), (20, 23)])
        self.assertEqual(len(view.truncated(99).rows("macro.index")), 2)       # a view never widens
        self.assertEqual(len(view.truncated(12).rows("macro.index")), 1)
        self.assertEqual(len(self.store.rows("macro.index")), 3)
        for call in (lambda: view.append("macro.index", [record(40, 41)]), lambda: view.add_capture(RECEIPT),
                     lambda: view.add_series(entry(id="other")),
                     lambda: view.add_definition("macro.index", "v2", "x", [])):
            with self.assertRaisesRegex(StoreError, "read-only"):
                call()

    def test_digest_does_not_depend_on_the_order_or_batching_of_appends(self):
        records = random_records(rng(STREAM_TEST, 11), self.cid, n_obs=60)
        self.store.append("macro.index", records)
        shuffled = [records[i] for i in rng(STREAM_TEST, 12).permutation(len(records))]
        other = Store.create(self.root / "other")
        other.add_capture(RECEIPT)
        other.add_series(entry())
        for start in range(0, len(shuffled), 7):
            other.append("macro.index", shuffled[start:start + 7])
        self.assertNotEqual(self.file.read_bytes(), (self.root / "other" / "records" / "s-macro.index.jsonl").read_bytes())
        self.assertEqual(self.store.rows("macro.index").digest(), other.rows("macro.index").digest())
        np.testing.assert_array_equal(self.store.rows("macro.index").value, other.rows("macro.index").value)


class GradeTest(StoreCase):
    """Rows: is the claimed knowledge time before the capture that delivered the value?"""

    def accepted(self, grade, known, **series):
        store = Store.create(self.root / f"g{len(list(self.root.iterdir()))}")
        cid = store.add_capture(RECEIPT)                          # retrieved_at = 1000
        store.add_series(entry(synthetic=False, **series))
        try:
            return store.append("macro.index", [record(10, known, grade=grade, capture=cid)]) == 1
        except StoreError:
            return False

    def test_from_the_retrieval_time_on_the_value_was_held(self):
        for grade in ("verified", "assumed", "unknown"):
            for revisions in ("none", "tracked", "untracked"):
                self.assertTrue(self.accepted(grade, 1000, revisions=revisions, release_timestamps=False))

    def test_a_time_before_the_capture_is_a_claim_about_the_past(self):
        cases = [  # grade, revisions, release_timestamps, accepted
            ("verified", "tracked", True, True), ("verified", "none", True, True),
            ("verified", "tracked", False, False), ("verified", "none", False, False),
            ("verified", "untracked", True, False), ("assumed", "none", False, True),
            ("assumed", "tracked", False, True), ("assumed", "untracked", False, False),
            ("assumed", "untracked", True, False), ("unknown", "untracked", False, True),
            ("unknown", "none", True, True)]
        for grade, revisions, release, expected in cases:
            self.assertEqual(self.accepted(grade, 999, revisions=revisions, release_timestamps=release),
                             expected, (grade, revisions, release))

    def test_synthetic_is_the_only_grade_of_a_synthetic_series_and_of_no_other(self):
        self.assertFalse(self.accepted("synthetic", 2000))
        for grade in ("verified", "assumed", "unknown"):
            with self.assertRaisesRegex(StoreError, "synthetic"):
                self.store.append("macro.index", [record(10, 2000, grade=grade)])


class StrictFileTest(StoreCase):
    def setUp(self):
        super().setUp()
        self.store.append("macro.index", [record(10, 12, 1.0), record(20, 23, 2.0)])
        self.good = self.file.read_bytes()

    def refused(self, raw):
        self.file.write_bytes(raw)
        with self.assertRaises(StoreError):
            Store(self.root / "store").rows("macro.index")

    def test_files_written_by_other_means_are_checked_like_appended_records(self):
        line = self.good.split(b"\n")[0]
        self.refused(self.good.replace(b"\n", b"\r\n"))                       # Windows line ends
        self.refused(self.good[:-1])                                          # torn last line
        self.refused(self.good + line + b"\n")                                # duplicate key pair
        self.refused(self.good.replace(b'"value":1.0', b'"value":1.00'))      # not canonical
        self.refused(self.good.replace(b'"value":1.0', b'"value":NaN'))
        self.refused(self.good.replace(b'"value":1.0', b'"value":1'))         # integer value
        self.refused(self.good.replace(b'"known_at":12', b'"known_at":9'))    # known before observed
        self.refused(self.good.replace(b'"grade":"synthetic"', b'"grade":"verified"'))
        self.refused(self.good + b"\n")                                       # empty line
        self.file.write_bytes(self.good)
        self.assertEqual(len(Store(self.root / "store").rows("macro.index")), 2)

    def test_catalogue_files_are_checked_too(self):
        series = self.root / "store" / "series.jsonl"
        raw = series.read_bytes()
        for bad in (raw + raw, raw.replace(b'"max_age":25', b'"max_age":null'), raw + b'{"other":1}\n',
                    raw + b'{"definition":{"id":"v1","note":"again","series":"macro.index","venues":[]}}\n'):
            series.write_bytes(bad)
            with self.assertRaises(StoreError):
                Store(self.root / "store")
        series.write_bytes(raw)
        captures = self.root / "store" / "captures.jsonl"
        captures.write_bytes(captures.read_bytes().replace(b'"retrieved_at":1000', b'"retrieved_at":true'))
        with self.assertRaises(StoreError):
            Store(self.root / "store")


class TimelineTest(unittest.TestCase):
    def test_the_measurement_view_carries_no_values(self):
        rows = Rows.from_records([record(10, 12, 1.0), record(10, 30, 1.0), record(10, 40, 1.5),
                                  record(10, 50, None), record(20, 23, None), record(20, 60, None)])
        line = rows.timeline()
        self.assertFalse(hasattr(line, "value"))
        by_key = {(int(o), int(k)): (bool(a), bool(c)) for o, k, a, c
                  in zip(line.obs_time, line.known_at, line.later, line.changed)}
        self.assertEqual(by_key, {(10, 12): (False, False), (10, 30): (True, False), (10, 40): (True, True),
                                  (10, 50): (True, True), (20, 23): (False, False), (20, 60): (True, False)})
        self.assertEqual(line.null.tolist(), np.isnan(rows.value).tolist())
        empty = Rows.from_records([]).timeline()
        self.assertEqual(len(empty.later), 0)


if __name__ == "__main__":
    unittest.main()
