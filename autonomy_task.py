"""Extend unified source catalog and identify exact missing Binance reference slots."""
import json
from datetime import datetime,timezone,date
from pathlib import Path
from collections import Counter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import sha
from binance_minute import ms
from collect_explore21 import unique_object

PRIOR=Path("/prior")
WORK=Path("/work")
CAT="autonomy-unified-catalog-001"
JOB="autonomy-binance-mark-index-verify-001"
FIRST=date(2024,1,1)
END=date(2026,11,29)
HOUR=3600000
FAMILIES=("markPriceKlines","indexPriceKlines","klines","premiumIndexKlines")
MISSING=(24,24,1,24)
CAP=16*1024*1024

def read_doc(job,name):
    raw=read(PRIOR/job/name,CAP)
    obj=json.loads(raw,object_pairs_hook=unique_object)
    if not isinstance(obj,dict) or obj.get("research_eligible") is not False:
        raise ValueError("invalid or admitted product")
    return obj,sha(raw),len(raw)

def missing_by_day(times):
    return Counter(datetime.fromtimestamp(t/1000,timezone.utc).strftime("%Y%m%d") for t in times)

def self_test():
    t=ms(FIRST)
    assert missing_by_day([t,t+HOUR,t+24*HOUR])=={"20240101":2,"20240102":1}

def run():
    self_test()
    cat,cat_hash,_=read_doc(CAT,"unified_source_catalog.json")
    if cat.get("schema")!="btc-lab-source-catalog-v1" or len(cat["entries"])!=21 or cat["failures"]:
        raise ValueError("prior catalog")
    entries=list(cat["entries"])
    ids=set()
    for e in entries:
        if e["id"] in ids or e["research_eligible"] is not False or e["availability_time_verified"] is not False:
            raise ValueError("catalog identity")
        ids.add(e["id"])
        for field in ("job","file"):
            if not isinstance(e[field],str) or Path(e[field]).name!=e[field] or e[field] in (".",".."):
                raise ValueError("catalog path")
        raw=read(PRIOR/e["job"]/e["file"],CAP)
        if sha(raw)!=e["sha256"] or len(raw)!=e["bytes"]:
            raise ValueError("prior catalog digest changed")
    report,rh,rn=read_doc(JOB,"mark_index_audit.json")
    q=report["metrics"]
    if report["failed_periods"] or q["checksum_pairs_verified"]!=124 or q["reference_pairs_verified"]!=124 or q["oi_valid_slots"]!=305670:
        raise ValueError("prior audit scope")
    grid=set(range(ms(FIRST),ms(END),HOUR))
    gaps={}
    metrics=dict(self_test_pass=True,previous_catalog_entries_verified=len(entries))
    def add(key,name,h,n,kind,coverage):
        if key in ids:raise ValueError("duplicate new entry")
        ids.add(key)
        entries.append(dict(id=key,job=JOB,file=name,checkpoint="DATA-81",kind=kind,sha256=h,bytes=n,
                            coverage=coverage,research_eligible=False,availability_time_verified=False,
                            limitation="Current archive snapshot; no historical availability or unit proof."))
    for family,expected in zip(FAMILIES,MISSING):
        cov=report["coverage"][family]
        missing=cov["missing_hour_ms"]
        if len(missing)!=expected or missing!=sorted(set(missing)) or not set(missing)<=grid:
            raise ValueError("gap scope")
        if q[family+"_hours"]!=len(grid)-expected or len(cov["source_periods"])!=62:
            raise ValueError("coverage mismatch")
        gaps[family]=set(missing)
        day_counts=missing_by_day(missing)
        metrics[family+"_gap_days"]=len(day_counts)
        for d,n in sorted(day_counts.items()):
            metrics[family+"_gap_d"+d]=n
        if family in FAMILIES[:2]:
            obj,h,n=read_doc(JOB,family+".json")
            if obj["schema"]!="binance-mark-index-hourly-v1" or obj["family"]!=family or obj["availability_time_verified"] is not False or obj["quality"]!=cov:
                raise ValueError("product identity")
            times=[row["hour_ms"] for row in obj["rows"]]
            if times!=sorted(grid-gaps[family]) or len(times)!=q[family+"_hours"]:
                raise ValueError("product grid")
            add("binance_"+family,family+".json",h,n,"product",dict(rows=len(times),expected_hours=len(grid),missing_hours=expected))
    add("binance_mark_index_audit","mark_index_audit.json",rh,rn,"audit",q)
    metrics.update(mark_index_gaps_identical=gaps[FAMILIES[0]]==gaps[FAMILIES[1]],
                   mark_premium_gaps_identical=gaps[FAMILIES[0]]==gaps[FAMILIES[3]],
                   shared_reference_gap_hours=len(gaps[FAMILIES[0]]&gaps[FAMILIES[1]]&gaps[FAMILIES[3]]),
                   trade_gap_overlap_hours=len(gaps[FAMILIES[2]]&gaps[FAMILIES[0]]),
                   all_four_common_hours=len(grid-set.union(*gaps.values())))
    # Identify affected OI days without exposing prices, quantities or positions.
    affected={datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat() for t in set.union(*gaps.values())}
    oi={row["date"]:row["counts"] for row in report["oi_days"] if "counts" in row}
    if len(oi)!=1063 or not affected<=oi.keys():raise ValueError("OI day linkage")
    for d in sorted(affected):
        for k in ("valid_slots","mark_missing","trade_missing"):
            metrics["oi_d"+d.replace("-","")+"_"+k]=oi[d][k]
    metrics.update(indexed_entries=len(entries),new_entries=3,indexed_products=sum(e["kind"]=="product" for e in entries),
                   indexed_audits=sum(e["kind"]=="audit" for e in entries),research_eligible_entries=0)
    with (WORK/"unified_source_catalog.json").open("x",encoding="utf-8") as out:
        json.dump(dict(cat,entries=entries,metrics=metrics,parent_catalog_sha256=cat_hash,
                       limitations=cat["limitations"]+["Added verified mark/index source products and audit; no repair or research admission."]),out,indent=2,allow_nan=False)
    with (WORK/"mark_index_gap_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(metrics=metrics,gaps={k:sorted(v) for k,v in gaps.items()},
                       affected_oi_days={d:oi[d] for d in sorted(affected)},
                       research_eligible=False,availability_time_verified=False),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
