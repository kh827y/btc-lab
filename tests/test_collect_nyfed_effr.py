import json
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from collect_nyfed_effr import parse,acquire,address,NOTICE,TERMS

def sample(year=2016):
    d=date(year,1,1)
    rows=[]
    while d.year==year:
        if d.weekday()<5:
            rows.append({"effectiveDate":d.isoformat(),"type":"EFFR","percentRate":0.35,
                         "revisionIndicator":"R" if d==date(2016,3,1) else None})
        d+=timedelta(days=1)
    return json.dumps({"refRates":rows}).encode()

class EFFRTests(unittest.TestCase):
    def test_method_change_and_flags(self):
        r=parse(sample(),2016)
        self.assertEqual(r["2016-02-29"]["method"],"broker_volume_weighted_mean")
        self.assertEqual(r["2016-03-01"]["method"],"transaction_volume_weighted_median")
        self.assertEqual(r["2016-03-01"]["revisionIndicator"],"R")
        self.assertEqual(r["2016-03-01"]["rate_percent"],"0.35")
    def test_invalid_and_duplicate(self):
        d=json.loads(sample())
        d["refRates"].append(d["refRates"][0])
        with self.assertRaises(ValueError):
            parse(json.dumps(d),2016)
        d=json.loads(sample())
        d["refRates"][0]["type"]="SOFR"
        with self.assertRaises(ValueError):
            parse(json.dumps(d),2016)
        with self.assertRaises(ValueError):
            address(2024)
    def test_missing_or_incomplete(self):
        d=json.loads(sample())
        d["refRates"][0]["percentRate"]=None
        with self.assertRaises(ValueError):
            parse(json.dumps(d),2016)
        with self.assertRaises(ValueError):
            parse('{"refRates":[]}',2016)
    def test_cache_and_notice(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            a=acquire(root,2016,lambda _:sample())
            def fail(_):
                self.fail("Unexpected network request")
            self.assertEqual(a,acquire(root,2016,fail))
            product=json.loads((root/"2016"/"daily.json").read_bytes())
            self.assertEqual(product["source"]["notice"],NOTICE)
            self.assertEqual(product["source"]["terms"],TERMS)
            self.assertIn(NOTICE,(root/"2016"/"NOTICE.txt").read_text())
            (root/"2016"/(a["source"]["sha256"]+".json")).write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                acquire(root,2016,fail)
if __name__=="__main__":
    unittest.main()
