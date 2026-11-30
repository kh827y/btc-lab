"""Consolidate previously audited OKX hourly products, no raw trade reparse or network."""
import json
import sys
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal,localcontext
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import resource,sha
from spot_hourly_archive import reconcile,candle_url,url_for,HOUR
from collect_explore21 import unique_object

APP=Path(__file__).resolve().parent
CACHE=Path("/market/autonomous_sources")
PRIOR=Path("/prior")
WORK=Path("/work")
FIRST=date(2024,1,1)
END=date(2025,12,31)
MISSING=date(2025,11,21)
SPLIT=date(2025,5,8)
BATCHES=("2025_q4","2025_q4_second","bulk_2024_2025")
JOBS=("autonomy-okx-bulk-verify-001","autonomy-okx-bulk-verify-002")
ERRORS=(OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError)

def load(path,cap=2097152):
    return json.loads(read(path,cap),object_pairs_hook=unique_object)

def start(d):
    return int(datetime.combine(d,datetime.min.time(),tzinfo=timezone(timedelta(hours=8))).timestamp())*1000

def job(d):
    return JOBS[1] if SPLIT<=d<MISSING else JOBS[0]

def pins():
    out={}
    for label in BATCHES:
        body=read(APP/("autonomy_okx_"+label+"_plan.json"),1048576)
        plan=json.loads(body)
        pin=load(APP/("autonomy_okx_"+label+"_receipts.json"),1048576)
        if sha(body)!=pin["manifest_sha256"]:raise ValueError("manifest digest")
        entries={x["id"]:x for x in plan["items"]}
        for p in pin["items"]:
            ident=p["id"]
            if ident in out:raise ValueError("duplicate pinned receipt")
            out[ident]=(entries[ident],p)
    expected={f"okx-{k}-{d.isoformat()}" for i in range((END-FIRST).days+1) if (d:=FIRST+timedelta(days=i))!=MISSING for k in ("trades","candles")}
    if set(out)!=expected:raise ValueError("source scope")
    return out

def validate_rows(d,p):
    a=p["audit"]
    if a["status"]!="format_pass" or a["hours_with_trades"]!=24 or any(a[k]!=0 for k in ("invalid_rows","duplicate_ids","outside_expected_day","id_range_missing","backwards_timestamp_rows")):
        raise ValueError("prior trade audit")
    rows=p["rows"]
    if len(rows)!=24 or [r["hour_ms"] for r in rows]!=[start(d)+i*HOUR for i in range(24)]:
        raise ValueError("hour grid")
    total=0
    with localcontext() as ctx:
        ctx.prec=40
        for row in rows:
            n=row["trades"]
            if type(n) is not int or n<=0:raise ValueError("trade count")
            total+=n
            vals={k:Decimal(row[k]) for k in ("buy_btc","sell_btc","buy_usdt","sell_usdt","net_usdt")}
            if any(not v.is_finite() for v in vals.values()) or any(v<0 for k,v in vals.items() if k!="net_usdt"):
                raise ValueError("volume domain")
            if vals["buy_usdt"]-vals["sell_usdt"]!=vals["net_usdt"]:
                raise ValueError("net accounting")
    if total!=a["rows"]:raise ValueError("trade total")
    return rows,total

def product(d,pinned):
    label=d.isoformat()
    name="okx-"+label+"-hourly.json"
    body=read(PRIOR/job(d)/name,2097152)
    p=json.loads(body,object_pairs_hook=unique_object)
    if p.get("day")!=label or any(p.get(k) is not False for k in ("research_eligible","sign_verified","pit_verified")):
        raise ValueError("prior flags")
    if (p.get("venue"),p.get("market"),p.get("symbol"))!=("okx","spot","BTC-USDT"):raise ValueError("product identity")
    t,tp=pinned["okx-trades-"+label]
    c,cp=pinned["okx-candles-"+label]
    h,ch=tp["sha256"],cp["sha256"]
    if (p["archive_sha256"],p["candle_sha256"])!=(h,ch) or t["url"]!=url_for("okx",label,through=END):
        raise ValueError("prior receipt identity")
    meta=load(CACHE/tp["cache_key"]/"source.json",8192)
    if any(meta[k]!=v for k,v in (("sha256",h),("url",t["url"]),("revision",t["revision"]),("bytes",tp["bytes"]))):
        raise ValueError("raw receipt")
    rows,n=validate_rows(d,p)
    if c["url"]!=candle_url("okx",rows):raise ValueError("candle request")
    q=reconcile("okx",rows,resource(CACHE,c,cp))
    if q["status"]!="matched" or q["matched"]!=24:raise ValueError("candle volume reconciliation")
    return rows,dict(file_day=label,source="prior/"+job(d)+"/"+name,product_sha256=sha(body),
                     archive_sha256=h,candle_sha256=ch,trades=n,matched_hours=q["matched"])

