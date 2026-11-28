import gzip
import io
import unittest
import zipfile
from datetime import datetime, timezone

from spot_archive_probe import inspect_csv, source_url, unpack


def ms(s):
    return int(datetime.fromisoformat(s).timestamp()) * 1000


class SpotArchiveProbeTest(unittest.TestCase):
    def test_bybit_utc_day(self):
        start = ms("2023-01-15T00:00:00+00:00")
        body = "id,timestamp,price,volume,side\n" + "".join(
            f"{i+1},{start+i*3600000},100,0.1,buy\n" for i in range(24))
        raw = body.encode()
        r = inspect_csv("bybit", "2023-01-15", unpack("bybit", gzip.compress(raw)))
        self.assertEqual(r["status"], "format_pass")
        self.assertEqual(r["hours_with_trades"], 24)
        self.assertEqual(r["id_range_missing"], 0)
        self.assertFalse(r["complete_trade_tape_proven"])

    def test_okx_eight_hour_offset(self):
        start = ms("2023-01-14T16:00:00+00:00")
        body = "instrument_name,trade_id,side,price,size,created_time\n" + "".join(
            f"BTC-USDT,{i+9},sell,100,0.2,{start+i*3600000}\n" for i in range(24))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("sample.csv", body)
        r = inspect_csv("okx", "2023-01-15", unpack("okx", buf.getvalue()))
        self.assertEqual(r["status"], "format_pass")
        self.assertEqual(r["expected_day_utc_start"], "2023-01-14T16:00:00+00:00")
        self.assertEqual(r["outside_expected_day"], 0)

    def test_invalid_and_duplicate_records(self):
        start = ms("2023-01-15T00:00:00+00:00")
        body = ("id,timestamp,price,volume,side\n"
                f"1,{start},100,0.1,buy\n"
                f"1,{start},100,0.1,buy\n"
                f"2,{start-1},100,0.1,sell\n"
                f"3,{start},NaN,1,buy\n")
        r = inspect_csv("bybit", "2023-01-15", body.encode())
        self.assertEqual(r["status"], "needs_review")
        self.assertEqual((r["duplicate_ids"], r["outside_expected_day"], r["invalid_rows"]), (1,1,1))

    def test_unknown_header_and_fixed_dates(self):
        self.assertEqual(inspect_csv("bybit","2023-01-15",b"x,y\n1,2\n")["status"],"unrecognized_schema")
        with self.assertRaises(ValueError):
            source_url("bybit","2026-11-28")


if __name__ == "__main__":
    unittest.main()
