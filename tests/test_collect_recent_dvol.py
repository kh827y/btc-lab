import json,tempfile,unittest
from datetime import date,timedelta
from pathlib import Path
from urllib.error import HTTPError
from collect_recent_dvol import run,ms,url

D=date(2024,1,1)
def fixture(rows,cursor=None):
    return json.dumps({"jsonrpc":"2.0","result":{"data":rows,"continuation":cursor}}).encode()

class RecentDvolTest(unittest.TestCase):
    def test_gaps_and_offline_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            e=D+timedelta(days=3)
            raw=fixture([[ms(D),60,70,50,65],[ms(D+timedelta(days=2)),61,71,51,66]])
            r=run(root,D,e,getter=lambda *_:raw,pause=lambda _:None)
            self.assertEqual(r["valid"],2)
            self.assertEqual(r["missing_dates"],["2024-01-02"])
            s=run(root,D,e,getter=lambda *_:self.fail("Unexpected network"),pause=lambda _:None)
            self.assertEqual(r["snapshot_sha256"],s["snapshot_sha256"])
            self.assertTrue(s["entries"][0]["pages"][0]["reused"])
    def test_conflict_and_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            t=ms(D)
            responses=iter([fixture([[t,60,70,50,65]],t),fixture([[t,60,70,50,66]])])
            r=run(root,D,D+timedelta(days=91),getter=lambda *_:next(responses),pause=lambda _:None)
            self.assertEqual(r["valid"],0)
            self.assertEqual([e["status"] for e in r["entries"]],["unavailable","not_attempted"])
    def test_rate_limit_no_retry(self):
        calls=[]
        def blocked(url,limit):
            calls.append(url)
            raise HTTPError(url,429,"Rate limit",None,None)
        with tempfile.TemporaryDirectory() as tmp:
            r=run(Path(tmp),D,D+timedelta(days=91),getter=blocked,pause=lambda _:None)
            self.assertEqual(len(calls),1)
            self.assertEqual(r["entries"][0]["http_status"],429)
            with self.assertRaises(ValueError):
                run(Path(tmp),date(2023,1,1),D,getter=blocked)
            self.assertEqual(len(calls),1)
