"""Index verified OKX 2024–2025 products alongside the prior source catalog."""
import json
import sys
from pathlib import Path
from datetime import datetime,timezone,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import sha
from collect_explore21 import unique_object

PRIOR=Path("/prior")
WORK=Path("/work")
PARENT="autonomy-binance-taker-diagnose-001"
SOURCE="autonomy-okx-bulk-consolidate-001"
CAP=16*1024*1024
HOUR=3600000

def load(job,name):
    raw=read(PRIOR/job/name,CAP)
    obj=json.loads(raw,object_pairs_hook=unique_object)
    if obj.get("research_eligible") is not False:
        raise ValueError("source eligibility")
    return obj,sha(raw),len(raw)

def validate(product,index,h):
    if index["product_sha256"]!=h or index["unacquired"]!=["2025-11-21"] or index["failed"]:
        raise ValueError("index identity")
    if any(product.get(k) is not False for k in ("research_eligible","sign_verified","pit_verified")):
        raise ValueError("source flags")
    if (product.get("venue"),product.get("symbol"))!=("okx","BTC-USDT"):
        raise ValueError("product identity")
    tz=timezone(timedelta(hours=8))
    lo=int(datetime(2024,1,1,tzinfo=tz).timestamp())*1000
    hi=int(datetime(2026,1,1,tzinfo=tz).timestamp())*1000
    gap=int(datetime(2025,11,21,tzinfo=tz).timestamp())*1000
    expected=[t for t in range(lo,hi,HOUR) if not gap<=t<gap+24*HOUR]
    rows=product["rows"]
    if [r["hour_ms"] for r in rows]!=expected or len(expected)!=17520:
        raise ValueError("coverage")
    if len(index["file_days"])!=730 or sum(x["trades"] for x in index["file_days"])!=443924322:
        raise ValueError("index trade count")
    if any(x["matched_hours"]!=24 for x in index["file_days"]):
        raise ValueError("index hours")
    if sum(r["trades"] for r in rows)!=443924322:
        raise ValueError("product trade count")

def run():
    cat,ch,_=load(PARENT,"unified_source_catalog.json")
    entries=list(cat["entries"])
    if len(entries)!=36 or len({x["id"] for x in entries})!=36 or cat["failures"]:
        raise ValueError("parent catalog")
    for e in entries:
        if e["research_eligible"] is not False:
            raise ValueError("parent flags")
    product,h,n=load(SOURCE,"okx_2024_2025_hourly.json")
    index,ih,inn=load(SOURCE,"okx_2024_2025_index.json")
    validate(product,index,h)
    # The previous catalog is preserved; this task only checks the new source links.
    coverage=dict(file_days=730,expected_file_days=731,hours=17520,missing_hours=24,trades=443924322)
    for key,name,digest,size,kind in (
        ("okx_2024_2025_hourly","okx_2024_2025_hourly.json",h,n,"product"),
        ("okx_2024_2025_index","okx_2024_2025_index.json",ih,inn,"audit")):
        if any(e["id"]==key for e in entries):raise ValueError("duplicate entry")
        entries.append(dict(id=key,job=SOURCE,file=name,sha256=digest,bytes=size,kind=kind,
            coverage=coverage,checkpoint="DATA-98",research_eligible=False,availability_time_verified=False,
            limitation="UTC+8 file days; Nov21 2025 absent; no independent trade sign or historical availability proof."))
    metrics=dict(indexed_entries=38,prior_entries_preserved=36,new_links_verified=2,
                 verified_file_days=730,verified_hours=17520,missing_hours=24,
                 trades=443924322,research_eligible_entries=0)
    out=dict(cat,entries=entries,parent_catalog_sha256=ch,metrics=metrics,
             limitations=cat["limitations"]+["Added two verified OKX 2024–2025 links; prior entries preserved, not rehashed."])
    with (WORK/"unified_source_catalog.json").open("x",encoding="utf-8") as f:
        json.dump(out,f,allow_nan=False,separators=(",",":"))
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
