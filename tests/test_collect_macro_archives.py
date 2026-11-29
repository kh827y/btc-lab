import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from collect_macro_archives import commands,run,inventory

class MacroArchiveTests(unittest.TestCase):
    def test_fixed_commands(self):
        c=list(commands(["rates","board","recent","bea","rtdsm"]))
        self.assertEqual(len(c),31)
        self.assertEqual(c[0],("rates",["collect_treasury.py"]))
        self.assertEqual(c[-1],("rtdsm",["collect_rtdsm_ruc.py"]))
        self.assertFalse(any("alfred" in str(x) or "bls" in str(x) for x in c))
        with self.assertRaises(ValueError):
            list(commands(["arbitrary"]))
    def test_inventory_only_and_hash_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            raw=b"synthetic archive"
            d=hashlib.sha256(raw).hexdigest()
            p=root/"rtdsm_employ_v1"/"employ"/d
            p.mkdir(parents=True)
            (p/"source.json").write_text(json.dumps({"sha256":d,"bytes":len(raw)}))
            (p/"source.xlsx").write_bytes(raw)
            r=run(["rtdsm","bea"],runner=lambda *a,**k:self.fail("Unexpected command"),root=root)
            self.assertEqual(r["commands"],[])
            self.assertEqual(r["inventory"]["rtdsm"]["verified_raw"],1)
            self.assertEqual(r["inventory"]["bea"]["status"],"not_seen")
            (p/"source.xlsx").write_bytes(b"x"*len(raw))
            self.assertEqual(inventory(root,["rtdsm"])["rtdsm"]["digest_or_size_mismatch"],1)
            (p/"source.xlsx").unlink()
            self.assertEqual(inventory(root,["rtdsm"])["rtdsm"]["raw_not_found"],1)
    def test_invalid_groups_and_nondefault_download_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            for g in ([],["bea","bea"],["unknown"]):
                with self.assertRaises(ValueError):
                    run(g,root=Path(tmp))
            with self.assertRaises(ValueError):
                run(["bea"],True,root=Path(tmp))
