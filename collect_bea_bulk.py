"""Bounded annual BEA acquisition, retain source bytes even on parser failure.

Report coverage only; no BTC outcomes. Source-stated release times are not
proof of actual dissemination or an unchanged first vintage.
"""
import argparse
from collections import Counter
from datetime import date,datetime,timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from acquisition_dates import DEVELOPMENT_END,last_completed_utc_date
from collect_bea_release_index import run as index_run,parse_page
from collect_bea_release_pilot import parse,MONTHS,ORDINALS
from collect_treasury import fetch,MAX_BYTES
from collect_bea_revision import is_revision,acquire_revision
from spot_hourly_archive import write_once,json_bytes

ROOT=Path(__file__).resolve().parent/"data"
CURRENT="https://www.bea.gov/news/current-releases"
STAGES="advance|second|third|initial|updated"

# The archive index dates this release one day earlier than its embargo.
RELEASE_DATE_CORRECTIONS={
    ("https://www.bea.gov/news/2018/gross-domestic-product-3rd-quarter-2018-advance-estimate",
     "2018-10-25"):"2018-10-26",
    ("https://www.bea.gov/news/2019/personal-income-and-outlays-december-2018-personal-income-january-2019",
     "2019-02-19"):"2019-03-01",
}

# Official dated pages omitted by the archive title filters. These are
# not invented regular stages; the source text confirms exceptional releases.
SUPPLEMENTAL={
    "gdp":[{"title":"Gross Domestic Product, Fourth Quarter and Annual 2018 (Initial Estimate)",
            "release_date":"2019-02-28",
            "url":"https://www.bea.gov/news/2019/initial-gross-domestic-product-4th-quarter-and-annual-2018"}],
    "pce":[{"title":"Personal Income, February 2019; Personal Outlays, January 2019",
            "release_date":"2019-03-29",
            "url":"https://www.bea.gov/news/2019/personal-income-february-2019-personal-outlays-january-2019"}],
}
COMBINED_2019="https://www.bea.gov/news/2019/personal-income-and-outlays-march-2019"

def actual_release_date(record):
    day=record["release_date"]
    return RELEASE_DATE_CORRECTIONS.get((record["url"],day),day)

def eligible(record,year,through):
    day=max(record["release_date"],actual_release_date(record))
    return day.startswith(str(year)+"-") and day<=through.isoformat()

def describe(kind,record):
    title=record["title"]
    day=date.fromisoformat(record["release_date"])
    url=record["url"]
    u=urlsplit(url)
    if u.scheme!="https" or u.netloc!="www.bea.gov" or u.query or u.fragment or not re.fullmatch(r"/news/\d{4}/[a-zA-Z0-9-]+",u.path):
        raise ValueError("Invalid release URL")
    if not date(2013,1,1)<=day<=last_completed_utc_date():
        raise ValueError("Invalid release date")
    if kind=="gdp":
        title=title.split(";",1)[0]
        suffix=r"\s+quarter(?:\s+and\s+(?:annual|year))?\s*,?\s*(20\d{2})\b"
        qpat=r"\b([1-4])\s*(?:st|nd|rd|th)?"+suffix
        pat=r"\b("+"|".join(ORDINALS)+r")"+suffix
        q=re.findall(qpat,title,re.I)
        q += [(str(ORDINALS.index(x.lower())+1),y) for x,y in re.findall(pat,title,re.I)]
        stage=re.findall(r"\b("+STAGES+r")\s+estimate\b",title,re.I)
        if len(q)!=1 or len(stage)!=1:
            raise ValueError("Ambiguous GDP period/stage")
        quarter,year=q[0]
        periods=[year+"-Q"+quarter]
        end_month=int(quarter)*3
        if (int(year),end_month)>=(day.year,day.month):
            raise ValueError("GDP period not ended")
        return periods,stage[0].lower()
    if kind!="pce":
        raise ValueError("Unknown release family")
    if record==SUPPLEMENTAL["pce"][0]:
        return ["2019-01"],None
    if (url,day.isoformat(),title)==(COMBINED_2019,"2019-04-29","Personal Income and Outlays, March 2019"):
        return ["2019-02","2019-03"],None
    mpat="|".join(MONTHS)
    m=re.search(r"^Personal Income and Outlays[:,]\s*("+mpat+r")(?:\s+and\s+("+mpat+r"))?\s+(20\d{2})\b",title,re.I)
    if not m:
        raise ValueError("Ambiguous PCE reference period")
    nums=[MONTHS.index(n.title())+1 for n in m.groups()[:2] if n]
    if len(nums)>1 and nums[1]!=nums[0]+1:
        raise ValueError("Nonconsecutive PCE months")
    year=int(m[3])
    if (year,nums[-1])>=(day.year,day.month):
        raise ValueError("PCE reference month not ended")
    return [f"{year}-{n:02d}" for n in nums],None

def catalog(root,kind,through,getter=fetch):
    recent=through>DEVELOPMENT_END
    # Acquisition-only snapshots; legacy data and prior index snapshots unchanged.
    report=index_run(root/("acquisition_post2023" if recent else "bea_bulk_v1")/"bea_indexes",
                     kind,getter,through=through if recent else None,include_records=True)
    records={r["url"]:r for r in report["records"]}
    if recent:
        raw=getter(CURRENT)
        _,current=parse_page(raw,kind,through=through)
        for r in current:
            # Exact dated index entry wins; reject disagreement on release date.
            if r["url"] in records and records[r["url"]]["release_date"]!=r["release_date"]:
                raise ValueError("Current/archive release date conflict")
            records.setdefault(r["url"],r)
        write_once(root/"acquisition_post2023"/"bea_indexes"/("current-"+hashlib.sha256(raw).hexdigest()+".html"),raw)
    if not recent:
        for r in SUPPLEMENTAL[kind]:
            if date.fromisoformat(r["release_date"])<=through:
                if r["url"] in records and records[r["url"]]!=r:
                    raise ValueError("Supplement/archive metadata conflict")
                records.setdefault(r["url"],r)
    return sorted(records.values(),key=lambda r:(r["release_date"],r["url"]))

