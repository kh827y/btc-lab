import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pandas as pd

from data_history_recovery import (API, API_COMMITS, PATHS, RAW, daily_samples,
                                   history, run, summaries, update_counts)

A, B, C = "a"*40, "b"*40, "c"*40
FRED = PATHS[0]


def commit(sha, date):
    return {"sha": sha, "commit": {"committer": {"date": date}}}


class RecoveryTests(unittest.TestCase):
    def test_daily_sample_keeps_both_endpoints(self):
        items = [(A, pd.Timestamp("2026-01-01T01:00Z")),
                 (B, pd.Timestamp("2026-01-01T02:00Z")),
                 (C, pd.Timestamp("2026-01-01T03:00Z"))]
        self.assertEqual([x[0] for x in daily_samples(items)], [A, C])

    def test_history_pins_path_and_commit(self):
        def get(url):
            q = parse_qs(urlparse(url).query)
            self.assertEqual(q["sha"], [A])
            self.assertEqual(q["path"], [FRED])
            return json.dumps([commit(B, "2026-01-01T02:00:00Z")]).encode()
        items, complete = history(A, FRED, get)
        self.assertTrue(complete)
        self.assertEqual(items, [(B, pd.Timestamp("2026-01-01T02:00Z"))])

    def test_union_retains_old_valid_observations_and_counts_revisions(self):
        u = {}
        cut = pd.Timestamp("2026-02-03T00:00Z")
        update_counts(u, FRED, {"series":{"DGS2":{"2026-01-01":3.21,
                                                    "2026-01-02":3.22}}}, cut)
        update_counts(u, FRED, {"series":{"DGS2":{"2026-01-02":3.23,
                                                    "2026-01-03":3.24}}}, cut)
        update_counts(u, FRED, {"series":{}}, cut)
        rows = summaries(u)
        two = next(v for k,v in rows.items() if "UST 2Y" in k)
        self.assertEqual(two["unique_valid_observations"], 3)
        self.assertEqual(two["timestamps_with_different_sampled_values"], 1)
        self.assertNotIn("3.23", str(rows))
        self.assertEqual(two["pit"], "unverified")

    def test_capture_pins_raw_bytes_and_handles_missing_snapshot(self):
        raw = b'{"2023-11-15T00:00:00+00:00":{"1M":{"atm_iv_pct":4.321}}}'
        def get(url):
            if url == API:
                return json.dumps({"sha": A}).encode()
            if url.startswith(API_COMMITS + "?"):
                return json.dumps([commit(B, "2026-01-01T00:00:00Z")]).encode()
            if url == RAW + B + "/" + PATHS[3]:
                return raw
            raise OSError("missing")
        with tempfile.TemporaryDirectory() as d:
            r = run(capture=d, getter=get)
            self.assertEqual(r["commit"], A)
            self.assertEqual(r["paths"][FRED]["status"], "restricted_pending_permissions")
            self.assertEqual(r["paths"][PATHS[3]]["status"], "sampled")
            self.assertTrue(all(r["paths"][p]["status"] == "partial" for p in PATHS[1:3]))
            blobs = list(Path(d).rglob("*.json"))
            self.assertEqual(len(blobs), 1)
            self.assertEqual(blobs[0].read_bytes(), raw)
            self.assertNotIn("4.321", str(r))


if __name__ == "__main__":
    unittest.main()
