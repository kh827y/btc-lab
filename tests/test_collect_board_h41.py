import tempfile
import unittest
from pathlib import Path
from collect_board_h41 import parse, acquire, address

DAY="2023-12-28"

def sample():
    header="<tr><th>Assets, liabilities, and capital</th><th>Eliminations from consolidation</th><th>Wednesday<br>Dec 27, 2023</th><th colspan='2'>Change since</th></tr>"
    def row(label,value):
        return f"<tr><th>{label}</th><td>(0)</td><td>{value}</td><td>0</td><td>0</td></tr>"
    return ("<html>Release Date: Thursday, December 28, 2023"
            "<table>"+row("Total assets","999")+"</table>"
            "<table>"+header+row("Total assets","1,000,000")+"</table>"
            "<table>"+header+row("Reverse repurchase agreements<sup>12</sup>","100,000")
            +row("U.S. Treasury, General Account","200,000")+row("Total liabilities","950,000")
            +row("Total capital","50,000")+"</table></html>").encode()

class BoardH41Tests(unittest.TestCase):
    def test_scope_and_observation(self):
        r=parse(sample(),DAY)
        self.assertEqual(r["observation_date"],"2023-12-27")
        self.assertEqual(r["fields"]["total_assets"],1000000)
        self.assertEqual(r["fields"]["reverse_repo_total"],100000)
    def test_date_and_accounting_rejection(self):
        with self.assertRaises(ValueError):
            parse(sample(),"2023-12-21")
        with self.assertRaises(ValueError):
            parse(sample().replace(b"950,000",b"900,000"),DAY)
        with self.assertRaises(ValueError):
            address("2024-01-04")
    def test_verified_delayed_holiday(self):
        for release, obs, heading in (
            ("2014-12-29", "2014-12-24", b"Monday, December 29, 2014"),
            ("2020-12-28", "2020-12-23", b"Monday, December 28, 2020"),
        ):
            day = obs[8:]
            raw = sample().replace(b"Thursday, December 28, 2023", heading)
            raw = raw.replace(b"Dec 27, 2023", f"Dec {day}, {obs[:4]}".encode())
            self.assertEqual(parse(raw, release)["observation_date"], obs)
        raw = sample().replace(b"Thursday, December 28, 2023", b"Monday, December 25, 2023")
        raw = raw.replace(b"Dec 27, 2023", b"Dec 20, 2023")
        with self.assertRaises(ValueError):
            parse(raw, "2023-12-25")
    def test_verified_archive_date_mismatches(self):
        for archive, release, obs, heading in (
            ("2016-11-18", "2016-11-17", "2016-11-16", b"Thursday, November 17, 2016"),
            ("2019-11-28", "2019-11-29", "2019-11-27", b"Friday, November 29, 2019"),
        ):
            raw = sample().replace(b"Thursday, December 28, 2023", heading)
            raw = raw.replace(b"Dec 27, 2023", f"Nov {obs[8:]}, {obs[:4]}".encode())
            out = parse(raw, archive)
            self.assertEqual(out["release_date"], release)
            self.assertEqual(out["archive_date"], archive)
            self.assertEqual(out["conservative_available_date"], max(archive, release))
            self.assertEqual(out["observation_date"], obs)
    def test_missing_rejected(self):
        with self.assertRaises(ValueError):
            parse(sample().replace(b"Total capital",b"Other capital"),DAY)
    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            a=acquire(root,DAY,lambda _:sample())
            def fail(_):
                raise AssertionError("Unexpected network")
            self.assertEqual(a,acquire(root,DAY,fail))
            next(root.rglob("*.html")).write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                acquire(root,DAY,fail)

if __name__=="__main__":
    unittest.main()
