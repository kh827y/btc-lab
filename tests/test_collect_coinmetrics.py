import unittest
from datetime import date
from collect_coinmetrics import parse,product,blob_hash,verify

class CoinMetricsTest(unittest.TestCase):
    def test_exact_strings_gaps_and_boundary(self):
        raw=b"time,CapMVRVCur,SplyCur\n2023-12-31,1.2300,19500000\n2024-01-01,,19500100\n2024-01-03,1.4,19500300\n"
        rows,info=parse(raw,date(2024,1,3))
        self.assertIn("FlowInExNtv",info["absent_metrics"])
        c,q=product(rows,date(2023,12,31),date(2024,1,1))
        self.assertEqual(c["CapMVRVCur"],{"2023-12-31":"1.2300"})
        c,q=product(rows,date(2024,1,1),date(2024,1,4))
        self.assertEqual(q["CapMVRVCur"]["missing_dates"],["2024-01-01","2024-01-02"])
        self.assertEqual(q["SplyCur"]["valid"],2)
        self.assertEqual(q["FlowInExNtv"]["valid"],0)
    def test_invalid_and_pinned_blob(self):
        for data in (b"2024-01-01,NaN\n",b"2024-01-01,-1\n",b"2024-01-01,1\n2024-01-01,2\n",
                     b"2024-01-01,1,2\n"):
            with self.assertRaises(ValueError):
                parse(b"time,SplyCur\n"+data,date(2024,1,2))
        self.assertEqual(blob_hash(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
        with self.assertRaises(ValueError):
            verify(b"wrong")
