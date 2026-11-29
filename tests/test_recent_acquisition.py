import unittest
from datetime import date,timedelta
import tempfile
from pathlib import Path
from unittest.mock import patch
from acquisition_dates import year_end,check_daily_coverage,last_completed_utc_date
from collect_recent_macro import run
import collect_treasury as treasury
import collect_nyfed_effr as effr

class RecentAcquisitionTests(unittest.TestCase):
    def test_default_unchanged_and_explicit_cutoff(self):
        with self.assertRaises(ValueError):
            treasury.address("nominal",2024)
        with self.assertRaises(ValueError):
            effr.address(2024)
        self.assertIn("2024",treasury.address("nominal",2024,date(2024,3,31)))
        self.assertIn("endDate=2024-03-31",effr.address(2024,date(2024,3,31)))
        with self.assertRaises(ValueError):
            year_end(2024,last_completed_utc_date()+timedelta(days=1))
    def test_partial_year(self):
        end=date(2024,3,31)
        rows={}
        d=date(2024,1,1)
        while d<=end:
            if d.weekday()<5: rows[d.isoformat()]=1
            d+=timedelta(days=1)
        check_daily_coverage(rows,2024,end)
        with self.assertRaises(ValueError):
            check_daily_coverage({"2024-01-02":1},2024,end)
        with self.assertRaises(ValueError):
            check_daily_coverage({**rows,"2024-04-01":1},2024,end)
    def test_separate_storage_and_explicit_dates(self):
        with tempfile.TemporaryDirectory() as d, patch("collect_recent_macro.treasury.acquire",return_value={"status":"read"}) as a, patch("collect_recent_macro.effr.acquire",return_value={"status":"read"}) as b:
            root=Path(d)
            through=date(2024,3,31)
            r=run(root,through)
            self.assertFalse(r["research_eligible"])
            self.assertEqual(len(r["series"]),3)
            self.assertEqual(a.call_count,2)
            self.assertEqual(a.call_args.args[0],root/"treasury")
            self.assertEqual(b.call_args.args[0],root/"effr")
            self.assertEqual(b.call_args.kwargs["through"],through)
            self.assertEqual(len(list(root.glob("report-*.json"))),1)
if __name__=="__main__":
    unittest.main()
