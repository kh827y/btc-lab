"""Offline coverage metadata for DATA-29 archives. Never emit market values.

Checks content-addressed report and linked product hashes. Does not establish
publication times or independently recompute coverage from underlying rows.
"""
import argparse
from datetime import date,datetime,timezone
import hashlib
import json
from pathlib import Path
import re

DATA=Path(__file__).resolve().parent/"data"
HEX=re.compile(r"[0-9a-f]{64}")
METRIC=re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
MAX_REPORT=2*1024*1024
MAX_PRODUCT=16*1024*1024
MAX_REPORTS=500
EXPLORE=("bitcoin-realized-cap","bitcoin-realized-price","bitcoin-percent-supply-in-profit",
         "bitcoin-realized-profit-loss","bitcoin-hodl-waves","bitcoin-puell-multiple")
def digest(path,limit):
    if any(p.is_symlink() for p in (path,*path.parents)) or not path.is_file() or path.stat().st_size>limit:
        raise ValueError("Missing or oversized file")
    h=hashlib.sha256()
    n=0
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(65536),b""):
            n+=len(chunk)
            if n>limit: raise ValueError("File cap")
            h.update(chunk)
    return h.hexdigest()

def verify(path,h,limit=MAX_PRODUCT):
    if not isinstance(h,str) or not HEX.fullmatch(h):
        raise ValueError("Invalid hash")
    try:
        return digest(path,limit)==h
    except (OSError,ValueError):
        return False

def report_doc(path,pattern):
    m=re.fullmatch(pattern,path.name)
    if not m or not verify(path,m.group(1),MAX_REPORT):
        raise ValueError("Report hash mismatch")
    d=json.loads(path.read_bytes())
    if not isinstance(d,dict) or d.get("research_eligible") is not False:
        raise ValueError("Unexpected report")
    return d

def count(d,k):
    n=d[k]
    if type(n) is not int or not 0<=n<=10000000:
        raise ValueError("Invalid coverage count")
    return n

def day(s):
    if not isinstance(s,str) or date.fromisoformat(s).isoformat()!=s:
        raise ValueError("Invalid date")
    return s

def coverage(c):
    out={}
    if not isinstance(c,dict) or len(c)>64:
        raise ValueError("Unexpected metric count")
    for k,v in c.items():
        if not METRIC.fullmatch(k): raise ValueError("Invalid metric name")
        expected,valid=count(v,"expected"),count(v,"valid")
        if valid>expected: raise ValueError("Coverage exceeds expectation")
        item={"expected":expected,"valid":valid,"missing":expected-valid}
        for name in ("first","last"):
            if name in v: item[name]=day(v[name]) if v[name] is not None else None
        for name in ("gap_valid","overlap_compared"):
            if name in v: item[name]=count(v,name)
        if "overlap_mismatch_dates" in v:
            item["overlap_mismatch_count"]=len(v["overlap_mismatch_dates"])
        out[k]=item
    return out

def snapshot(folder,h):
    if not isinstance(h,str) or not HEX.fullmatch(h): raise ValueError("Invalid snapshot hash")
    return verify(folder/("snapshot-"+h+".json"),h)

