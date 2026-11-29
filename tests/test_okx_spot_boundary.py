import json
from datetime import date,datetime,timezone
import unittest
from okx_spot_boundary import boundary,utc_day,compare_sample,HOUR

class BoundaryTests(unittest.TestCase):
    def test_boundaries(self):
        left={"max_id":100}
        self.assertEqual(boundary(left,{"min_id":101})["status"],"adjacent")
        self.assertEqual(boundary(left,{"min_id":104})["id_delta"],3)
        self.assertEqual(boundary(left,{"min_id":100})["status"],"overlap_or_reset")
    def test_utc_assembly(self):
        day=date(2024,1,15)
        start=int(datetime(2024,1,15,tzinfo=timezone.utc).timestamp())*1000
        def product(i):
            return {"rows":[{"hour_ms":start+(i+j)*HOUR,"trades":1,
                "buy_btc":"2","sell_btc":"1","buy_usdt":"200","sell_usdt":"101","net_usdt":"99"} for j in range(24)]}
        left,right=product(-8),product(16)
        out=utc_day(day,left,right)
        self.assertEqual(out["hours"],24)
        self.assertEqual(out["net_usdt"],"2376")
        right["rows"].pop(0)
        with self.assertRaises(ValueError):
            utc_day(day,left,right)
    def test_side_reference(self):
        data="trade_id,created_time,price,size,side\n"
        rows=[]
        for i in range(100,200):
            side="buy" if i%2 else "sell"
            data+=f"{i},{1000+i},12.5,0.1,{side}\n"
            rows.append({"instId":"BTC-USDT","tradeId":str(i),"ts":str(1000+i),
                         "px":"12.50","sz":"0.10","side":side})
        raw=json.dumps({"code":"0","data":rows}).encode()
        self.assertEqual(compare_sample(data.encode(),200,raw)["status"],"matched_both_sides")
        rows[0]["side"]="buy"
        self.assertEqual(compare_sample(data.encode(),200,json.dumps({"code":"0","data":rows}).encode())["side_mismatch"],1)
