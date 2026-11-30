"""One-pass read-only coverage/provenance inventory across installed market roots.

No protected outcomes, raw data export, acquisition or source modification.
Collector-reported counts are not independently recomputed row coverage.
"""
import json
from pathlib import Path
from datetime import date
from collections import defaultdict
from audit_local_acquisition import scan
from binance_minute import periods, FIRST

MARKET=Path("/market")
CUTOFF=date(2026,11,29)
SPLIT=date(2024,1,1)

def report_flags(obj):
    flags=[]
    if isinstance(obj,dict):
        for k,v in obj.items():
            if k in ("snapshot_verified","source_verified","product_verified","candle_source_verified"):
                flags.append(v is True)
            elif isinstance(v,(dict,list)):
                flags.extend(report_flags(v))
    elif isinstance(obj,list):
        for v in obj:
            flags.extend(report_flags(v))
    return flags

def summarize_group(group):
    rows=group["reports"]
    flags=report_flags(rows)
    valid=[r for r in rows if r.get("status")!="invalid_or_unreadable"]
    out=dict(reports=len(rows),invalid_reports=len(rows)-len(valid),
             hash_checks=len(flags),failed_hash_checks=sum(not v for v in flags))
    # Report each vintage separately in local inventory; scalar extrema are not
    # combined coverage and must not be interpreted as one chosen vintage.
    cov=defaultdict(list)
    for r in valid:
        if r.get("snapshot_verified") is True:
            for k,v in r.get("coverage",{}).items():
                cov[k].append((v["expected"],v["valid"]))
    out["snapshot_metrics"]=len(cov)
    if cov:
        out["min_best_report_coverage_bp"]=min(max(10000*v//e if e else 0 for e,v in obs) for obs in cov.values())
        out["metrics_with_complete_report"]=sum(any(e==v and e>0 for e,v in obs) for obs in cov.values())
    return out

def spot_summary(groups,start,end):
    expected={(kind,label):(b-a).days*24 for kind,label,a,b in periods(start,end)}
    candidates=defaultdict(set)
    unexpected=set()
    for g in groups:
        for report in g["reports"]:
            for e in report.get("entries",[]):
                if not (e.get("source_verified") is True and e.get("product_verified") is True):
                    continue
                k=(e["kind"],e["period"])
                if k not in expected or e["expected"]!=expected[k]:
                    unexpected.add(k)
                    continue
                candidates[k].add(e["valid"])
    missing=[k for k in expected if not candidates[k]]
    conflicts=[k for k in expected if len(candidates[k])>1]
    good={k:next(iter(v)) for k,v in candidates.items() if len(v)==1}
    return dict(expected_hours=sum(expected.values()),reported_verified_hours=sum(good.values()),
                expected_periods=len(expected),verified_periods=len(good),
                missing_periods=len(missing),conflicting_periods=len(conflicts),
                unexpected_periods=len(unexpected),
                partial_periods=sum(v!=expected[k] for k,v in good.items()),
                # Complete grid periods only; do not silently infer coverage from
                # overlapping alternative archive granularities.
                missing_labels=[list(k) for k in missing],
                conflict_labels=[list(k) for k in conflicts],
                partial_labels=[list(k) for k,v in good.items() if v!=expected[k]])

def funding_summary(group,kind):
    records=defaultdict(set)
    for r in group["reports"]:
        for e in (r.get("entries",[]) if kind=="binance" else [r]):
            if e.get("source_verified") is not True:
                continue
            if kind=="binance":
                if e.get("product_verified") is not True:
                    continue
                counts=(e["records"],e["eight_hour_grid_expected"],e["eight_hour_grid_covered"],e["off_grid_or_other_interval"])
            else:
                if e.get("source_rates_validated") is not True:
                    continue
                counts=(e["rows"],)
            records[e["month"]].add(counts)
    expected_start=date(2024,1,1) if kind=="binance" else date(2022,3,1)
    d=expected_start
    months=[]
    while d<date(2026,11,1):
        months.append(d.isoformat()[:7])
        d=date(d.year+(d.month==12),d.month%12+1,1)
    missing=[m for m in months if not records[m]]
    conflicts=[m for m in months if len(records[m])>1]
    good={m:next(iter(records[m])) for m in months if len(records[m])==1}
    out=dict(expected_months=len(months),verified_months=len(good),
             missing_months=len(missing),conflicting_months=len(conflicts),
             records=sum(x[0] for x in good.values()),
             missing_labels=missing,conflict_labels=conflicts)
    if kind=="binance":
        out.update(grid_expected=sum(x[1] for x in good.values()),
                   grid_covered=sum(x[2] for x in good.values()),
                   off_grid=sum(x[3] for x in good.values()))
    return out

def run(root=MARKET,work=Path("/work")):
    inv=scan(root)
    groups=inv["groups"]
    summary={k:summarize_group(v) for k,v in groups.items()}
    spot={
        "spot_pre":spot_summary([groups["binance_spot/pre2024"]],FIRST,SPLIT),
        "spot_recent":spot_summary([groups["binance_spot/post2023"]],SPLIT,CUTOFF)}
    okx={"reports":groups["okx_funding/pre2024"]["reports"]+groups["okx_funding"]["reports"]}
    funding={"funding_binance":funding_summary(groups["binance_funding"],"binance"),
             "funding_okx":funding_summary(okx,"okx")}
    # Existing scan covers reports only. Raw-only roots are explicitly outside its
    # verification; missing reports are not classified as missing source data.
    raw_roots=("binance_1m","binance_minute_hourly_v1",
               "acquisition_post2023/binance_minute_hourly_v1",
               "acquisition_sources/coinmetrics_btc_v1","autonomous_sources")
    presence={k:(root/k).is_dir() for k in raw_roots}
    inv.update(summary=summary,spot_periods=spot,funding_months=funding,raw_root_present=presence)
    with (work/"source_coverage_inventory.json").open("x",encoding="utf-8") as f:
        json.dump(inv,f,indent=2,allow_nan=False)
    metrics={}
    for group,fields in {**summary,**spot,**funding}.items():
        prefix=group.replace("/","_").replace("-","_")
        for k,v in fields.items():
            if type(v) is int:
                metrics[prefix+"."+k]=v
    for k,v in presence.items():
        metrics["root."+k.replace("/","_")]=v
    metrics.update(groups=len(groups),reports=sum(v["reports"] for v in summary.values()),
                   invalid_reports=sum(v["invalid_reports"] for v in summary.values()),
                   failed_hash_checks=sum(v["failed_hash_checks"] for v in summary.values()),
                   research_eligible_metadata=False)
    if len(metrics)>512:
        raise ValueError("metadata cap")
    return dict(version="lab-work-v1",status="ok",metrics=metrics,research_eligible=False)