def self_test():
    d=FIRST
    p={"audit":dict(status="format_pass",hours_with_trades=24,rows=24,invalid_rows=0,duplicate_ids=0,outside_expected_day=0,id_range_missing=0,backwards_timestamp_rows=0),
       "rows":[dict(hour_ms=start(d)+i*HOUR,trades=1,buy_btc="1",sell_btc="0",buy_usdt="1",sell_usdt="0",net_usdt="1") for i in range(24)]}
    assert validate_rows(d,p)[1]==24
    p["rows"][0]["net_usdt"]="0"
    try:validate_rows(d,p)
    except ValueError:pass
    else:raise AssertionError("bad net accepted")

def run():
    self_test()
    pinned=pins()
    days=[]
    hours=[]
    failed=[]
    counts={k:0 for k in JOBS}
    for i in range((END-FIRST).days+1):
        d=FIRST+timedelta(days=i)
        if d==MISSING:continue
        try:
            rows,entry=product(d,pinned)
            days.append(entry)
            hours.extend(rows)
            counts[job(d)]+=entry["trades"]
        except ERRORS as exc:
            failed.append(dict(file_day=d.isoformat(),error_type=type(exc).__name__))
    times=[r["hour_ms"] for r in hours]
    if times!=sorted(set(times)):raise ValueError("global hour order")
    expected=set(range(start(FIRST),start(END)+24*HOUR,HOUR))
    if not set(times)<=expected:raise ValueError("hour scope")
    if not failed and list(counts.values())!=[307920794,136003528]:
        raise ValueError("prior trade totals")
    by_utc={}
    for t in times:
        d=datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()
        by_utc[d]=by_utc.get(d,0)+1
    metrics=dict(self_test_pass=True,expected_file_days=731,acquired_file_days=730,
                 verified_file_days=len(days),failed_file_days=len(failed),unacquired_file_days=1,
                 expected_hours=len(expected),verified_hours=len(times),missing_hours=len(expected-set(times)),
                 complete_utc_days=sum(n==24 for n in by_utc.values()),partial_utc_days=sum(n<24 for n in by_utc.values()),
                 total_trades=sum(counts.values()),raw_trade_reparse=False,sign_verified=False,pit_verified=False)
    for row in failed[:100]:metrics["unresolved_d"+row["file_day"].replace("-","")]=True
    raw=json.dumps(dict(schema="okx-spot-hourly-consolidated-v1",venue="okx",symbol="BTC-USDT",rows=hours,
                        research_eligible=False,sign_verified=False,pit_verified=False),allow_nan=False,separators=(",",":")).encode()
    with (WORK/"okx_2024_2025_hourly.json").open("xb") as out:out.write(raw)
    with (WORK/"okx_2024_2025_index.json").open("x",encoding="utf-8") as out:
        json.dump(dict(metrics=metrics,product_sha256=sha(raw),file_days=days,failed=failed,
                       unacquired=[MISSING.isoformat()],utc_day_hour_counts=by_utc,missing_hour_ms=sorted(expected-set(times)),
                       research_eligible=False,limitations=["File-day UTC+8 versus UTC aggregation.","No reparse of raw trades; prior audit trusted.","No independent sign, cross-file trade ID or historical availability proof."]),out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
