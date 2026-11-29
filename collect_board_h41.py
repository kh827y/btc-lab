"""Direct dated H.4.1 releases: pilot of publication-aware balance sheet data.

This is measurement, not outcome research. No FRED. The URL is the dated
archive, not proof that the file was never corrected after publication.
"""
import argparse
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
import hashlib
import json
from pathlib import Path
import re

from acquisition_dates import year_end
from collect_treasury import fetch
from spot_hourly_archive import write_once, json_bytes

ROOT = Path(__file__).resolve().parent / "data" / "board_h41_v1"
BASE = "https://www.federalreserve.gov/releases/h41/"
PILOT = ("2018-01-04", "2020-03-19", "2022-06-16", "2023-01-05", "2023-12-28")
ARCHIVE_DATE_CORRECTIONS = {"2016-11-18": "2016-11-17", "2019-11-28": "2019-11-29"}
HOLIDAY_OBSERVATIONS = {"2014-12-29": "2014-12-24", "2020-12-28": "2020-12-23", "2025-12-29": "2025-12-24"}
FIELDS = {"Total assets": "total_assets",
          "U.S. Treasury, General Account": "treasury_general_account",
          "Reverse repurchase agreements": "reverse_repo_total",
          "Total liabilities": "total_liabilities",
          "Total capital": "total_capital"}


def norm(s):
    return " ".join(s.split())


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.stack = []
        self.sup = 0
        self.page = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.stack.append({"rows": [], "row": None, "cell": None})
        if tag == "sup":
            self.sup += 1
        if not self.stack:
            return
        t = self.stack[-1]
        if tag == "tr":
            t["row"] = []
        elif tag in ("td", "th"):
            t["cell"] = []
        elif tag == "br" and t["cell"] is not None:
            t["cell"].append(" ")

    def handle_data(self, data):
        if self.sup:
            return
        self.page.append(data)
        if self.stack and self.stack[-1]["cell"] is not None:
            self.stack[-1]["cell"].append(data)

    def handle_endtag(self, tag):
        if tag == "sup":
            self.sup = max(0, self.sup - 1)
        if not self.stack:
            return
        t = self.stack[-1]
        if tag in ("td", "th") and t["row"] is not None and t["cell"] is not None:
            t["row"].append(norm("".join(t["cell"])))
            t["cell"] = None
        elif tag == "tr" and t["row"] is not None:
            t["rows"].append(t["row"])
            t["row"] = None
        elif tag == "table":
            self.tables.append(self.stack.pop()["rows"])


def address(day, through=None):
    d = date.fromisoformat(day)
    if d.isoformat() != day or not date(2013,1,1) <= d <= year_end(d.year,through):
        raise ValueError("Release outside acquisition date range")
    return BASE + d.strftime("%Y%m%d") + "/h41.htm"


