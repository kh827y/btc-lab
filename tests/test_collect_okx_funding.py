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
