import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from collect_bea_bulk import SUPPLEMENTAL,COMBINED_2019,describe,catalog
from collect_bea_release_pilot import parse,monthly_summary,adjacent_price_prose
from test_collect_bea_release_pilot import doc

class CalendarTests(unittest.TestCase):
    def test_supplements(self):
        for kind in ("gdp","pce"):
            r=SUPPLEMENTAL[kind][0]
            with TemporaryDirectory() as tmp, patch("collect_bea_bulk.index_run",return_value={"records":[]}):
                self.assertEqual(catalog(Path(tmp),kind,date(2019,1,1)),[])
                self.assertEqual(catalog(Path(tmp),kind,date(2023,12,31)),[r])
        self.assertEqual(describe("gdp",SUPPLEMENTAL["gdp"][0]),(["2018-Q4"],"initial"))
        self.assertEqual(describe("pce",SUPPLEMENTAL["pce"][0]),(["2019-01"],None))
    def test_january_income_only(self):
        title=SUPPLEMENTAL["pce"][0]["title"]
        body="<p>February estimates are limited to personal income. Estimates of outlays for February will be available later.</p><p>Real DPI decreased 0.2 percent in January, and real PCE increased 0.1 percent. The PCE price index decreased 0.1 percent. Excluding food and energy, the PCE price index increased 0.1 percent.</p>"
        raw=doc(title,body,"8:30 A.M. EDT, FRIDAY, MARCH 29, 2019")
        r=parse(raw,"2019-03-29",["2019-01"],None)["rows"]
        self.assertEqual(set(r),{"2019-01"})
        self.assertEqual(r["2019-01"]["pce_price_mom_percent"]["value"],"-0.1")
        with self.assertRaises(ValueError):
            parse(raw,"2019-03-29",["2019-02"],None)
    def test_combined_february_march(self):
        body="<p>Personal consumption expenditures are updated for January and new estimates are available for February and March.</p><p>Real DPI decreased 0.2 percent in March, and real PCE increased 0.7 percent. The PCE price index increased 0.2 percent. Excluding food and energy, the PCE price index increased less than 0.1 percent.</p><p>Real DPI increased less than 0.1 percent in February, and real PCE decreased less than 0.1 percent. The PCE price index increased 0.1 percent. Excluding food and energy, the PCE price index increased 0.1 percent.</p>"
        record={"title":"Personal Income and Outlays, March 2019","release_date":"2019-04-29","url":COMBINED_2019}
        periods,stage=describe("pce",record)
        self.assertEqual(periods,["2019-02","2019-03"])
        raw=doc(record["title"],body,"8:30 A.M. EDT, MONDAY, APRIL 29, 2019")
        rows=parse(raw,record["release_date"],periods,stage)["rows"]
        self.assertEqual(rows["2019-02"]["core_pce_price_mom_percent"]["value"],"0.1")
        self.assertEqual(rows["2019-03"]["core_pce_price_mom_percent"]["interval_open"],["0","0.1"])
    def test_2020_prose(self):
        text="Real DPI increased 0.7 percent in September and Real PCE increased 1.2 percent (tables 5 and 7). The PCE price index increased 0.2 percent (table 9). Excluding food and energy, the PCE price index increased 0.2 percent."
        self.assertEqual(adjacent_price_prose(text,"2020-09")["pce_price_mom_percent"]["value"],"0.2")
        text="Real DPI decreased 0.8 percent in October and Real PCE increased 0.5 percent (tables 5 and 7). The PCE price index was unchanged from September. The PCE price index excluding food and energy was also unchanged (table 9)."
        self.assertEqual(adjacent_price_prose(text,"2020-10")["core_pce_price_mom_percent"]["value"],"0.0")
        self.assertIsNone(adjacent_price_prose(text.replace("from September","from August"),"2020-10"))
