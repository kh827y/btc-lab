import io
import json
import tempfile
import unittest
import zipfile
from datetime import date,timedelta
from pathlib import Path
from unittest.mock import patch
from binance_minute import ms,MINUTE,filename,source,digest
from binance_minute_hourly import run,aggregate,compare,plan

def fixture(day,omit=None):
    f=1000 if day.year>=2025 else 1
    rows=[]
    for i in range(1440):
        if i==omit:
            continue
        t=(ms(day)+i*MINUTE)*f
        rows.append(",".join(map(str,[t,100,101,99,100,3,t+MINUTE*f-1,300,2,2,200,0])))
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr(filename(day.isoformat())[:-4]+".csv","\n".join(rows))
    return buf.getvalue()

class MinuteHourlyTest(unittest.TestCase):
    def test_units_and_missing_minute(self):
        for d in (date(2023,11,15),date(2025,1,15)):
            rows,q=aggregate(fixture(d,omit=62),d.isoformat(),d,d+timedelta(days=1))
            self.assertEqual(len(rows),23)
            self.assertEqual(q["incomplete_hours"],[{"hour_ms":ms(d)+3600000,"accepted_minutes":59}])
            self.assertEqual(rows[0]["buy_btc"],"120")
            self.assertEqual(rows[0]["sell_btc"],"60")
            self.assertEqual(rows[0]["net_usdt"],"6000")
            self.assertEqual(rows[0]["trades"],120)
    def test_local_receipt_and_no_network(self):
        d=date(2023,11,15)
        e=d+timedelta(days=1)
        label=d.isoformat()
        raw=fixture(d)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"input"
            path=root/"daily"/filename(label)
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            path.with_suffix(".json").write_text(json.dumps({"schema":2,"url":source("daily",label),
                "start":label,"stop":e.isoformat(),"sha256":digest(raw),"rows":1440,"rejected_rows":0}))
            output=Path(tmp)/"out"
            compact=Path(tmp)/"compact"
            with patch("urllib.request.urlopen",side_effect=AssertionError("network")):
                a=run(d,e,minute_root=root,root=output,compact_root=compact)
                b=run(d,e,minute_root=root,root=output,compact_root=compact)
            self.assertEqual(a,b)
            self.assertEqual(a["complete_hours"],24)
            self.assertEqual(len(list(output.rglob("report-*.json"))),1)
            path.write_bytes(b"bad")
            r=run(d,e,minute_root=root,root=output,compact_root=compact)
            self.assertEqual(r["complete_hours"],0)
            self.assertEqual(r["entries"][0]["status"],"unavailable")
    def test_monthly_preference_and_comparison(self):
        d=date(2023,11,15)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"monthly"/filename("2023-11")
            p.parent.mkdir()
            p.write_bytes(b"bad")
            self.assertEqual(list(plan(root,d,d+timedelta(days=1)))[0][:2],("monthly","2023-11"))
        rows,_=aggregate(fixture(d),d.isoformat(),d,d+timedelta(days=1))
        ref=[dict(r) for r in rows[1:]]
        ref[0]["buy_usdt"]="1"
        c=compare(rows,ref)
        self.assertEqual((c["common_hours"],c["exact_matches"],c["minute_only"]),(23,22,1))
        self.assertEqual(len(c["mismatch_hour_ms"]),1)
        self.assertEqual(c["field_mismatch_counts"]["buy_usdt"],1)
        self.assertEqual(c["field_mismatch_counts"]["trades"],0)
        self.assertGreater(float(c["max_scaled_volume_difference"]["buy_usdt"]),0)
