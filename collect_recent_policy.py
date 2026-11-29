"""Extend official target rate history without modifying frozen research data."""
import argparse
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

from acquisition_dates import last_completed_utc_date,DEVELOPMENT_END
from collect_board_h41 import Tables,norm
from collect_board_policy_dollar import POLICY,parse_policy
from collect_recent_macro import ROOT
from collect_treasury import fetch
from spot_hourly_archive import write_once,json_bytes

URL="https://www.federalreserve.gov/monetarypolicy/openmarket.htm"

class YearTables(Tables):
    def __init__(self):
        super().__init__()
        self.heading=None
        self.year=None
        self.year_tables=[]
    def handle_starttag(self,tag,attrs):
        super().handle_starttag(tag,attrs)
        if tag in ("h2","h3","h4","h5","h6","caption"):
            self.heading=[]
    def handle_data(self,data):
        super().handle_data(data)
        if self.heading is not None:
            self.heading.append(data)
    def handle_endtag(self,tag):
        if tag in ("h2","h3","h4","h5","h6","caption") and self.heading is not None:
            label=norm(" ".join(self.heading))
            if re.fullmatch(r"20\d{2}",label):
                self.year=int(label)
            self.heading=None
        n=len(self.tables)
        super().handle_endtag(tag)
        if len(self.tables)>n:
            self.year_tables.append((self.year,self.tables[-1]))

def parse_changes(raw,through):
    p=YearTables()
    p.feed(raw.decode("utf-8-sig"))
    p.close()
    events={}
    seen_years=set()
    for year,rows in p.year_tables:
        if not rows or [c.lower() for c in rows[0]]!=["date","increase","decrease","level (%)"]:
            continue
        if year is None:
            raise ValueError("Unidentified year in target-rate table")
        if not 2013<=year<=through.year:
            continue
        if year in seen_years:
            raise ValueError("Duplicate year table")
        seen_years.add(year)
        previous=None
        for row in rows[1:]:
            if len(row)!=4:
                raise ValueError("Unexpected target-rate columns")
            day=re.sub(r"\s*\*$","",row[0]).strip()
            d=datetime.strptime(f"{year} {day}","%Y %B %d").date()
            if previous is not None and d>=previous:
                raise ValueError("Unexpected date order")
            previous=d
            if d>through:
                continue
            if not re.fullmatch(r"\d+",row[1]) or not re.fullmatch(r"\d+",row[2]):
                raise ValueError("Invalid basis-point change")
            up,down=int(row[1]),int(row[2])
            if bool(up)==bool(down) or (up+down)%25:
                raise ValueError("Unexpected change")
            m=re.fullmatch(r"(\d+(?:\.\d+)?)\s*[-–]\s*(\d+(?:\.\d+)?)",row[3])
            if not m:
                raise ValueError("Invalid target range")
            lo,hi=map(Decimal,m.groups())
            if not 0<=lo<hi<=20 or hi-lo!=Decimal(".25") or d in events:
                raise ValueError("Invalid or duplicate target range")
            events[d]=(lo,hi,up-down)
    if not events:
        raise ValueError("No target-rate changes")
    return dict(sorted(events.items()))

def reconcile(raw,legacy,through):
    if not DEVELOPMENT_END<through<=last_completed_utc_date():
        raise ValueError("Invalid recent cutoff")
    changes=parse_changes(raw,through)
    expected={}
    for row in legacy["events"]:
        d=date.fromisoformat(row["date"])
        # Board's explicit 2024 correction; never modify legacy product.
        if d==date(2020,3,3):
            d=date(2020,3,4)
        expected[d]=(Decimal(row["lower_percent"]),Decimal(row["upper_percent"]))
    historical={d:v[:2] for d,v in changes.items() if d<=DEVELOPMENT_END}
    if len(expected)!=25 or historical!=expected:
        raise ValueError("Official history differs from verified legacy events")
    active=tuple(Decimal(legacy["rows"]["2023-12-31"][key]) for key in ("lower_percent","upper_percent"))
    current_date=date.fromisoformat(legacy["rows"]["2023-12-31"]["effective_date"])
    recent={d:v for d,v in changes.items() if d>DEVELOPMENT_END}
    rows={}
    for n in range(1,(through-DEVELOPMENT_END).days+1):
        d=DEVELOPMENT_END+timedelta(days=n)
        if d in recent:
            lo,hi,bp=recent[d]
            delta=Decimal(bp)/100
            if (lo-active[0],hi-active[1])!=(delta,delta):
                raise ValueError("Inconsistent change arithmetic at "+d.isoformat())
            active=(lo,hi)
            current_date=d
        rows[d.isoformat()]={"lower_percent":str(active[0]),"upper_percent":str(active[1]),
                             "effective_date":current_date.isoformat()}
    return {"schema":"btc-lab/recent-policy-v1","research_eligible":False,
            "historical_events_reconciled":len(historical),
            "events":[{"date":d.isoformat(),"lower_percent":str(v[0]),"upper_percent":str(v[1]),"change_bp":v[2]} for d,v in recent.items()],
            "rows":rows,"availability":"Effective dates; announcement timestamp not verified. Carry forward last published target, not market rates."}

def run(root,through,getter=fetch):
    if not DEVELOPMENT_END<through<=last_completed_utc_date():
        raise ValueError("Invalid recent cutoff")
    raw=getter(URL)
    old=getter(POLICY)
    product=reconcile(raw,parse_policy(old),through)
    source={"url":URL,"sha256":hashlib.sha256(raw).hexdigest(),"legacy_url":POLICY,
            "legacy_sha256":hashlib.sha256(old).hexdigest(),"retrieved_utc":datetime.now(timezone.utc).isoformat()}
    product["source"]=source
    encoded=json_bytes(product)
    folder=root/"policy"/through.isoformat()/hashlib.sha256(encoded).hexdigest()
    write_once(folder/"source.html",raw)
    write_once(folder/"daily.json",encoded)
    report={"schema":"btc-lab/recent-policy-coverage-v1","research_eligible":False,"source":source,
            "days":len(product["rows"]),"changes":len(product["events"]),
            "historical_events_reconciled":product["historical_events_reconciled"],
            "first":min(product["rows"]),"last":max(product["rows"]),
            "latest_change":product["events"][-1]["date"] if product["events"] else None,
            "limitations":["Current official effective-date history; not original publication vintages.",
                           "Separate local storage, not physical isolation."]}
    write_once(folder/"report.json",json_bytes(report))
    print(json.dumps(report),flush=True)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--through",type=date.fromisoformat,default=last_completed_utc_date())
    a=p.parse_args()
    run(a.root,a.through)
    return 0
if __name__=="__main__":
    raise SystemExit(main())
