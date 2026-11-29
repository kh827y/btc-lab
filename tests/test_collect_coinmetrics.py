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

class CoinMetricsCommunityTest(unittest.TestCase):
    def test_api_exact_decimal_and_null(self):
        import json
        from collect_coinmetrics import parse_api,api_url
        raw=json.dumps({"data":[
            {"asset":"btc","time":"2026-05-20T00:00:00.000000000Z","SplyCur":"19500000.0000"},
            {"asset":"btc","time":"2026-05-22T00:00:00Z","SplyCur":None}]}).encode()
        self.assertEqual(parse_api(raw,("SplyCur",)),{
            date(2026,5,20):{"SplyCur":"19500000.0000"},date(2026,5,22):{}})
        u=api_url(("SplyCur","CapRealUSD"))
        self.assertIn("assets=btc",u)
        self.assertIn("page_size=500",u)
        self.assertIn("start_time=2026-05-20",u)
        self.assertIn("end_time=2026-11-28",u)
        self.assertNotIn("api_key",u)
    def test_api_fail_closed(self):
        import json
        from collect_coinmetrics import parse_api
        good={"asset":"btc","time":"2026-05-20T00:00:00Z","SplyCur":"1"}
        for obj in ({"data":[]},{"data":[good],"next_page_token":"token"},
                    {"data":[good],"next_page_url":"https://example.com"},
                    {"data":[good,good]},
                    {"data":[{**good,"asset":"eth"}]},
                    {"data":[{**good,"time":"2026-05-19T00:00:00Z"}]},
                    {"data":[{**good,"time":"2026-05-20T12:00:00Z"}]},
                    {"data":[{**good,"SplyCur":1}]},
                    {"data":[{**good,"SplyCur":"NaN"}]},
                    {"data":[{**good,"SplyCur":"-1"}]},
                    {"data":[{**good,"unexpected":"1"}]}):
            with self.subTest(obj=obj),self.assertRaises(ValueError):
                parse_api(json.dumps(obj).encode(),("SplyCur",))
    def test_pilot_overlap_and_partial_retention(self):
        import json,tempfile
        from pathlib import Path
        from unittest.mock import patch
        from collect_coinmetrics import run_community_gap,COMMIT,FIELDS
        old=b"time,SplyCur\n2026-05-20,1.0\n2026-05-21,2\n"
        new=json.dumps({"data":[
            {"asset":"btc","time":"2026-05-20T00:00:00Z","SplyCur":"1"},
            {"asset":"btc","time":"2026-05-21T00:00:00Z","SplyCur":"3"},
            {"asset":"btc","time":"2026-05-24T00:00:00Z","SplyCur":"4"}]}).encode()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            pinned=root/"acquisition_sources"/"coinmetrics_btc_v1"/COMMIT/"btc.csv"
            pinned.parent.mkdir(parents=True)
            pinned.write_bytes(old)
            with patch("collect_coinmetrics.SIZE",len(old)),patch("collect_coinmetrics.verify"),patch("time.sleep"),patch("builtins.print"):
                from unittest.mock import Mock
                getter=Mock(side_effect=[new,OSError("source unavailable")])
                with self.assertRaises(OSError):
                    run_community_gap(root,getter)
            self.assertEqual(getter.call_count,2)
            self.assertEqual(pinned.read_bytes(),old)
            dst=root/"acquisition_post2023"/"coinmetrics_community_gap_v1"
            audit=json.loads(next(dst.glob("audit-*.json")).read_bytes())
            cov=audit["coverage"]["SplyCur"]
            self.assertEqual(cov["expected"],193)
            self.assertEqual(cov["valid"],3)
            self.assertEqual(cov["gap_valid"],1)
            self.assertEqual(cov["overlap_compared"],2)
            self.assertEqual(cov["overlap_mismatch_dates"],["2026-05-21"])
            self.assertFalse(audit["research_eligible"])
            self.assertEqual(len(list(dst.glob("snapshot-*.json"))),1)
