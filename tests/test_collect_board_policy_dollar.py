import unittest
import tempfile
from pathlib import Path
from datetime import date,timedelta
from collect_board_policy_dollar import parse_h10,parse_policy,HEADER,START,END,acquire

def table(rows):
    return ("<html><table>"+"".join("<tr>"+"".join(f"<td>{x}</td>" for x in r)+"</tr>" for r in rows)+"</table></html>").encode()

def fx(day="January 8, 2018", base="JAN97=100", extra=False):
    rows=[["COUNTRY","CURRENCY","Jan. 1","Jan. 2","Jan. 3","Jan. 4","Jan. 5"],
          ["1) BROAD",base,"ND","100","101","102","103"]]
    if extra:
        rows.append(["4) BROAD - goods only","JAN97=100","ND","110","111","112","113"])
    return table(rows).replace(b"<html>",f"<html>Release Date: {day}".encode())

class BoardPolicyDollarTests(unittest.TestCase):
    def test_old_index_missing_preserved(self):
        r=parse_h10(fx(),"2018-01-08")
        self.assertEqual(r["regime"],"pre_2019_goods")
        self.assertIsNone(r["series"]["broad_goods_only_1997"]["2018-01-01"])
        self.assertEqual(r["series"]["broad_goods_only_1997"]["2018-01-05"],"103")
    def test_bases_separate(self):
        raw=fx("January 13, 2020","JAN06=100",True)
        for i in range(5,0,-1):
            raw=raw.replace(f"Jan. {i}</td>".encode(),f"Jan. {i+5}</td>".encode())
        r=parse_h10(raw,"2020-01-13")
        self.assertEqual(set(r["series"]),{"broad_goods_only_1997","broad_goods_services_2006"})
        self.assertEqual(r["regime"],"new_method_reindexed")
    def test_archive_date_exception(self):
        raw=fx("February 27, 2019","JAN06=100",True)
        for i in range(1,6):
            raw=raw.replace(f"Jan. {i}</td>".encode(),f"Feb. {17+i}</td>".encode())
        out=parse_h10(raw,"2019-02-25")
        self.assertEqual(out["release_date"],"2019-02-27")
        self.assertEqual(out["conservative_available_date"],"2019-02-27")
        with self.assertRaises(ValueError):
            parse_h10(raw,"2019-02-24")
    def test_delayed_2016_release(self):
        raw=fx("June 2, 2016")
        for i in range(1,6):
            raw=raw.replace(f"Jan. {i}</td>".encode(),f"May {22+i}</td>".encode())
        result=parse_h10(raw,"2016-05-31")
        self.assertEqual(result["conservative_available_date"],"2016-06-02")
    def test_corrected_2020_weeks(self):
        for archive, first, labels in (
            ("2020-01-06","2019-12-30",["Dec. 30","Dec. 31","Jan. 1","Jan. 2","Jan. 3"]),
            ("2020-01-13","2020-01-06",[f"Jan. {i}" for i in range(6,11)]),
            ("2020-01-20","2020-01-13",[f"Jan. {i}" for i in range(13,18)]),
        ):
            raw=table([["COUNTRY","CURRENCY",*labels],
                       ["1) BROAD","JAN06=100","100","101","102","103","104"]])
            raw=raw.replace(b"<html>",b"<html>Data for the Broad index were corrected. Release Date: January 30, 2020")
            out=parse_h10(raw,archive)
            self.assertEqual(min(out["series"]["broad_goods_services_2006"]),first)
            self.assertEqual(out["conservative_available_date"],"2020-01-30")
            self.assertIn("source_correction",out)
            with self.assertRaises(ValueError):
                parse_h10(raw.replace(b"were corrected",b"were published"),archive)
        with self.assertRaises(ValueError):
            parse_h10(raw,"2020-01-06")
    def test_cache_digest(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            a=acquire(root,"test.json","source",lambda raw:parse_h10(raw,"2018-01-08"),lambda _:fx())
            def fail(_):
                raise AssertionError("Unexpected download")
            self.assertEqual(a,acquire(root,"test.json","source",fail,fail))
            (root/"test.json").write_text("{}")
            with self.assertRaises(ValueError):
                acquire(root,"test.json","source",fail,fail)
    def test_bad_date_or_base(self):
        with self.assertRaises(ValueError):
            parse_h10(fx(base="UNKNOWN"),"2018-01-08")
        with self.assertRaises(ValueError):
            parse_h10(fx(),"2018-01-15")
    def test_policy_daily_expansion(self):
        rows=[HEADER,["31 December 2008","ND","0","0.25"]]
        for i in range(24):
            d=date(2015,1,1)+timedelta(days=30*i)
            rows.append([d.strftime("%d %B %Y"),"ND","0.25","0.50"])
        rows.append(["27 July 2023","ND","5.25","5.50"])
        r=parse_policy(table(rows))
        self.assertEqual(len(r["rows"]),(END-START).days)
        self.assertEqual(r["rows"]["2013-01-01"]["lower_percent"],"0")
        self.assertEqual(r["rows"]["2023-12-31"]["upper_percent"],"5.50")
        self.assertEqual(len(r["events"]),25)
        with self.assertRaises(ValueError):
            parse_policy(table(rows[:-1]))

if __name__=="__main__":
    unittest.main()
