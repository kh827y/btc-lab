import unittest
from datetime import date
from collect_rtdsm_ruc import normalize,vintage,reference

class RUCTests(unittest.TestCase):
    def test_snapshot_and_missing(self):
        rows=[("Date","RUC65Q4","RUC66Q1"),("1948:01",None,3.4),
              ("1948:02",None,3.8),("1948:03",None,4),("1948:04",3.9,4.1)]
        out=normalize(rows,date(1966,3,1))
        padded=[rows[0]]+[(f"1947:{m:02d}",None,None) for m in range(1,13)]+rows[1:]
        self.assertEqual(normalize(padded,date(1966,3,1)),out)
        padded[1]=("1947:01",2.0,None)
        with self.assertRaises(ValueError):
            normalize(padded,date(1966,3,1))
        self.assertEqual(out["vintages"][0]["documented_snapshot_cutoff"],"1965-11-15")
        self.assertEqual(out["vintages"][0]["conservative_available_date"],"1965-11-16")
        self.assertNotIn("1948-01",out["vintages"][0]["rows"])
        self.assertEqual(out["vintages"][1]["rows"]["1948-04"],"4.1")
        self.assertFalse(out["research_eligible"])
        with self.assertRaises(ValueError):
            normalize(rows,date(1966,2,14))
        with self.assertRaises(ValueError):
            normalize([rows[0],rows[1],rows[3]],date(1966,3,1))
    def test_labels(self):
        self.assertEqual(vintage("RUC26Q4"),(2026,4,date(2026,11,15)))
        self.assertEqual(reference("2025:M9"),(2025,9))
        with self.assertRaises(ValueError):
            vintage("RUC2026")