def inspect_trade_report(path,kind):
    # Legacy reports are timestamped, not content-addressed.
    if kind=="trade_batch":
        m=re.fullmatch(r"batch-report-([0-9a-f]{64})\.json",path.name)
        if not m or not verify(path,m.group(1),MAX_REPORT):
            raise ValueError("Trade batch report hash mismatch")
        schema="okx-local-batch-v1"
    else:
        if not re.fullmatch(r"report-[0-9]{8}T[0-9]{12}Z\.json",path.name):
            raise ValueError("Unexpected legacy report name")
        schema="spot-hourly-v1"
    d=json.loads(path.read_bytes())
    if d.get("schema")!=schema or d.get("research_eligible") is not False:
        raise ValueError("Unexpected trade archive report")
    entries=[]
    for e in d["entries"]:
        venue=e.get("venue","okx" if kind=="trade_batch" else None)
        if venue not in ("okx","bybit") or (kind=="trade_batch" and venue!="okx"):
            raise ValueError("Unknown venue")
        label=day(e["day"])
        status=e["status"]
        if status not in ("aggregated","unavailable","not_attempted"):
            raise ValueError("Unknown status")
        row={"venue":venue,"file_day":label,"status":status,
             "file_day_utc_offset_hours":8 if venue=="okx" else 0}
        if status=="aggregated":
            folder=path.parent/venue/label
            h=e["source"]["sha256"]
            if not isinstance(h,str) or not HEX.fullmatch(h):
                raise ValueError("Invalid archive hash")
            rows=count(e,"rows")
            if rows!=24:
                raise ValueError("Unexpected hour count")
            row.update(hours=rows,trades=count(e,"trades"),
                       source_verified=verify(folder/(h+".archive"),h,64*1024*1024),
                       product_verified=verify(folder/"hourly.json",e["hourly_sha256"]))
            q=e["candle_reconciliation"]
            qstatus=q["status"]
            if qstatus not in ("matched","mismatch","unavailable"):
                raise ValueError("Unknown candle status")
            row["candle_status"]=qstatus
            if qstatus!="unavailable":
                covered,matched=count(q,"covered"),count(q,"matched")
                if not 0<=matched<=covered<=rows or (qstatus=="matched")!=(matched==rows):
                    raise ValueError("Invalid reconciliation counts")
                ch=q["source"]["sha256"]
                if not isinstance(ch,str) or not HEX.fullmatch(ch):
                    raise ValueError("Invalid candle hash")
                row.update(candle_covered=covered,candle_matched=matched,
                           candle_source_verified=verify(folder/(ch+".candles.json"),ch,1024*1024))
        entries.append(row)
    return {"filename_hash_verified":kind=="trade_batch","entries":entries,
            "direction_independently_verified":False,
            "limitations":"File-day coverage only; no cross-file continuity or venue independence."}

def inspect(path,kind):
    if kind in ("trade_batch","trade_legacy"):
        return inspect_trade_report(path,kind)
    d=report_doc(path,r"(?:audit|report|batch)-([0-9a-f]{64})\.json" if kind!="okx" else r"([0-9a-f]{64})\.report\.json")
    if kind in ("coinmetrics","gap","explore"):
        return {"snapshot_sha256":d["snapshot_sha256"],
                "snapshot_verified":snapshot(path.parent,d["snapshot_sha256"]),
                "coverage":coverage(d["coverage"])}
    if kind=="dvol":
        return {"start":day(d["start"]),"end_exclusive":day(d["end_exclusive"]),
                "snapshot_sha256":d["snapshot_sha256"],
                "snapshot_verified":snapshot(path.parent,d["snapshot_sha256"]),
                "coverage":coverage({"DVOL":d})}
    if kind=="funding":
        entries=[]
        for e in d["entries"]:
            m=e["month"]
            day(m+"-01")
            row={"month":m,"acquired":e["status"]=="acquired"}
            if row["acquired"]:
                for k in ("records","eight_hour_grid_expected","eight_hour_grid_covered","off_grid_or_other_interval"):
                    row[k]=count(e,k)
                row["product_verified"]=verify(path.parent/m/"funding.json",e["product_sha256"])
                h=e["source_sha256"]
                if not HEX.fullmatch(h): raise ValueError("Invalid source hash")
                row["source_verified"]=verify(path.parent/m/(h+".zip"),h)
            entries.append(row)
        return {"entries":entries}
    if kind=="derivatives":
        m=d["month"];day(m+"-01")
        entries=[]
        for e in d["entries"]:
            fam=e["family"]
            if fam not in ("klines","premiumIndexKlines","metrics"): raise ValueError("Unknown family")
            label=day(e["date"]) if fam=="metrics" else m
            h=e["source_sha256"]
            if not HEX.fullmatch(h): raise ValueError("Invalid source hash")
            row={"family":fam,"period":label,"source_verified":verify(path.parent/fam/label/(h+".zip"),h)}
            keys=("expected_five_minute_slots","exact_five_minute_slots","occupied_five_minute_slots","conflicts","rejected","unit_or_hour_mismatch") if fam=="metrics" else ("hours","expected_hours")
            row.update({k:count(e,k) for k in keys})
            entries.append(row)
        return {"month":m,"entries":entries,"source_error_reported":d["error"] is not None}
    if kind=="spot_batch":
        expected,valid=count(d,"expected"),count(d,"valid")
        if valid>expected: raise ValueError("Invalid spot coverage")
        rows=[]
        for e in d["entries"]:
            k=e["kind"];label=e["label"]
            if k=="monthly": day(label+"-01")
            elif k=="daily": day(label)
            else: raise ValueError("Invalid archive kind")
            status=e["status"]
            if status not in ("complete_grid","partial_grid","failed","not_attempted"):
                raise ValueError("Invalid archive status")
            row={"kind":k,"period":label,"status":status,"expected":count(e,"expected")}
            if status in ("complete_grid","partial_grid"):
                h=e["source_sha256"]
                if not HEX.fullmatch(h): raise ValueError("Invalid source hash")
                row.update(valid=count(e,"rows"),source_verified=verify(path.parent/k/label/(h+".zip"),h),
                           product_verified=verify(path.parent/k/label/"hourly.json",e["hourly_sha256"]))
                if row["valid"]>row["expected"]: raise ValueError("Invalid archive coverage")
            rows.append(row)
        return {"start":day(d["start"]),"end_exclusive":day(d["end_exclusive"]),
                "expected":expected,"valid":valid,"missing":expected-valid,"entries":rows}
    if kind=="okx":
        h=d["source"]["archive_sha256"]
        if not HEX.fullmatch(h): raise ValueError("Invalid source hash")
        return {"month":day(d["month"]+"-01")[:7],"rows":count(d,"rows"),
                "source_verified":verify(path.parent/(h+".zip"),h),
                "source_rates_validated":d["status"]=="source_rates_validated",
                "realized_rate_verified":d.get("realized_rate_verified") is True}
    raise ValueError("Unknown report kind")

