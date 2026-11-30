"""Reusable offline OKX spot batch verifier; no network or outcomes."""
import csv
import json
import time
from datetime import date
from pathlib import Path
import zipfile
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from spot_hourly_archive import aggregate,reconcile,candle_url,url_for,unpack

APP=Path(__file__).resolve().parent
CUTOFF=date(2026,11,28)
ERRORS=(OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError,zipfile.BadZipFile,csv.Error,EOFError,StopIteration)

def pair_days(entries,pins,*,max_items=128,first_day=date(2024,1,1)):
    if not date(2021,9,1)<=first_day<=CUTOFF:
        raise ValueError("invalid first day")
    ids=[x["id"] for x in entries]
    pids=[x["id"] for x in pins]
    if len(ids)!=len(set(ids)) or len(pids)!=len(set(pids)) or not 2<=len(ids)<=max_items<=1400:
        raise ValueError("duplicate or oversized manifest")
    if not set(pids)<=set(ids):
        raise ValueError("unexpected receipt")
    labels=[]
    for i in pids:
        if not i.startswith("okx-trades-"):
            continue
        label=i[len("okx-trades-"):]
        day=date.fromisoformat(label)
        if day.isoformat()!=label or not first_day<=day<=CUTOFF:
            raise ValueError("invalid date")
        if "okx-candles-"+label not in pids:
            raise ValueError("incomplete pair")
        labels.append(label)
    if set(pids)!={p+label for label in labels for p in ("okx-trades-","okx-candles-")} or not labels:
        raise ValueError("unexpected pair")
    return sorted(labels)

def validate_missing(entries,pins,expected_missing=()):
    if len(expected_missing)!=len(set(expected_missing)):
        raise ValueError("duplicate missing IDs")
    if not set(pins)<=set(entries) or set(entries)-set(pins)!=set(expected_missing):
        raise ValueError("undeclared missing IDs")

def okx(cache,work,plan_path,receipt_path,*,expected_missing=(),
        max_items=128,selected_labels=None,deadline=None,row_limit=None,first_day=date(2024,1,1)):
    cap=262144 if max_items<=128 else 1024*1024
    rawplan=read(plan_path,cap)
    plan=json.loads(rawplan)
    pin=json.loads(read(receipt_path,cap))
    if sha(rawplan)!=pin["manifest_sha256"]:
        raise ValueError("manifest hash")
    entries={x["id"]:x for x in plan["items"]}
    pins={x["id"]:x for x in pin["items"]}
    labels=pair_days(plan["items"],pin["items"],max_items=max_items,first_day=first_day)
    validate_missing(entries,pins,expected_missing)
    if selected_labels is not None:
        wanted=list(selected_labels)
        if len(set(wanted))!=len(wanted) or not set(wanted)<=set(labels):
            raise ValueError("unexpected selected day scope")
        labels=wanted
    results=[]
    totals=dict(okx_expected_days=len(labels),okx_receipt_pairs_verified=0,
                okx_aggregated_days=0,okx_matched_days=0,okx_hours=0,
                okx_matched_hours=0,okx_trades=0,okx_failed_days=0)
    for label in labels:
        if deadline is not None and time.monotonic()>=deadline:
            break
        result=dict(day=label)
        try:
            t,c="okx-trades-"+label,"okx-candles-"+label
            through=None if date.fromisoformat(label)<date(2024,1,1) else CUTOFF
            if entries[t]["url"]!=url_for("okx",label,through=through):
                raise ValueError("archive source")
            raw=resource(cache,entries[t],pins[t])
            candles=resource(cache,entries[c],pins[c])
            totals["okx_receipt_pairs_verified"]+=1
            audit,rows=aggregate("okx",label,unpack("okx",raw),row_limit=row_limit)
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

def run(cache=Path("/market/autonomous_sources"),work=Path("/work")):
    totals,days=okx(cache,work,APP/"autonomy_okx_sepoct_plan.json",APP/"autonomy_okx_sepoct_receipts.json")
    with (work/"okx_batch_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(totals=totals,days=days,research_eligible=False,sign_verified=False,pit_verified=False),f,indent=2,allow_nan=False)
    return dict(version="lab-work-v1",status="ok",metrics=totals,research_eligible=False)
