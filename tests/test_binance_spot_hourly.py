import io
import zipfile
import tempfile
import unittest
from pathlib import Path
from datetime import date,timedelta
from binance_minute import ms,digest
from binance_spot_hourly import parse,obtain,minute_crosscheck,HOUR

def fixture(day,interval=HOUR,omit=None,bad=False):
    label=day.isoformat()
    name="BTCUSDT-"+("1h" if interval==HOUR else "1m")+"-"+label
    factor=1000 if day.year>=2025 else 1
    n=86400000//interval
    mult=60 if interval==HOUR else 1
    rows=[]
    for i in range(n):
        if i==omit:
            continue
        t=(ms(day)+i*interval)*factor
        rows.append(",".join(map(str,[t,100,101,99,100,3*mult,t+interval*factor-1,
                            300*mult,2*mult,(4 if bad else 2)*mult,200*mult,0])))
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr(name+".csv","\n".join(rows))
    return buf.getvalue()

class BinanceSpotHourlyTest(unittest.TestCase):
    def test_both_timestamp_units(self):
        for day in (date(2023,11,15),date(2025,1,15)):
            rows,q=parse(fixture(day),"daily",day.isoformat(),day,day+timedelta(days=1))
            self.assertEqual(q["rows"],24)
            self.assertEqual(rows[0]["net_usdt"],"6000")
            self.assertEqual(rows[0]["hour_ms"],ms(day))
            p={"rows":rows}
            self.assertEqual(minute_crosscheck(p,fixture(day,60000),day.isoformat(),day)["matched"],24)
            self.assertEqual(minute_crosscheck(p,fixture(day,60000,omit=12),day.isoformat(),day)["covered"],23)

    def test_missing_and_bad_volumes(self):
        d=date(2023,11,15)
        _,q=parse(fixture(d,omit=5),"daily",d.isoformat(),d,d+timedelta(days=1))
        self.assertEqual(q["missing_hour_ms"],[ms(d)+5*HOUR])
        with self.assertRaises(ValueError):
            parse(fixture(d,bad=True),"daily",d.isoformat(),d,d+timedelta(days=1))

    def test_cache_and_checksum(self):
        d=date(2023,11,15)
        raw=fixture(d)
        name="BTCUSDT-1h-"+d.isoformat()+".zip"
        def getter(url,limit):
            return (digest(raw)+"  "+name+"\n").encode() if url.endswith(".CHECKSUM") else raw
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            _,a=obtain(root,"daily",d.isoformat(),d,d+timedelta(days=1),getter)
            _,b=obtain(root,"daily",d.isoformat(),d,d+timedelta(days=1),lambda *_:self.fail("Unexpected network"))
            self.assertEqual(a["hourly_sha256"],b["hourly_sha256"])
            self.assertTrue(b["reused"])
            next(root.rglob("*.zip")).write_bytes(b"bad")
            with self.assertRaises(ValueError):
                obtain(root,"daily",d.isoformat(),d,d+timedelta(days=1),getter)
