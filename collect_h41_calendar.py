"""Enumerate dated H41 archives from official release index; bounded acquisition."""
import argparse
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from acquisition_dates import DEVELOPMENT_END, year_end
from collect_board_h41 import ROOT, BASE, acquire, fetch
from spot_hourly_archive import write_once, json_bytes

INDEX = BASE + "releaseDates.json"


def dates_from_index(raw, through=None):
    limit=DEVELOPMENT_END if through is None else through
    year_end(limit.year,through)
    doc=json.loads(raw)
    if not isinstance(doc,list):
        raise ValueError("Unexpected calendar structure")
    days=set()
    years=set()
    for year in doc:
        y=int(year["yearValue"])
        if not 2013<=y<=limit.year:
            continue
        if y in years or not isinstance(year["Months"],list):
            raise ValueError("Duplicate or invalid year")
        years.add(y)
        months=set()
        for month in year["Months"]:
            key=month["MonthValue"]
            if not re.fullmatch(r"\d{6}",key) or int(key[:4])!=y or not 1<=int(key[4:])<=12 or key in months:
                raise ValueError("Invalid or duplicate month")
            months.add(key)
            if not isinstance(month["Dates"],list):
                raise ValueError("Invalid release date list")
            for stamp in month["Dates"]:
                if not isinstance(stamp,str) or not re.fullmatch(r"\d{8}",stamp) or stamp[:6]!=key:
                    raise ValueError("Invalid release date")
                d=datetime.strptime(stamp,"%Y%m%d").date()
                if d in days:
                    raise ValueError("Duplicate release date")
                if d<=limit:
                    days.add(d)
        end=year_end(y,through)
        required={f"{y}{m:02d}" for m in range(1,end.month+(1 if end.day>=28 else 0))}
        if not required.issubset(months):
            raise ValueError("Incomplete release-year calendar")
    if not days:
        raise ValueError("No development release dates")
    return sorted(days)


def checked_year(days, year, through=None):
    end=year_end(year,through)
    rows = [d for d in days if d.year == year and d<=end]
    weeks=((end-date(year,1,1)).days+1)//7
    minimum,maximum=(50,54) if end==date(year,12,31) else (max(1,weeks-2),weeks+3)
    if len(set(rows)) != len(rows) or not minimum <= len(rows) <= maximum:
        raise ValueError(f"{year}: unexpected index count {len(rows)}")
    if rows != sorted(rows) or (rows[0]-date(year,1,1)).days > 8 or (end-rows[-1]).days > (8 if end==date(year,12,31) else 10):
        raise ValueError("Incomplete or unordered calendar")
    return rows


def run(root, years, getter=fetch, collector=acquire, index_only=False, *, through=None):
    raw = getter(INDEX)
    digest = hashlib.sha256(raw).hexdigest()
    days = dates_from_index(raw,through)
    selected = {str(y):checked_year(days,y,through) for y in years}
    write_once(root/"indexes"/(digest+".json"), raw)
    report = {"schema":"btc-lab/h41-calendar-v1",
              "index":{"url":INDEX,"sha256":digest,"retrieved_utc":datetime.now(timezone.utc).isoformat()},
              "years":{y:{"listed":len(ds),"dates":[d.isoformat() for d in ds],
                          "read":0,"errors":{},
                          "unusual_gaps":[{"from":a.isoformat(),"to":b.isoformat(),"days":(b-a).days} for a,b in zip(ds,ds[1:]) if not 4<=(b-a).days<=10]} for y,ds in selected.items()},
              "index_only":index_only,
              "limitations":["Calendar validation is a sanity check, not proof of every publication.",
                             "Dated archive copies may include later corrections. No outcomes."]}
    for y,ds in selected.items():
        result=report["years"][y]
        if not index_only:
            for d in ds:
                day=d.isoformat()
                try:
                    r=collector(root,day,getter) if through is None else collector(root,day,getter,through=through)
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
