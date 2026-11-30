"""Offline November archive verification and bounded source-label diagnostics."""
import csv
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal
import hashlib
import io
import json
import math
from pathlib import Path
import re
import stat
import zipfile

from audit_oi_raw import read, read_cached_archive, inspect_day, BASE, CAP, HEX
from binance_minute import ms, expected_hash
from audit_oi_units import ERRORS
from autonomy_oi_audit import GRID

APP = Path(__file__).resolve().parent
CACHE = Path("/market/autonomous_sources")
OLD = Path("/market/acquisition_post2023/binance_derivatives_v1/metrics")
STEP = 300000
ANCHORS = tuple(date.fromisoformat(s) for s in (
    "2024-01-01","2024-01-02","2026-03-31","2026-04-01",
    "2026-06-24","2026-06-25","2026-11-15","2026-11-16"))

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def resource(cache, item, pinned):
    key = sha((item["url"]+"\n"+item["revision"]).encode("ascii"))
    if pinned["cache_key"] != key or not HEX.fullmatch(pinned["sha256"]):
        raise ValueError("pinned resource identity")
    folder = cache / key
    info = json.loads(read(folder / "source.json",8192))
    if (info["url"] != item["url"] or info["revision"] != item["revision"] or
        info["sha256"] != pinned["sha256"] or info["bytes"] != pinned["bytes"]):
        raise ValueError("receipt mismatch")
    raw = read(folder / (pinned["sha256"]+".blob"),item["max_bytes"])
    if len(raw) != pinned["bytes"] or sha(raw) != pinned["sha256"]:
        raise ValueError("resource checksum mismatch")
    return raw

def rows(raw,name):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members = z.infolist()
        if len(members) != 1:
            raise ValueError("archive members")
        m = members[0]
        if (m.filename != name[:-4]+".csv" or m.is_dir() or m.file_size > CAP
            or stat.S_IFMT(m.external_attr >> 16) not in (0,stat.S_IFREG)
            or m.flag_bits & 1 or m.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)):
            raise ValueError("archive member")
        with z.open(m) as f:
            body=f.read(CAP+1)
    if len(body)>CAP:
        raise ValueError("archive size")
    result=list(csv.reader(io.StringIO(body.decode("utf-8-sig"),newline="")))
    if len(result)>2001 or any(len(x)>512 for row in result for x in row):
        raise ValueError("row cap")
    return result

def ratio(total,buy):
    q,b=float(total),float(buy)
    if not math.isfinite(q) or not math.isfinite(b) or not 0<b<q:
        return None
    v=b/(q-b)
    return v if math.isfinite(v) and v>0 else None

def candles(raw,day):
    name="BTCUSDT-5m-"+day.isoformat()+".zip"
    rr=rows(raw,name)
    if rr and rr[0] and rr[0][0] in ("open_time","openTime"):
        rr=rr[1:]
    out={}
    last=-1
    for row in rr:
        if len(row)!=12:
            raise ValueError("candle columns")
        t,close=int(row[0]),int(row[6])
        if not ms(day)<=t<ms(day)+86400000 or t%STEP or close!=t+STEP-1 or t<=last:
            raise ValueError("candle time")
        last=t
        out[t]=(ratio(row[5],row[9]),ratio(row[7],row[10]))
    return out

def metric_ratios(raw,day):
    name="BTCUSDT-metrics-"+day.isoformat()+".zip"
    rr=rows(raw,name)
    if not rr or len(rr[0])!=len(set(rr[0])):
        raise ValueError("metrics header")
    header=rr[0]
    fields=[header.index(k) for k in ("create_time","symbol","sum_taker_long_short_vol_ratio")]
    seen,conflicts={},set()
    for row in rr[1:]:
        if len(row)!=len(header):
            raise ValueError("metrics row")
        stamp,symbol,v=(row[i] for i in fields)
        if symbol!="BTCUSDT" or not re.fullmatch(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?",stamp):
            continue
        t=datetime.fromisoformat(stamp.replace("Z","+00:00"))
        t=t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)
        if t.date()!=day or t.second or t.microsecond or t.minute%5:
            continue
        k=int(t.timestamp())*1000
        try:
            x=float(v)
            if not math.isfinite(x) or x<=0:
                x=None
        except ValueError:
            x=None
        if k in seen and seen[k]!=x:
            conflicts.add(k)
        seen[k]=x
    return {k:v for k,v in seen.items() if v is not None and k not in conflicts}

