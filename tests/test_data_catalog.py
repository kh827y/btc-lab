import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from data_catalog import (API, RAW, CVD, capture_blob, coverage, cvd_structure,
                          decode, hash_bytes, public_inventory, local_inventory)


class CatalogTest(unittest.TestCase):
    def test_capture_is_content_addressed_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            raw = b'{"test":1}'
            h = capture_blob(raw, d)
            self.assertEqual(h, hash_bytes(raw))
            self.assertEqual(capture_blob(raw, d), h)
            self.assertNotEqual(capture_blob(b'{"test":2}', d), h)
            p = Path(d) / "blobs" / h[:2] / (h + ".json")
            self.assertEqual(p.read_bytes(), raw)
            p.write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                capture_blob(raw, d)
            self.assertEqual(p.read_bytes(), b"corrupt")

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(ValueError):
            decode(b'{"x":1,"x":2}')

    def test_inventory_pins_all_reads_and_keeps_missing_sources(self):
        sha = "a" * 40
        calls = []
        def get(url):
            calls.append(url)
            if url == API:
                return json.dumps({"sha": sha}).encode()
            if url.endswith(CVD):
                return b'{"hourly":{}}'
            raise OSError("unavailable test source")
        result = public_inventory(getter=get)
        self.assertEqual(result["commit"], sha)
        self.assertTrue(all(x.startswith(RAW + sha + "/") for x in calls[1:]))
        self.assertEqual(result["files"][CVD]["status"], "read")
        self.assertTrue(any(v["status"] == "unavailable" for v in result["files"].values()))
        self.assertTrue(result["files"][CVD]["sha256"])

    def test_coverage_is_metadata_not_values(self):
        s = pd.Series([1.23456789, None, 8.7654321],
                      index=pd.date_range("2024-01-01", periods=3, tz="UTC"))
        r = coverage(s, "D")
        self.assertEqual(r["observations"], 2)
        self.assertEqual(r["null_or_missing_slots"], 1)
        self.assertNotIn("1.23456789", str(r))
        self.assertEqual(r["pit"], "unverified")

    def test_cvd_proof_is_distinct_from_source_complete(self):
        data = {"hourly": {"coinbase": {
            "2024-01-01T00:00:00Z": {"complete": True, "integrity": "id_continuous_verified"},
            "2024-01-01T01:00:00Z": {"complete": True},
            "2024-01-01T02:00:00Z": {"complete": False},
            "2024-01-01T03:00:00Z": {"complete": True, "integrity": "id_continuous_verified"},
        }}}
        x = cvd_structure(data, pd.Timestamp("2024-01-01T03:30:00Z"))["coinbase"]
        self.assertEqual((x["closed_hour_records"], x["source_marked_complete"],
                          x["id_verified_complete"]), (3, 2, 1))

    def test_local_missing_paths_dont_create_database_or_read_keys(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "data").mkdir()
            (root / "data" / "provider_keys.json").write_text("secret placeholder")
            r = local_inventory(root)
            self.assertTrue(all(x["status"] == "unavailable" for x in r["files"].values()))
            self.assertNotIn("secret placeholder", str(r))
            self.assertFalse((root / "data" / "history.sqlite3").exists())


    def test_local_cli_survives_public_rate_limit(self):
        from data_catalog import main
        from unittest.mock import patch
        from urllib.error import HTTPError
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"inventory.json"
            err=HTTPError(API,403,"rate limit exceeded",{},None)
            with patch("data_catalog.public_inventory",side_effect=err) as public, \
                 patch("data_catalog.local_inventory",return_value={"files":{"local/test":{"status":"read"}}}), \
                 patch("builtins.print"):
                main(["--local","--capture","--out",str(out)])
                public.assert_called_once()
            doc=json.loads(out.read_bytes())
            self.assertEqual(doc["local"]["files"]["local/test"]["status"],"read")
            self.assertEqual(doc["public"]["http_status"],403)
            self.assertEqual(doc["public"]["status"],"unavailable")
            self.assertIsNone(doc["public"]["commit"])
            self.assertEqual(doc["public"]["files"],{})

    def test_public_only_still_fails_on_unavailable_commit(self):
        from data_catalog import main
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"inventory.json"
            with patch("data_catalog.public_inventory",side_effect=OSError("offline")):
                with self.assertRaises(OSError):
                    main(["--out",str(out)])
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
