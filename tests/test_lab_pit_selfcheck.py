"""python -m lab.pit.selfcheck: every acceptance check passes and the committed result is current."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from lab.pit import selfcheck

CHECKS = ("a_truncation", "b_latest_value_control", "c_permissions", "d_hashes", "e_gaps", "f_measurement")


class SelfcheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = selfcheck.run()

    def test_every_acceptance_check_passes(self):
        checks = self.result["checks"]
        self.assertEqual({k: v["pass"] for k, v in checks.items()}, {k: True for k in CHECKS})
        self.assertTrue(self.result["pass"])
        a = checks["a_truncation"]
        self.assertEqual((a["trials"], a["violations"], a["hash_mismatches"]), (selfcheck.TRIALS, 0, 0))
        self.assertEqual(a["violation_rate_95"][0], 0.0)
        self.assertLess(a["violation_rate_95"][1], 0.01)
        revised = checks["b_latest_value_control"]["revised_fixture"]
        self.assertEqual((revised["as_of_violations"], revised["fixtures_where_control_fails"]), (0, revised["fixtures"]))
        self.assertEqual(self.result["seeds"], {"namespace": 105, "stream": 2, "trials": selfcheck.TRIALS,
                                                "markets": selfcheck.MARKETS})

    def test_the_committed_result_is_what_this_code_produces(self):
        committed = json.loads(selfcheck.RESULT.read_bytes())
        self.assertEqual(sorted(committed.pop("environment")), ["byteorder", "machine", "numpy", "python", "system"])
        self.assertEqual(committed["code_sha256"], selfcheck.code_sha256(),
                         "lab/pit changed: rerun python -m lab.pit.selfcheck and commit selfcheck_result.json")
        self.assertEqual(committed, self.result)

    def test_intervals(self):
        low, high = selfcheck.wilson(0, 500)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 0.0076243, places=6)
        low, high = selfcheck.wilson(50, 100)
        self.assertAlmostEqual(low + high, 1.0)
        self.assertAlmostEqual(low, 0.40383, places=4)
        self.assertEqual(selfcheck.wilson(7, 7)[1], 1.0)
        self.assertEqual(selfcheck.wilson(0, 0), [None, None])

    def test_the_code_hash_ignores_line_ends_and_sees_every_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, sep in (("lf", b"\n"), ("crlf", b"\r\n"), ("changed", b"\n")):
                folder = Path(tmp) / name
                folder.mkdir()
                (folder / "a.py").write_bytes(b"x = 1" + sep + (b"y = 3" if name == "changed" else b"y = 2") + sep)
                (folder / "notes.txt").write_bytes(name.encode())
            hashes = []
            for name in ("lf", "crlf", "changed"):
                with mock.patch.object(selfcheck, "HERE", Path(tmp) / name):
                    hashes.append(selfcheck.code_sha256())
        self.assertEqual(hashes[0], hashes[1])
        self.assertNotEqual(hashes[0], hashes[2])

    def test_the_command_writes_a_new_file_and_signals_failure(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out, \
                contextlib.redirect_stderr(io.StringIO()) as err:
            path = Path(tmp) / "result.json"
            with mock.patch.object(selfcheck, "run", lambda *a: self.result):
                self.assertEqual(selfcheck.main(["--out", str(path)]), 0)
                with self.assertRaises(FileExistsError):
                    selfcheck.main(["--out", str(path)])
            written = json.loads(path.read_bytes())
            self.assertNotIn(b"\r", path.read_bytes())
            failed = {**self.result, "pass": False, "checks": {"a_truncation": {"pass": False}}}
            with mock.patch.object(selfcheck, "run", lambda *a: failed):
                self.assertEqual(selfcheck.main([]), 1)
        self.assertEqual({k: v for k, v in written.items() if k != "environment"}, self.result)
        self.assertEqual(json.loads(out.getvalue().split("\n}\n")[0] + "\n}"), written)
        self.assertIn("PASS  a_truncation", err.getvalue())
        self.assertIn("FAIL  a_truncation", err.getvalue())


if __name__ == "__main__":
    unittest.main()