def parse(raw, day, through=None):
    address(day,through)
    release = date.fromisoformat(ARCHIVE_DATE_CORRECTIONS.get(day, day))
    if release>year_end(release.year,through):
        raise ValueError("Release date after acquisition cutoff")
    p = Tables()
    p.feed(raw.decode("utf-8", errors="strict"))
    p.close()
    full = norm(" ".join(p.page))
    month = release.strftime("%B")
    if not re.search(r"(?:Release Date:\s*(?:[A-Za-z]+,\s*)?|For Release at\s+[^\d]*\d{1,2}:\d{2}\s*P\.M\.\s*E\s*[DS]\s*T\s*)" + month
                     + r"\s+0?" + str(release.day) + r",\s*" + str(release.year), full, re.I):
        raise ValueError("Release date does not match archived URL")
    selected = {}
    observations = set()
    for table in p.tables:
        head = norm(" ".join(c for row in table[:7] for c in row))
        # Table 5 specifically: do not mix weekly averages (table 1) or
        # individual reserve banks (table 6) into the Wednesday stock.
        if "Eliminations from consolidation" not in head or "Wednesday" not in head:
            continue
        match = re.search(r"Wednesday\s+([A-Za-z]{3,9})\s+(\d{1,2}),\s*(\d{4})", head)
        if not match:
            continue
        for fmt in ("%b %d %Y", "%B %d %Y"):
            try:
                obs = datetime.strptime(" ".join(match.groups()), fmt).date()
                break
            except ValueError:
                pass
        else:
            raise ValueError("Unknown observation date")
        known_holiday = HOLIDAY_OBSERVATIONS.get(day) == obs.isoformat()
        if obs.weekday()!=2 or not (timedelta(0) <= release-obs <= timedelta(days=3) or known_holiday):
            raise ValueError("Unexpected Wednesday/release alignment")
        for row in table:
            if len(row)!=5:
                continue
            label = re.sub(r"\s*\(?\d+\)?\.?\s*$", "", row[0]).strip()
            if label not in FIELDS:
                continue
            key=FIELDS[label]
            val=row[2].replace(",","").replace(" ","")
            if key in selected or not re.fullmatch(r"\d+",val):
                raise ValueError("Duplicate or malformed table-5 stock")
            selected[key]=int(val)
            observations.add(obs.isoformat())
    if set(selected)!=set(FIELDS.values()) or len(observations)!=1:
        raise ValueError("Missing or ambiguous table-5 stocks; found " + ",".join(sorted(selected)) + "; reverse repo labels " + str([(row[0],len(row)) for t in p.tables for row in t if row and "Reverse repurchase agreements" in row[0]][:8]))
    if abs(selected["total_assets"]-selected["total_liabilities"]-selected["total_capital"])>2:
        raise ValueError("Balance sheet identity failed")
    if not 0 < selected["total_assets"] < 100_000_000 or any(
            selected[k]>selected["total_assets"] for k in selected if k!="total_assets"):
        raise ValueError("Invalid magnitude or units")
    return {"release_date":release.isoformat(),**({"archive_date":day, "conservative_available_date":max(day,release.isoformat())} if day in ARCHIVE_DATE_CORRECTIONS else {}),"observation_date":observations.pop(),
            "unit":"million_USD","fields":selected,
            "availability":"dated archive; exact release clock and subsequent corrections not verified",
            "reverse_repo_scope":"total reverse repos, not daily ON RRP facility usage"}


def acquire(root, day, getter=fetch, *, through=None):
    url=address(day,through)
    folder=Path(root)/day
    receipt=folder/"source.json"
    if receipt.exists():
        meta=json.loads(receipt.read_bytes())
        h=meta["sha256"]
        if meta["url"]!=url or not re.fullmatch(r"[0-9a-f]{64}",h):
            raise ValueError("Source receipt mismatch")
        p=folder/(h+".html")
        if p.stat().st_size>4*1024*1024:
            raise ValueError("Cached archive too large")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=h or len(raw)!=meta["bytes"]:
            raise ValueError("Cached archive integrity failure")
    else:
        raw=getter(url)
        if len(raw)>4*1024*1024:
            raise ValueError("Archive too large")
        parse(raw,day,through)
        h=hashlib.sha256(raw).hexdigest()
        meta={"url":url,"sha256":h,"bytes":len(raw),"retrieved_utc":datetime.now(timezone.utc).isoformat()}
        write_once(folder/(h+".html"),raw)
        write_once(receipt,json_bytes(meta))
    result=parse(raw,day,through)
    write_once(folder/"stocks.json",json_bytes({**result,"source":meta}))
    return {"status":"read","source":meta,"release_date":result["release_date"],
            **({"archive_date":day,"conservative_available_date":result["conservative_available_date"]} if day in ARCHIVE_DATE_CORRECTIONS else {}),
            "observation_date":result["observation_date"],"fields":sorted(result["fields"]),
            "balance_identity":"within 2 million USD rounding tolerance"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--dates",nargs="+",default=list(PILOT))
    args=p.parse_args()
    if len(args.dates)>31 or len(set(args.dates))!=len(args.dates):
        raise SystemExit("Use at most 31 distinct release dates")
    for day in args.dates:
        address(day)
    report={"schema":"btc-lab/board-h41-v1","releases":{}}
    for day in args.dates:
        try:
            r=acquire(args.root,day)
        except (OSError,ValueError,KeyError,TypeError) as e:
            r={"status":"unavailable","error":type(e).__name__,"detail":str(e)[:200]}
        report["releases"][day]=r
        print(day,json.dumps(r),flush=True)
    target=args.root/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    write_once(target,json_bytes(report))
    return int(any(x["status"]!="read" for x in report["releases"].values()))


if __name__=="__main__":
    raise SystemExit(main())
