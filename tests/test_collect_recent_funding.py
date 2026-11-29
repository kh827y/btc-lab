import io
import tempfile
import unittest
import zipfile
from pathlib import Path
from datetime import date
from urllib.error import HTTPError
from binance_minute import ms,digest
from collect_recent_funding import identity,parse,obtain,run,STEP

MONTH=date(2024,1,1)
def fixture(rows):
    name,_=identity(MONTH)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr(name[:-4]+".csv","calc_time,funding_interval_hours,last_funding_rate\n"+
            "\n".join(",".join(map(str,r)) for r in rows))
    return buf.getvalue()

class FundingTests(unittest.TestCase):
    def test_preserve_interval_and_actual_time(self):
        t=ms(MONTH)
        raw=fixture([(t+5,8,"0.0001"),(t+STEP,4,"-0.0002")])
        rows,q=parse(raw,MONTH)
        self.assertEqual(rows[0]["calc_time_ms"],t+5)
        self.assertEqual(rows[1]["declared_interval_hours"],"4")
        self.assertEqual(rows[1]["last_funding_rate_fraction"],"-0.0002")
        self.assertEqual(q["eight_hour_grid_covered"],1)
        self.assertEqual(q["off_grid_or_other_interval"],1)
        for bad in ([(t,8,"NaN")],[(t,8,"0"),(t,8,"0")],[(t,0,"0")]):
            with self.assertRaises(ValueError):
                parse(fixture(bad),MONTH)
    def test_checksum_and_cache(self):
        raw=fixture([(ms(MONTH),8,"0.0001")])
        name,_=identity(MONTH)
        def getter(url,limit):
            return (digest(raw)+"  "+name+"\n").encode() if url.endswith(".CHECKSUM") else raw
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=obtain(root,MONTH,getter)
            b=obtain(root,MONTH,lambda *_:self.fail("unexpected network"))
            self.assertEqual(a["product_sha256"],b["product_sha256"])
            self.assertTrue(b["reused"])
            next(root.rglob("*.zip")).write_bytes(b"bad")
            with self.assertRaises(ValueError):
                obtain(root,MONTH,getter)
    def test_stop_and_scope(self):
        calls=[]
        def fail(url,limit):
            calls.append(url)
            raise HTTPError(url,403,"Forbidden",None,None)
        with tempfile.TemporaryDirectory() as tmp:
            r=run(Path(tmp),MONTH,date(2024,3,1),getter=fail)
            self.assertEqual(len(calls),1)
            self.assertEqual([x["status"] for x in r["entries"]],["unavailable","not_attempted"])
        with self.assertRaises(ValueError):
            identity(date(2023,12,1))
