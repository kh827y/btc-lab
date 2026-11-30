"""Offline Explore21 publication-vintage integrity and revision audit only."""
import csv
import io
import json
import re
import sys
from datetime import date,timedelta
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from collect_explore21 import unique_object

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
WORK=Path("/work")
FIRST=date(2011,9,16)
DAYS=[date(2026,11,d) for d in range(18,30)]
PROOFS={date(2026,11,d) for d in (18,23,28)}
FILENAME="bitcoin-mvrv-ratio.csv"
HEX=re.compile(r"[a-fA-F0-9]{64}")

def parse_csv(raw,label):
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    if next(reader,None)!=["date","mvrv_ratio","btc_close_usd"]:
        raise ValueError("unexpected CSV schema")
    rows={}
    for row in reader:
        if len(row)!=3 or len(rows)>=6500:
            raise ValueError("row width/cap")
        d=date.fromisoformat(row[0])
        if d.isoformat()!=row[0] or not FIRST<=d<=label or (rows and d<=next(reversed(rows))):
            raise ValueError("date scope/order")
        vals=[]
        for cell in row[1:]:
            if len(cell)>128:
                raise ValueError("value size")
            val=Decimal(cell) if cell else None
            if val is not None and (not val.is_finite() or val<=0):
                raise ValueError("invalid value")
            vals.append(val)
        rows[d]=tuple(vals)
    if not rows:
        raise ValueError("empty series")
    return rows

def manifest_links(doc):
    # Accept only a digest explicitly attached to the named CSV, never an
    # arbitrary hash elsewhere in the manifest. Unknown schemas stay unresolved.
    links=[]
    def hashes(v):
        if isinstance(v,str) and HEX.fullmatch(v):
            return [v.lower()]
        if isinstance(v,dict):
            return [v[k].lower() for k in ("sha256","sha256_hex","hash") if isinstance(v.get(k),str) and HEX.fullmatch(v[k])]
        return []
    def named(v):
        return isinstance(v,str) and (v==FILENAME or v.endswith("/"+FILENAME))
    def walk(obj):
        if isinstance(obj,dict):
            if any(named(obj.get(k)) for k in ("filename","file","path","name","url","csv")):
                links.extend(hashes(obj))
            for k,v in obj.items():
                if named(k):
                    links.extend(hashes(v))
                if isinstance(v,(dict,list)):
                    walk(v)
        elif isinstance(obj,list):
            for v in obj:
                walk(v)
    walk(doc)
    return set(links)

def delta(a,b):
    common=a.keys()&b.keys()
    return dict(common_days=len(common),added_days=len(b.keys()-a.keys()),removed_days=len(a.keys()-b.keys()),
                revised_mvrv_days=sum(a[d][0]!=b[d][0] for d in common),
                revised_price_days=sum(a[d][1]!=b[d][1] for d in common),
                revised_old_mvrv_days=sum(d<date(2026,11,18) and a[d][0]!=b[d][0] for d in common))

def self_test():
    h="a"*64
    assert manifest_links({"files":{FILENAME:{"sha256":h},"other.csv":"b"*64}})=={h}
    assert manifest_links({"files":[{"filename":FILENAME,"sha256":h}]})=={h}
    assert manifest_links({"other.csv":h})==set()
    a=parse_csv(b"date,mvrv_ratio,btc_close_usd\n2026-11-17,1.2,100\n",DAYS[0])
    b=parse_csv(b"date,mvrv_ratio,btc_close_usd\n2026-11-17,1.3,100\n2026-11-18,1.2,101\n",DAYS[1])
    assert delta(a,b)==dict(common_days=1,added_days=1,removed_days=0,revised_mvrv_days=1,revised_price_days=0,revised_old_mvrv_days=1)
    for bad in (b"date,mvrv_ratio,btc_close_usd\n2026-11-19,1,100\n",b"date,mvrv_ratio,btc_close_usd\n2026-11-17,NaN,100\n",b"date,mvrv_ratio,btc_close_usd\n2026-11-17,1,100\n2026-11-17,1,100\n"):
        try:
            parse_csv(bad,DAYS[0])
        except ValueError:
            pass
        else:
            raise AssertionError("invalid CSV accepted")

