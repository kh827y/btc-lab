"""Offline ETF flow integrity/coverage audit, no price or outcome analysis."""
import json
import re
import sys
from datetime import date,timedelta
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from collect_explore21 import unique_object

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
FIRST=date(2024,1,11)
CUTOFF=date(2026,11,28)
# NYSE published full-day closures; early closes remain sessions.
# 2025-01-09 added from separate official national day of mourning announcement.
HOLIDAYS={date.fromisoformat(x) for x in """
2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25
2025-01-01 2025-01-09 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25
2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26
""".split()}
TRANSITION=date(2026,7,27)
TOL=Decimal("0.01")
VENDOR_GATE=Decimal("500000")

def num(v):
    if v is None:
        return None
    if type(v) not in (int,Decimal):
        raise ValueError("numeric field")
    x=Decimal(v)
    if not x.is_finite() or abs(x)>Decimal("1e15"):
        raise ValueError("numeric range")
    return x

def day(v):
    d=date.fromisoformat(v)
    if d.isoformat()!=v or not FIRST<=d<=CUTOFF or d.weekday()>4:
        raise ValueError("invalid session date")
    return d

def document(raw):
    doc=json.loads(raw,parse_float=Decimal,object_pairs_hook=unique_object)
    if not isinstance(doc,dict) or doc.get("units")!="USD" or "spot bitcoin" not in str(doc.get("name","")).lower() or doc.get("license")!="https://creativecommons.org/licenses/by/4.0/":
        raise ValueError("dataset scope or licence")
    return doc

def parse_row(row):
    d=day(row["date"])
    net=num(row["netFlowUsd"])
    vendor=num(row.get("vendorNetFlowUsd"))
    assets=num(row.get("totalNetAssetsUsd"))
    if assets is not None and assets<0:
        raise ValueError("negative assets")
    funds=row.get("perEtfUsd")
    if funds is None:
        funds={}
    if not isinstance(funds,dict) or len(funds)>100 or any(not re.fullmatch(r"[A-Z0-9.-]{1,12}",k) for k in funds):
        raise ValueError("unexpected fund map")
    funds={k:num(v) for k,v in funds.items()}
    present=[v for v in funds.values() if v is not None]
    sum_error=abs(sum(present,Decimal(0))-net) if present and net is not None else None
    vendor_gap=abs(vendor-net) if vendor is not None and net is not None else None
    return d,dict(net=net,vendor=vendor,assets=assets,funds=funds,reported=len(present),
                  sum_error=sum_error,vendor_gap=vendor_gap,
                  source_holiday=net==0 and not present)

def parse_full(doc):
    arrays=[doc[k] for k in ("days","sessions","daily","data","rows","history","dailyFlows")
            if isinstance(doc.get(k),list) and doc[k] and isinstance(doc[k][0],dict) and "netFlowUsd" in doc[k][0]]
    if len(arrays)!=1 or not 21<=len(arrays[0])<=1000:
        raise ValueError("unexpected history list")
    rows={}
    for raw in arrays[0]:
        d,row=parse_row(raw)
        if d in rows:
            raise ValueError("duplicate date")
        rows[d]=row
    ds=list(rows)
    if ds!=sorted(ds) and ds!=sorted(ds,reverse=True):
        raise ValueError("date order")
    if day(doc["updatedThrough"])!=max(rows):
        raise ValueError("latest date mismatch")
    return rows

def calendar(end):
    return {FIRST+timedelta(days=i) for i in range((end-FIRST).days+1)
            if (FIRST+timedelta(days=i)).weekday()<5 and FIRST+timedelta(days=i) not in HOLIDAYS}

def counts(rows,expected):
    covered={d for d in expected if d in rows and rows[d]["net"] is not None and not rows[d]["source_holiday"]}
    return dict(expected_sessions=len(expected),covered_sessions=len(covered),missing_sessions=len(expected-covered),
                absent_rows=len(expected-set(rows)),source_holiday_on_session=sum(d in expected and r["source_holiday"] for d,r in rows.items()),
                nonholiday_closed_rows=sum(d in HOLIDAYS and not r["source_holiday"] for d,r in rows.items()),
                holiday_rows=sum(r["source_holiday"] for r in rows.values()),
                fund_breakdown_sessions=sum(d in covered and r["reported"]>0 for d,r in rows.items()),
                vendor_only_sessions=sum(d in covered and r["reported"]==0 for d,r in rows.items()),
                fund_null_cells=sum(v is None for r in rows.values() for v in r["funds"].values()),
                fund_sum_over_cent=sum(r["sum_error"] is not None and r["sum_error"]>TOL for r in rows.values()),
                vendor_gap_over_half_million=sum(r["vendor_gap"] is not None and r["vendor_gap"]>VENDOR_GATE for r in rows.values()),
                vendor_fallback_mismatch=sum(r["reported"]==0 and r["vendor_gap"] is not None and r["vendor_gap"]>TOL for r in rows.values()),
                distinct_funds=len({k for r in rows.values() for k in r["funds"]}),
                missing_session_dates=[d.isoformat() for d in sorted(expected-covered)])

