import json
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from collect_h41_calendar import dates_from_index,checked_year,run,INDEX

def sample():
    start=date(2023,1,5)
    dates=[start+timedelta(days=7*i) for i in range(52)]
    dates[46]=dates[46]+timedelta(days=1)
    months=[{"MonthValue":f"2023{m:02d}","Dates":[d.strftime("%Y%m%d") for d in dates if d.month==m]} for m in range(1,13)]
    return json.dumps([{"yearValue":"2023","Months":months},{"yearValue":"2024","Months":[]}]).encode()

class CalendarTests(unittest.TestCase):
    def test_index_bounds_and_holiday(self):
        dates=dates_from_index(sample())
        self.assertEqual(len(checked_year(dates,2023)),52)
        self.assertIn(date(2023,11,24),dates)
        self.assertNotIn(date(2023,11,23),dates)
    def test_missing_index_fails(self):
        with self.assertRaises(ValueError):
            dates_from_index(b'<html>2023</html>')
        with self.assertRaises(ValueError):
            checked_year(dates_from_index(sample())[:-1],2023)
    def test_bounded_report_retains_errors(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def get(url):
                self.assertEqual(url,INDEX)
                return sample()
            def collect(root,day,getter):
                if day=="2023-11-24":
                    raise ValueError("synthetic failure")
                return {"status":"read"}
            r=run(root,[2023],get,collect)
            self.assertEqual(r["years"]["2023"]["read"],51)
            self.assertIn("2023-11-24",r["years"]["2023"]["errors"])
            self.assertEqual(len(list(root.glob("calendar-report-*.json"))),1)
    def test_index_only_does_not_collect(self):
        with tempfile.TemporaryDirectory() as d:
            r=run(Path(d),[2023],lambda _:sample(),lambda *a: self.fail("unexpected download"),True)
            self.assertEqual(r["years"]["2023"]["read"],0)

if __name__=="__main__":
    unittest.main()
