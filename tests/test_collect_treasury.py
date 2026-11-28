import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from collect_treasury import parse, acquire, address, KINDS, NS

def sample(kind="nominal", year=2023):
    d=date(year,1,1)
    days=[]
    while d.year==year:
        if d.weekday()<5:
            days.append(d)
        d+=timedelta(days=1)
    entries=[]
    for d in days:
        fields="".join(f"<d:{f}>-0.25</d:{f}>" for f in KINDS[kind][1])
        entries.append(f"<entry><content><m:properties><d:NEW_DATE>{d}T00:00:00</d:NEW_DATE>{fields}</m:properties></content></entry>")
    return (f'<feed xmlns="{NS["a"]}" xmlns:m="{NS["m"]}" xmlns:d="{NS["d"]}">'+"".join(entries)+"</feed>").encode()

class TreasuryTests(unittest.TestCase):
    def test_both_curves_negative_rates(self):
        for kind in KINDS:
            rows=parse(sample(kind),kind,2023)
            self.assertEqual(len(rows),260)
            self.assertEqual(next(iter(rows.values()))[KINDS[kind][1][0]],"-0.25")
    def test_reject_wrong_dates_and_fields(self):
        with self.assertRaises(ValueError):
            parse(sample(year=2022),"nominal",2023)
        with self.assertRaises(ValueError):
            parse(sample("real"),"nominal",2023)
        with self.assertRaises(ValueError):
            address("nominal",2024)
    def test_missing_not_zero(self):
        raw=sample().replace(b"<d:BC_2YEAR>-0.25</d:BC_2YEAR>",b"<d:BC_2YEAR/>",1)
        rows=parse(raw,"nominal",2023)
        self.assertIsNone(next(iter(rows.values()))["BC_2YEAR"])
    def test_resume_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            a=acquire(root,"nominal",2023,lambda _:sample())
            def fail(_):
                raise AssertionError("Unexpected network")
            self.assertEqual(a,acquire(root,"nominal",2023,fail))
            next(root.rglob("*.xml")).write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                acquire(root,"nominal",2023,fail)

if __name__=="__main__":
    unittest.main()
