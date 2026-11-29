import io,json,tempfile,unittest,zipfile
from datetime import date
from pathlib import Path
from collect_okx_funding import select,query,obtain

D=date(2024,1,1)
NAME="BTC-USDT-SWAP-funding-rate-2024-01.zip"
URL="https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202401/"+NAME+"?fixture=1"
def fixture(url=URL):
    return json.dumps({"code":"0","data":[{"dateAggrType":"monthly","details":[
        {"instType":"SWAP","instFamily":"BTC-USDT","instId":"","groupDetails":[
            {"filename":NAME,"url":url,"sizeMB":"0.01"}]}]}]}).encode()
def archive():
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        z.writestr(NAME[:-4]+".csv","instrument,time,rate\nBTC-USDT-SWAP,1,0.001\n")
    return b.getvalue()
class FundingArchiveTest(unittest.TestCase):
    def test_scope_and_destination(self):
        self.assertIn("module=3",query(D))
        self.assertEqual(select(fixture(),D),(NAME,URL))
        with self.assertRaises(ValueError):
            select(fixture("https://other.example/"+NAME),D)
        with self.assertRaises(ValueError):
            query(date(2021,1,1))
    def test_raw_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=obtain(root,D,lambda url:fixture() if url==query(D) else archive())
            b=obtain(root,D,lambda _:self.fail("network on resume"))
            self.assertEqual(a["rows"],1)
            self.assertFalse(a["realized_rate_verified"])
            self.assertTrue(b["reused"])
            next(root.rglob("*.zip")).write_bytes(b"bad")
            with self.assertRaises(ValueError):
                obtain(root,D)

    def test_realized_vs_predicted(self):
        from decimal import Decimal
        from collect_okx_funding import compare_rates
        r={"instId":"BTC-USDT-SWAP","instType":"SWAP","fundingTime":"100",
           "realizedRate":"0.001","fundingRate":"0.002"}
        raw=json.dumps({"code":"0","data":[r]}).encode()
        self.assertTrue(compare_rates({100:Decimal("0.001")},raw)["realized_rate_verified_for_sample"])
        self.assertFalse(compare_rates({100:Decimal("0.002")},raw)["realized_rate_verified_for_sample"])
        self.assertFalse(compare_rates({100:Decimal("0.001"),200:Decimal("0.001")},raw)["realized_rate_verified_for_sample"])


class FundingBatchTest(unittest.TestCase):
    def test_plan_bounds(self):
        from collect_okx_funding import batch_plan
        self.assertEqual(len(batch_plan(D,date(2025,1,1))),12)
        for a,b in ((date(2023,12,1),date(2024,2,1)),(D,date(2025,2,1)),
                    (date(2022,2,1),D),(date(2024,1,2),date(2024,2,1))):
            with self.assertRaises(ValueError):
                batch_plan(a,b)

    def test_validated_cache_and_metadata(self):
        from collect_okx_funding import batch,stamp
        from types import SimpleNamespace
        from unittest.mock import Mock,patch
        raw=io.BytesIO()
        with zipfile.ZipFile(raw,"w") as z:
            z.writestr(NAME[:-4]+".csv","instrument_name,funding_rate,funding_time\n"+
                       "BTC-USDT-SWAP,0.001,"+str(stamp(D))+"\n")
        source=raw.getvalue()
        get=Mock(side_effect=[fixture(),source])
        with tempfile.TemporaryDirectory() as tmp,patch("builtins.print"):
            root=Path(tmp)
            kw={"wait":lambda _:None,"free":lambda _:SimpleNamespace(free=2**30)}
            first=batch(root,D,date(2024,2,1),getter=get,**kw)
            self.assertEqual(first["entries"][0]["status"],"source_rates_validated")
            self.assertFalse(first["entries"][0]["realized_rate_verified"])
            self.assertEqual(first["requests"],2)
            self.assertEqual(first["charged_bytes"],len(fixture())+len(source))
            self.assertNotIn("0.001",json.dumps(first))
            again=batch(root,D,date(2024,2,1),getter=lambda _:self.fail("network"),**kw)
            self.assertEqual(again["requests"],0)
            self.assertTrue(again["entries"][0]["reused"])

    def test_unknown_schema_and_refusal_stop(self):
        from collect_okx_funding import batch,LIMIT
        from types import SimpleNamespace
        from unittest.mock import Mock,patch
        from urllib.error import HTTPError
        kw={"wait":lambda _:None,"free":lambda _:SimpleNamespace(free=2**30)}
        with tempfile.TemporaryDirectory() as tmp,patch("builtins.print"):
            get=Mock(side_effect=[fixture(),archive()])
            report=batch(Path(tmp),D,date(2024,3,1),getter=get,**kw)
            self.assertEqual([e["status"] for e in report["entries"]],
                             ["raw_only_schema_review","not_attempted"])
            self.assertEqual(get.call_count,2)
            self.assertEqual(len(list(Path(tmp).rglob("*.zip"))),1)
        with tempfile.TemporaryDirectory() as tmp,patch("builtins.print"):
            get=Mock(side_effect=HTTPError("https://www.okx.com",429,"limit",None,None))
            report=batch(Path(tmp),D,date(2024,3,1),getter=get,**kw)
            self.assertEqual([e["status"] for e in report["entries"]],["failed","not_attempted"])
            self.assertEqual(report["entries"][0]["http_status"],429)
            self.assertEqual(report["charged_bytes"],LIMIT)
            self.assertEqual(get.call_count,1)
            kw["free"]=lambda _:SimpleNamespace(free=0)
            report=batch(Path(tmp),D,date(2024,2,1),getter=get,**kw)
            self.assertEqual(report["requests"],0)
            self.assertEqual(get.call_count,1)
