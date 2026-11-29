import tempfile
import unittest
from pathlib import Path
from datetime import date
from collect_bea_bulk import describe,acquire,catalog
from test_collect_bea_release_pilot import doc
from test_collect_bea_release_index import page
from unittest.mock import patch

def record(title,day="2026-01-22",url="https://www.bea.gov/news/2026/example"):
    return {"title":title,"release_date":day,"url":url}

class BulkBEATests(unittest.TestCase):
    def test_periods_and_stage(self):
        self.assertEqual(describe("gdp",record("GDP (Updated Estimate), Third Quarter 2025")), (["2025-Q3"],"updated"))
        self.assertEqual(describe("pce",record("Personal Income and Outlays, October and November 2025")), (["2025-10","2025-11"],None))
        with self.assertRaises(ValueError):
            describe("gdp",record("GDP (Second Estimate), First Quarter 2026"))
        with self.assertRaises(ValueError):
            describe("pce",record("Personal Income and Outlays, November 2025",url="https://example.org/news/2026/x"))
    def test_failed_parse_retains_source_without_refetch(self):
        r=record("Personal Income and Outlays, November 2025")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(ValueError):
                acquire(root,"pce",r,lambda _:b"<html>invalid</html>")
            self.assertEqual(len(list(root.rglob("source.json"))),1)
            self.assertEqual(len(list(root.rglob("*.html"))),1)
            def fail(_): self.fail("Unexpected network")
            with self.assertRaises(ValueError): acquire(root,"pce",r,fail)
            self.assertEqual(len(list(root.rglob("release-*.json"))),0)
    def test_current_supplement(self):
        old=record("Personal Income and Outlays, September 2026","2026-10-29")
        current=page([("Personal Income and Outlays, October 2026","November 25, 2026","/news/2026/pce-oct")])
        with tempfile.TemporaryDirectory() as d, patch("collect_bea_bulk.index_run",return_value={"records":[old]}):
            r=catalog(Path(d),"pce",date(2026,11,28),lambda _:current)
            self.assertEqual(len(r),2)
            self.assertEqual(r[-1]["release_date"],"2026-11-25")
    def test_q1_rollover(self):
        from collect_bea_release_pilot import parse
        raw=doc("GDP (Second Estimate), First Quarter 2026","<p>Percent change (SAAR) from 2025:Q4 to 2026:Q1</p><table><tr><th></th><th>Second Estimate</th></tr><tr><td>Real GDP</td><td>1.5</td></tr></table>","8:30 a.m. EDT, Thursday, May 28, 2026")
        self.assertEqual(parse(raw,"2026-05-28",["2026-Q1"],"second")["rows"]["2026-Q1"]["real_gdp_qoq_saar_percent"]["value"],"1.5")
if __name__=="__main__":
    unittest.main()
