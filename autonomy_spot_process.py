"""Grouped offline OKX November processing and old Binance spot gap inventory."""
import csv
import json
from datetime import date,datetime,timezone
from pathlib import Path
import zipfile
from audit_oi_raw import read,read_cached_archive
from autonomy_oi_november import resource,sha
from spot_hourly_archive import aggregate,reconcile,candle_url,url_for,unpack
from binance_spot_hourly import identity,parse,HOUR
from binance_minute import FIRST,periods,ms
from binance_minute_hourly import load_minute

APP=Path(__file__).resolve().parent
MARKET=Path("/market")
CUTOFF=date(2026,11,28)
NEW=tuple(n for n in range(1,29) if not 20<=n<=26)
ERRORS=(OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError,zipfile.BadZipFile,csv.Error,EOFError,StopIteration)

def okx(cache,work):
    rawplan=read(APP/"autonomy_okx_nov_plan.json",262144)
    plan=json.loads(rawplan)
    pin=json.loads(read(APP/"autonomy_okx_nov_receipts.json",262144))
    if sha(rawplan)!=pin["manifest_sha256"]:
        raise ValueError("manifest hash")
    entries={x["id"]:x for x in plan["items"]}
    pins={x["id"]:x for x in pin["items"]}
    if len(entries)!=42 or len(pins)!=42 or set(entries)!=set(pins):
        raise ValueError("source plan")
    results=[]
    totals=dict(okx_expected_days=len(NEW),okx_receipt_pairs_verified=0,
                okx_aggregated_days=0,okx_matched_days=0,okx_hours=0,
                okx_matched_hours=0,okx_trades=0,okx_failed_days=0)
    for n in NEW:
        label=date(2026,11,n).isoformat()
        result=dict(day=label)
        try:
            t,c="okx-trades-"+label,"okx-candles-"+label
            if entries[t]["url"]!=url_for("okx",label,through=CUTOFF):
                raise ValueError("archive source")
            raw=resource(cache,entries[t],pins[t])
            candles=resource(cache,entries[c],pins[c])
            totals["okx_receipt_pairs_verified"]+=1
            audit,rows=aggregate("okx",label,unpack("okx",raw))
            if entries[c]["url"]!=candle_url("okx",rows):
                raise ValueError("candle source")
            check=reconcile("okx",rows,candles)
            result.update(status=check["status"],trades=audit["rows"],hours=len(rows),
                          matched=check["matched"],covered=check["covered"],
                          archive_sha256=pins[t]["sha256"],candle_sha256=pins[c]["sha256"])
            totals["okx_aggregated_days"]+=1
            totals["okx_hours"]+=len(rows)
            totals["okx_trades"]+=audit["rows"]
            totals["okx_matched_hours"]+=check["matched"]
            totals["okx_matched_days"]+=int(check["status"]=="matched")
            # Store separate local derived product, even mismatched products explicitly quarantined.
            with (work/("okx-"+label+"-hourly.json")).open("x",encoding="utf-8") as f:
                json.dump(dict(day=label,venue="okx",market="spot",symbol="BTC-USDT",
                    archive_sha256=pins[t]["sha256"],candle_sha256=pins[c]["sha256"],
                    audit=audit,reconciliation=check,rows=rows,research_eligible=False,
                    sign_verified=False,pit_verified=False),f,allow_nan=False)
        except ERRORS as exc:
            result.update(status="unavailable",error_type=type(exc).__name__)
            totals["okx_failed_days"]+=1
        results.append(result)
    return totals,results

def candidate_hours(market,kind,label,a,b):
    # Existing minute-derived products are candidates, never substitutions.
    folder=market/"binance_minute_hourly_v1"/kind/label
    products=sorted(folder.glob("*.json"))
    if not products:
        return set()
    if len(products)>16:
        raise ValueError("candidate vintage cap")
    raw,meta=load_minute(market/"binance_1m",kind,label,a,b)
    candidates=set()
    for p in products:
        body=read(p,16*1024*1024)
        if p.stem!=sha(body):
            raise ValueError("minute product digest")
        doc=json.loads(body)
        if (doc.get("schema")!="binance-minute-hourly-v1" or doc.get("research_eligible") is not False
            or doc.get("source_receipt")!=meta or doc.get("source_kind")!=kind or doc.get("source_label")!=label):
            raise ValueError("minute product identity")
        hrs=[x["hour_ms"] for x in doc["rows"]]
        if len(hrs)!=len(set(hrs)) or any(type(h) is not int or h%HOUR or not ms(a)<=h<ms(b) for h in hrs):
            raise ValueError("minute product grid")
        candidates.update(hrs)
    return candidates

def gaps(market):
    totals=dict(spot_old_expected_hours=0,spot_old_reparsed_hours=0,
                spot_old_periods_verified=0,spot_old_periods_unavailable=0,
                spot_old_gap_hours=0,spot_old_gap_days=0,
                spot_old_minute_candidate_hours=0,spot_old_minute_reference_errors=0)
    details=[]
    day_counts={}
    for kind,label,a,b in periods(FIRST,date(2024,1,1)):
        expected=(b-a).days*24
        totals["spot_old_expected_hours"]+=expected
        row=dict(kind=kind,label=label,expected=expected)
        try:
            name,url=identity(kind,label,a,b)
            folder=market/"binance_spot_hourly_v1"/kind/label
            raw,h=read_cached_archive(folder,url,name)
            parsed,q=parse(raw,kind,label,a,b)
            missing=q["missing_hour_ms"]
            if len(parsed)+len(missing)!=expected:
                raise ValueError("spot partition")
            row.update(valid=len(parsed),missing_hours=missing,source_sha256=h)
            totals["spot_old_reparsed_hours"]+=len(parsed)
            totals["spot_old_periods_verified"]+=1
            totals["spot_old_gap_hours"]+=len(missing)
            for t in missing:
                key=datetime.fromtimestamp(t/1000,timezone.utc).strftime("gap_d%Y%m%d")
                day_counts[key]=day_counts.get(key,0)+1
            if missing:
                try:
                    recovered=sorted(set(missing)&candidate_hours(market,kind,label,a,b))
                    row["minute_candidate_hours"]=recovered
                    totals["spot_old_minute_candidate_hours"]+=len(recovered)
                except ERRORS as exc:
                    row["minute_reference_error"]=type(exc).__name__
                    totals["spot_old_minute_reference_errors"]+=1
        except ERRORS as exc:
            row.update(status="unavailable",error_type=type(exc).__name__)
            totals["spot_old_periods_unavailable"]+=1
        details.append(row)
    totals["spot_old_gap_days"]=len(day_counts)
    # Only aggregate per-day gap counts, not prices or flows; bounded mailbox.
    if len(day_counts)<=400:
        totals.update(day_counts,gap_day_list_complete=True)
    else:
        totals["gap_day_list_complete"]=False
    return totals,details

def run(market=MARKET,work=Path("/work")):
    m,ok=okx(market/"autonomous_sources",work)
    g,details=gaps(market)
    with (work/"spot_source_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(okx=ok,old_spot=details,summary={**m,**g},
                       research_eligible=False,sign_verified=False,pit_verified=False),f,indent=2,allow_nan=False)
    return dict(version="lab-work-v1",status="ok",metrics={**m,**g},
                research_eligible=False)