def acquire(root,kind,record,getter=fetch,*,through=None):
    periods,stage=describe(kind,record)
    day=record["release_date"]
    url=record["url"]
    if date.fromisoformat(max(day,actual_release_date(record)))>(through or last_completed_utc_date()):
        raise ValueError("Actual release date after acquisition cutoff")
    partition="acquisition_post2023" if date.fromisoformat(day)>DEVELOPMENT_END else "bea_bulk_v1"
    folder=root/partition/"bea_content_bulk"/kind/day/hashlib.sha256(url.encode()).hexdigest()
    receipt=folder/"source.json"
    if receipt.exists():
        source=json.loads(receipt.read_bytes())
        digest=source["sha256"]
        if source["url"]!=url or not re.fullmatch(r"[0-9a-f]{64}",digest):
            raise ValueError("Cache provenance mismatch")
        path=folder/(digest+".html")
        if path.stat().st_size>MAX_BYTES:
            raise ValueError("Oversized cache")
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest or len(raw)!=source["bytes"]:
            raise ValueError("Cache digest mismatch")
    else:
        raw=getter(url)
        if len(raw)>MAX_BYTES:
            raise ValueError("Oversized release")
        digest=hashlib.sha256(raw).hexdigest()
        source={"url":url,"sha256":digest,"bytes":len(raw),"retrieved_utc":datetime.now(timezone.utc).isoformat()}
        write_once(folder/(digest+".html"),raw)
        write_once(receipt,json_bytes(source))
    actual_day=actual_release_date(record)
    product=parse(raw,actual_day,periods,stage)
    product["archive_date"]=day
    product["conservative_available_date"]=max(day,actual_day)
    product["source"]=source
    product["index_title"]=record["title"]
    if record in SUPPLEMENTAL[kind]:
        product["record_origin"]="official supplemental dated release"
    encoded=json_bytes(product)
    write_once(folder/("release-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
    return {"status":"read","release_date":actual_day,"archive_date":day,"periods":periods,"stage":stage,
            "fields":{p:sorted(r) for p,r in product["rows"].items()},
            "source_sha256":digest,"source_stated_release_time":product["source_stated_release_time"]}

def run(root,years,through,getter=fetch):
    if not date(2013,1,1)<=through<=last_completed_utc_date() or not years or len(set(years))!=len(years) or any(not 2013<=y<=through.year for y in years):
        raise ValueError("Invalid acquisition years/cutoff")
    report={"schema":"btc-lab/bea-bulk-coverage-v1","through":through.isoformat(),"research_eligible":False,
            "years":{},"limitations":["Indexed release coverage, not proof of full calendar or unchanged vintage.",
                                        "Revisions are separate from ordinary numeric release coverage; check normalization status.",
                                        "Separate storage is not physical isolation; no research access authorized."]}
    for kind in ("gdp","pce"):
        records=[]
        if any(y<=2023 for y in years):
            records.extend(catalog(root,kind,DEVELOPMENT_END,getter))
        if any(y>=2024 for y in years):
            records.extend(catalog(root,kind,through,getter))
        for year in sorted(years):
            selected=[r for r in records if eligible(r,year,through)]
            if len(selected)>30:
                raise ValueError("Annual release cap exceeded")
            entry={"listed":len(selected),"read":0,"errors":{},"coverage":{},"releases":[],"revisions":[]}
            counts=Counter()
            for record in selected:
                try:
                    if is_revision(kind,record):
                        entry["revisions"].append(acquire_revision(root,record,through,getter))
                        continue
                    r=acquire(root,kind,record,getter,through=through)
                    for period in r["periods"]:
                        counts[period+("/"+r["stage"] if r["stage"] else "")]+=1
                    entry["releases"].append({"url":record["url"],**r})
                    entry["read"]+=1
                except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
                    entry["errors"][record["url"]]={"date":record["release_date"],"title":record["title"],
                                                       "error":type(exc).__name__,"detail":str(exc)[:160]}
            entry["coverage"]=dict(sorted(counts.items()))
            entry["status"]="partial"
            if selected and not entry["errors"] and entry["read"]+len(entry["revisions"])==len(selected):
                entry["status"]=("read_with_revision" if all(x["numeric_values_validated"] for x in entry["revisions"]) else "read_with_revision_raw") if entry["revisions"] else "read"
            report["years"][f"{kind}/{year}"]=entry
            print(kind,year,json.dumps({k:v for k,v in entry.items() if k!="releases"}),flush=True)
    write_once(root/("bea-bulk-report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json"),json_bytes(report))
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--years",nargs="+",type=int,help="Default: all release years from 2013 through cutoff year")
    p.add_argument("--through",type=date.fromisoformat,default=last_completed_utc_date())
    a=p.parse_args()
    years=a.years if a.years is not None else list(range(2013,a.through.year+1))
    r=run(a.root,years,a.through)
    return int(any(v["status"]=="partial" for v in r["years"].values()))
if __name__=="__main__":
    raise SystemExit(main())
