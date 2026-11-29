"""BEA dated national GDP/PCE release index, not revised economic outcomes."""
import argparse
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlencode, urljoin, urlsplit
from html.parser import HTMLParser

from acquisition_dates import DEVELOPMENT_END, last_completed_utc_date
from collect_treasury import fetch
from spot_hourly_archive import write_once, json_bytes

ROOT=Path(__file__).resolve().parent/"data"/"bea_release_index_v1"
BASE="https://www.bea.gov/news/archive"
START=date(2013,1,1)
END=date(2024,1,1)
MAX_PAGES=30


class Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows=[]
        self.row=None
        self.cell=None
    def handle_starttag(self,tag,attrs):
        if tag=="tr":
            self.row={"cells":[],"links":[]}
        elif tag=="td" and self.row is not None:
            self.cell=[]
        elif tag=="a" and self.row is not None:
            href=dict(attrs).get("href")
            if href:
                self.row["links"].append(href)
    def handle_data(self,data):
        if self.cell is not None:
            self.cell.append(data)
    def handle_endtag(self,tag):
        if tag=="td" and self.cell is not None and self.row is not None:
            self.row["cells"].append(" ".join(" ".join(self.cell).split()))
            self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row)
            self.row=None
            self.cell=None


def address(kind,page,*,recent=False,supplemental=False):
    if kind not in ("pce","gdp") or type(page) is not int or not 0<=page<MAX_PAGES:
        raise ValueError("Invalid archive request")
    return BASE+"?"+urlencode({"created_1":"All","field_related_product_target_id":"476" if kind=="pce" else ("451" if recent and not supplemental else "All"),
                               "title":"" if kind=="pce" or (recent and not supplemental) else ("GDP" if supplemental else "Gross Domestic Product"),"page":page})


def parse_page(raw,kind,*,through=None):
    if through is not None and not DEVELOPMENT_END<through<=last_completed_utc_date():
        raise ValueError("Invalid recent cutoff")
    lower=START if through is None else END
    upper=DEVELOPMENT_END if through is None else through
    p=Rows()
    p.feed(raw.decode("utf-8-sig"))
    p.close()
    dates=[]
    records=[]
    for row in p.rows:
        if len(row["cells"])!=2:
            continue
        title,stamp=row["cells"]
        try:
            d=datetime.strptime(stamp,"%B %d, %Y").date()
        except ValueError:
            continue
        dates.append(d)
        if not lower<=d<=upper:
            continue
        low=title.lower()
        if kind=="pce":
            if not low.startswith("personal income and outlays"):
                continue
        elif kind=="gdp":
            if through is None:
                valid=low.startswith("gross domestic product") and re.search(r"\b(?:advance|second|third)\s+estimate\b",low)
            else:
                valid=(low.startswith("gross domestic product") or low.startswith("gdp (")) and re.search(r"\b(?:advance|second|third|initial|updated)\s+estimate\b",low)
            if not valid:
                continue
            if re.search(r"\b(?:by state|by county|by metropolitan|by industry|by territory)\b",low.split(",")[0]):
                continue
        else:
            raise ValueError("Unknown kind")
        links=set()
        for link in row["links"]:
            u=urlsplit(urljoin(BASE,link))
            if u.scheme=="https" and u.netloc in ("bea.gov","www.bea.gov") and re.match(r"/(?:index\.php/)?news/\d{4}/[^/]+/?$",u.path) and not u.query and not u.fragment:
                links.add("https://www.bea.gov"+u.path.replace("/index.php/news/","/news/").rstrip("/"))
        if len(links)!=1:
            raise ValueError("Missing or ambiguous BEA release link: "+title[:100])
        records.append({"title":title,"release_date":d.isoformat(),"url":links.pop()})
    if not dates:
        raise ValueError("No dated archive rows")
    if dates!=sorted(dates,reverse=True):
        raise ValueError("Archive page not reverse chronological")
    return dates,records


def run(root,kind,getter=fetch,*,through=None,include_records=False):
    if through is not None and not DEVELOPMENT_END<through<=last_completed_utc_date():
        raise ValueError("Invalid recent cutoff")
    lower=START if through is None else END
    rows={}
    sources=[]
    for supplemental in ([False,True] if through is not None and kind=="gdp" else [False]):
        previous=None
        seen=set()
        for page in range(MAX_PAGES):
            url=address(kind,page,recent=through is not None,supplemental=supplemental)
            raw=getter(url)
            dates,records=parse_page(raw,kind,through=through)
            if previous is not None and dates[0]>previous:
                raise ValueError("Nonmonotone pagination")
            previous=dates[-1]
            digest=hashlib.sha256(raw).hexdigest()
            sources.append({"url":url,"sha256":digest,"bytes":len(raw),
                            "retrieved_utc":datetime.now(timezone.utc).isoformat()})
            for record in records:
                key=record["url"]
                if key in seen:
                    raise ValueError("Duplicate release across pages")
                seen.add(key)
                if key in rows and rows[key]!=record:
                    raise ValueError("Conflicting release metadata across index filters")
                rows[key]=record
            if dates[-1]<lower:
                break
        else:
            raise ValueError("Pagination cap reached before acquisition start")
    if not rows:
        raise ValueError("No eligible releases")
    ordered=sorted(rows.values(),key=lambda r:(r["release_date"],r["url"]))
    product={"schema":"btc-lab/bea-release-index-v1","kind":kind,"sources":sources,"rows":ordered,
             **({"research_eligible":False,"through":through.isoformat()} if through is not None else {}),
             "limitations":["Archive metadata only; content, estimate vintage, and exact release time unverified.",
                            "No claim of complete coverage from index alone."]}
    encoded=json_bytes(product)
    write_once(root/kind/(hashlib.sha256(encoded).hexdigest()+".json"),encoded)
    return {"status":"read","pages":len(sources),"releases":len(ordered),"first":ordered[0]["release_date"],
            "last":ordered[-1]["release_date"],"sources":sources,
            **({"records":ordered} if include_records else {})}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    report={"schema":"btc-lab/bea-index-coverage-v1","families":{}}
    for kind in ("pce","gdp"):
        try:
            entry=run(a.root,kind)
        except (OSError,ValueError,KeyError,TypeError) as e:
            entry={"status":"unavailable","error":type(e).__name__,"detail":str(e)[:200]}
        report["families"][kind]=entry
        print(kind,json.dumps(entry),flush=True)
    write_once(a.root/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json"),json_bytes(report))
    return int(any(r["status"]!="read" for r in report["families"].values()))

if __name__=="__main__":
    raise SystemExit(main())
