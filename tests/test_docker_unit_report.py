"""Regression: unit report must be the final JSON line on one stream."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

TASK=Path(__file__).resolve().parents[1]/"docker_unit_task.py"
MARKER=b"BTC_LAB_REPORT "

WRAPPER=r"""
import os,runpy,sys,unittest
class Probe(unittest.TestCase):
    def test_streams(self):
        print("python stdout",flush=True)
        print("python stderr",file=sys.stderr,flush=True)
        os.write(2,b"descriptor stderr\n")
        if sys.argv[2]=="fail":
            self.fail("synthetic failure")
unittest.defaultTestLoader.discover=lambda *a,**k:unittest.TestSuite([Probe("test_streams")])
runpy.run_path(sys.argv[1],run_name="__main__")
"""

class UnitReportStreamTest(unittest.TestCase):
    def test_success_and_failure_use_single_stream(self):
        for mode in ("ok","fail"):
            with self.subTest(mode=mode):
                p=subprocess.run([sys.executable,"-I","-B","-u","-c",WRAPPER,str(TASK),mode],
                                 capture_output=True,timeout=20,check=True)
                self.assertEqual(p.stderr,b"")
                self.assertEqual(p.stdout.count(MARKER),1)
                prefix,marker,payload=p.stdout.rpartition(MARKER)
                self.assertEqual(marker,MARKER)
                for line in (b"python stdout",b"python stderr",b"descriptor stderr",b"Ran 1 test"):
                    self.assertIn(line,prefix)
                # Same strict parse as the installed local_docker controller.
                report=json.loads(payload)
                self.assertEqual(report["version"],"docker-unit-v1")
                self.assertEqual(report["tests_run"],1)
                self.assertEqual(report["status"],"ok" if mode=="ok" else "error")
                self.assertEqual(report["failures"],int(mode=="fail"))
                self.assertEqual(report["errors"],0)
                self.assertEqual(len(report["failed_tests"]),int(mode=="fail"))
    def test_observed_reordered_tail_still_rejected(self):
        # Do not loosen the controller's parser to silently discard arbitrary bytes.
        payload=b'{"version":"docker-unit-v1","status":"ok"}\n.\nRan 492 tests\nOK (skipped=25)\n'
        with self.assertRaises(json.JSONDecodeError):
            json.loads(payload)
