"""Offline November funding coverage and October overlap audit. No network."""
import json
import re
import sys
from datetime import date,datetime,timezone
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
import collect_recent_funding as bn
import collect_okx_funding as ok

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
ROOT=Path("/market/acquisition_post2023")
WORK=Path("/work")
OCT=date(2026,10,1)
NOV=date(2026,11,1)
LO=1790812800000
MID=1793491200000
HI=1795910400000
STEP=28800000

def number(v):
    if not isinstance(v,str) or len(v)>100:
        raise ValueError("rate type")
    x=Decimal(v)
    if not x.is_finite():
        raise ValueError("rate finite")
    return x

def timestamp(v):
    if type(v) not in (str,int) or not re.fullmatch(r"[0-9]{13}",str(v)):
        raise ValueError("timestamp type")
    return int(v)

def parse_api(venue,raw):
    doc=json.loads(raw)
    if venue=="okx":
        if not isinstance(doc,dict) or doc.get("code")!="0":
            raise ValueError("OKX status")
        source=doc["data"]
        cap=400
    else:
        source=doc
        cap=1000
    if not isinstance(source,list) or not 1<=len(source)<=cap:
        raise ValueError("response count")
    rows={}
    order=[]
    for x in source:
        if venue=="okx":
            if x["instId"]!="BTC-USDT-SWAP" or x["instType"]!="SWAP":
                raise ValueError("instrument")
            t=timestamp(x["fundingTime"])
            a,p=number(x["realizedRate"]),number(x["fundingRate"])
            if not LO-120*86400000<=t<HI:
                raise ValueError("OKX time scope")
            row=dict(realized_rate=str(a),source_funding_rate=str(p))
        else:
            if x["symbol"]!="BTCUSDT":
                raise ValueError("instrument")
            t=timestamp(x["fundingTime"])
            if not LO<=t<HI:
                raise ValueError("Binance time scope")
            row=dict(funding_rate=str(number(x["fundingRate"])))
        if t in rows:
            raise ValueError("duplicate time")
        rows[t]=row
        order.append(t)
    if order!=sorted(order,reverse=venue=="okx"):
        raise ValueError("unexpected API order")
    return rows

def grid(rows,lo,hi):
    scope={t:v for t,v in rows.items() if lo<=t<hi}
    slots={}
    off=0
    for t in scope:
        slot=t-t%STEP
        if t-slot<=60000 and lo<=slot<hi:
            slots.setdefault(slot,[]).append(t)
        else:
            off+=1
    expected=set(range(lo,hi,STEP))
    unique={s:v[0] for s,v in slots.items() if len(v)==1}
    return dict(records=len(scope),expected=len(expected),unique_slots=len(unique),
                missing_slots=len(expected-set(slots)),ambiguous_slots=sum(len(v)>1 for v in slots.values()),
                off_grid=off),unique

def digest_name(v):
    if not isinstance(v,str) or not re.fullmatch(r"[a-f0-9]{64}",v):
        raise ValueError("invalid source hash")
    return v

def october_binance():
    folder=ROOT/"binance_funding_v1"/"2026-10"
    meta=json.loads(read(folder/"source.json",8192))
    name,url=bn.identity(OCT)
    h=digest_name(meta["sha256"])
    raw=read(folder/(h+".zip"),bn.LIMIT)
    checksum=read(folder/(h+".CHECKSUM"),4096)
    if meta["url"]!=url or meta["bytes"]!=len(raw) or sha(raw)!=h or bn.expected_hash(checksum,name)!=h:
        raise ValueError("Binance October identity")
    rows,q=bn.parse(raw,OCT)
    return {x["calc_time_ms"]:Decimal(x["last_funding_rate_fraction"]) for x in rows}

def october_okx():
    folder=ROOT/"okx_funding_v1"/"2026-10"
    meta=json.loads(read(folder/"source.json",16384))
    lh=digest_name(meta["listing_sha256"])
    ah=digest_name(meta["archive_sha256"])
    listing=read(folder/(lh+".listing.json"),ok.LIMIT)
    raw=read(folder/(ah+".zip"),ok.LIMIT)
    name,url=ok.select(listing,OCT)
    if sha(listing)!=lh or sha(raw)!=ah or meta["listing_url"]!=ok.query(OCT) or meta["filename"]!=name or meta["archive_url"]!=url:
        raise ValueError("OKX October identity")
    ok.inspect(raw,name)
    return ok.validate_rates(raw,name,OCT)

