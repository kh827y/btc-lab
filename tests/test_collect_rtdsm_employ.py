import tempfile
import unittest
from pathlib import Path
from collect_rtdsm_employ import capture,EMPLOY,DATES,normalize_employ,coverage
from datetime import date
from unittest.mock import patch

class RTDSMTests(unittest.TestCase):
    def test_capture_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=b"PK\x03\x04fixture"
            out,meta=capture(root,"employ",lambda url:raw if url==EMPLOY else self.fail("Wrong URL"))
            self.assertEqual(out,raw)
            self.assertEqual(meta["url"],EMPLOY)
            self.assertEqual((root/"employ"/meta["sha256"]/"source.xlsx").read_bytes(),raw)
            self.assertEqual(capture(root,"employ",lambda _:raw),(out,meta))
    def test_wrong_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            for key in ("employ","dates"):
                with self.assertRaises(ValueError):
                    capture(Path(tmp),key,lambda _:b"<html>Access denied</html>")
            self.assertEqual(list(Path(tmp).rglob("source.*")),[])

    def test_normalization_and_missing(self):
        notes={2:{"A2":"Variable ID: EMPLOY"},3:{"A3":"Unit of Measurement: M/M Change (Thousands of Employees, Seasonally Adjusted)"},4:{"A4":"Source: Bureau of Labor Statistics (BLS)"},9:{"A9":"Last updated on: November 9, 2026"}}
        rows={1:{"A1":"Nonfarm Payroll Employment - Monthly Change in Level (EMPLOY)"},2:{"A2":"M/M Change (Thousands of Employees, Seasonally Adjusted)"},5:{"A5":"Date","B5":"First","C5":"Second","D5":"Third","E5":"Most_Recent"},6:{"A6":"1964:11","B6":"-999.0000","C6":"#N/A","D6":"0","E6":"125"}}
        with patch("collect_rtdsm_employ.cells",return_value=[("NOTES",notes),("DATA",rows)]):
            p=normalize_employ(b"x",date(2026,11,28))
            self.assertEqual(p["rows"]["1964-11"],{"first":-999,"second":None,"third":0,"most_recent":125})
            self.assertFalse(p["release_dates_verified"])
            self.assertFalse(p["research_eligible"])
            with self.assertRaises(ValueError):
                normalize_employ(b"x",date(2026,11,1))
            rows[7]={"A7":"1965:01","B7":"1","C7":"2","D7":"3","E7":"4"}
            with self.assertRaises(ValueError):
                normalize_employ(b"x",date(2026,11,28))
            del rows[7]
            rows[6]["C6"]=""
            with self.assertRaises((ValueError,ArithmeticError)):
                normalize_employ(b"x",date(2026,11,28))
