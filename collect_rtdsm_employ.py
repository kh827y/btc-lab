"""Bounded source-format pilot for Philadelphia Fed RTDSM payroll data.

No outcomes, no research eligibility. Local source captures only; no public
redistribution of workbooks. Dates are not inferred from the observation month.
"""
import argparse
from datetime import date,datetime,timezone
from decimal import Decimal
import re
import hashlib
import json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
from collect_bea_revision import cells
from spot_hourly_archive import write_once,json_bytes

PAGE="https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/employ"
EMPLOY="https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/real-time-data/data-files/xlsx/employ_level_first_second_third.xlsx?hash=038598EEF20022DF3CAE6801113BDF87&sc_lang=en"
DATES="https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/real-time-data/data-files/documentation/Release_-Dates-Employment_Situation-BLS.xls?hash=17AFD71F659BEA793E9D95F0796C44C5&sc_lang=en"
MAX=4*1024*1024
ROOT=Path(__file__).resolve().parent/"data"/"rtdsm_employ_v1"
URLS={"employ":EMPLOY,"dates":DATES}

def download(url):
    if url not in URLS.values():
        raise ValueError("Unapproved source")
    with urlopen(Request(url,headers={"User-Agent":"btc-lab-rtdsm-research/1"}),timeout=30) as r:
        if urlsplit(r.geturl()).hostname!="www.philadelphiafed.org":
            raise ValueError("Unexpected source host")
        raw=r.read(MAX+1)
    if not raw or len(raw)>MAX:
        raise ValueError("Empty or oversized source")
    return raw

def capture(root,key,getter=download):
    url=URLS[key]
    raw=getter(url)
    if not raw or len(raw)>MAX:
        raise ValueError("Empty or oversized source")
    if key=="employ" and raw[:4]!=b"PK\x03\x04":
        raise ValueError("Expected XLSX")
    if key=="dates" and raw[:8]!=b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ValueError("Expected legacy XLS")
    digest=hashlib.sha256(raw).hexdigest()
    folder=root/key/digest
    write_once(folder/("source.xlsx" if key=="employ" else "source.xls"),raw)
    receipt={"url":url,"sha256":digest,"bytes":len(raw)}
    write_once(folder/"source.json",json_bytes(receipt))
    return raw,receipt

def month_index(period):
    if not re.fullmatch(r"\d{4}:(?:0[1-9]|1[0-2])",period):
        raise ValueError("Invalid reference period")
    y,m=map(int,period.split(":"))
    return y*12+m-1

def normalize_employ(raw,through):
    tables=dict(cells(raw))
    notes=tables["NOTES"]
    rows=tables["DATA"]
    unit="M/M Change (Thousands of Employees, Seasonally Adjusted)"
    if (notes[2].get("A2")!="Variable ID: EMPLOY" or
        notes[3].get("A3")!="Unit of Measurement: "+unit or
        notes[4].get("A4")!="Source: Bureau of Labor Statistics (BLS)" or
        rows[1].get("A1")!="Nonfarm Payroll Employment - Monthly Change in Level (EMPLOY)" or
        rows[2].get("A2")!=unit or
        rows[5]!={"A5":"Date","B5":"First","C5":"Second","D5":"Third","E5":"Most_Recent"}):
        raise ValueError("Unexpected payroll workbook identity or units")
    updated=notes[9].get("A9","")
    if not updated.startswith("Last updated on: "):
        raise ValueError("Missing workbook update date")
    updated_day=datetime.strptime(updated.split(": ",1)[1],"%B %d, %Y").date()
    if updated_day>through:
        raise ValueError("Workbook update after acquisition cutoff")
    result={}
    last=None
    fields={"B":"first","C":"second","D":"third","E":"most_recent"}
    for i,row in sorted(rows.items()):
        if i<=5:
            continue
        period=row.get("A"+str(i),"")
        idx=month_index(period)
        if last is not None and idx!=last+1:
            raise ValueError("Nonconsecutive or duplicate payroll reference periods")
        last=idx
        if idx>=through.year*12+through.month-1:
            raise ValueError("Payroll observation month not ended")
        record={}
        for col,key in fields.items():
            value=row.get(col+str(i))
            if value=="#N/A":
                record[key]=None
                continue
            if value is None:
                raise ValueError("Unexplained empty payroll cell")
            n=Decimal(value)
            if not n.is_finite() or n!=n.to_integral_value() or abs(n)>100000:
                raise ValueError("Invalid payroll change")
            record[key]=int(n)
        result[period.replace(":","-")]=record
    if not result or min(result)!="1964-11":
        raise ValueError("Unexpected payroll history start")
    return {"schema":"rtdsm-employ-monthly-changes-v1","source_updated_date":updated_day.isoformat(),
            "units":"thousands of employees, seasonally adjusted, month-over-month change",
            "release_dates_verified":False,"release_times_verified":False,
            "latest_revised_not_first_release":True,"research_eligible":False,"rows":result}

