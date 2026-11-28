import tempfile
import unittest
from pathlib import Path

from lab.ledger import Ledger, LedgerError
from lab.ledger_tools import head_receipt, summary


class LedgerToolsTests(unittest.TestCase):
    def test_read_only_summary_counts_reuse_without_double_charging(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger.jsonl"
            with Ledger(path) as l:
                for family in ("A", "B"):
                    l.append("family_opened", {"family": family,
                                              "generator": {"kind": "programmatic", "id": "grid"}})
                l.append("trial_reserved", {"trial_key": "t", "family": "A", "spec": {},
                                            "compute_id": "c"})
                l.append("trial_completed", {"trial_key": "t", "family": "A",
                                            "resources": {"wall_s": 2, "cpu_s": 1},
                                            "result": {"value": "SECRET_SYNTHETIC_RESULT"}})
                l.append("trial_duplicate", {"trial_key": "t", "family": "B"})
                l.append("trial_invalid", {"family": "B", "errors": ["invalid"]})
                l.append("access", {"generation": 1, "concept": "c", "outcome": "SECRET_SYNTHETIC_VERDICT"})
                with self.assertRaises(LedgerError):
                    head_receipt(path)
            before = path.read_bytes()
            report = summary(path)
            self.assertEqual(report["unique_trial_states"], {"completed": 1})
            self.assertEqual(report["duplicate_requests"], 1)
            self.assertEqual(report["invalid_without_trial_key"], 1)
            self.assertEqual(report["generators"]["programmatic:grid"]["membership_counts"]["completed"], 2)
            self.assertEqual(report["actual_completed_resources"], {"recorded_completed_runs": 1,
                                                                     "wall_s": 2.0, "cpu_s": 1.0})
            self.assertEqual(report["families"]["B"]["actual_completed_resources"]["wall_s"], 0)
            self.assertNotIn("SECRET_SYNTHETIC", str(report))
            self.assertEqual(head_receipt(path)["head"], report["receipt"]["head"])
            self.assertEqual(path.read_bytes(), before)

    def test_missing_and_torn_ledgers_are_not_anchored(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "ledger.jsonl"
            with self.assertRaises(LedgerError):
                head_receipt(path)
            self.assertFalse(path.exists())
            with Ledger(path):
                pass
            with path.open("ab") as f:
                f.write(b'{"partial":')
            before = path.read_bytes()
            with self.assertRaises(LedgerError):
                head_receipt(path)
            self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
