"""Offline metadata-only audit of the downloaded Binance USD-M BTCUSDT OI cache.
No networking, no source changes, no outcomes or eligibility claims.
"""
import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import zipfile

ROOT = Path(__file__).resolve().parent / 'data/acquisition_post2023/binance_derivatives_v1/metrics'
FIRST, END = date(2024, 1, 1), date(2026, 4, 1)
BASE = 'https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/'
CAP = 2 * 1024 * 1024
HEX = re.compile(r'[0-9a-f]{64}')


def read(path, cap):
    if any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)() for p in (path, *path.parents)):
        raise ValueError('linked path')
    if not path.is_file():
        raise FileNotFoundError('missing cache file')
    with path.open('rb') as f:
        raw = f.read(cap + 1)
    if len(raw) > cap:
        raise ValueError('file exceeds cap')
    return raw


def read_cached_archive(folder, url, name):
    """Verify immutable source identity and bytes without any network fallback."""
    meta = json.loads(read(folder / 'source.json', 8192))
    h = meta['sha256']
    if not isinstance(h, str) or not HEX.fullmatch(h) or meta['url'] != url:
        raise ValueError('receipt identity')
    raw = read(folder / (h + '.zip'), CAP)
    checksum = read(folder / (h + '.CHECKSUM'), 4096).decode('ascii').split()
    if (type(meta['bytes']) is not int or meta['bytes'] != len(raw)
            or hashlib.sha256(raw).hexdigest() != h or len(checksum) != 2
            or checksum[0].lower() != h or checksum[1].lstrip('*') != name):
        raise ValueError('checksum or size mismatch')
    return raw, h


def inspect_day(root, day, *, include_samples=False):
    label = day.isoformat()
    name = 'BTCUSDT-metrics-' + label + '.zip'
    raw, h = read_cached_archive(root / label, BASE + name, name)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members = z.infolist()
        if len(members) != 1:
            raise ValueError('unexpected members')
        m = members[0]
        if (m.filename != name[:-4] + '.csv' or m.is_dir() or m.file_size > CAP
                or stat.S_IFMT(m.external_attr >> 16) not in (0, stat.S_IFREG)
                or m.flag_bits & 1 or m.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
            raise ValueError('unexpected member')
        with z.open(m) as f:
            data = f.read(CAP + 1)
    if len(data) > CAP:
        raise ValueError('CSV exceeds cap')
    rows = csv.reader(io.StringIO(data.decode('utf-8-sig'), newline=''))
    header = next(rows, [])
    required = ('create_time', 'symbol', 'sum_open_interest', 'sum_open_interest_value')
    if len(header) != len(set(header)) or not set(required) <= set(header):
        raise ValueError('unexpected header')
    cols = [header.index(k) for k in required]
    seen, conflicts = {}, set()
    q = dict(rows=0, naive_timestamps=0, invalid_timestamp=0, wrong_date=0,
             off_grid=0, wrong_symbol=0, invalid_values=0, duplicates=0)
    for row in rows:
        q['rows'] += 1
        if q['rows'] > 2000 or len(row) != len(header) or any(len(x) > 512 for x in row):
            raise ValueError('unexpected row structure')
        stamp, symbol, quantity, value = (row[i] for i in cols)
        if symbol != 'BTCUSDT':
            q['wrong_symbol'] += 1
            continue
        try:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?', stamp):
                raise ValueError('timestamp precision')
            t = datetime.fromisoformat(stamp.replace('Z', '+00:00'))
        except ValueError:
            q['invalid_timestamp'] += 1
            continue
        if t.tzinfo is None:
            q['naive_timestamps'] += 1
            t = t.replace(tzinfo=timezone.utc)
        else:
            try:
                t = t.astimezone(timezone.utc)
            except (ValueError, OverflowError):
                q['invalid_timestamp'] += 1
                continue
        if t.date() != day:
            q['wrong_date'] += 1
            continue
        if t.second or t.microsecond or t.minute % 5:
            q['off_grid'] += 1
            continue
        slot = t.hour * 12 + t.minute // 5
        try:
            pair = Decimal(quantity), Decimal(value)
            if not all(x.is_finite() and x > 0 for x in pair):
                raise ValueError('nonpositive or nonfinite')
        except (InvalidOperation, ValueError):
            q['invalid_values'] += 1
            pair = None
        if slot in seen:
            q['duplicates'] += 1
            if pair != seen[slot]:
                conflicts.add(slot)
        else:
            seen[slot] = pair
    valid = {s for s, pair in seen.items() if pair is not None and s not in conflicts}
    result = dict(date=label, source_sha256=h, status='inspected', **q,
                conflicting_slots=len(conflicts), valid_slots=len(valid),
                missing_slots=[s for s in range(288) if s not in valid])
    # Samples are internal only, never part of the default audit or mailbox report.
    return (result, {s: seen[s] for s in sorted(valid)}) if include_samples else result


def audit(root=ROOT, start=FIRST, end=END):
    if not FIRST <= start < end <= END:
        raise ValueError('outside approved archive span')
    days = []
    day = start
    while day < end:
        try:
            result = inspect_day(Path(root), day)
        except (OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile, csv.Error, RuntimeError, NotImplementedError) as exc:
            result = dict(date=day.isoformat(), status='unavailable', error_type=type(exc).__name__)
        days.append(result)
        day += timedelta(days=1)
    good = [d for d in days if d['status'] == 'inspected']
    return dict(schema='oi-raw-grid-audit-v1', start=start.isoformat(), end_exclusive=end.isoformat(),
                expected_days=len(days), inspected_days=len(good), expected_slots=288*len(days),
                valid_slots=sum(d['valid_slots'] for d in good), days=days,
                research_eligible=False, units_verified=False, pit_verified=False,
                limitations=['Naive timestamps interpreted as UTC, not independently verified.',
                             'Positive finite decimals are not proof of units or contract semantics.',
                             'No price comparison or original publication-time proof.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', type=date.fromisoformat, default=FIRST)
    parser.add_argument('--end', type=date.fromisoformat, default=END)
    args = parser.parse_args()
    print(json.dumps(audit(start=args.start, end=args.end), separators=(',', ':')))
