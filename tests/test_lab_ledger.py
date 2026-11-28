"""Trial ledger: chain integrity, crash recovery, single writer (numpy-free)."""
import json
import tempfile
import unittest
from pathlib import Path

from lab.ledger import GENESIS, Ledger, LedgerError, LedgerLocked, record_hash


def tick():
    state = {"n": 0}

    def clock():
        state["n"] += 1
        return f"2026-11-29T00:00:{state['n']:02d}.000000Z"
    return clock


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "ledger.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_chain_and_deterministic_bytes(self):
        with Ledger(self.path, clock=tick()) as a:
            a.append("note", {"x": 1.0, "nan": float("nan"), "nested": {"b": 2, "a": [1, 2]}})
            head = a.head()
            self.assertEqual(a.verify(), {"records": 2, "head": head["hash"]})
        lines = self.path.read_bytes().split(b"\n")[:-1]
        first, second = (json.loads(x) for x in lines)
        self.assertEqual((first["kind"], first["prev"], second["prev"]),
                         ("genesis", GENESIS, first["hash"]))
        self.assertIsNone(second["body"]["nan"])            # no NaN ever reaches the file
        self.assertEqual(second["hash"], record_hash(second))
        other = Path(self.tmp.name) / "again.jsonl"
        with Ledger(other, clock=tick()) as b:
            b.append("note", {"nested": {"a": [1, 2], "b": 2}, "nan": float("nan"), "x": 1.0})
        self.assertEqual(other.read_bytes(), self.path.read_bytes())

    def test_single_writer_lock(self):
        a = Ledger(self.path)
        with self.assertRaises(LedgerLocked):
            Ledger(self.path)
        reader = Ledger(self.path, writer=False)
        self.assertEqual(len(reader.records()), 1)
        with self.assertRaises(LedgerError):
            reader.append("note", {})
        a.close()
        Ledger(self.path).close()

    def test_edit_in_the_middle_is_detected(self):
        with Ledger(self.path) as a:
            for i in range(5):
                a.append("note", {"i": i})
        lines = self.path.read_bytes().split(b"\n")
        for damaged in (lines[:2] + [lines[2].replace(b'"i":1', b'"i":9')] + lines[3:],
                        lines[:2] + lines[3:],                       # a record removed
                        lines[:2] + [lines[3], lines[2]] + lines[4:]):  # two records swapped
            self.path.write_bytes(b"\n".join(damaged))
            with self.assertRaises(LedgerError):
                Ledger(self.path, writer=False)
            self.assertFalse(self.path.with_name("ledger.jsonl.lock").exists())

    def test_torn_tail_is_set_aside_and_recorded(self):
        with Ledger(self.path) as a:
            a.append("note", {"i": 1})
            good = a.head()
        torn = b'{"seq":2,"kind":"note","body":{"i":'            # crash in the middle of a write
        with open(self.path, "ab") as f:
            f.write(torn)
        reader = Ledger(self.path, writer=False)
        self.assertTrue(reader.torn)
        self.assertEqual(reader.head(), good)
        with Ledger(self.path) as b:
            self.assertEqual(b.records()[-1]["kind"], "recovery")
            self.assertEqual(b.records()[-1]["body"]["removed_bytes"], len(torn))
            self.assertEqual(b.records()[-2]["hash"], good["hash"])
            b.verify()
        self.assertEqual(len(list(Path(self.tmp.name).glob("ledger.jsonl.torn-*"))), 1)

    def test_trial_states_and_family_counts(self):
        with Ledger(self.path) as a:
            a.append("family_opened", {"family": "F", "search_mode": "fixed", "universe": ["c1"]})
            a.append("trial_invalid", {"family": "F", "spec_sha256": None, "errors": ["x"]})
            for key in ("k1", "k2", "k3"):
                a.append("trial_reserved", {"trial_key": key, "family": "F", "spec": {},
                                            "compute_id": "c" + key})
            a.append("trial_completed", {"trial_key": "k1", "family": "F", "result": {}})
            a.append("trial_failed", {"trial_key": "k2", "family": "F", "error": "ValueError"})
            a.append("trial_duplicate", {"trial_key": "k1", "family": "F"})
            self.assertEqual(a.interrupted(), ["k3"])
            self.assertEqual(a.family_counts("F"),
                             {"attempted": 4, "completed": 1, "failed": 1, "invalid": 1,
                              "interrupted": 1, "duplicate_requests": 1})
        again = Ledger(self.path, writer=False)                 # state is rebuilt by replay
        self.assertEqual(again.trial("k1")["state"], "completed")
        self.assertEqual(again.interrupted(), ["k3"])

    def test_reserve_query_accounting(self):
        with Ledger(self.path) as a:
            for concept, outcome in (("c1", "replicated"), ("c1", "denied"), ("c2", "inconclusive")):
                a.append("access", {"generation": 1, "concept": concept, "outcome": outcome})
            a.append("access", {"generation": 2, "concept": "c1", "outcome": "contradicted"})
            self.assertEqual((a.reserve_queries(1), a.reserve_queries(1, "c1"),
                              a.reserve_queries(2, "c1")), (2, 1, 1))


if __name__ == "__main__":
    unittest.main()
