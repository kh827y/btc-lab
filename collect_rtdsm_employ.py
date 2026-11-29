"""Bounded source-format pilot for Philadelphia Fed RTDSM payroll data.

No outcomes, no research eligibility. Local source captures only; no public
redistribution of workbooks. Dates are not inferred from the observation month.
"""
import argparse
from datetime import datetime,timezone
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

def run(root,getter=download):
    report={"schema":"rtdsm-employ-pilot-v1","research_eligible":False,
            "retrieved_utc":datetime.now(timezone.utc).isoformat(),"sources":{}}
    for key in URLS:
        try:
            raw,receipt=capture(root,key,getter)
            layout=inspect_employ(raw) if key=="employ" else inspect_dates(raw)
            entry={"status":"layout_read","source":receipt,"layout":layout}
        except (OSError,ValueError,KeyError,TypeError,ImportError,IndexError,ArithmeticError) as exc:
            entry={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:200]}
        report["sources"][key]=entry
        print(key,json.dumps(entry),flush=True)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    a=p.parse_args()
    r=run(a.root)
    raise SystemExit(int(any(x["status"]!="layout_read" for x in r["sources"].values())))
