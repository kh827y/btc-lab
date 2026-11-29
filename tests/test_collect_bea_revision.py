import tempfile
import unittest
from datetime import date
from io import BytesIO
from pathlib import Path
import zipfile

from collect_bea_revision import URL,WORKBOOK,DAY,TITLE,acquire_revision,inspect_workbook,monthly_revision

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
    def test_monthly_revision(self):
        from unittest.mock import patch
        rows={1:{"A1":"Release date:","C1":"December 23, 2025"}}
        table={
            2:{"A2":"Table 5. Price Indexes for Personal Consumption Expenditures: Level and Percent Change from Preceding Period (Months)"},
            4:{c+"4":"2025" for c in "GHIJ"},
            5:dict(zip(("G5","H5","I5","J5"),("June","July r","Aug. r","Sept. r"))),
            6:{"B6":"Chain-type price indexes (2017=100), seasonally adjusted"},
            18:{"B18":"Percent change from preceding period in price indexes, seasonally adjusted at monthly rates"},
            7:{"A7":"1","B7":"Personal consumption expenditures (PCE)","G7":"126.743","H7":"126.957","I7":"127.287","J7":"127.626"},
            13:{"A13":"6","B13":"PCE excluding food and energy","G13":"126.121","H13":"126.426","I13":"126.707","J13":"126.955"},
            19:{"A19":"11","B19":"Personal consumption expenditures (PCE)","H19":"0.2","I19":"0.3","J19":"0.3"},
            25:{"A25":"16","B25":"PCE excluding food and energy","H25":"0.2","I25":"0.2","J25":"0.2"},
        }
        with patch("collect_bea_revision.cells",return_value=[("Contents",rows),("Table 5",table)]):
            result=monthly_revision(b"fixture")
            self.assertEqual(result["2025-08"]["pce_price_mom_percent"]["value"],"0.3")
            self.assertEqual(result["2025-09"]["core_pce_price_mom_percent"]["source_cell"],"J25")
            table[19]["I19"]="2.7"
            with self.assertRaises(ValueError):
                monthly_revision(b"fixture")
            table[19]["I19"]="0.3"
            table[18]["B18"]="Percent change from month one year ago"
            with self.assertRaises(ValueError):
                monthly_revision(b"fixture")
    def test_invalid_workbook(self):
        with self.assertRaises(ValueError):
            inspect_workbook(b"<html>error</html>")
        b=BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("../escape","bad")
        with self.assertRaises(ValueError):
            inspect_workbook(b.getvalue())
