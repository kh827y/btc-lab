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


class SpotBatchTest(unittest.TestCase):
    def test_monthly_plan_and_partial_tail(self):
        from batch_binance_spot_hourly import plan
        p=plan(date(2017,8,17),date(2018,1,1))
        self.assertEqual(len(p),5)
        self.assertEqual(p[0],("monthly","2017-08",date(2017,8,17),date(2017,9,1)))
        p=plan(date(2025,1,1),date(2025,2,3))
        self.assertEqual([x[0] for x in p],["monthly","daily","daily"])
        for a,b in ((date(2023,12,1),date(2024,2,1)),
                    (date(2024,1,1),date(2025,2,1)),
                    (date(2024,1,2),date(2024,3,28))):
            with self.assertRaises(ValueError):
                plan(a,b)

    def test_daily_cache_and_missing_hours(self):
        from batch_binance_spot_hourly import run
        from types import SimpleNamespace
        d=date(2025,1,15)
        raw=fixture(d,omit=2)
        name="BTCUSDT-1h-"+d.isoformat()+".zip"
        calls=[]
        def get(url,limit):
            calls.append(url)
            self.assertIn("/1h/",url)
            return (digest(raw)+"  "+name+"\n").encode() if url.endswith(".CHECKSUM") else raw
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            kw={"wait":lambda _:None,"free":lambda _:SimpleNamespace(free=2**30)}
            report=run(root,d,d+timedelta(days=1),getter=get,**kw)
            self.assertEqual(report["requests"],2)
            self.assertEqual(report["valid"],23)
            self.assertEqual(report["missing_or_unverified"],1)
            self.assertEqual(report["entries"][0]["status"],"partial_grid")
            again=run(root,d,d+timedelta(days=1),getter=lambda *_:self.fail("network"),**kw)
            self.assertEqual(again["requests"],0)
            self.assertTrue(again["entries"][0]["reused"])
            self.assertFalse(again["research_eligible"])

    def test_stop_on_refusal_and_low_disk(self):
        from batch_binance_spot_hourly import run
        from types import SimpleNamespace
        from urllib.error import HTTPError
        from unittest.mock import Mock
        d=date(2025,1,15)
        get=Mock(side_effect=HTTPError("https://data.binance.vision",429,"limit",None,None))
        with tempfile.TemporaryDirectory() as t:
            r=run(Path(t),d,d+timedelta(days=2),getter=get,wait=lambda _:None,
                  free=lambda _:SimpleNamespace(free=2**30))
            self.assertEqual([e["status"] for e in r["entries"]],["failed","not_attempted"])
            self.assertEqual(r["entries"][0]["http_status"],429)
            self.assertEqual(r["charged_bytes"],4096)
            self.assertEqual(r["missing_or_unverified"],48)
            self.assertEqual(get.call_count,1)
            r=run(Path(t),d,d+timedelta(days=1),getter=get,wait=lambda _:None,
                  free=lambda _:SimpleNamespace(free=0))
            self.assertEqual(r["requests"],0)
            self.assertEqual(get.call_count,1)
