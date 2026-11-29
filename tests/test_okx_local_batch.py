import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from okx_local_batch import run,MIB,RESERVE,MAX_DOWNLOAD

class LocalBatchTests(unittest.TestCase):
    def test_budget_and_resume(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            calls=[]
            def get(url):
                calls.append(url)
                return b"x"*(40*MIB)
            def proc(root,venue,day,getter,candles,**kwargs):
                folder=root/venue/day
                receipt=folder/"source.json"
                if not receipt.exists():
                    getter("fixture")
                    folder.mkdir(parents=True,exist_ok=True)
                    receipt.write_text("{}")
                return {"day":day,"status":"aggregated","candle_reconciliation":{"status":"matched"}}
            opts=dict(root=root,budget_mib=64,getter=get,processor=proc,
                      disk_usage=lambda _:SimpleNamespace(free=10**10),pause=lambda _:None)
            a=run(date(2024,1,1),date(2024,1,4),**opts)
            self.assertEqual(a["stop_reason"],"archive_budget")
            self.assertEqual(a["new_archive_requests"],1)
            self.assertEqual(a["archive_bytes_charged"],40*MIB)
            b=run(date(2024,1,1),date(2024,1,4),**opts)
            self.assertEqual(b["new_archive_requests"],1)
            self.assertEqual(b["entries"][0]["status"],"aggregated")
            self.assertEqual(len(calls),2)

    def test_restriction_and_disk(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            calls=[]
            def proc(root,venue,day,getter,candles,**kwargs):
                calls.append(day)
                getter("fixture")
            def fail(_):
                raise HTTPError("https://static.okx.com/example",429,"Rate limit",None,None)
            opts=dict(root=root,getter=fail,processor=proc,pause=lambda _:None)
            r=run(date(2024,1,1),date(2024,1,3),disk_usage=lambda _:SimpleNamespace(free=10**10),**opts)
            self.assertEqual(r["stop_reason"],"source_restriction_429")
            self.assertEqual(r["archive_bytes_charged"],MAX_DOWNLOAD)
            self.assertEqual(len(calls),1)
            r=run(date(2024,1,1),date(2024,1,3),disk_usage=lambda _:SimpleNamespace(free=RESERVE),**opts)
            self.assertEqual(r["stop_reason"],"disk_reserve")
            self.assertEqual(len(calls),1)

    def test_scope_before_network(self):
        for start,end in ((date(2023,12,31),date(2024,1,2)),(date(2024,1,1),date(2024,2,2))):
            with self.assertRaises(ValueError):
                run(start,end,getter=lambda _:self.fail("Unexpected request"))
