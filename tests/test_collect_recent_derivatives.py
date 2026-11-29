import io,json,tempfile,unittest,zipfile
from datetime import date
from pathlib import Path
from urllib.error import HTTPError
from binance_minute import ms,digest
from collect_recent_derivatives import identity,run,HOUR

D=date(2024,1,1)
def fixture(family):
    url,name=identity(family,D)
    b=io.BytesIO()
    if family=="metrics":
        data="create_time,symbol,sum_open_interest,sum_open_interest_value\n2024-01-01 00:00:00,BTCUSDT,10.00,1000.00\n"
    else:
        p=100 if family=="klines" else -0.001
        data=",".join(map(str,[ms(D),p,p,p,p,10,ms(D)+HOUR-1,1000,5,2,250,0]))+"\n"
    with zipfile.ZipFile(b,"w") as z:
        z.writestr(name[:-4]+".csv",data)
    return url,name,b.getvalue()

class RecentDerivativeTests(unittest.TestCase):
    def test_acquisition_and_cache(self):
        sources={}
        for family in ("klines","premiumIndexKlines","metrics"):
            url,name,raw=fixture(family)
            sources[url]=raw
            sources[url+".CHECKSUM"]=(digest(raw)+"  "+name+"\n").encode()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            r=run(root,D,[D],getter=lambda url,limit:sources[url])
            self.assertIsNone(r["error"])
            self.assertEqual(r["joint_futures_premium_hours"],1)
            self.assertEqual(r["entries"][2]["exact_five_minute_slots"],1)
            data=json.loads(next(root.rglob("*.oi.json")).read_bytes())
            self.assertEqual(data["rows"][0]["sum_open_interest"],"10.00")
            self.assertEqual(data["rows"][0]["source_create_time"],"2024-01-01 00:00:00")
            again=run(root,D,[D],getter=lambda *_:self.fail("network"))
            self.assertTrue(all(e["reused"] for e in again["entries"]))
    def test_scope_and_stop(self):
        calls=[]
        def blocked(url,limit):
            calls.append(url)
            raise HTTPError(url,429,"Rate limit",None,None)
        with tempfile.TemporaryDirectory() as tmp:
            r=run(Path(tmp),D,[D],getter=blocked)
            self.assertEqual(r["error"]["http_status"],429)
            self.assertEqual(len(calls),1)
            with self.assertRaises(ValueError):
                run(Path(tmp),D,[date(2023,12,31)],getter=blocked)
            self.assertEqual(len(calls),1)