def compare(metrics, bars, column):
    # Same rows across all shifts; only source diagnostic, no inferred timestamp correction.
    shifts=(-1,0,1)
    common=[(t,v) for t,v in metrics.items() if all(
        t+s*STEP in bars and bars[t+s*STEP][column] is not None for s in shifts)]
    out={"common":len(common)}
    for s in shifts:
        errors=[abs(math.log(v)-math.log(bars[t+s*STEP][column])) for t,v in common]
        key={-1:"minus",0:"zero",1:"plus"}[s]
        out[key+"_within_01pct"]=sum(e<=math.log1p(.001) for e in errors)
        out[key+"_within_1pct"]=sum(e<=math.log1p(.01) for e in errors)
    return out

def run(cache=CACHE, old=OLD, work=Path("/work")):
    plan=json.loads(read(APP/"autonomy_oi_november_plan.json",262144))
    pin=json.loads(read(APP/"autonomy_oi_november_receipts.json",262144))
    pinned={x["id"]:x for x in pin["items"]}
    entries={x["id"]:x for x in plan["items"]}
    if len(entries)!=72 or len(pinned)!=72 or set(entries)!=set(pinned):
        raise ValueError("source plan identity")
    bodies={i:resource(cache,x,pinned[i]) for i,x in entries.items()}
    pairs={}
    for i in entries:
        if not i.endswith("-zip"):
            continue
        name=entries[i]["url"].rsplit("/",1)[1]
        chk=i[:-4]+"-checksum"
        if entries[chk]["url"]!=entries[i]["url"]+".CHECKSUM" or expected_hash(bodies[chk],name)!=sha(bodies[i]):
            raise ValueError("publisher checksum mismatch")
        pairs[i[:-4]]=(bodies[i],bodies[chk],name,entries[i]["url"])
    if len(pairs)!=36:
        raise ValueError("pair count")
    # New job-owned receipt layout; never edit original source cache.
    root=work/"november_metrics"
    root.mkdir()
    daily=[]
    for n in range(1,29):
        day=date(2026,11,n)
        raw,chk,name,url=pairs["oi-"+day.isoformat()]
        h=sha(raw)
        folder=root/day.isoformat()
        folder.mkdir()
        (folder/(h+".zip")).write_bytes(raw)
        (folder/(h+".CHECKSUM")).write_bytes(chk)
        (folder/"source.json").write_text(json.dumps({"url":url,"sha256":h,"bytes":len(raw)}),encoding="utf-8")
        daily.append(inspect_day(root,day))
    totals={k:sum(row[k] for row in daily) for k in GRID}
    totals.update(pairs_verified=len(pairs),resources_verified=len(bodies),nov_days=len(daily),
                  expected_slots=28*288,complete_days=sum(row["valid_slots"]==288 for row in daily))
    bars={}
    for day in ANCHORS:
        bars.update(candles(pairs["timing-"+day.isoformat()][0],day))
    timing={}
    for day in ANCHORS:
        label=day.isoformat()
        try:
            name="BTCUSDT-metrics-"+label+".zip"
            raw=(pairs["oi-"+label][0] if day.month==11 and day.year==2026
                 else read_cached_archive(old/label,BASE+name,name)[0])
            values=metric_ratios(raw,day)
            timing[label]={"ratio_rows":len(values),"base":compare(values,bars,0),
                           "quote":compare(values,bars,1)}
        except ERRORS as exc:
            timing[label]={"error_type":type(exc).__name__}
    metrics=dict(totals)
    for label,result in timing.items():
        key="d"+label.replace("-","")
        metrics[key+".available"]="error_type" not in result
        if "error_type" not in result:
            metrics[key+".ratio_rows"]=result["ratio_rows"]
            for kind in ("base","quote"):
                for k,v in result[kind].items():
                    metrics[key+"."+kind+"."+k]=v
    metrics.update(pit_verified=False,units_verified=False,timestamps_verified=False)
    with (work/"november_source_audit.json").open("x",encoding="utf-8") as f:
        json.dump({"totals":totals,"daily":daily,"timing":timing,"research_eligible":False,
                   "note":"Naive timestamps treated as UTC; shift is candle open minus metric label. Similarity is not publication-time proof."},f,indent=2,allow_nan=False)
    return {"version":"lab-work-v1","status":"ok","metrics":metrics,"research_eligible":False}
