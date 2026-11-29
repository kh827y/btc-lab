import unittest
from datetime import date
from unittest.mock import patch
from collect_rtdsm_growth import normalize

class GrowthTests(unittest.TestCase):
    def test_units_missing_and_cutoff(self):
        unit="M/M Growth (Annualized Percentage Points)"
        notes={2:{"A2":"Variable ID: PCPI"},3:{"A3":"Unit of Measurement: "+unit},
               9:{"A9":"Last updated on: November 9, 2026"}}
        rows={1:{"A1":"Consumer Price Index (PCPI)"},2:{"A2":unit},
              5:{"A5":"Date","B5":"First","C5":"Second","D5":"Third","E5":"Most_Recent"},
              6:{"A6":"2026:09","B6":"2.345","C6":"#N/A","D6":"0","E6":"-0.1"}}
        with patch("collect_rtdsm_growth.cells",return_value=[("NOTES",notes),("DATA",rows)]):
            out=normalize(b"fixture","PCPI",date(2026,11,28))
            self.assertEqual(out["rows"]["2026-09"],{"first":"2.345","second":None,"third":"0","most_recent":"-0.1"})
            self.assertFalse(out["release_dates_verified"])
            self.assertFalse(out["research_eligible"])
            with self.assertRaises(ValueError):
                normalize(b"fixture","PCPI",date(2026,11,1))
            rows[2]["A2"]="Index level"
            with self.assertRaises(ValueError):
                normalize(b"fixture","PCPI",date(2026,11,28))
