"""Enumerate dated H41 archives from official release index; bounded acquisition."""
import argparse
from datetime import date, datetime, timezone
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

from collect_board_h41 import ROOT, BASE, acquire, fetch
from spot_hourly_archive import write_once, json_bytes

INDEX = BASE + "default.htm"


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "script" and attrs.get("src"):
            self.scripts.append(attrs["src"])


def dates_from_index(raw):
    text = raw.decode("utf-8")
    parser = Links()
    parser.feed(text)
    days = set()
    for link in parser.links:
        u = urlsplit(urljoin(INDEX, link))
        if u.scheme != "https" or u.netloc != "www.federalreserve.gov":
            continue
        m = re.fullmatch(r"/releases/h41/(\d{8})/(?:h41\.(?:htm|pdf)|default\.htm)?",u.path,re.I)
        if m:
            days.add(datetime.strptime(m[1],"%Y%m%d").date())
    # Diagnostic only: identify embedded calendar format if the direct links
    # are not present. Do not synthesize Thursday dates or silently accept
    # generic date strings from unrelated page content.
    if not days:
        markers = {}
        for marker in ("20231228","2023-12-28","12/28/2023","2023"):
            i = text.find(marker)
            if i >= 0:
                markers[marker] = text[max(0,i-100):i+140]
        raise ValueError("No dated archive links; scripts="+str(parser.scripts)+" markers="+str(markers))
    return sorted(d for d in days if 2013 <= d.year <= 2023)


def checked_year(days, year):
    rows = [d for d in days if d.year == year]
    if len(set(rows)) != len(rows) or not 50 <= len(rows) <= 54:
        raise ValueError(f"{year}: unexpected index count {len(rows)}")
    if rows != sorted(rows) or (rows[0]-date(year,1,1)).days > 8 or (date(year,12,31)-rows[-1]).days > 8:
        raise ValueError("Incomplete or unordered calendar")
    if any(not 4 <= (b-a).days <= 10 for a,b in zip(rows,rows[1:])):
        raise ValueError("Unexpected release interval; inspect calendar")
    return rows


def run(root, years, getter=fetch, collector=acquire, index_only=False):
    raw = getter(INDEX)
    digest = hashlib.sha256(raw).hexdigest()
    days = dates_from_index(raw)
    selected = {str(y):checked_year(days,y) for y in years}
    write_once(root/"indexes"/(digest+".html"), raw)
    report = {"schema":"btc-lab/h41-calendar-v1",
              "index":{"url":INDEX,"sha256":digest,"retrieved_utc":datetime.now(timezone.utc).isoformat()},
              "years":{y:{"listed":len(ds),"dates":[d.isoformat() for d in ds],
                          "read":0,"errors":{}} for y,ds in selected.items()},
              "index_only":index_only,
              "limitations":["Calendar validation is a sanity check, not proof of every publication.",
                             "Dated archive copies may include later corrections. No outcomes."]}
    for y,ds in selected.items():
        result=report["years"][y]
        if not index_only:
            for d in ds:
                day=d.isoformat()
                try:
                    r=collector(root,day,getter)
                    if r["status"]!="read":
                        raise ValueError("Release not read")
                    result["read"]+=1
                except (OSError,ValueError,TypeError,KeyError) as e:
                    result["errors"][day]={"type":type(e).__name__,"detail":str(e)[:200]}
        print(y,json.dumps(result),flush=True)
    out=root/("calendar-report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    write_once(out,json_bytes(report))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--years",type=int,nargs="+",default=[2023])
    p.add_argument("--index-only",action="store_true")
    a=p.parse_args()
    if len(set(a.years))!=len(a.years) or any(not 2013<=y<=2023 for y in a.years):
        raise SystemExit("Use distinct development years 2013–2023")
    if len(a.years)>1 and not a.index_only:
        raise SystemExit("One acquisition year per batch")
    r=run(a.root,a.years,index_only=a.index_only)
    return int(any(y["errors"] for y in r["years"].values()))


if __name__=="__main__":
    raise SystemExit(main())
