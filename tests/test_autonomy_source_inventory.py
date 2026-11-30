import unittest
from datetime import date
from autonomy_source_inventory import summarize_group, spot_summary, funding_summary
class InventoryTest(unittest.TestCase):
    def test_vintages_not_summed(self):
        row=dict(snapshot_verified=True,coverage={"a":{"expected":10,"valid":9}})
        r=summarize_group({"reports":[row,row]})
        self.assertEqual(r["min_best_report_coverage_bp"],9000)
        self.assertEqual(r["snapshot_metrics"],1)
    def test_duplicate_periods_not_summed(self):
        e=dict(kind="monthly",period="2024-01",expected=744,valid=740,source_verified=True,product_verified=True)
        g={"reports":[{"entries":[e]},{"entries":[e]}]}
        r=spot_summary([g],date(2024,1,1),date(2024,2,1))
        self.assertEqual(r["reported_verified_hours"],740)
        self.assertEqual(r["partial_periods"],1)
        g["reports"].append({"entries":[dict(e,valid=741)]})
        r=spot_summary([g],date(2024,1,1),date(2024,2,1))
        self.assertEqual(r["conflicting_periods"],1)
        self.assertEqual(r["reported_verified_hours"],0)