class Text(HTMLParser):
    def __init__(self,raw):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.skip=0
        self.feed(raw.decode("utf-8"))
        self.close()
    def handle_starttag(self,t,a):
        if t in ("script","style"):self.skip+=1
    def handle_endtag(self,t):
        if t in ("script","style") and self.skip:self.skip-=1
    def handle_data(self,d):
        if not self.skip:self.parts.append(d)

def self_test():
    d,r=parse_row(dict(date="2024-01-11",netFlowUsd=3,vendorNetFlowUsd=4,perEtfUsd={"A":3,"B":None}))
    assert r["reported"]==1 and r["sum_error"]==0 and not r["source_holiday"]
    d,h=parse_row(dict(date="2025-01-09",netFlowUsd=0,perEtfUsd={}))
    assert h["source_holiday"] and d in HOLIDAYS
    assert date(2026,11,27) in calendar(CUTOFF) and date(2026,11,26) not in calendar(CUTOFF)
    assert counts({d:h},{d})["missing_sessions"]==1

def run():
    self_test()
    body=read(APP/"autonomy_etf_history_plan.json",262144)
    plan=json.loads(body)
    pin=json.loads(read(APP/"autonomy_etf_history_receipts.json",262144))
    if sha(body)!=pin["manifest_sha256"]:
        raise ValueError("manifest digest")
    entries={x["id"]:x for x in plan["items"]}
    pins={x["id"]:x for x in pin["items"]}
    names={k:"tftc-etf-"+k+"-20261130" for k in ("full-history","latest","methodology")}
    if set(entries)!=set(names.values()) or set(pins)!=set(entries) or len(plan["items"])!=3 or len(pin["items"])!=3:
        raise ValueError("scope")
    raw={k:resource(CACHE,entries[i],pins[i]) for k,i in names.items()}
    text=" ".join(" ".join(Text(raw["methodology"]).parts).split()).lower()
    for phrase in ("null or missing fund reports are unreported, not zero","vendornetflowusd","cc by 4.0","nov 3, 2026"):
        if phrase not in text:raise ValueError("methodology text mismatch")
    full=document(raw["full-history"])
    latest=document(raw["latest"])
    rows=parse_full(full)
    expected=calendar(CUTOFF)
    q=counts(rows,expected)
    metrics=dict(self_test_pass=True,resources_verified=3,methodology_verified=True,
                 history_rows=len(rows),first_date=int(min(rows).strftime("%Y%m%d")),
                 last_date=int(max(rows).strftime("%Y%m%d")))
    metrics.update({k:v for k,v in q.items() if type(v) is int})
    recent=latest["recentSessions"]
    if not isinstance(recent,list) or len(recent)!=5:
        raise ValueError("recent session schema")
    ds=[day(r["date"]) for r in recent]
    if ds!=sorted(set(ds),reverse=True):raise ValueError("recent order")
    metrics["recent_totals_matched"]=sum(d in rows and rows[d]["net"]==num(r["netFlowUsd"]) for d,r in zip(ds,recent))
    ld,lr=parse_row(latest["latestSession"])
    if ld!=day(latest["updatedThrough"]) or ld!=ds[0]:
        raise ValueError("latest date identity")
    metrics["latest_date_matches"]=ld==max(rows)
    metrics["latest_funds_match"]=ld in rows and lr["funds"]==rows[ld]["funds"]
    metrics["latest_total_matches"]=ld in rows and lr["net"]==rows[ld]["net"]
    era={}
    for name,pre in (("pre_transition",True),("post_transition",False)):
        er={d:r for d,r in rows.items() if (d<TRANSITION)==pre}
        ec={d for d in expected if (d<TRANSITION)==pre}
        era[name]=counts(er,ec)
        metrics.update({name+"_"+k:v for k,v in era[name].items() if type(v) is int})
    def val(v):return str(v) if v is not None else None
    product=[]
    for d,r in sorted(rows.items()):
        product.append(dict(date=d.isoformat(),net_flow_usd=val(r["net"]),vendor_net_flow_usd=val(r["vendor"]),
                            assets_usd=val(r["assets"]),per_fund_usd={k:val(v) for k,v in r["funds"].items()},
                            source_holiday=r["source_holiday"],nyse_closure=d in HOLIDAYS,
                            fund_sum_abs_difference_usd=val(r["sum_error"]),vendor_abs_difference_usd=val(r["vendor_gap"])))
    report=dict(schema="tftc-etf-history-v1",rows=product,quality=q,era=era,
                source_hashes={k:pins[i]["sha256"] for k,i in names.items()},
                attribution="The Commoner Bitcoin ETF Tracker by TFTC https://www.tftc.io/bitcoin-etf-flows",
                data_through=max(rows).isoformat(),accessed="2026-11-30",license="CC BY 4.0",
                calendar_sources=["https://ir.theice.com/press/news-details/2023/NYSE-Group-Announces-2024-2025-and-2026-Holiday-and-Early-Closings-Calendar/default.aspx",
                                  "https://ir.theice.com/press/news-details/2024/The-New-York-Stock-Exchange-Will-Close-Markets-on-January-9-to-Honor-the-Passing-of-Former-President-Jimmy-Carter-on-National-Day-of-Mourning/default.aspx"],
                research_eligible=False,availability_time_verified=False)
    with (WORK/"etf_history_audit.json").open("x",encoding="utf-8") as out:
        json.dump(report,out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