def run():
    self_test()
    planraw=read(APP/"autonomy_explore21_vintages_plan.json",262144)
    plan=json.loads(planraw)
    pin=json.loads(read(APP/"autonomy_explore21_vintages_receipts.json",262144))
    if sha(planraw)!=pin["manifest_sha256"]:
        raise ValueError("plan digest")
    entries={x["id"]:x for x in plan["items"]}
    pins={x["id"]:x for x in pin["items"]}
    expected={"explore21-vintage-"+kind+"-"+d.isoformat() for d in DAYS for kind in ("manifest","mvrv")}
    expected|={"explore21-vintage-ots-"+d.isoformat() for d in PROOFS}
    if set(entries)!=expected or set(pins)!=expected or len(plan["items"])!=27 or len(pin["items"])!=27:
        raise ValueError("scope")
    def get(kind,d):
        ident="explore21-vintage-"+kind+"-"+d.isoformat()
        return resource(CACHE,entries[ident],pins[ident])
    metrics=dict(self_test_pass=True,resources_verified=0,manifest_links_verified=0,
                 manifest_links_unresolved=0,manifest_links_conflicting=0,csv_valid=0,
                 proof_files_retained=0,proof_magic_present=0,proof_anchor_verified=0)
    results=[]
    prev=None
    prev_day=None
    first=None
    last=None
    hashes=set()
    for d in DAYS:
        mraw=get("manifest",d)
        raw=get("mvrv",d)
        metrics["resources_verified"]+=2
        h=sha(raw)
        hashes.add(h)
        doc=json.loads(mraw,object_pairs_hook=unique_object)
        links=manifest_links(doc)
        state="verified" if links=={h} else "conflicting" if links else "unresolved"
        metrics["manifest_links_"+state]+=1
        record=dict(publication_label=d.isoformat(),manifest_sha256=sha(mraw),csv_sha256=h,
                    manifest_link_status=state,manifest_top_level_keys=sorted(doc) if isinstance(doc,dict) else [],
                    link_candidates=len(links),anchor_verified=False)
        if d in PROOFS:
            proof=get("ots",d)
            metrics["resources_verified"]+=1
            metrics["proof_files_retained"]+=1
            magic=proof.startswith(b"\x00OpenTimestamps\x00\x00Proof\x00")
            metrics["proof_magic_present"]+=int(magic)
            record.update(proof_sha256=sha(proof),proof_magic_present=magic)
        try:
            rows=parse_csv(raw,d)
        except (ValueError,UnicodeError,ArithmeticError,csv.Error) as exc:
            record.update(csv_valid=False,error_type=type(exc).__name__)
            prev=None
        else:
            metrics["csv_valid"]+=1
            record.update(csv_valid=True,rows=len(rows),first=min(rows).isoformat(),last=max(rows).isoformat(),
                          internal_missing_days=(max(rows)-min(rows)).days+1-len(rows),
                          missing_mvrv=sum(v[0] is None for v in rows.values()),
                          missing_price=sum(v[1] is None for v in rows.values()),
                          latest_observation_lag_days=(d-max(rows)).days)
            if prev is not None:
                record["previous_publication"]=prev_day.isoformat()
                record["delta"]=delta(prev,rows)
            if d==DAYS[0]:
                first=rows
            if d==DAYS[-1]:
                last=rows
            prev,prev_day=rows,d
        results.append(record)
    metrics["unique_csv_hashes"]=len(hashes)
    metrics["adjacent_comparisons"]=sum("delta" in x for x in results)
    for key in ("common_days","added_days","removed_days","revised_mvrv_days","revised_price_days","revised_old_mvrv_days"):
        metrics["adjacent_sum_"+key]=sum(x["delta"][key] for x in results if "delta" in x)
    if first is not None and last is not None:
        for k,v in delta(first,last).items():
            metrics["first_last_"+k]=v
    valid=[x for x in results if x["csv_valid"]]
    if valid:
        metrics.update(min_rows=min(x["rows"] for x in valid),max_rows=max(x["rows"] for x in valid),
                       max_internal_missing_days=max(x["internal_missing_days"] for x in valid),
                       max_observation_lag_days=max(x["latest_observation_lag_days"] for x in valid),
                       total_missing_mvrv=sum(x["missing_mvrv"] for x in valid))
    with (WORK/"explore21_vintage_audit.json").open("x",encoding="utf-8") as out:
        json.dump(dict(vintages=results,metrics=metrics,attribution="Explore21 Charts, Bitcoin MVRV Ratio, https://charts.explore21.com/bitcoin-mvrv-ratio, accessed 30 November 2026, CC BY 4.0",research_eligible=False,availability_time_verified=False),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