def coverage(product):
    rows=product["rows"]
    relevant={k:v for k,v in rows.items() if k>="2012-12"}
    return {"all_months":len(rows),"first_period":min(rows),"last_period":max(rows),
            "source_updated_date":product["source_updated_date"],
            "project_months":len(relevant),
            "missing_by_field":{f:[k for k,v in relevant.items() if v[f] is None]
                                for f in ("first","second","third","most_recent")},
            "release_dates_verified":False}

def inspect_employ(raw):
    result=[]
    for name,rows in cells(raw):
        # Small layout diagnostic, not a public time-series export.
        indices=sorted(rows)
        sample=indices[:8]+[i for i in indices[-5:] if i not in indices[:8]]
        result.append({"sheet":name,"row_count":len(rows),"layout":[[i,rows[i]] for i in sample]})
    return result

def inspect_dates(raw):
    import xlrd
    book=xlrd.open_workbook(file_contents=raw,on_demand=True)
    result=[]
    try:
        for sheet in book.sheets():
            if sheet.nrows>20000 or sheet.ncols>100:
                raise ValueError("Unexpected calendar dimensions")
            indices=list(range(min(8,sheet.nrows)))+list(range(max(8,sheet.nrows-5),sheet.nrows))
            samples=[]
            for i in indices:
                row=[]
                for c in sheet.row(i):
                    val=c.value
                    if c.ctype==xlrd.XL_CELL_DATE:
                        val=xlrd.xldate_as_datetime(val,book.datemode).isoformat()
                    row.append(val)
                samples.append([i+1,row])
            result.append({"sheet":sheet.name,"rows":sheet.nrows,"columns":sheet.ncols,"layout":samples})
    finally:
        book.release_resources()
    return result

def run(root,getter=download,*,include_historic_calendar=False):
    report={"schema":"rtdsm-employ-pilot-v1","research_eligible":False,
            "retrieved_utc":datetime.now(timezone.utc).isoformat(),"sources":{}}
    for key in (URLS if include_historic_calendar else ("employ",)):
        try:
            raw,receipt=capture(root,key,getter)
            if key=="employ":
                product=normalize_employ(raw,datetime.now(timezone.utc).date())
                product["source"]=receipt
                encoded=json_bytes(product)
                write_once(root/key/receipt["sha256"]/("normalized-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
                entry={"status":"numeric_read","source":receipt,"coverage":coverage(product)}
            else:
                layout=inspect_dates(raw)
                # The historic calendar ends in 2010 (tentative dates in its last year).
                if len(layout)!=1 or "1966-2010" not in str(layout[0]["layout"][0]):
                    raise ValueError("Unexpected calendar scope")
                entry={"status":"historic_only","source":receipt,"coverage":"1966-2010, 2010 tentative; no 2013+ dates"}
        except (OSError,ValueError,KeyError,TypeError,ImportError,IndexError,ArithmeticError) as exc:
            entry={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:200]}
        report["sources"][key]=entry
        print(key,json.dumps(entry),flush=True)
    encoded=json_bytes(report)
    write_once(root/("report-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--historic-calendar",action="store_true",help="Optional legacy XLS inspection; requires xlrd==2.0.2; not a modern calendar")
    a=p.parse_args()
    r=run(a.root,include_historic_calendar=a.historic_calendar)
    raise SystemExit(int(any(x["status"] not in ("numeric_read","historic_only") for x in r["sources"].values())))
