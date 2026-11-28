import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import collect_alfred as A


def response(q, rows, count=None):
    return json.dumps({**q, "count": len(rows) if count is None else count,
                       "observations": rows}).encode()


def row(a,b,v,obs="2019-01-01"):
    return {"date":obs,"realtime_start":a,"realtime_end":b,"value":v}


class AlfredArchiveTest(unittest.TestCase):
    def test_revisions_and_missing_values_are_preserved_without_values_in_report(self):
        q=A.params("PAYEMS",0)
        raw=response(q,[row("2019-02-01","2019-02-28","123.456789"),
                        row("2019-03-01","2023-12-31","234.567891"),
                        row("2019-02-01","2023-12-31",".","2019-01-02")])
        with tempfile.TemporaryDirectory() as d:
            result=A.collect_series(Path(d),"PAYEMS","a"*32,lambda query,key:raw)
            self.assertEqual(result["numeric_dates"],1)
            self.assertEqual(result["missing_only_dates"],1)
            self.assertEqual(result["dates_with_changed_numeric_value"],1)
            self.assertNotIn("123.456789",str(result))
            self.assertNotIn("a"*32,str(result))
            self.assertEqual(next(Path(d).rglob("*.json")).read_bytes(),raw)

    def test_query_bounds_and_credential_rejection(self):
        q=A.params("DGS2",0)
        with self.assertRaises(ValueError):
            A.parse_page(response(q,[row("2023-01-01","2024-01-01","1")]),q)
        with self.assertRaises(ValueError):
            A.params("arbitrary",0)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                A.collect_series(Path(d),"DGS2","a"*32,lambda q,k:k.encode())
            self.assertFalse(list(Path(d).rglob("*.json")))

    def test_overlapping_intervals_rejected(self):
        rows=[row("2019-01-01","2019-03-01","1"),row("2019-03-01","2019-04-01","2")]
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                A.collect_series(Path(d),"DGS2","a"*32,lambda q,k:response(q,rows))

    def test_pagination(self):
        with patch.object(A,"LIMIT",2), tempfile.TemporaryDirectory() as d:
            rows=[row("2019-01-01","2019-02-01","1"),
                  row("2019-02-02","2019-03-01","2"),
                  row("2019-03-02","2019-04-01","3")]
            def get(q,k):
                return response(q,rows[q["offset"]:q["offset"]+2],3)
            r=A.collect_series(Path(d),"PAYEMS","a"*32,get)
            self.assertEqual(len(r["pages"]),2)
            self.assertEqual(r["version_rows"],3)


if __name__=="__main__":
    unittest.main()
