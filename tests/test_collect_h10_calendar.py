import json
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
from collect_h10_calendar import run,INDEX

def index():
    days=[date(2023,1,2)+timedelta(days=7*i) for i in range(52)]
    return json.dumps([{"yearValue":"2023","Months":[{"MonthValue":f"2023{m:02d}",
        "Dates":[d.strftime("%Y%m%d") for d in days if d.month==m]} for m in range(1,13)]}]).encode()

class H10CalendarTests(unittest.TestCase):
    def test_index_only(self):
        with tempfile.TemporaryDirectory() as d:
            r=run(Path(d),2023,lambda _:index(),True)
            self.assertEqual(r["listed"],52)
            self.assertEqual(r["read"],0)
    def test_regimes_and_errors(self):
        def fake(root,name,url,parser,getter):
            if "2023-01-02" in name:
                raise ValueError("synthetic failure")
            regime="a" if "2023-01-09" in name else "b"
            return {"regime":regime,"series":{"broad":{"2023-01-01":"100"}}}
        with tempfile.TemporaryDirectory() as d, patch("collect_h10_calendar.acquire",fake):
            r=run(Path(d),2023,lambda _:index())
            self.assertEqual(r["read"],51)
            self.assertIn("2023-01-02",r["errors"])
            self.assertEqual(set(r["series"]),{"broad/a","broad/b"})
    def test_bad_year(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                run(Path(d),2024,lambda _:self.fail("unexpected fetch"))

if __name__=="__main__":
    unittest.main()
