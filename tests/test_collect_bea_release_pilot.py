import unittest
from collect_bea_release_pilot import parse,signed

def doc(title,body,stamp="8:30 A.M. EST, MONDAY, DECEMBER 23, 2013"):
    return (f"<html><p>EMBARGOED UNTIL RELEASE AT {stamp}</p><h1>{title}</h1>{body}</html>").encode()

class BEAPilotTests(unittest.TestCase):
    def test_gdp_units_and_stage(self):
        raw=doc("Gross Domestic Product, 3rd quarter 2013 (advance estimate)","<p>Real gross domestic product (GDP) decreased at an annual rate of 2.8 percent in the third quarter of 2013.</p>")
        r=parse(raw,"2013-12-23",["2013-Q3"],"advance")
        self.assertEqual(r["rows"]["2013-Q3"]["real_gdp_qoq_saar_percent"]["value"],"-2.8")
        self.assertEqual(r["source_stated_release_time"],"2013-12-23T08:30:00-05:00")
        with self.assertRaises(ValueError):
            parse(raw,"2013-12-23",["2013-Q3"],"second")
        with self.assertRaises(ValueError):
            parse(raw,"2013-12-24",["2013-Q3"],"advance")
    def test_gdp_stage_table(self):
        raw=doc("GDP (Second Estimate) and Corporate Profits, 3rd Quarter 2026","<p>Percent change (SAAR) from 2026:Q2 to 2026:Q3</p><table><tr><th></th><th>Advance Estimate</th><th>Second Estimate</th></tr><tr><td>Real GDP</td><td>1.0</td><td>2.0</td></tr></table>","8:30 a.m. EST, Wednesday, November 25, 2026")
        out=parse(raw,"2026-11-25",["2026-Q3"],"second")
        self.assertEqual(out["rows"]["2026-Q3"]["real_gdp_qoq_saar_percent"]["value"],"2.0")
        with self.assertRaises(ValueError):
            parse(raw.replace(b"SAAR",b"monthly"),"2026-11-25",["2026-Q3"],"second")
    def test_less_than_is_not_zero(self):
        raw=doc("Personal Income and Outlays, November 2013","<p>The price index for PCE increased less than 0.1 percent in November. The PCE price index, excluding food and energy, increased 0.1 percent in November.</p>")
        r=parse(raw,"2013-12-23",["2013-11"],None)["rows"]["2013-11"]
        self.assertIsNone(r["pce_price_mom_percent"]["value"])
        self.assertEqual(r["pce_price_mom_percent"]["interval_open"],["0","0.1"])
        self.assertEqual(r["core_pce_price_mom_percent"]["value"],"0.1")
    def test_combined_months_and_imputation(self):
        raw=doc("Personal Income and Outlays, October and November 2025","<p>Percent Change From Preceding Month</p><table><tr><th></th><th>October</th><th>November</th></tr><tr><td>PCE price index</td><td>0.2</td><td>0.3</td></tr><tr><td>PCE price index, excluding food and energy</td><td>-0.1</td><td>0.2</td></tr></table><p>imputed using geometric mean</p>","10:00 a.m. EST, Thursday, January 22, 2026")
        r=parse(raw,"2026-01-22",["2025-10","2025-11"],None)
        self.assertEqual(r["rows"]["2025-11"]["pce_price_mom_percent"]["value"],"0.3")
        self.assertIn("source_imputation",r["rows"]["2025-10"])
        with self.assertRaises(ValueError):
            parse(raw.replace(b"geometric mean",b"unknown"),"2026-01-22",["2025-10","2025-11"],None)
if __name__=="__main__":
    unittest.main()
