import tempfile
import unittest
from pathlib import Path
from collect_rtdsm_employ import capture,EMPLOY,DATES

class RTDSMTests(unittest.TestCase):
    def test_capture_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=b"PK\x03\x04fixture"
            out,meta=capture(root,"employ",lambda url:raw if url==EMPLOY else self.fail("Wrong URL"))
            self.assertEqual(out,raw)
            self.assertEqual(meta["url"],EMPLOY)
            self.assertEqual((root/"employ"/meta["sha256"]/"source.xlsx").read_bytes(),raw)
            self.assertEqual(capture(root,"employ",lambda _:raw),(out,meta))
    def test_wrong_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            for key in ("employ","dates"):
                with self.assertRaises(ValueError):
                    capture(Path(tmp),key,lambda _:b"<html>Access denied</html>")
            self.assertEqual(list(Path(tmp).rglob("source.*")),[])
