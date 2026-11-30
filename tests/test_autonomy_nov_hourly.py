import io
import unittest
import zipfile
from datetime import date
from binance_minute import ms
from autonomy_nov_hourly import parse,HOUR

class HourlyTest(unittest.TestCase):
    day=date(2026,11,1)
    name="BTCUSDT-1h-2026-11-01.zip"
    def raw(self,rows):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr(self.name[:-4]+".csv","\n".join(",".join(map(str,r)) for r in rows))
        return b.getvalue()
    def row(self,t=None,price=100):
        t=ms(self.day) if t is None else t
        return [t,price,price,price,price,2,t+HOUR-1,200,2,1,100,0]
    def test_price_and_signed_premium(self):
        self.assertEqual(len(parse(self.raw([self.row()]),self.name,self.day,"klines")),1)
        self.assertEqual(len(parse(self.raw([self.row(price=-.01)]),self.name,self.day,"premiumIndexKlines")),1)
        with self.assertRaises(ValueError):
            parse(self.raw([self.row(price=-.01)]),self.name,self.day,"klines")
    def test_duplicate_and_wrong_day(self):
        for rr in ([self.row(),self.row()],[self.row(ms(self.day)+24*HOUR)]):
            with self.assertRaises(ValueError):
                parse(self.raw(rr),self.name,self.day,"klines")
