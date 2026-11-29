"""Direct Board target-rate history and dated H10 dollar-index pilot.

Only selected Board-produced measures are retained; raw HTML hashes provide
provenance without archiving unrelated third-party exchange-rate inputs.
No BTC outcomes, no API keys, no FRED.
"""
import argparse
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re

from acquisition_dates import year_end
from collect_board_h41 import Tables, norm
from collect_treasury import fetch
from spot_hourly_archive import write_once, json_bytes

ROOT = Path(__file__).resolve().parent / "data" / "board_policy_dollar_v1"
POLICY = "https://www.federalreserve.gov/publications/2023-ar-accessible.htm"
H10 = "https://www.federalreserve.gov/releases/h10/"
START = date(2013,1,1)
END = date(2024,1,1)
PILOT = ("2018-01-08", "2019-02-05", "2019-06-10", "2019-06-24", "2023-12-26")
HEADER = ["Period","Target federal funds rate","Lower target federal funds rate","Upper target federal funds rate"]


def html(raw):
    p=Tables()
    p.feed(raw.decode("utf-8"))
    p.close()
    return p


def numeric(v):
    if v=="ND":
        return None
    if not re.fullmatch(r"\d+(?:\.\d+)?",v):
        raise ValueError("Invalid numeric value")
    return Decimal(v)


def parse_policy(raw):
    matches=[t for t in html(raw).tables if t and t[0]==HEADER]
    if len(matches)!=1:
        raise ValueError("Policy table missing or ambiguous")
    changes=[]
    prev=None
    for row in matches[0][1:]:
        if len(row)!=4:
            raise ValueError("Unexpected policy columns")
        d=datetime.strptime(row[0],"%d %B %Y").date()
        if prev is not None and d<=prev:
            raise ValueError("Unordered policy dates")
        prev=d
        if not date(2008,1,1)<=d<END:
            raise ValueError("Unexpected policy source date")
        lo,hi=map(numeric,row[2:])
        if lo is None and hi is None and d<START:
            continue
        if lo is None or hi is None or hi-lo!=Decimal("0.25") or not 0<=lo<=hi<=20:
            raise ValueError("Invalid target range")
        changes.append((d,lo,hi))
    base=[x for x in changes if x[0]<START]
    events=[x for x in changes if x[0]>=START]
    if not base or len(events)!=25 or events[-1][0]!=date(2023,7,27):
        raise ValueError("Unexpected historical change count/bounds")
    active=base[-1]
    if active[1:]!=(Decimal(0),Decimal("0.25")):
        raise ValueError("Unexpected 2013 initial range")
    rows={}
    cursor=0
    for n in range((END-START).days):
        d=START+timedelta(days=n)
        if cursor<len(events) and d==events[cursor][0]:
            active=events[cursor]
            cursor+=1
        rows[d.isoformat()]={"lower_percent":str(active[1]),"upper_percent":str(active[2]),
                            "effective_date":active[0].isoformat()}
    return {"series":"FOMC_target_range","source":"Board 2023 annual report accessible table",
            "availability":"effective-date history; not announcement-time archive",
            "events":[{"date":d.isoformat(),"lower_percent":str(lo),"upper_percent":str(hi)}
                      for d,lo,hi in events],
            "rows":rows}


def h10_url(day, through=None):
    d=date.fromisoformat(day)
    if d.isoformat()!=day or not START<=d<=year_end(d.year,through):
        raise ValueError("Outside acquisition date range")
    return H10+d.strftime("%Y%m%d")+"/"


