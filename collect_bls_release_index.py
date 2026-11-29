"""Enumerate BLS dated CPI and employment releases from official index pages.

Index metadata only. No numeric macro or BTC outcomes. Retain explicit missing
references; do not invent calendar dates from scheduled release conventions.
"""
import argparse
from datetime import date, datetime, timezone
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

from acquisition_dates import DEVELOPMENT_END,last_completed_utc_date
from collect_treasury import fetch
from spot_hourly_archive import write_once, json_bytes

ROOT=Path(__file__).resolve().parent/"data"/"bls_release_index_v1"
BASE="https://www.bls.gov/bls/news-release/"
KINDS={"cpi":"Consumer Price Index","empsit":"Employment Situation"}
START=date(2013,1,1)
END=date(2024,1,1)
MAX_INDEX_BYTES=4*1024*1024
MONTHS="January February March April May June July August September October November December".split()


class Items(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[]
        self.items=[]

    def handle_starttag(self,tag,attrs):
        if tag=="li":
            self.stack.append({"text":[],"links":[]})
        elif tag=="a" and self.stack:
            href=dict(attrs).get("href")
            if href:
                self.stack[-1]["links"].append(href)

    def handle_data(self,data):
        if self.stack:
            self.stack[-1]["text"].append(data)

    def handle_endtag(self,tag):
        if tag=="li" and self.stack:
            item=self.stack.pop()
            self.items.append((" ".join(" ".join(item["text"]).split()),item["links"]))


def index_url(kind):
    if kind not in KINDS:
        raise ValueError("Unknown release family")
    return BASE+kind+".htm"


def parse_index(raw,kind,*,through=None):
    if through is not None and not DEVELOPMENT_END<through<=last_completed_utc_date():
        raise ValueError("Invalid recent cutoff")
    lower=START if through is None else END
    upper=DEVELOPMENT_END if through is None else through
    url=index_url(kind)
    if len(raw)>MAX_INDEX_BYTES:
        raise ValueError("Index exceeds size cap")
    p=Items()
    p.feed(raw.decode("utf-8-sig"))
    p.close()
    rows={}
    for label,links in p.items:
        matches=re.findall(r"\b("+"|".join(MONTHS)+r")\s+(\d{4})\s+"+re.escape(KINDS[kind])+r"\b",label,re.I)
        if not matches:
            continue
        if len(matches)!=1:
            raise ValueError("Ambiguous reference month in archive index")
        m,y=matches[0]
        obs=date(int(y),MONTHS.index(m.title())+1,1)
        if not START<=obs<=upper:
            continue
        files={}
        releases=set()
        for link in links:
            u=urlsplit(urljoin(url,link))
            if u.scheme!="https" or u.netloc!="www.bls.gov" or u.query or u.fragment:
                continue
            mat=re.fullmatch(r"/news\.release/archives/"+kind+r"_(\d{8})\.(pdf|htm)",u.path,re.I)
            if not mat:
                continue
            release=datetime.strptime(mat[1],"%m%d%Y").date()
            if (release.year,release.month)<=(obs.year,obs.month) or (release-obs).days>100:
                raise ValueError("Unexpected archive release/reference alignment")
            if not lower<=release<=upper:
                continue
            fmt=mat[2].lower()
            if fmt in files and files[fmt]!=u.geturl():
                raise ValueError("Conflicting archive links")
            files[fmt]=u.geturl()
            releases.add(release.isoformat())
        if len(releases)>1:
            raise ValueError("Conflicting dates within reference month")
        key=obs.isoformat()[:7]
        if not files:
            continue
        row={"reference_month":key,"release_date":releases.pop(),"links":files}
        if key in rows and rows[key]!=row:
            raise ValueError("Conflicting archive entries for reference month")
        rows[key]=row
    if not rows:
        raise ValueError("No matching BLS archive links")
    return dict(sorted(rows.items()))


def run(root,getter=fetch,offline_dir=None,*,through=None):
    if through is not None and (offline_dir is None or not DEVELOPMENT_END<through<=last_completed_utc_date()):
        raise ValueError("Recent BLS requires explicit completed cutoff and offline input; direct access blocked")
    report={"schema":"btc-lab/bls-release-index-v1","families":{},
            "limitations":["Only index links, not verified document contents or embargo times.",
                           "Cutoff applies to release date, not reference month alone.",
                           "Archived document may be a corrected release. No economic values."]}
    for kind in KINDS:
        url=index_url(kind)
        try:
            if offline_dir is None:
                raw=getter(url)
                mode="direct_http"
            else:
                p=Path(offline_dir)/(kind+".htm")
                if p.stat().st_size>MAX_INDEX_BYTES:
                    raise ValueError("Index exceeds size cap")
                raw=p.read_bytes()
                mode="owner_supplied_html_unverified_origin"
            rows=parse_index(raw,kind,through=through)
            expected={f"{y}-{m:02d}" for y in range(2013,2024) for m in range(1,13)
                      if (y,m)<(2023,12)}
            if through is not None:
                expected={f"{y}-{m:02d}" for y in range(2023,through.year+1) for m in range(1,13)
                          if (2023,12)<=(y,m)<(through.year,through.month)}
            source={"url":url,"sha256":hashlib.sha256(raw).hexdigest(),
                    "retrieved_utc":datetime.now(timezone.utc).isoformat(),"mode":mode}
            product={"source":source,"kind":kind,"rows":rows,
                     **({"research_eligible":False,"through":through.isoformat()} if through is not None else {})}
            write_once(root/kind/(source["sha256"]+".html"),raw)
            product_id=hashlib.sha256(json_bytes(product)).hexdigest()
            write_once(root/kind/(product_id+".json"),json_bytes(product))
            entry={"status":"read" if set(rows)==expected else "partial","source":source,"count":len(rows),
                   "missing_reference_months":sorted(expected-set(rows)),
                   **({"coverage_note":"Reference months may be delayed, omitted or not yet published; inspect gaps."} if through is not None else {}),
                   "html_links":sum("htm" in r["links"] for r in rows.values()),
                   "pdf_links":sum("pdf" in r["links"] for r in rows.values()),
                   "first":min(rows),"last":max(rows)}
        except (OSError,ValueError,TypeError,KeyError) as e:
            entry={"status":"unavailable","error":type(e).__name__,"detail":str(e)[:200]}
        report["families"][kind]=entry
        print(kind,json.dumps(entry),flush=True)
    path=root/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    write_once(path,json_bytes(report))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--index-dir",type=Path,help="Directory containing owner-saved cpi.htm and empsit.htm. No network in this mode.")
    a=p.parse_args()
    return int(any(r["status"]!="read" for r in run(a.root,offline_dir=a.index_dir)["families"].values()))

if __name__=="__main__":
    raise SystemExit(main())
