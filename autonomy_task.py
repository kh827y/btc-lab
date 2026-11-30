"""Offline CFTC TFF futures-only Bitcoin contract coverage and accounting audit."""
import json
import re
import sys
from datetime import date,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from collect_explore21 import unique_object

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
CUTOFF=date(2026,11,29)
CODES={"133741":"bitcoin","133742":"micro_bitcoin"}
GROUPS={
    "dealer":("dealer_positions_long_all","dealer_positions_short_all","dealer_positions_spread_all"),
    "asset_mgr":("asset_mgr_positions_long","asset_mgr_positions_short","asset_mgr_positions_spread"),
    "lev_money":("lev_money_positions_long","lev_money_positions_short","lev_money_positions_spread"),
    "other_rept":("other_rept_positions_long","other_rept_positions_short","other_rept_positions_spread"),
}
TOTALS=("open_interest_all","tot_rept_positions_long_all","tot_rept_positions_short","nonrept_positions_long_all","nonrept_positions_short_all")
FIELDS=TOTALS+tuple(k for v in GROUPS.values() for k in v)

def count(value):
    if type(value) not in (int,str) or not re.fullmatch(r"[0-9]{1,15}",str(value)):
        raise ValueError("nonnegative integer required")
    return int(value)

def row_date(value):
    if not isinstance(value,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:T00:00:00(?:\.0{1,6})?)?",value):
        raise ValueError("report date format")
    d=date.fromisoformat(value[:10])
    if not date(2017,12,1)<=d<CUTOFF:
        raise ValueError("report date scope")
    return d

def parse(raw,code):
    doc=json.loads(raw,object_pairs_hook=unique_object)
    if not isinstance(doc,list) or not 0<len(doc)<1000:
        raise ValueError("empty, invalid or potentially truncated API response")
    rows={}
    for row in doc:
        if row["cftc_contract_market_code"]!=code:
            raise ValueError("contract code")
        name=row["market_and_exchange_names"]
        if not isinstance(name,str) or "BITCOIN" not in name.upper() or "CHICAGO MERCANTILE EXCHANGE" not in name.upper():
            raise ValueError("contract name")
        if ("MICRO" in name.upper())!=(code=="133742"):
            raise ValueError("contract type")
        if str(row.get("futonly_or_combined","")).strip().lower() not in ("futonly","futures only"):
            raise ValueError("not futures only")
        d=row_date(row["report_date_as_yyyy_mm_dd"])
        if rows and d<=next(reversed(rows)):
            raise ValueError("duplicate/unordered date")
        values={k:count(row[k]) for k in FIELDS}
        rows[d]=dict(positions=values,market_and_exchange_names=name,
                     contract_units=row.get("contract_units"),report_date_source=row["report_date_as_yyyy_mm_dd"])
    return rows

def accounting(v):
    oi,rl,rs,nl,ns=(v[k] for k in TOTALS)
    spread=sum(v[g[2]] for g in GROUPS.values())
    long=sum(v[g[0]] for g in GROUPS.values())+spread
    short=sum(v[g[1]] for g in GROUPS.values())+spread
    return dict(reportable_long=long==rl,reportable_short=short==rs,
                open_interest_long=rl+nl==oi,open_interest_short=rs+ns==oi)

def audit(rows):
    ds=list(rows)
    # ISO-week coverage is a diagnostic, not a claim of weekly publication dates.
    weeks={}
    for d in ds:
        week=d-timedelta(days=d.weekday())
        weeks.setdefault(week,[]).append(d)
    start,end=min(weeks),max(weeks)
    expected={start+timedelta(days=i*7) for i in range((end-start).days//7+1)}
    bad={d.isoformat():[k for k,v in accounting(row["positions"]).items() if not v]
         for d,row in rows.items() if not all(accounting(row["positions"]).values())}
    return dict(records=len(rows),first_date=int(ds[0].strftime("%Y%m%d")),last_date=int(ds[-1].strftime("%Y%m%d")),
                expected_iso_weeks=len(expected),represented_iso_weeks=len(weeks),
                missing_weeks=len(expected-set(weeks)),multiple_report_weeks=sum(len(x)>1 for x in weeks.values()),
                non_tuesday_dates=sum(d.weekday()!=1 for d in ds),accounting_failed_rows=len(bad),
                zero_oi_rows=sum(v["positions"]["open_interest_all"]==0 for v in rows.values()),
                missing_week_labels=[d.isoformat() for d in sorted(expected-set(weeks))],accounting_failures=bad,
                contract_units_labels=sorted({str(v["contract_units"]) for v in rows.values()}))

def self_test():
    v={k:0 for k in FIELDS}
    v.update(open_interest_all=10,tot_rept_positions_long_all=8,tot_rept_positions_short=6,
             nonrept_positions_long_all=2,nonrept_positions_short_all=4)
    v.update(dealer_positions_long_all=5,dealer_positions_short_all=3,dealer_positions_spread_all=3)
    assert all(accounting(v).values())
    assert not accounting(dict(v,open_interest_all=11))["open_interest_long"]
    row=dict(v,cftc_contract_market_code="133741",market_and_exchange_names="BITCOIN - CHICAGO MERCANTILE EXCHANGE",
             futonly_or_combined="FutOnly",report_date_as_yyyy_mm_dd="2026-11-03T00:00:00.000")
    rows=parse(json.dumps([row,dict(row,report_date_as_yyyy_mm_dd="2026-11-17T00:00:00.000")]).encode(),"133741")
    q=audit(rows)
    assert q["missing_weeks"]==1 and q["accounting_failed_rows"]==0
    for invalid in ([row,row],[dict(row,open_interest_all="-1")],[dict(row,futonly_or_combined="Combined")]):
        try:
            parse(json.dumps(invalid).encode(),"133741")
        except ValueError:
            pass
        else:
            raise AssertionError("invalid input accepted")

def run():
    self_test()
    body=read(APP/"autonomy_cftc_history_plan.json",262144)
    plan=json.loads(body)
    pin=json.loads(read(APP/"autonomy_cftc_history_receipts.json",262144))
    if sha(body)!=pin["manifest_sha256"]:
        raise ValueError("manifest digest")
    entries={x["id"]:x for x in plan["items"]}
    pins={x["id"]:x for x in pin["items"]}
    expected={"cftc-tff-futures-"+c for c in CODES}
    if set(entries)!=expected or set(pins)!=expected or len(plan["items"])!=2 or len(pin["items"])!=2:
        raise ValueError("manifest scope")
    metrics=dict(self_test_pass=True,resources_verified=0)
    report={}
    for code,name in CODES.items():
        ident="cftc-tff-futures-"+code
        raw=resource(CACHE,entries[ident],pins[ident])
        metrics["resources_verified"]+=1
        rows=parse(raw,code)
        q=audit(rows)
        report[name]=q
        for k,v in q.items():
            if type(v) is int:
                metrics[name+"_"+k]=v
        # Keep even accounting failures explicit, never repair or impute.
        product=dict(schema="cftc-tff-futures-only-v1",contract_code=code,source_sha256=pins[ident]["sha256"],
                     rows=[dict(report_date=d.isoformat(),**v) for d,v in rows.items()],
                     quality=q,research_eligible=False,availability_time_verified=False)
        with (WORK/(name+"_cftc_history.json")).open("x",encoding="utf-8") as out:
            json.dump(product,out,allow_nan=False)
    with (WORK/"cftc_history_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(contracts=report,research_eligible=False,availability_time_verified=False),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