def compare_bn(old,new):
    common=old.keys()&new.keys()
    result=dict(archive_records=len(old),exact_time_common=len(common),
                exact_time_rate_equal=sum(old[t]==Decimal(new[t]["funding_rate"]) for t in common))
    _,os=grid(old,LO,MID)
    _,ns=grid(new,LO,MID)
    both=os.keys()&ns.keys()
    result.update(unique_slot_common=len(both),
                  unique_slot_rate_equal=sum(old[os[s]]==Decimal(new[ns[s]]["funding_rate"]) for s in both),
                  unique_slot_time_different=sum(os[s]!=ns[s] for s in both))
    return result

def compare_ok(old,new):
    common=old.keys()&new.keys()
    return dict(archive_records=len(old),exact_time_common=len(common),
                realized_equal=sum(old[t]==Decimal(new[t]["realized_rate"]) for t in common),
                source_equal=sum(old[t]==Decimal(new[t]["source_funding_rate"]) for t in common),
                different_reference_fields=sum(new[t]["realized_rate"]!=new[t]["source_funding_rate"] for t in common),
                utc_october_not_in_archive=sum(LO<=t<MID and t not in old for t in new))

def self_test():
    t=MID
    new={t:{"funding_rate":"0.0001"},t+STEP+1:{"funding_rate":"0.0002"}}
    q,s=grid(new,t,t+3*STEP)
    assert q==dict(records=2,expected=3,unique_slots=2,missing_slots=1,ambiguous_slots=0,off_grid=0)
    q,s=grid({**new,t+1:{"funding_rate":"0.0001"}},t,t+3*STEP)
    assert q["ambiguous_slots"]==1 and q["unique_slots"]==1
    rows=[dict(symbol="BTCUSDT",fundingTime=t,fundingRate="0.0001")]
    assert len(parse_api("binance",json.dumps(rows).encode()))==1
    for bad in (rows+rows,[dict(rows[0],symbol="ETHUSDT")],[dict(rows[0],fundingRate="NaN")]):
        try:
            parse_api("binance",json.dumps(bad).encode())
        except ValueError:
            pass
        else:
            raise AssertionError("invalid response accepted")
    x=compare_bn({LO+1:Decimal("0.0001")},{LO:{"funding_rate":"0.0001"}})
    assert x["exact_time_common"]==0 and x["unique_slot_rate_equal"]==1

def run():
    self_test()
    body=read(APP/"autonomy_funding_nov_plan.json",262144)
    plan=json.loads(body)
    pin=json.loads(read(APP/"autonomy_funding_nov_receipts.json",262144))
    if sha(body)!=pin["manifest_sha256"]:
        raise ValueError("manifest digest")
    entries={i["id"]:i for i in plan["items"]}
    pins={i["id"]:i for i in pin["items"]}
    ids={"okx-funding-octnov-2026","binance-funding-octnov-2026"}
    if set(entries)!=ids or set(pins)!=ids or len(plan["items"])!=2 or len(pin["items"])!=2:
        raise ValueError("manifest scope")
    metrics=dict(self_test_pass=True,resources_verified=0)
    report={}
    for venue,compare,archive in (("okx",compare_ok,october_okx),("binance",compare_bn,october_binance)):
        ident=venue+"-funding-octnov-2026"
        raw=resource(CACHE,entries[ident],pins[ident])
        metrics["resources_verified"]+=1
        rows=parse_api(venue,raw)
        q,_=grid(rows,MID,HI)
        record=dict(november=q,api_records=len(rows),october_archive_verified=False)
        for k,v in q.items():
            metrics[venue+"_nov_"+k]=v
        metrics[venue+"_api_records"]=len(rows)
        if venue=="okx":
            metrics["okx_nov_distinct_rates"]=sum(v["realized_rate"]!=v["source_funding_rate"] for t,v in rows.items() if MID<=t<HI)
        try:
            comparison=compare(archive(),rows)
            record["october_archive_verified"]=True
            record["october_comparison"]=comparison
            for k,v in comparison.items():
                metrics[venue+"_oct_"+k]=v
        except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as exc:
            record["archive_error_type"]=type(exc).__name__
        metrics[venue+"_oct_archive_verified"]=record["october_archive_verified"]
        product=dict(venue=venue,source_sha256=pins[ident]["sha256"],scope_start_ms=LO,scope_end_exclusive_ms=HI,
                     rows=[dict(funding_time_ms=t,**v) for t,v in sorted(rows.items()) if LO<=t<HI],
                     research_eligible=False,availability_time_verified=False)
        with (WORK/(venue+"_funding_api_octnov.json")).open("x",encoding="utf-8") as out:
            json.dump(product,out,allow_nan=False)
        report[venue]=record
    with (WORK/"funding_nov_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(venues=report,metrics=metrics,research_eligible=False),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
