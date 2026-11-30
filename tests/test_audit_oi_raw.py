import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from datetime import date
from audit_oi_raw import audit, BASE, inspect_day

DAY = date(2024, 1, 1)
NAME = 'BTCUSDT-metrics-2024-01-01.zip'
HEADER = 'create_time,symbol,sum_open_interest,sum_open_interest_value\n'


def cache(root, rows):
    folder = root / DAY.isoformat()
    folder.mkdir()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(NAME[:-4] + '.csv', HEADER + '\n'.join(rows))
    raw = buf.getvalue()
    h = hashlib.sha256(raw).hexdigest()
    (folder / (h + '.zip')).write_bytes(raw)
    (folder / (h + '.CHECKSUM')).write_text(h + '  ' + NAME)
    (folder / 'source.json').write_text(json.dumps(dict(url=BASE + NAME, sha256=h, bytes=len(raw))))
    return folder / (h + '.zip')


class AuditTest(unittest.TestCase):
    def test_full_grid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache(root, [f'2024-01-01 {s//12:02}:{s%12*5:02}:00,BTCUSDT,1,2' for s in range(288)])
            d = inspect_day(root, DAY)
            self.assertEqual(d['valid_slots'], 288)
            self.assertEqual(d['naive_timestamps'], 288)
            self.assertEqual(d['missing_slots'], [])

    def test_bad_rows_and_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache(root, ['2024-01-01 00:00:00,BTCUSDT,1,2',
                         '2024-01-01T00:00:00Z,BTCUSDT,1.0,2.00',
                         '2024-01-01 00:05:00,BTCUSDT,1,2',
                         '2024-01-01 00:05:00,BTCUSDT,1,3',
                         '2024-01-01 00:11:00,BTCUSDT,1,2',
                         '2024-01-01 00:15:00,BTCUSDT,NaN,2',
                         '2024-01-01 00:20:00,ETHUSDT,1,2',
                         '2024-01-02 00:00:00,BTCUSDT,1,2',
                         '2024-01-01,BTCUSDT,1,2'])
            d = inspect_day(root, DAY)
            self.assertEqual(d['valid_slots'], 1)
            self.assertEqual(d['duplicates'], 2)
            self.assertEqual(d['conflicting_slots'], 1)
            for k in ('off_grid','invalid_values','wrong_symbol','wrong_date','invalid_timestamp'):
                self.assertEqual(d[k], 1)

    def test_cache_tamper_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p = cache(root, ['2024-01-01 00:00:00,BTCUSDT,1,2'])
            p.write_bytes(b'changed')
            r = audit(root, DAY, date(2024,1,3))
            self.assertEqual(r['inspected_days'], 0)
            self.assertEqual(r['valid_slots'], 0)
            self.assertFalse(r['research_eligible'])
            self.assertEqual([d['error_type'] for d in r['days']], ['ValueError','FileNotFoundError'])

    def test_timestamp_overflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache(root, ['0001-01-01T00:00:00+01:00,BTCUSDT,1,2',
                         '2024-01-01 00:05:00,BTCUSDT,1,2'])
            d = inspect_day(root, DAY)
            self.assertEqual(d['invalid_timestamp'], 1)
            self.assertEqual(d['valid_slots'], 1)

    def test_span_guard(self):
        with self.assertRaises(ValueError):
            audit(start=date(2023,12,31))
