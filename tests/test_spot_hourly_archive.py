import gzip
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta
from unittest.mock import patch
from urllib.error import HTTPError
from pathlib import Path

from spot_hourly_archive import aggregate, cached, process, reconcile, run, url_for, HOUR


def sample():
    t=int(datetime.fromisoformat("2023-11-15T00:00:00+00:00").timestamp())*1000
    body="id,timestamp,price,volume,side\n"
    for i in range(24):
        body+=f"{2*i+1},{t+i*HOUR},100,2,buy\n{2*i+2},{t+i*HOUR+1},101,1,sell\n"
    return body.encode()


def candles(rows):
    return json.dumps({"retCode":0,"result":{"symbol":"BTCUSDT","category":"spot",
                       "list":[[str(r["hour_ms"]),"100","101","100","101","3","301"] for r in rows]}}).encode()


class SpotHourlyTest(unittest.TestCase):
    def test_hourly_aggregation_and_reconciliation(self):
        audit,rows=aggregate("bybit","2023-11-15",sample())
        self.assertEqual(audit["rows"],48)
        self.assertEqual(len(rows),24)
        self.assertEqual(rows[0]["buy_usdt"],"200")
        self.assertEqual(rows[0]["sell_usdt"],"101")
        self.assertEqual(rows[0]["net_usdt"],"99")
        check=reconcile("bybit",rows,candles(rows))
        self.assertEqual(check["matched"],24)
        self.assertFalse(check["direction_independently_verified"])
        rows[0]["buy_btc"]="3"
        self.assertEqual(reconcile("bybit",rows,candles(rows))["matched"],23)

    def test_okx_volume_and_utc_alignment(self):
        t=int(datetime.fromisoformat("2023-11-14T16:00:00+00:00").timestamp())*1000
        body="instrument_name,trade_id,side,price,size,created_time\n"
        for i in range(24):
            body+=f"BTC-USDT,{i+1},sell,100,2,{t+i*HOUR}\n"
        _,rows=aggregate("okx","2023-11-15",body.encode())
        self.assertEqual(rows[0]["hour_ms"],t)
        self.assertEqual(rows[0]["net_usdt"],"-200")
        ref={"code":"0","data":[[str(r["hour_ms"]),"100","100","100","100","2","200","200","1"] for r in rows]}
        self.assertEqual(reconcile("okx",rows,json.dumps(ref).encode())["matched"],24)

    def test_cache_resume_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            raw=gzip.compress(sample())
            calls=[]
            def get(url):
                calls.append(url)
                return raw
            ref=candles(aggregate("bybit","2023-11-15",sample())[1])
            a=process(root,"bybit","2023-11-15",get,lambda _:ref)
            def fail(_):
                raise AssertionError("Unexpected network on resume")
            b=process(root,"bybit","2023-11-15",fail,fail)
            self.assertEqual(a["hourly_sha256"],b["hourly_sha256"])
            self.assertTrue(b["reused"])
            self.assertEqual(len(calls),1)
            path=next(root.rglob("*.archive"))
            path.write_bytes(b"corruption")
            with self.assertRaises(ValueError):
                cached(root,"bybit","2023-11-15",fail)

    def test_gap_and_protected_dates_rejected(self):
        raw=sample().replace(b"\n2,",b"\n500,",1)
        with self.assertRaises(ValueError):
            aggregate("bybit","2023-11-15",raw)
        with self.assertRaises(ValueError):
            url_for("okx","2024-01-01")
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                run(Path(d),("bybit",),date(2023,1,1),date(2023,3,1))

    def test_explicit_recent_scope(self):
        through=date(2024,2,1)
        self.assertIn("/20240115/",url_for("okx","2024-01-15",through=through))
        for venue,day,limit in (("bybit","2024-01-15",through),("okx","2023-12-31",through),
                                ("okx","2024-02-02",through),("okx","2024-01-15",date.today()+timedelta(days=2))):
            with self.assertRaises(ValueError):
                url_for(venue,day,through=limit)
        from spot_hourly_archive import ROOT
        with self.assertRaises(ValueError):
            run(ROOT,("okx",),date(2024,1,15),date(2024,1,16),through=through)

    def test_restriction_stops_batch(self):
        with tempfile.TemporaryDirectory() as d, patch("spot_hourly_archive.process",side_effect=HTTPError(
            "https://static.okx.com/example",403,"Forbidden",None,None)) as p:
            r=run(Path(d),("okx",),date(2024,1,15),date(2024,1,18),through=date(2024,2,1))
            self.assertEqual(p.call_count,1)
            self.assertEqual([x["status"] for x in r["entries"]],["unavailable","not_attempted","not_attempted"])
            self.assertEqual(r["entries"][0]["http_status"],403)
            self.assertFalse(r["research_eligible"])


if __name__=="__main__":
    unittest.main()
