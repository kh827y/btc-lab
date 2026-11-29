import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from collect_bea_release_index import parse_page
from collect_bls_release_index import parse_index,run as bls_run
from collect_recent_release_indexes import run
from test_collect_bea_release_index import page
from test_collect_bls_release_index import sample

class RecentReleaseTests(unittest.TestCase):
    def test_bea_release_window(self):
        raw=page([("Personal Income and Outlays, February 2024","March 29, 2024","/news/2024/pce-feb"),
                  ("Personal Income and Outlays, December 2023","January 26, 2024","/news/2024/pce-dec"),
                  ("Personal Income and Outlays, November 2023","December 22, 2023","/news/2023/pce-nov")])
        self.assertEqual(len(parse_page(raw,"pce")[1]),1)
        rows=parse_page(raw,"pce",through=date(2024,2,1))[1]
        self.assertEqual([r["release_date"] for r in rows],["2024-01-26"])
    def test_modern_and_exceptional_gdp_titles(self):
        raw=page([
            ("GDP (Second Estimate) and Corporate Profits, 3rd Quarter 2026","November 25, 2026","/news/2026/gdp-second"),
            ("Gross Domestic Product, 3rd Quarter 2025 (Updated Estimate), GDP by Industry","January 22, 2026","/index.php/news/2026/gdp-updated/"),
            ("Gross Domestic Product, 3rd Quarter 2025 (Initial Estimate)","December 23, 2025","/news/2025/gdp-initial"),
            ("Gross Domestic Product by State (Advance Estimate)","December 22, 2025","/news/2025/state")])
        rows=parse_page(raw,"gdp",through=date(2026,11,28))[1]
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[1]["url"],"https://www.bea.gov/news/2026/gdp-updated")
    def test_bls_window(self):
        raw=sample("cpi","Consumer Price Index")
        self.assertEqual(set(parse_index(raw,"cpi",through=date(2024,2,1))),{"2023-12"})
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                bls_run(Path(d),through=date(2024,2,1))
    def test_separation_and_no_blocked_request(self):
        with tempfile.TemporaryDirectory() as d, patch("collect_recent_release_indexes.bea.run",return_value={"status":"read"}) as a, patch("collect_recent_release_indexes.bls.run") as b:
            r=run(Path(d),date(2024,2,1))
            self.assertFalse(r["research_eligible"])
            self.assertEqual(a.call_count,2)
            self.assertEqual(a.call_args.args[0],Path(d)/"bea")
            self.assertEqual(r["bls"]["status"],"deferred")
            b.assert_not_called()
if __name__=="__main__":
    unittest.main()
