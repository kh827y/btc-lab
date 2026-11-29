import json
import tempfile
import unittest
from pathlib import Path
from collect_bls_release_index import parse_index,run,index_url

def sample(kind,title):
    return f'''<ul>
    <li>January 2013 {title} (<a href="/news.release/archives/{kind}_02212013.pdf">PDF</a>)</li>
    <li><a href="/news.release/archives/{kind}_12122023.htm">November 2023 {title}</a>
    (<a href="/news.release/archives/{kind}_12122023.pdf">PDF</a>)</li>
    <li><a href="/news.release/archives/{kind}_01112024.pdf">December 2023 {title}</a></li>
    <li><a href="https://example.org/news.release/archives/{kind}_03122013.pdf">February 2013 {title}</a></li>
    </ul>'''.encode()

class BLSIndexTests(unittest.TestCase):
    def test_links_and_cutoff(self):
        for kind,title in (("cpi","Consumer Price Index"),("empsit","Employment Situation")):
            r=parse_index(sample(kind,title),kind)
            self.assertEqual(set(r),{"2013-01","2023-11"})
            self.assertEqual(r["2013-01"]["release_date"],"2013-02-21")
            self.assertEqual(set(r["2023-11"]["links"]),{"htm","pdf"})
    def test_conflict_rejected(self):
        raw=sample("cpi","Consumer Price Index").replace(b"cpi_12122023.pdf",b"cpi_12132023.pdf")
        with self.assertRaises(ValueError):
            parse_index(raw,"cpi")
    def test_empty_and_unknown(self):
        with self.assertRaises(ValueError):
            parse_index(b"<html>Nothing</html>","cpi")
        with self.assertRaises(ValueError):
            index_url("untrusted")
    def test_metadata_only_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def get(url):
                self.assertIn(url,(index_url("cpi"),index_url("empsit")))
                kind="cpi" if url==index_url("cpi") else "empsit"
                return sample(kind,"Consumer Price Index" if kind=="cpi" else "Employment Situation")
            r=run(root,get)
            self.assertEqual(r["families"]["cpi"]["count"],2)
            self.assertEqual(r["families"]["cpi"]["status"],"partial")
            self.assertEqual(len(r["families"]["cpi"]["missing_reference_months"]),129)
            self.assertEqual(len(list(root.glob("*/"+"*.json"))),2)
    def test_offline_import_no_network_and_preserve_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            input_dir=root/"input"
            input_dir.mkdir()
            for kind,title in (("cpi","Consumer Price Index"),("empsit","Employment Situation")):
                (input_dir/(kind+".htm")).write_bytes(sample(kind,title))
            def fail(_):
                raise AssertionError("Unexpected network")
            output=root/"output"
            report=run(output,fail,offline_dir=input_dir)
            self.assertEqual(report["families"]["cpi"]["source"]["mode"],"owner_supplied_html_unverified_origin")
            self.assertEqual(report["families"]["cpi"]["status"],"partial")
            self.assertEqual(len(list(output.glob("cpi/*.html"))),1)
            # A repeated import does not replace existing files.
            run(output,fail,offline_dir=input_dir)
            self.assertEqual(len(list(output.glob("cpi/*.html"))),1)

if __name__=="__main__":
    unittest.main()
