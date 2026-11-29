import unittest
from collect_bea_release_pilot import parse,monthly_summary
from collect_bea_bulk import describe
from test_collect_bea_release_pilot import doc
from test_collect_bea_bulk import record

class HistoricalFormatTests(unittest.TestCase):
    def test_monthly_summary_split_year_and_yoy(self):
        text="2020 2021 Sept. Oct. Nov. Dec. Jan. Percent change from preceding month Personal income: Current dollars 0.7 -0.7 -1.2 0.6 10.0 Price indexes: PCE 0.2 0.1 0.0 0.4 0.3 PCE, excluding food and energy 0.2 0.0 0.0 0.3 0.3 Price indexes: Percent change from month one year ago PCE 1.4 1.2 1.2 1.3 1.5"
        r=monthly_summary(text,"2021-01")
        self.assertEqual(r["pce_price_mom_percent"]["value"],"0.3")
        self.assertEqual(r["core_pce_price_mom_percent"]["value"],"0.3")
        self.assertIsNone(monthly_summary(text,"2020-12"))
        self.assertIsNone(monthly_summary(text.replace("preceding month","year ago"),"2021-01"))
        with self.assertRaises(ValueError):
            monthly_summary(text+" "+text,"2021-01")
    def test_prose_table_reference_and_also(self):
        raw=doc("Personal Income and Outlays, October 2024","<p>The PCE price index increased 0.2 percent in October (table 5). Excluding food and energy, the PCE price index increased 0.3 percent.</p>","10:00 a.m. EST, Wednesday, November 27, 2024")
        row=parse(raw,"2024-11-27",["2024-10"],None)["rows"]["2024-10"]
        self.assertEqual(row["pce_price_mom_percent"]["value"],"0.2")
        self.assertEqual(row["core_pce_price_mom_percent"]["value"],"0.3")
    def test_historical_duplicate_headline(self):
        raw=doc("Personal Income and Outlays, December 2014","<p>The price index for PCE decreased 0.2 percent in December, the same decrease as in November.</p><p>Other details.</p><p>The price index for PCE decreased 0.2 percent in December, the same decrease as in November. The PCE price index, excluding food and energy, increased less than 0.1percent in December; the price index increased less than 0.1 percent in November.</p>","8:30 A.M. EST, Monday, February 2, 2015")
        row=parse(raw,"2015-02-02",["2014-12"],None)["rows"]["2014-12"]
        self.assertEqual(row["pce_price_mom_percent"]["value"],"-0.2")
        self.assertEqual(row["core_pce_price_mom_percent"]["interval_open"],["0","0.1"])
    def test_stamp_and_colon(self):
        raw=doc("Gross Domestic Product (Third Estimate), 1st Quarter 2021","<p>Real gross domestic product (GDP) increased at an annual rate of 6.4 percent in the first quarter of 2021.</p>","8:30 A.M., EDT, Thursday, June 24, 2021")
        self.assertEqual(parse(raw,"2021-06-24",["2021-Q1"],"third")["rows"]["2021-Q1"]["real_gdp_qoq_saar_percent"]["value"],"6.4")
        self.assertEqual(describe("pce",record("Personal Income and Outlays: February 2020",day="2020-03-27")), (["2020-02"],None))