def parse_h10(raw, day, through=None):
    h10_url(day,through)
    release=date.fromisoformat(day)
    p=html(raw)
    page=norm(" ".join(p.page))
    match=re.search(r"Release Date:\s*(?:[A-Za-z]+,\s*)?([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})",page)
    if not match:
        raise ValueError("No release date")
    actual=datetime.strptime(" ".join(match.groups()),"%B %d %Y").date()
    corrected_weeks = {"2020-01-06":"2019-12-30","2020-01-13":"2020-01-06","2020-01-20":"2020-01-13"}
    corrected = day in corrected_weeks and actual.isoformat()=="2020-01-30"
    if corrected and "were corrected" not in page:
        raise ValueError("Expected explicit correction notice")
    known_archive_mismatch = (day, actual.isoformat()) in {("2019-02-25", "2019-02-27"), ("2016-05-31", "2016-06-02"), ("2024-08-07", "2024-08-05")} or corrected
    anchor=release if corrected else actual
    if (abs((actual-release).days)>1 and not known_archive_mismatch) or actual>year_end(actual.year,through):
        raise ValueError("Unexpected archive/release date")
    candidates=[]
    for table in p.tables:
        headers=[r for r in table if len(r)==7 and [x.upper() for x in r[:2]]==["COUNTRY","CURRENCY"]]
        if not headers:
            continue
        if len(headers)!=1:
            raise ValueError("Ambiguous H10 column dates")
        days=[]
        for label in headers[0][2:]:
            m=re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{1,2})",label)
            if not m:
                raise ValueError("Unexpected H10 date label: "+label)
            poss=[]
            for year in (anchor.year-1,anchor.year):
                for fmt in ("%Y %b %d","%Y %B %d"):
                    try:
                        d=datetime.strptime(f"{year} {m[1]} {m[2]}",fmt).date()
                    except ValueError:
                        continue
                    if 0<(anchor-d).days<=10:
                        poss.append(d)
            if len(set(poss))!=1:
                raise ValueError("Ambiguous observation year")
            days.append(poss[0])
        if len(set(days))!=5 or any(d.weekday()!=i for i,d in enumerate(days)) or any(b-a!=timedelta(days=1) for a,b in zip(days,days[1:])):
            raise ValueError("Unexpected H10 Monday-Friday columns")
        if corrected and days[0].isoformat()!=corrected_weeks[day]:
            raise ValueError("Unexpected corrected observation week")
        for row in table:
            if len(row)!=7:
                continue
            label=re.sub(r"^\d+\)\s*","",row[0]).strip().upper()
            if label not in ("BROAD","BROAD - GOODS ONLY"):
                continue
            base=row[1].upper().replace(" ","")
            if base=="JAN97=100":
                series="broad_goods_only_1997"
            elif base=="JAN06=100" and label=="BROAD":
                series="broad_goods_services_2006"
            else:
                raise ValueError("Unknown dollar index methodology/base")
            values={}
            for d,v in zip(days,row[2:]):
                n=numeric(v.upper())
                if n is not None and not 0<n<1000:
                    raise ValueError("Invalid index magnitude")
                values[d.isoformat()]=str(n) if n is not None else None
            candidates.append((series,values))
    if not candidates or len(dict(candidates))!=len(candidates):
        raise ValueError("Missing or ambiguous broad dollar index")
    regime=("pre_2019_goods" if actual<date(2019,2,4) else
            "new_method_pre_reindex" if actual<date(2019,6,24) else "new_method_reindexed")
    return {"archive_date":day,"release_date":actual.isoformat(),
            "conservative_available_date":max(day,actual.isoformat()),"regime":regime,
            **({"source_correction":"explicit January 30, 2020 corrected release; original vintage unavailable"} if corrected else {}),
            "series":dict(candidates),
            "limitations":"Board-published index; do not splice levels across regimes; subsequent revisions not excluded"}


def acquire(root, filename, url, parser, getter=fetch):
    path=root/filename
    receipt=path.with_suffix(".sha256")
    if path.exists():
        encoded=path.read_bytes()
        if not receipt.exists() or receipt.read_text().strip()!=hashlib.sha256(encoded).hexdigest():
            raise ValueError("Cache digest missing or mismatched")
        product=json.loads(encoded)
        if product["source"]["url"]!=url:
            raise ValueError("Cache source mismatch")
        return product
    if receipt.exists():
        raise ValueError("Orphan cache digest")
    raw=getter(url)
    product=parser(raw)
    product["source"]={"url":url,"raw_sha256":hashlib.sha256(raw).hexdigest(),
                       "bytes":len(raw),"retrieved_utc":datetime.now(timezone.utc).isoformat()}
    encoded=json_bytes(product)
    write_once(path,encoded)
    write_once(receipt,(hashlib.sha256(encoded).hexdigest()+"\n").encode())
    return product


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--dates",nargs="+",default=list(PILOT))
    a=p.parse_args()
    if not 1<=len(a.dates)<=31 or len(set(a.dates))!=len(a.dates):
        raise SystemExit("Use 1–31 distinct H10 archive dates")
    for day in a.dates:
        h10_url(day)
    report={"schema":"btc-lab/board-policy-dollar-v1","h10":{}}
    try:
        r=acquire(a.root,"policy.json",POLICY,parse_policy)
        report["policy"]={"status":"read","source":r["source"],"days":len(r["rows"]),
                          "changes":len(r["events"]),"first":min(r["rows"]),"last":max(r["rows"])}
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as e:
        report["policy"]={"status":"unavailable","error":type(e).__name__,"detail":str(e)[:200]}
    print("policy",json.dumps(report["policy"]),flush=True)
    for day in a.dates:
        try:
            r=acquire(a.root,"h10/"+day+".json",h10_url(day),lambda raw:parse_h10(raw,day))
            entry={"status":"read","source":r["source"],"release_date":r["release_date"],
                   "regime":r["regime"],"series":{k:{"dates":len(v),"valid":sum(x is not None for x in v.values())}
                                                  for k,v in r["series"].items()}}
        except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as e:
            entry={"status":"unavailable","error":type(e).__name__,"detail":str(e)[:200]}
        report["h10"][day]=entry
        print(day,json.dumps(entry),flush=True)
    write_once(a.root/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json"),json_bytes(report))
    return int(report["policy"]["status"]!="read" or any(r["status"]!="read" for r in report["h10"].values()))

if __name__=="__main__":
    raise SystemExit(main())
