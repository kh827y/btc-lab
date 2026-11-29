import tempfile
import unittest
from datetime import date
from io import BytesIO
from pathlib import Path
import zipfile

from collect_bea_revision import URL,WORKBOOK,DAY,TITLE,acquire_revision,inspect_workbook

def fixture():
    b=BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        z.writestr("[Content_Types].xml","<Types/>")
        z.writestr("xl/workbook.xml",'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheets><sheet name="Table 1"/></sheets></workbook>')
        z.writestr("xl/worksheets/sheet1.xml","<worksheet/>")
    return b.getvalue()

class BEARevisionTests(unittest.TestCase):
    def test_capture_cache_and_provenance(self):
        record={"url":URL,"release_date":DAY,"title":TITLE}
        page=(f"<h1>{TITLE}</h1><p>December 23, 2025</p><p>July, August, and September 2025 first issued on December 5</p><a href='{WORKBOOK}'>Workbook</a>").encode()
        sources={URL:page,WORKBOOK:fixture()}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(ValueError):
                acquire_revision(root,record,date(2025,12,22),lambda _:self.fail("Unexpected network"))
            out=acquire_revision(root,record,date(2025,12,23),sources.__getitem__)
            self.assertEqual(out["periods"],["2025-07","2025-08","2025-09"])
            self.assertIsNone(out["source_stated_release_time"])
            self.assertFalse(out["numeric_values_validated"])
            self.assertFalse(out["research_eligible"])
            self.assertEqual(out["sheets"],["Table 1"])
            self.assertEqual(out,acquire_revision(root,record,date(2025,12,23),lambda _:self.fail("Unexpected network")))
            self.assertEqual(len(list(root.rglob("*.xlsx"))),1)
    def test_invalid_workbook(self):
        with self.assertRaises(ValueError):
            inspect_workbook(b"<html>error</html>")
        b=BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("../escape","bad")
        with self.assertRaises(ValueError):
            inspect_workbook(b.getvalue())