def scan(root=DATA):
    root=Path(root)
    pre=root/"acquisition_pre2024";post=root/"acquisition_post2023"
    targets=[]
    for zone,base in (("pre2024",pre),("post2023",post)):
        targets.append(("coinmetrics/"+zone,base/"coinmetrics_btc_v1","audit-*.json","coinmetrics"))
        for m in EXPLORE:
            targets.append(("explore21/"+zone+"/"+m,base/"explore21_v1"/m,"audit-*.json","explore"))
    for zone,base in (("pre2024",root),("post2023",post)):
        targets.extend([("spot_trades/"+zone+"/batch",base/"spot_hourly_v1","batch-report-*.json","trade_batch"),
                        ("spot_trades/"+zone+"/legacy",base/"spot_hourly_v1","report-*.json","trade_legacy")])
    targets.extend([("binance_spot/pre2024",root/"binance_spot_hourly_v1","batch-*.json","spot_batch"),
                    ("binance_spot/post2023",post/"binance_spot_hourly_v1","batch-*.json","spot_batch"),
                    ("coinmetrics/gap",post/"coinmetrics_community_gap_v1","audit-*.json","gap"),
                    ("dvol",post/"dvol_v1","report-*.json","dvol"),
                    ("binance_funding",post/"binance_funding_v1","report-*.json","funding"),
                    ("binance_derivatives",post/"binance_derivatives_v1","report-*.json","derivatives"),
                    ("okx_funding/pre2024",root/"okx_funding_v1","*/*.report.json","okx"),
                    ("okx_funding",post/"okx_funding_v1","*/*.report.json","okx")])
    result={}
    n=0
    for label,folder,pattern,kind in targets:
        items=[]
        for p in sorted(folder.glob(pattern)):
            n+=1
            if n>MAX_REPORTS: raise ValueError("Report inventory cap")
            try:
                # Prevent escape from the fixed data tree through symlinked directories.
                p.resolve().relative_to(root.resolve())
                items.append({"report_sha256":digest(p,MAX_REPORT),**inspect(p,kind)})
            except (OSError,ValueError,KeyError,TypeError,AttributeError):
                items.append({"status":"invalid_or_unreadable"})
        result[label]={"status":"reports_present" if items else "not_seen","reports":items}
    return {"schema":"local-acquisition-coverage-v1","created_utc":datetime.now(timezone.utc).isoformat(),
            "research_eligible":False,"groups":result,
            "limitations":["All report vintages listed separately; never sum overlapping reports.",
                           "Coverage is collector-reported, not independently recomputed.",
                           "Hash checks establish local file identity, not source truth or PIT availability.",
                           "Missing report is not proof of missing market data. No market values emitted."]}

def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    report=scan()
    folder=DATA/"local_acquisition_coverage"
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    with path.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2);f.write("\n")
    print("Coverage metadata:",path)
    return 0
if __name__=="__main__":
    raise SystemExit(main())
