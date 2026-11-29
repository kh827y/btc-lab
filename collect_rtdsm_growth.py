"""Acquisition-only RTDSM price and industrial production release values.

Fixed official workbook links. Preserve annualized monthly growth as supplied;
never assume exact publication times or replace missing early vintages.
"""
import argparse
from datetime import datetime,timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlsplit

from collect_bea_revision import cells
from collect_rtdsm_employ import month_index
from spot_hourly_archive import write_once,json_bytes
from acquisition_dates import last_completed_utc_date

ROOT=Path(__file__).resolve().parent/"data"/"rtdsm_growth_v1"
BASE="https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/real-time-data/data-files/xlsx/"
SOURCES={
    "PCPI":("pcpi","3AD2A1024E65EFCDA2FF94C017C540E6"),
    "PCPIX":("pcpix","D73EBCACD3BEA899569AE4E330847B3E"),
    "PPPI":("pppi","B6FA025CEB68E0847D40396CBE0F54F5"),
    "IPT":("ipt","B18AA2443F00DFB2C7795116BBDF8853"),
}
URLS={k:BASE+v[0]+"_first_second_third.xlsx?hash="+v[1]+"&sc_lang=en" for k,v in SOURCES.items()}
MAX=4*1024*1024

def download(url):
    if url not in URLS.values():
        raise ValueError("Unsupported source")
    with urlopen(Request(url,headers={"User-Agent":"btc-lab-rtdsm-research/1"}),timeout=30) as response:
        if urlsplit(response.geturl()).hostname!="www.philadelphiafed.org":
            raise ValueError("Unexpected source host")
        raw=response.read(MAX+1)
    if not raw or len(raw)>MAX:
        raise ValueError("Empty or oversized workbook")
    return raw

def normalize(raw,key,through):
    tables=dict(cells(raw))
    notes=tables["NOTES"]
    rows=tables["DATA"]
    variable=notes[2].get("A2","")
    units=notes[3].get("A3","")
    if variable!="Variable ID: "+key:
        raise ValueError("Unexpected variable identity: "+variable)
    if not units.startswith("Unit of Measurement: "):
        raise ValueError("Missing source units")
    unit=units.split(": ",1)[1]
    if unit!=rows[2].get("A2"):
        raise ValueError("Workbook unit disagreement")
    # Exact approved semantics; fail closed on unknown spelling or units.
    if unit not in ("M/M Growth (Annual Rate, Percentage Points)",
                    "M/M Growth (Annualized Percentage Points)",
                    "M/M Growth Rate (Annualized Percentage Points)",
                    "M/M Growth Rates (Annualized Percentage Points)"):
        raise ValueError("Unrecognized units: "+unit)
    if not rows[1].get("A1","").endswith("("+key+")"):
        raise ValueError("Unexpected DATA variable")
    if rows[5]!={"A5":"Date","B5":"First","C5":"Second","D5":"Third","E5":"Most_Recent"}:
        raise ValueError("Unexpected release stage columns")
    stamps=[r["A"+str(i)] for i,r in notes.items() if r.get("A"+str(i),"").startswith("Last updated on: ")]
    if len(stamps)!=1:
        raise ValueError("Missing or ambiguous workbook update date")
    updated=datetime.strptime(stamps[0].split(": ",1)[1],"%B %d, %Y").date()
    if updated>through:
        raise ValueError("Workbook update after cutoff")
    fields={"B":"first","C":"second","D":"third","E":"most_recent"}
    out={}
    previous=None
    for i,row in sorted(rows.items()):
        if i<=5:
            continue
        period=row.get("A"+str(i),"")
        idx=month_index(period)
        if previous is not None and idx!=previous+1:
            raise ValueError("Nonconsecutive reference months")
        previous=idx
        if idx>=through.year*12+through.month-1:
            raise ValueError("Reference month not ended")
        record={}
        for col,name in fields.items():
            val=row.get(col+str(i))
            if val=="#N/A":
                record[name]=None
            else:
                if val is None or val=="":
                    raise ValueError("Unexplained missing cell")
                n=Decimal(val)
                if not n.is_finite() or not -100<n<10000:
                    raise ValueError("Invalid annualized growth magnitude")
                record[name]=str(n)
        out[period.replace(":","-")]=record
    if not out:
        raise ValueError("No observations")
    return {"schema":"rtdsm-growth-v1","variable":key,"source_title":rows[1]["A1"],
            "source_units":unit,"source_updated_date":updated.isoformat(),
            "units":"annualized percentage points, month-over-month growth",
            "release_dates_verified":False,"release_times_verified":False,
            "latest_revised_not_first_release":True,"research_eligible":False,"rows":out}

def run(root,keys,through,getter=download):
    if not keys or len(set(keys))!=len(keys) or through>last_completed_utc_date():
        raise ValueError("Invalid acquisition request")
    report={"schema":"rtdsm-growth-coverage-v1","research_eligible":False,
            "through":through.isoformat(),"retrieved_utc":datetime.now(timezone.utc).isoformat(),"sources":{}}
    for key in keys:
        try:
            raw=getter(URLS[key])
            if len(raw)>MAX or raw[:4]!=b"PK\x03\x04":
                raise ValueError("Invalid XLSX")
            digest=hashlib.sha256(raw).hexdigest()
            folder=root/key/digest
            write_once(folder/"source.xlsx",raw)
            source={"url":URLS[key],"sha256":digest,"bytes":len(raw)}
            write_once(folder/"source.json",json_bytes(source))
            # Retain raw bytes before validation. Only aggregate metadata in logs.
            product=normalize(raw,key,through)
            product["source"]=source
            encoded=json_bytes(product)
            write_once(folder/("normalized-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
            rows=product["rows"]
            project={k:v for k,v in rows.items() if k>="2012-12"}
            entry={"status":"numeric_read","source":source,"source_title":product["source_title"],
                   "source_units":product["source_units"],"source_updated_date":product["source_updated_date"],
                   "all_months":len(rows),"first_period":min(rows),"last_period":max(rows),
                   "project_months":len(project),"missing_by_field":{
                       f:[k for k,v in project.items() if v[f] is None] for f in ("first","second","third","most_recent")}}
        except (OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError) as exc:
            entry={"status":"unavailable","error":type(exc).__name__,"detail":str(exc)[:200]}
        report["sources"][key]=entry
        print(key,json.dumps(entry),flush=True)
    encoded=json_bytes(report)
    write_once(root/("report-"+hashlib.sha256(encoded).hexdigest()+".json"),encoded)
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--keys",nargs="+",choices=list(URLS),default=list(URLS))
    a=p.parse_args()
    r=run(a.root,a.keys,last_completed_utc_date())
    raise SystemExit(int(any(x["status"]!="numeric_read" for x in r["sources"].values())))
