"""Synthetic checks for the extended metadata-only audit."""
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import autonomy_oi_audit as A

class ExtendedOIAudit(unittest.TestCase):
    def test_aggregate_missing_reference_and_day(self):
        grid = dict.fromkeys(A.GRID, 0)
        grid.update(rows=2, valid_slots=2, source_sha256="a"*64)
        units = dict.fromkeys(A.UNITS, 0)
        units.update(missing_reference=2, valid_slots=2, source_sha256="a"*64)
        with patch.object(A, "monthly_reference", side_effect=FileNotFoundError), \
             patch.object(A, "inspect_day", side_effect=[grid, FileNotFoundError]), \
             patch.object(A, "screen_day", return_value=units):
            r = A.audit(Path("/unused"), date(2026,10,30), date(2026,11,1))
        t = r["totals"]
        self.assertEqual((t["expected_days"],t["inspected_days"],t["unavailable_days"]), (2,1,1))
        self.assertEqual((t["valid_slots"],t["missing_reference"],t["reference_hours"]), (2,2,0))
        self.assertFalse(r["research_eligible"])
    def test_outside_span(self):
        with self.assertRaises(ValueError):
            A.audit(start=date(2023,12,31))
