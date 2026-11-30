"""Catalog already audited data products; no outcomes, network, or source changes."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_oi_raw import read
from autonomy_oi_november import sha
from collect_explore21 import unique_object

PRIOR=Path("/prior")
WORK=Path("/work")
CAP=16*1024*1024
# Fixed job IDs and output names from verified checkpoints. Audit reports are
# metadata evidence, not independently reconstructed source observations.
SPECS=(
 ("baseline_inventory","autonomy-source-inventory-001","source_coverage_inventory.json","DATA-46","inventory",(),{"groups":26}),
 ("binance_oi_2024_oct2026","autonomy-oi-audit-001","oi_source_audit.json","DATA-41","audit",("totals",),{"valid_slots":297606,"expected_days":1035}),
 ("binance_oi_nov2026","autonomy-oi-nov-verify-001","november_source_audit.json","DATA-43","audit",("totals",),{"valid_slots":8064}),
 ("binance_hourly_nov2026","autonomy-nov-hourly-verify-001","november_hourly_audit.json","DATA-45","audit",("totals",),{"price_hours":672,"premium_hours":672,"joint_hours":672,"valid_slots":8064}),
 ("funding_nov2026","autonomy-funding-nov-verify-001","funding_nov_audit.json","DATA-66","audit",("metrics",),{"resources_verified":2,"okx_nov_unique_slots":84,"binance_nov_unique_slots":84}),
 ("mvrv_vintages","autonomy-explore21-vintages-verify-001","explore21_vintage_audit.json","DATA-68","audit",("metrics",),{"csv_valid":12,"manifest_links_verified":12,"proof_anchor_verified":0}),
 ("cftc_release_exceptions","autonomy-cftc-release-verify-001","cftc_release_exceptions.json","DATA-72","audit",("metrics",),{"prior_contract_rows":740,"exception_rows":28}),
 ("etf","autonomy-etf-history-verify-001","etf_history_audit.json","DATA-74","product",("quality",),{"expected_sessions":723,"covered_sessions":723,"missing_sessions":0,"distinct_funds":13}),
 ("explore21_network","autonomy-explore21-network-verify-001","explore21_network_audit.json","DATA-76","audit",("metrics",),{"valid_series":6,"method_links_verified":6}),
 ("okx_hourly","autonomy-okx-consolidate-001","okx_2026_index.json","DATA-77","audit",("metrics",),{"verified_file_days":332,"verified_hours":7968,"total_trades":177569186,"missing_hours":0}),
)
PRODUCTS=(
 ("binance_funding_api","autonomy-funding-nov-verify-001","binance_funding_api_octnov.json","DATA-66",None,177),
 ("okx_funding_api","autonomy-funding-nov-verify-001","okx_funding_api_octnov.json","DATA-66",None,None),
 ("cftc_bitcoin","autonomy-cftc-history-verify-001","bitcoin_cftc_history.json","DATA-70","cftc-tff-futures-only-v1",450),
 ("cftc_micro_bitcoin","autonomy-cftc-history-verify-001","micro_bitcoin_cftc_history.json","DATA-70","cftc-tff-futures-only-v1",290),
 ("hashrate","autonomy-explore21-network-verify-001","hashrate.json","DATA-76","explore21-network-source-v1",6528),
 ("mining_difficulty","autonomy-explore21-network-verify-001","mining-difficulty.json","DATA-76","explore21-network-source-v1",486),
 ("block_interval","autonomy-explore21-network-verify-001","block-interval.json","DATA-76","explore21-network-source-v1",485),
 ("block_size","autonomy-explore21-network-verify-001","block-size.json","DATA-76","explore21-network-source-v1",6534),
 ("transactions","autonomy-explore21-network-verify-001","transactions-per-day.json","DATA-76","explore21-network-source-v1",6534),
 ("mvrv_z_score","autonomy-explore21-network-verify-001","mvrv-z-score.json","DATA-76","explore21-network-source-v1",5553),
 ("okx_hourly_rows","autonomy-okx-consolidate-001","okx_2026_hourly.json","DATA-77","okx-spot-hourly-consolidated-v1",7968),
)
LIMITS={
 "baseline_inventory":"Reported coverage and linked hashes, not independent row recomputation; raw-only roots not audited.",
 "binance_oi_2024_oct2026":"344 invalid slots, 130 absent; units and naive timestamp interpretation unresolved.",
 "binance_oi_nov2026":"Naive labels and changing taker-ratio timing; no timestamp correction.",
 "binance_hourly_nov2026":"Price and premium separate, no exact futures basis or PIT claim.",
 "funding_nov2026":"October overlap, UTC versus UTC+8; OKX realized/source semantics unresolved.",
 "mvrv_vintages":"No Bitcoin anchor verification; observed revision sample only.",
 "cftc_release_exceptions":"Partial release evidence; inferred and scheduled dates not actual publication.",
 "etf":"36 vendor gaps; active-fund completeness and first-release dates unverified.",
 "explore21_network":"Current method versions; no historical vintage proof; epoch and daily distinct.",
 "okx_hourly":"Volume reconciliation only; no independent sign or cross-file ID proof.",
}
def open_doc(job,name):
    body=read(PRIOR/job/name,CAP)
    doc=json.loads(body,object_pairs_hook=unique_object)
    if not isinstance(doc,dict) or doc.get("research_eligible") is not False:
        raise ValueError("unapproved or invalid product")
    return doc,sha(body),len(body)

def check_fields(obj,expected):
    for k,v in expected.items():
        if type(obj.get(k)) is not type(v) or obj[k]!=v:
            raise ValueError("checkpoint mismatch")

def self_test():
    check_fields({"rows":4},{"rows":4})
    for bad in ({"rows":5},{"rows":True},{}):
        try:check_fields(bad,{"rows":4})
        except ValueError:pass
        else:raise AssertionError("invalid checkpoint accepted")

def run():
    self_test()
    entries=[]
    failures=[]
    okx_digest=None
    for key,job,name,point,kind,path,expected in SPECS:
        try:
            obj,h,n=open_doc(job,name)
            q=obj
            for k in path:q=q[k]
            if key=="baseline_inventory":
                check_fields({"groups":len(obj["groups"])},expected)
                coverage=dict(groups=len(obj["groups"]),reports=sum(v["reports"] for v in obj["summary"].values()),
                              spot_periods=obj["spot_periods"],funding_months=obj["funding_months"],
                              summary=obj["summary"],raw_root_present=obj["raw_root_present"])
            else:
                check_fields(q,expected)
                coverage={k:v for k,v in q.items() if type(v) in (bool,int,float)}
            if key=="okx_hourly":okx_digest=obj["product_sha256"]
            entries.append(dict(id=key,job=job,file=name,checkpoint=point,kind=kind,sha256=h,bytes=n,
                                coverage=coverage,limitation=LIMITS[key],research_eligible=False,availability_time_verified=False))
        except (OSError,ValueError,TypeError,KeyError,ArithmeticError) as exc:
            failures.append(dict(id=key,job=job,file=name,error_type=type(exc).__name__))
    for key,job,name,point,schema,expected in PRODUCTS:
        try:
            obj,h,n=open_doc(job,name)
            if schema and obj.get("schema")!=schema:raise ValueError("schema")
            rows=obj["rows"]
            if not isinstance(rows,list) or not rows or expected is not None and len(rows)!=expected:
                raise ValueError("row count")
            if key=="okx_hourly_rows" and h!=okx_digest:raise ValueError("index digest")
            if key!="okx_hourly_rows" and obj.get("availability_time_verified") is not False:
                raise ValueError("availability flag")
            entries.append(dict(id=key,job=job,file=name,checkpoint=point,kind="product",sha256=h,bytes=n,
                                rows=len(rows),schema=obj.get("schema"),research_eligible=False,availability_time_verified=False))
        except (OSError,ValueError,TypeError,KeyError,ArithmeticError) as exc:
            failures.append(dict(id=key,job=job,file=name,error_type=type(exc).__name__))
    metrics=dict(self_test_pass=True,expected_entries=len(SPECS)+len(PRODUCTS),indexed_entries=len(entries),
                 missing_or_invalid_entries=len(failures),indexed_products=sum(e["kind"]=="product" for e in entries),
                 indexed_audits=sum(e["kind"]=="audit" for e in entries),indexed_baseline_inventories=sum(e["kind"]=="inventory" for e in entries),
                 indexed_bytes=sum(e["bytes"] for e in entries),okx_index_product_hash_matched=any(e["id"]=="okx_hourly_rows" for e in entries),
                 research_eligible_entries=0)
    with (WORK/"unified_source_catalog.json").open("x",encoding="utf-8") as out:
        json.dump(dict(schema="btc-lab-source-catalog-v1",cutoff="2026-11-28",entries=entries,failures=failures,metrics=metrics,
                       research_eligible=False,limitations=["Fixed authorized prior outputs only; not full host disk inventory.",
                       "SHA256 records current local bytes, not independently anchored historical hashes.",
                       "Checkpoint counts checked; no reparse of market values or research admission.",
                       "Paths relative to /prior; legacy roots and inaccessible sources not assumed missing."]),
                  out,indent=2,allow_nan=False)
    return metrics

if __name__=="__main__":
    print("BTC_LAB_REPORT "+json.dumps(dict(version="lab-work-v1",status="ok",metrics=run(),research_eligible=False),allow_nan=False),flush=True)
