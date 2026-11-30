"""Recover the completed local audit after a late report-construction error."""
import json
import sys
from pathlib import Path
from datetime import date,timedelta,datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parent))
from autonomy_okx_spring_group import SPECS,APP,CACHE
from autonomy_okx_verify import pair_days,validate_missing,sha,resource,reconcile,candle_url,url_for,CUTOFF
from audit_oi_raw import read

PRIOR=Path("/prior/autonomy-okx-spring-verify-001")
WORK=Path("/work")

def recover():
    previous=json.loads(read(PRIOR/"okx_batch_audit.json",2*1024*1024))
    if any(previous.get(k) is not False for k in ("research_eligible","sign_verified","pit_verified")):
        raise ValueError("prior flags")
    days=previous["days"]
    by_day={row["day"]:row for row in days}
    expected=[(date(2026,3,12)+timedelta(days=i)).isoformat() for i in range(111)]
    if len(days)!=111 or sorted(by_day)!=expected:
        raise ValueError("prior scope")
    metrics=dict(okx_expected_days=111,okx_receipt_pairs_verified=0,
        okx_aggregated_days=0,okx_matched_days=0,okx_hours=0,
        okx_matched_hours=0,okx_trades=0,okx_failed_days=0,
        recovered_products=0,original_manifest_missing_items=sum(len(x[2]) for x in SPECS),
        batches_verified=0)
    recovered=[]
    seen=set()
    for name,count,missing in SPECS:
        rawplan=read(APP/("autonomy_okx_"+name+"_plan.json"),262144)
        plan=json.loads(rawplan)
        pin=json.loads(read(APP/("autonomy_okx_"+name+"_receipts.json"),262144))
        if sha(rawplan)!=pin["manifest_sha256"]:
            raise ValueError("manifest hash")
        labels=pair_days(plan["items"],pin["items"])
        entries={x["id"]:x for x in plan["items"]}
        pins={x["id"]:x for x in pin["items"]}
        validate_missing(entries,pins,missing)
        if len(labels)!=count or seen.intersection(labels):
            raise ValueError("manifest scope")
        seen.update(labels)
        for label in labels:
            row=by_day[label]
            t,c="okx-trades-"+label,"okx-candles-"+label
            if entries[t]["url"]!=url_for("okx",label,through=CUTOFF):
                raise ValueError("archive source")
            resource(CACHE,entries[t],pins[t])
            candles=resource(CACHE,entries[c],pins[c])
            metrics["okx_receipt_pairs_verified"]+=1
            if row["status"]=="unavailable":
                metrics["okx_failed_days"]+=1
                continue
            body=read(PRIOR/("okx-"+label+"-hourly.json"),2*1024*1024)
            product=json.loads(body)
            if (product["day"]!=label or product["venue"]!="okx" or product["market"]!="spot"
                or product["symbol"]!="BTC-USDT"
                or any(product.get(k) is not False for k in ("research_eligible","sign_verified","pit_verified"))
                or product["archive_sha256"]!=pins[t]["sha256"] or product["candle_sha256"]!=pins[c]["sha256"]
                or row["archive_sha256"]!=pins[t]["sha256"] or row["candle_sha256"]!=pins[c]["sha256"]):
                raise ValueError("product identity")
            rows=product["rows"]
            lo=int(datetime.fromisoformat(label+"T00:00:00+08:00").timestamp())*1000
            if [r["hour_ms"] for r in rows]!=list(range(lo,lo+86400000,3600000)):
                raise ValueError("hour grid")
            trades=sum(r["trades"] for r in rows)
            if trades!=product["audit"]["rows"] or trades!=row["trades"]:
                raise ValueError("trade counts")
            if entries[c]["url"]!=candle_url("okx",rows):
                raise ValueError("candle identity")
            check=reconcile("okx",rows,candles)
            if (check!=product["reconciliation"] or check["status"]!=row["status"]
                or check["matched"]!=row["matched"] or check["covered"]!=row["covered"]
                or len(rows)!=row["hours"]):
                raise ValueError("prior reconciliation")
            metrics["okx_aggregated_days"]+=1
            metrics["okx_hours"]+=len(rows)
            metrics["okx_trades"]+=trades
            metrics["okx_matched_hours"]+=check["matched"]
            metrics["okx_matched_days"]+=int(check["status"]=="matched")
            metrics["recovered_products"]+=1
            recovered.append(dict(day=label,product_sha256=sha(body)))
        metrics["batches_verified"]+=1
    if seen!=set(expected):
        raise ValueError("combined scope")
    for k,v in previous["totals"].items():
        if metrics.get(k)!=v:
            raise ValueError("prior summary mismatch")
    if set(previous["totals"])!={"okx_expected_days","okx_receipt_pairs_verified","okx_aggregated_days","okx_matched_days","okx_hours","okx_matched_hours","okx_trades","okx_failed_days"}:
        raise ValueError("summary keys")
    with (WORK/"recovered_audit.json").open("x",encoding="utf-8") as f:
        json.dump(dict(prior_job=PRIOR.name,prior_summary=previous,products=recovered,
                       metrics=metrics,research_eligible=False),f,indent=2,allow_nan=False)
    metrics["prior_report_recovered"]=True
    metrics["trade_tape_reparsed"]=False
    return metrics

if __name__=="__main__":
    try:
        metrics=recover()
        status="ok"
    except Exception as exc:
        metrics=dict(prior_report_recovered=False,
                     missing_file=isinstance(exc,FileNotFoundError),
                     validation_error=isinstance(exc,ValueError),
                     key_error=isinstance(exc,KeyError))
        status="error"
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status=status,
          metrics=metrics,research_eligible=False),allow_nan=False),flush=True)
