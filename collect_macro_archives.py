"""Owner-local acquisition and retention inventory for verified macro sources.

Default is an offline receipt inventory. --download explicitly runs only the
fixed existing collectors, sequentially. No runner changes, no research.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"
GROUPS={
    "rates":("treasury_direct_v1","nyfed_effr_v1"),
    "board":("board_h41_v1","board_policy_dollar_v1"),
    "recent":("acquisition_post2023",),
    "bea":("bea_bulk_v1","acquisition_post2023/bea_content_bulk","acquisition_post2023/bea_revisions"),
    "rtdsm":("rtdsm_employ_v1","rtdsm_growth_v1","rtdsm_ruc_v1"),
}
# Recent contains other partitions; inspect only known recent macro subtrees.
RECENT_DIRS=("treasury","effr","h41","h10","policy")
MAX_RECEIPTS=10000
MAX_RAW=16*1024*1024
MAX_RECEIPT=64*1024

def commands(groups):
    for group in groups:
        if group=="rates":
            yield group,["collect_treasury.py"]
            yield group,["collect_nyfed_effr.py"]
        elif group=="board":
            for y in range(2013,2024):
                yield group,["collect_h41_calendar.py","--years",str(y)]
                yield group,["collect_h10_calendar.py","--year",str(y),"--policy"]
        elif group=="recent":
            for script in ("collect_recent_macro.py","collect_recent_board.py","collect_recent_policy.py"):
                yield group,[script]
        elif group=="bea":
            yield group,["collect_bea_bulk.py"]
        elif group=="rtdsm":
            for script in ("collect_rtdsm_employ.py","collect_rtdsm_growth.py","collect_rtdsm_ruc.py"):
                yield group,[script]
        else:
            raise ValueError("Unknown group")

def inventory_folders(group):
    if group=="recent":
        return tuple("acquisition_post2023/"+p for p in RECENT_DIRS)
    return GROUPS[group]

def inside(path,root):
    return path.resolve().is_relative_to(root.resolve())

def inspect_receipt(receipt,root):
    if not inside(receipt,root) or receipt.is_symlink():
        raise ValueError("Receipt outside archive")
    if receipt.stat().st_size>MAX_RECEIPT:
        raise ValueError("Receipt too large")
    meta=json.loads(receipt.read_bytes())
    digest=meta.get("sha256","")
    size=meta.get("bytes")
    if not isinstance(digest,str) or not re.fullmatch("[0-9a-f]{64}",digest):
        return "unsupported_receipt"
    if type(size) is not int or not 0<size<=MAX_RAW:
        return "unsupported_receipt"
    candidates=[receipt.parent/(digest+ext) for ext in (".html",".xml",".json",".xlsx",".xls")]
    candidates.extend(receipt.parent/("source"+ext) for ext in (".html",".xml",".xlsx",".xls"))
    matches=[p for p in candidates if p.is_file()]
    if not matches:
        return "raw_not_found"
    for p in matches:
        if p.is_symlink() or not inside(p,root):
            raise ValueError("Raw file outside archive")
        if p.stat().st_size==size and hashlib.sha256(p.read_bytes()).hexdigest()==digest:
            return "verified_raw"
    return "digest_or_size_mismatch"

def inventory(root,groups):
    result={}
    for group in groups:
        entry={"receipts":0,"verified_raw":0,"raw_not_found":0,
               "digest_or_size_mismatch":0,"unsupported_receipt":0,"errors":0}
        seen=set()
        for sub in inventory_folders(group):
            folder=root/sub
            if not inside(folder,root) or folder.is_symlink():
                entry["errors"]+=1
                continue
            for receipt in folder.rglob("source.json"):
                if receipt in seen:
                    continue
                seen.add(receipt)
                if len(seen)>MAX_RECEIPTS:
                    raise ValueError("Receipt scan limit")
                entry["receipts"]+=1
                try:
                    entry[inspect_receipt(receipt,root)]+=1
                except (OSError,ValueError,TypeError,AttributeError):
                    entry["errors"]+=1
        entry["status"]="not_seen" if not seen else "receipt_inventory_only"
        result[group]=entry
    return result

def run(groups,download=False,*,runner=subprocess.run,root=DATA):
    if not groups or len(set(groups))!=len(groups) or any(g not in GROUPS for g in groups):
        raise ValueError("Invalid groups")
    report={"schema":"macro-archive-local-inventory-v1","research_eligible":False,
            "mode":"download_then_inventory" if download else "inventory_only",
            "started_utc":datetime.now(timezone.utc).isoformat(),"commands":[],
            "limitations":["Receipt count and matching raw hashes only; not series/calendar completeness.",
                "Some legacy collectors have no compatible receipt; absence is not proof of absence of data.",
                "RTDSM actual release dates unverified. RUC quarterly snapshots, not first releases. No FRED/BLS/FRASER access.",
                "Current-source vintage is not point-in-time release proof. Source-specific reports remain authoritative."]}
    if download:
        if root!=DATA:
            raise ValueError("Downloads use existing fixed local archive paths")
        for group,args in commands(groups):
            try:
                proc=runner([sys.executable,str(ROOT/args[0]),*args[1:]],cwd=ROOT,timeout=1800,check=False)
                entry={"group":group,"args":args,"exit_code":proc.returncode}
            except (OSError,subprocess.TimeoutExpired) as exc:
                entry={"group":group,"args":args,"exit_code":None,"error":type(exc).__name__}
            report["commands"].append(entry)
    report["inventory"]=inventory(root,groups)
    report["finished_utc"]=datetime.now(timezone.utc).isoformat()
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--download",action="store_true",help="Explicitly acquire selected archives")
    p.add_argument("--groups",nargs="+",choices=list(GROUPS),default=list(GROUPS))
    args=p.parse_args()
    report=run(args.groups,args.download)
    folder=DATA/"macro_archive_inventory"
    folder.mkdir(parents=True,exist_ok=True)
    out=folder/("report-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".json")
    with out.open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2,ensure_ascii=False)
        f.write("\n")
    print(json.dumps(report,indent=2),flush=True)
    print("Report:",out)
    return int(any(x["exit_code"]!=0 for x in report["commands"]) or
        any(x["errors"] or x["digest_or_size_mismatch"] or x["raw_not_found"] for x in report["inventory"].values()))

if __name__=="__main__":
    raise SystemExit(main())
