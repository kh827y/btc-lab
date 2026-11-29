import json
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
from collect_h41_calendar import dates_from_index,checked_year
from collect_board_h41 import address
from collect_board_policy_dollar import h10_url
from collect_recent_board import run

def calendar():
    start=date(2024,1,4)
    days=[start+timedelta(days=7*i) for i in range(52)]
    return json.dumps([{"yearValue":"2024","Months":[{"MonthValue":f"2024{m:02}","Dates":[d.strftime("%Y%m%d") for d in days if d.month==m]} for m in range(1,13)]}]).encode()

class RecentBoardTests(unittest.TestCase):
    def test_partial_calendar(self):
        cutoff=date(2024,6,30)
        days=checked_year(dates_from_index(calendar(),cutoff),2024,cutoff)
        self.assertEqual(len(days),26)
        self.assertEqual(days[-1],date(2024,6,27))
        with self.assertRaises(ValueError):
            dates_from_index(calendar())
        with self.assertRaises(ValueError):
            checked_year(days[:-5],2024,cutoff)
    def test_explicit_date_limits(self):
        for fn in (address,h10_url):
            with self.assertRaises(ValueError): fn("2024-01-04")
            self.assertIn("20240104",fn("2024-01-04",date(2024,6,30)))
            with self.assertRaises(ValueError): fn("2024-07-01",date(2024,6,30))
    def test_recent_archive_exceptions(self):
        from collect_board_h41 import parse
        from collect_board_policy_dollar import parse_h10
        from test_collect_board_h41 import sample
        from test_collect_board_policy_dollar import fx
        cutoff=date(2026,1,31)
        raw=sample().replace(b"Thursday, December 28, 2023",b"Monday, December 29, 2025")
        raw=raw.replace(b"Dec 27, 2023",b"Dec 24, 2025")
        out=parse(raw,"2025-12-29",cutoff)
        self.assertEqual(out["observation_date"],"2025-12-24")
        raw=fx("August 5, 2024","JAN06=100")
        for i,label in enumerate(["Jul. 29","Jul. 30","Jul. 31","Aug. 1","Aug. 2"],1):
            raw=raw.replace(f"Jan. {i}</td>".encode(),f"{label}</td>".encode())
        out=parse_h10(raw,"2024-08-07",cutoff)
        self.assertEqual(out["release_date"],"2024-08-05")
        self.assertEqual(out["conservative_available_date"],"2024-08-07")
    def test_separation(self):
        report={"read":1,"listed":1,"dates":["2024-01-04"],"errors":{}}
        with tempfile.TemporaryDirectory() as d, patch("collect_recent_board.h41.run",return_value={"years":{"2024":report}}) as a, patch("collect_recent_board.h10.run",return_value=report) as b:
            root=Path(d)
            through=date(2024,6,30)
            r=run(root,through)
            self.assertFalse(r["research_eligible"])
            self.assertEqual(a.call_args.args[0],root/"h41")
            self.assertEqual(b.call_args.args[0],root/"h10")
            self.assertEqual(a.call_args.kwargs["through"],through)
            self.assertEqual(b.call_args.kwargs["through"],through)
            self.assertEqual(len(r["series"]),2)
if __name__=="__main__":
    unittest.main()
