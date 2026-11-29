import tempfile
import unittest
from pathlib import Path
from collect_bea_release_index import parse_page,run,address

def page(rows):
    return ("<table><tr><th>News Release</th><th>Published</th></tr>"+"".join(f'<tr><td><a href="{href}">{title}</a></td><td>{stamp}</td></tr>' for title,stamp,href in rows)+"</table>").encode()

class BEAIndexTests(unittest.TestCase):
    def test_cutoff_and_scope(self):
        raw=page([("Personal Income and Outlays, December 2023","January 26, 2024","/news/2024/pce-dec"),
                  ("Personal Income and Outlays, November 2023","December 22, 2023","/news/2023/pce-nov"),
                  ("Gross Domestic Product, Third Quarter 2023 (Advance Estimate)","October 26, 2023","/news/2023/gdp"),
                  ("Gross Domestic Product by State, Third Quarter 2023 (Advance Estimate)","October 24, 2023","/news/2023/gdp-state")])
        self.assertEqual(len(parse_page(raw,"pce")[1]),1)
        self.assertEqual(len(parse_page(raw,"gdp")[1]),1)
    def test_link_scope_and_order(self):
        with self.assertRaises(ValueError):
            parse_page(page([("Personal Income and Outlays, June 2023","July 28, 2023","https://example.org/news/2023/pce")]),"pce")
        with self.assertRaises(ValueError):
            parse_page(page([("Other","January 1, 2013","/news/2013/a"),("Other","January 1, 2023","/news/2023/b")]),"pce")
        with self.assertRaises(ValueError):
            address("gdp",30)
    def test_pagination_and_stop(self):
        pages=[page([("Personal Income and Outlays, January 2013","March 1, 2013","/news/2013/pce-jan")]),
               page([("Personal Income and Outlays, November 2012","December 22, 2012","/news/2012/pce-nov")])]
        with tempfile.TemporaryDirectory() as d:
            def getter(url):
                return pages[[address("pce",i) for i in range(2)].index(url)]
            r=run(Path(d),"pce",getter)
            self.assertEqual(r["pages"],2)
            self.assertEqual(r["releases"],1)
            self.assertEqual(len(list((Path(d)/"pce").glob("*.json"))),1)
    def test_duplicate_rejected(self):
        raw=page([("Personal Income and Outlays, January 2013","March 1, 2013","/news/2013/pce-jan")])
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                run(Path(d),"pce",lambda _:raw)
if __name__=="__main__":
    unittest.main()
