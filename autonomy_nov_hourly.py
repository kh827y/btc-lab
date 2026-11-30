"""Offline November hourly source quality and OI unit plausibility."""
import json
import math
from datetime import date
from pathlib import Path
from binance_minute import ms, expected_hash
from audit_oi_raw import read, read_cached_archive
from audit_oi_units import screen_metrics
from autonomy_oi_november import resource, rows, sha

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
PRIOR=Path("/prior/autonomy-oi-nov-verify-001/november_metrics")
HOUR=3600000
FAMILIES=("klines","premiumIndexKlines")

def finite(s):
    x=float(s)
    if not math.isfinite(x):
        raise ValueError("nonfinite candle")
    return x

def parse(raw,name,day,family):
    if family not in FAMILIES:
        raise ValueError("unknown family")
    rr=rows(raw,name)
    if rr and rr[0] and rr[0][0] in ("open_time","openTime"):
        rr=rr[1:]
    out={}
    prev=-1
    for row in rr:
        if len(row)!=12:
            raise ValueError("column count")
        t,close=int(row[0]),int(row[6])
        if not ms(day)<=t<ms(day)+24*HOUR or t%HOUR or close!=t+HOUR-1 or t<=prev:
            raise ValueError("invalid candle grid or order")
        prev=t
        o,h,l,c=map(finite,row[1:5])
        if not l<=min(o,c)<=max(o,c)<=h:
            raise ValueError("invalid OHLC")
        if family=="klines":
            q,b=finite(row[7]),finite(row[10])
            v,bv=finite(row[5]),finite(row[9])
            if l<=0 or not 0<=b<=q or not 0<=bv<=v:
                raise ValueError("invalid price or volume")
            if q==0:
                continue
        out[t]={"low":l,"high":h}
    return out

def verify(cache=CACHE,prior=PRIOR,work=Path("/work")):
    rawplan=read(APP/"autonomy_nov_hourly_plan.json",262144)
    plan=json.loads(rawplan)
    pin=json.loads(read(APP/"autonomy_nov_hourly_receipts.json",262144))
    if sha(rawplan)!=pin["manifest_sha256"]:
        raise ValueError("manifest digest")
    entries={x["id"]:x for x in plan["items"]}
    pinned={x["id"]:x for x in pin["items"]}
    if len(entries)!=112 or len(pinned)!=112 or set(entries)!=set(pinned):
        raise ValueError("source plan")
    bodies={i:resource(cache,x,pinned[i]) for i,x in entries.items()}
    oi_pin=json.loads(read(APP/"autonomy_oi_november_receipts.json",262144))
    oi_hash={x["id"]:x["sha256"] for x in oi_pin["items"]}
    totals=dict(expected_hours=672,price_hours=0,premium_hours=0,joint_hours=0,
                expected_oi_slots=8064,valid_slots=0,plausible=0,outside_range=0,
                missing_reference=0,unusable_ratio=0,pairs_verified=0,oi_pairs_rechecked=0)
    days=[]
    for n in range(1,29):
        day=date(2026,11,n)
        label=day.isoformat()
        parsed={}
        digests={}
        for family in FAMILIES:
            i=family+"-"+label
            z,chk=i+"-zip",i+"-checksum"
            name="BTCUSDT-1h-"+label+".zip"
            url="https://data.binance.vision/data/futures/um/daily/"+family+"/BTCUSDT/1h/"+name
            if entries[z]["url"]!=url or entries[chk]["url"]!=url+".CHECKSUM":
                raise ValueError("source URL")
            raw=bodies[z]
            if expected_hash(bodies[chk],name)!=sha(raw):
                raise ValueError("publisher checksum")
            parsed[family]=parse(raw,name,day,family)
            digests[family]=sha(raw)
            totals["pairs_verified"]+=1
        name="BTCUSDT-metrics-"+label+".zip"
        url="https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/"+name
        raw,h=read_cached_archive(prior/label,url,name)
        if h!=oi_hash["oi-"+label+"-zip"]:
            raise ValueError("prior OI archive differs")
        totals["oi_pairs_rechecked"]+=1
        units=screen_metrics(prior,day,parsed["klines"])
        if units["source_sha256"]!=h:
            raise ValueError("OI identity")
        counts={k:units[k] for k in ("valid_slots","plausible","outside_range","missing_reference","unusable_ratio")}
        counts.update(price_hours=len(parsed["klines"]),premium_hours=len(parsed["premiumIndexKlines"]),
                      joint_hours=len(set(parsed["klines"]) & set(parsed["premiumIndexKlines"])))
        for k,v in counts.items():
            totals[k]+=v
        days.append(dict(day=label,counts=counts,source_hashes=digests,oi_sha256=h))
    if totals["valid_slots"]!=sum(totals[k] for k in ("plausible","outside_range","missing_reference","unusable_ratio")):
        raise ValueError("unit partition")
    with (work/"november_hourly_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(totals=totals,days=days,units_verified=False,pit_verified=False,
                       research_eligible=False),f,indent=2,allow_nan=False)
    return totals

def run():
    import unittest
    import io
    suite=unittest.TestSuite()
    for pattern in ("test_autonomy_oi_audit.py","test_autonomy_oi_november.py","test_autonomy_nov_hourly.py"):
        suite.addTests(unittest.TestLoader().discover(str(APP/"tests"),pattern=pattern))
    result=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    metrics=dict(tests_run=result.testsRun,test_failures=len(result.failures),test_errors=len(result.errors))
    if not result.wasSuccessful():
        return dict(version="lab-work-v1",status="error",metrics=metrics,research_eligible=False)
    metrics.update(verify(),units_verified=False,pit_verified=False)
    return dict(version="lab-work-v1",status="ok",metrics=metrics,research_eligible=False)
