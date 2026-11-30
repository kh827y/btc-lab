"""Fixed Windows relay for cloud and offline Docker checks. No remote code on host."""
import base64
import csv
import hashlib
import http.client as http_client
import ipaddress
import socket
import ssl
from urllib.parse import urlsplit, parse_qsl
import io
import shutil
import zipfile
import ctypes
import getpass
import json
import os
import re
import secrets
import stat
import sys
import time
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPRedirectHandler

# -I excludes the script directory. Only the explicitly installed peer module is used.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_relay import Relay, configure_bot
import local_docker

ROOT = Path(r"D:\Проекты\btc-lab")
CONTROL = ROOT / "data" / "local_runner"
OFFICIAL = "kh827y/btc-lab"
TASKS = {"market_state", "archive_check", "unit_tests", "ci_wait", "oi_archive", "oi_archive_batch", "oi_grid_audit", "lab_work", "public_acquire"}
CI_WORKFLOW = "lab_tests.yml"
CLOUD_TASKS = {"market_state", "ci_wait"}
OI_BASE = "https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/"
OI_LIMIT = 2 * 1024 * 1024
# Owner-approved remaining history only, not a generic date-range downloader.
OI_BATCH_START = date(2025, 7, 1)
OI_BATCH_END = date(2026, 4, 1)
OI_BATCH_BYTES = 64 * 1024 * 1024
OI_BATCH_SECONDS = 3600
OI_TERMS = "https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md"
WORKFLOW = "market_state_check.yml"
MAX_OUTPUT = 16 * 1024 * 1024
MAX_REPORT = 256 * 1024
POLL_SECONDS = 15
CLOUD_POLL_SECONDS = 75
START_BAT = b'@echo off\r\ncd /d "%~dp0..\\.."\r\n.venv\\Scripts\\python.exe -I -S -B "%~dp0controller.py" listen\r\nif errorlevel 1 pause\r\n'
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
SHA = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
REPO = re.compile(r"kh827y/btc-lab-bridge", re.I)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = build_opener(NoRedirect())


def utc():
    return datetime.now(timezone.utc).isoformat()


def safe_path(path):
    """Reject symlinks, Windows junctions and all paths outside the fixed root."""
    path = Path(path)
    if path != ROOT and ROOT not in path.parents:
        raise ValueError("Path outside BTC-Lab")
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Invalid local path")
    for p in [*reversed(path.parents), path]:
        try:
            s = p.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
            raise ValueError("Symlink or junction is not allowed")
    return path


def new_bytes(path, raw):
    path = safe_path(path)
    safe_path(path.parent).mkdir(parents=True, exist_ok=True)
    with safe_path(path).open("xb") as f:
        f.write(raw)


def read_bytes(path, limit=MAX_OUTPUT):
    with safe_path(path).open("rb") as f:
        raw = f.read(limit+1)
    if len(raw)>limit:
        raise ValueError("Local file exceeds size limit")
    return raw


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode("utf-8")


def dpapi(raw, decrypt=False):
    """Windows current-user DPAPI, no plaintext token file."""
    class Blob(ctypes.Structure):
        _fields_ = [("cbData", ctypes.c_ulong), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]
    buf = (ctypes.c_ubyte * len(raw)).from_buffer_copy(raw)
    source = Blob(len(raw), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    dest = Blob()
    fn = ctypes.windll.crypt32.CryptUnprotectData if decrypt else ctypes.windll.crypt32.CryptProtectData
    if not fn(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(dest)):
        raise OSError("Windows DPAPI failed")
    free = ctypes.windll.kernel32.LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p
    try:
        return ctypes.string_at(dest.pbData,dest.cbData)
    finally:
        free(ctypes.cast(dest.pbData,ctypes.c_void_p))


def http(url, token=None, method="GET", body=None, limit=2*1024*1024):
    headers={"User-Agent":"BTC-Lab local runner","Accept":"application/vnd.github+json"}
    if token:
        if not url.startswith("https://api.github.com/repos/"):
            raise ValueError("Credential destination rejected")
        headers["Authorization"]="Bearer "+token
        headers["X-GitHub-Api-Version"]="2022-11-28"
    if body is not None:
        headers["Content-Type"]="application/json"
    req=Request(url, data=body, headers=headers, method=method)
    with OPENER.open(req,timeout=30) as r:
        raw=r.read(limit+1)
    if len(raw)>limit:
        raise ValueError("HTTP response exceeds limit")
    return raw


PUBLIC_API="https://api.github.com/repos/"+OFFICIAL
PUBLIC_TOKEN_FILE="public_read.dpapi"

def public_fetch(url, token=None, *, limit=2*1024*1024):
    """GET only existing fixed public-source endpoints; never forward a PAT to raw/codeload."""
    if re.fullmatch(re.escape(PUBLIC_API+"/actions/runs/")+r"[1-9][0-9]{0,18}",url):
        return http(url,token,limit=limit)
    if url==PUBLIC_API+"/commits/main" or re.fullmatch(
        re.escape(PUBLIC_API+"/actions/workflows/"+WORKFLOW+"/runs?event=push&branch=main&head_sha=")
        +r"[0-9a-f]{40}&per_page=20",url):
        return http(url,token,limit=limit)
    if re.fullmatch(r"https://codeload\.github\.com/kh827y/btc-lab/zip/[0-9a-f]{40}",url) or re.fullmatch(
        r"https://raw\.githubusercontent\.com/kh827y/btc-lab/[0-9a-f]{40}/(?:docker_archive_task|binance_minute|docker_oi_audit_task|audit_oi_raw)\.py",url) or re.fullmatch(
        r"https://raw\.githubusercontent\.com/kh827y/btc-lab/[0-9a-f]{40}/autonomy_plan\.json",url):
        return http(url,limit=limit)
    raise ValueError("Public source destination rejected")

def validate_public_token(token):
    if not re.fullmatch(r"github_pat_[A-Za-z0-9_]{20,250}",token):
        raise ValueError("Expected a separate fine-grained public read token")
    head=json.loads(public_fetch(PUBLIC_API+"/commits/main",token))
    commit=head.get("sha","")
    if not isinstance(commit,str) or not SHA.fullmatch(commit):
        raise ValueError("Unexpected authenticated main response")
    runs=json.loads(public_fetch(PUBLIC_API+"/actions/workflows/"+WORKFLOW+
        "/runs?event=push&branch=main&head_sha="+commit+"&per_page=20",token))
    if not isinstance(runs.get("workflow_runs"),list):
        raise ValueError("Unexpected authenticated workflow response")

def load_public_token():
    p=safe_path(CONTROL/PUBLIC_TOKEN_FILE)
    if not p.exists():
        return None
    token=dpapi(read_bytes(p,8192),True).decode("utf-8")
    if not re.fullmatch(r"github_pat_[A-Za-z0-9_]{20,250}",token):
        raise ValueError("Invalid stored public read token; refresh locally")
    return token

def private_repo(repo, token):
    if not REPO.fullmatch(repo) or repo.lower()==OFFICIAL:
        raise ValueError("Use a dedicated repository under kh827y, not BTC-Lab")
    info=json.loads(http("https://api.github.com/repos/"+repo,token))
    if info.get("private") is not True or info.get("full_name","").lower()!=repo.lower() or info.get("default_branch")!="main":
        raise ValueError("Mailbox must be PRIVATE and initialized with main")


def contents(repo, token, path):
    return "https://api.github.com/repos/"+repo+"/contents/"+path


def remote_read(repo, token, path):
    try:
        obj=json.loads(http(contents(repo,token,path)+"?ref=main",token))
    except HTTPError as exc:
        if exc.code==404:
            return None
        raise
    if obj.get("type")!="file" or obj.get("encoding")!="base64":
        raise ValueError("Mailbox entry is not a small regular file")
    raw=base64.b64decode(obj["content"].replace("\n",""),validate=True)
    if len(raw)>MAX_REPORT*2:
        raise ValueError("Mailbox file too large")
    return json.loads(raw)


def remote_create(repo, token, path, obj):
    private_repo(repo,token)
    existing=remote_read(repo,token,path)
    if existing is not None:
        if existing != obj:
            raise ValueError("Remote result already exists with different content")
        return
    body=encoded({"message":"Local runner result: "+path,
                  "content":base64.b64encode(encoded(obj)).decode("ascii"),"branch":"main"})
    http(contents(repo,token,path),token,"PUT",body)


def oi_month(value):
    if not isinstance(value,str) or not re.fullmatch(r"202[456]-(?:0[1-9]|1[0-2])",value):
        raise ValueError("Expected fixed 2024-2026 OI month")
    a=date.fromisoformat(value+"-01")
    b=date(a.year+1,1,1) if a.month==12 else date(a.year,a.month+1,1)
    if b>date(2026,4,1) or b>datetime.now(timezone.utc).date():
        raise ValueError("Only outstanding completed months January 2024-March 2026")
    return a,b


def oi_batch_span(value):
    a, _ = oi_month(value)
    if not OI_BATCH_START <= a < OI_BATCH_END:
        raise ValueError("Batch start must be July 2025-March 2026")
    return a, OI_BATCH_END


def validate_job(job):
    if not isinstance(job,dict):
        raise ValueError("Expected job object")
    task=job.get("task")
    fields={"id","commit","task"}
    if task=="ci_wait":
        fields.add("run_id")
    if task=="oi_archive":
        fields.add("month")
    if task=="oi_archive_batch":
        fields.add("start_month")
    if set(job)!=fields or not all(isinstance(job.get(k),str) for k in ("id","commit","task")):
        raise ValueError("Unexpected job fields or types")
    if (not ID.fullmatch(job["id"]) or re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])",job["id"])
            or not SHA.fullmatch(job["commit"]) or not isinstance(task,str) or task not in TASKS):
        raise ValueError("Job not on fixed allowlist")
    if task=="ci_wait" and (type(job["run_id"]) is not int or not 0<job["run_id"]<10**19):
        raise ValueError("Invalid exact CI run ID")
    if task=="oi_archive":
        oi_month(job["month"])
    if task=="oi_archive_batch":
        oi_batch_span(job["start_month"])
    return job


def ci_result(job,fetch=public_fetch):
    """Read only one exact official lab PR run; no checkout, dispatch or artifact download."""
    validate_job(job)
    if job["task"]!="ci_wait":
        raise ValueError("Expected CI wait job")
    run=json.loads(fetch(PUBLIC_API+"/actions/runs/"+str(job["run_id"])))
    if (run.get("id")!=job["run_id"] or run.get("head_sha")!=job["commit"]
            or run.get("repository",{}).get("full_name")!=OFFICIAL
            or (run.get("head_repository") or {}).get("full_name")!=OFFICIAL
            or run.get("event")!="pull_request"
            or run.get("path","").split("@")[0]!=".github/workflows/"+CI_WORKFLOW):
        raise ValueError("CI run identity mismatch")
    if run.get("status")!="completed":
        return None
    conclusion=run.get("conclusion")
    if not isinstance(conclusion,str) or not conclusion:
        raise ValueError("Missing CI conclusion")
    return {"version":"ci-wait-result-v1",**job,
            "status":"ok" if conclusion=="success" else "error",
            "conclusion":conclusion,"finished_utc":run.get("updated_at"),
            "run_url":"https://github.com/"+OFFICIAL+"/actions/runs/"+str(job["run_id"]),
            "note":"Inspect exact run logs via GitHub. No local code or artifacts executed."}


def oi_fetch(url,limit):
    """Fixed TLS archive endpoint, no credential, redirects, or arbitrary URL."""
    if not re.fullmatch(re.escape(OI_BASE)+r"BTCUSDT-metrics-202[456]-[0-9]{2}-[0-9]{2}\.zip(?:\.CHECKSUM)?",url):
        raise ValueError("Archive destination rejected")
    label=url[len(OI_BASE)+len("BTCUSDT-metrics-"):len(OI_BASE)+len("BTCUSDT-metrics-")+10]
    d=date.fromisoformat(label)
    oi_month(d.isoformat()[:7])
    if limit!=(4096 if url.endswith(".CHECKSUM") else OI_LIMIT):
        raise ValueError("Archive size limit mismatch")
    return http(url,limit=limit)


def oi_hash(raw,name):
    fields=raw.decode("ascii").strip().split()
    if len(fields)!=2 or not re.fullmatch(r"[a-fA-F0-9]{64}",fields[0]) or fields[1].lstrip("*")!=name:
        raise ValueError("Invalid source checksum")
    return fields[0].lower()


def oi_zip(raw,name):
    """Inspect a single bounded CSV in memory; never extract or execute members."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        if len(members)!=1:
            raise ValueError("Expected one CSV member")
        m=members[0]
        if (m.filename!=name[:-4]+".csv" or m.is_dir() or m.file_size>OI_LIMIT
                or stat.S_IFMT(m.external_attr>>16) not in (0,stat.S_IFREG)
                or m.flag_bits&1 or m.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)):
            raise ValueError("Unexpected archive member")
        with z.open(m) as f:
            data=f.read(OI_LIMIT+1)
        if len(data)>OI_LIMIT:
            raise ValueError("CSV size cap exceeded")
        rows=csv.reader(io.StringIO(data.decode("utf-8-sig"),newline=""))
        header=next(rows,[])
        if len(header)!=len(set(header)) or not {"create_time","sum_open_interest","sum_open_interest_value"}<=set(header):
            raise ValueError("Unexpected CSV header")
        count=0
        for row in rows:
            if len(row)!=len(header) or any(len(v)>512 for v in row):
                raise ValueError("Unexpected CSV row")
            count+=1
            if count>2000:
                raise ValueError("Too many daily CSV rows")
        if not count:
            raise ValueError("Empty daily archive")
        return count


def oi_archive_result(job,fetch=oi_fetch,public_reader=public_fetch,wait=time.sleep):
    """Bounded raw archive readiness, monthly or fixed-end batch. No automatic retry.

    Write only compatible immutable raw receipts in the existing acquisition
    directory; a separate reviewed parser must verify time grid and units.
    """
    validate_job(job)
    if job["task"] not in ("oi_archive","oi_archive_batch"):
        raise ValueError("Expected OI archive job")
    if json.loads(public_reader(PUBLIC_API+"/commits/main")).get("sha")!=job["commit"]:
        raise ValueError("Archive job must reference current official main")
    batch=job["task"]=="oi_archive_batch"
    a,b=oi_batch_span(job["start_month"]) if batch else oi_month(job["month"])
    expected=(b-a).days
    max_requests=2*expected if batch else 62
    max_bytes=OI_BATCH_BYTES if batch else 31*(OI_LIMIT+4096)
    max_seconds=OI_BATCH_SECONDS if batch else 900
    root=safe_path(ROOT/"data"/"acquisition_post2023"/"binance_derivatives_v1"/"metrics")
    out={"version":"oi-archive-result-v1",**job,"status":"ok","started_utc":utc(),
         "research_eligible":False,"requests":0,"charged_bytes":0,"days":[],
         "expected_days":(b-a).days,"note":"Raw checksum and CSV structure only; no time-grid, unit, PIT or research validation."}
    deadline=time.monotonic()+max_seconds
    def get(url,limit):
        if time.monotonic()>deadline:
            raise TimeoutError("Archive batch deadline")
        if shutil.disk_usage(ROOT).free<512*1024*1024:
            raise ValueError("Insufficient disk space")
        if out["requests"]:
            wait(1)
        if time.monotonic()>deadline:
            raise TimeoutError("Archive batch deadline")
        if out["requests"]>=max_requests or out["charged_bytes"]+limit>max_bytes:
            raise ValueError("Archive batch budget")
        out["requests"]+=1
        out["charged_bytes"]+=limit
        raw=fetch(url,limit)
        if not isinstance(raw,bytes) or len(raw)>limit:
            raise ValueError("Archive size cap")
        out["charged_bytes"]-=limit-len(raw)
        return raw
    d=a
    print("OI acquisition:",job["id"],"0/"+str(expected),flush=True)
    while d<b:
        label=d.isoformat()
        name="BTCUSDT-metrics-"+label+".zip"
        url=OI_BASE+name
        folder=safe_path(root/label)
        receipt=safe_path(folder/"source.json")
        try:
            if time.monotonic()>deadline:
                raise TimeoutError("Archive batch deadline")
            reused=receipt.is_file()
            if reused:
                meta=json.loads(read_bytes(receipt,8192))
                h=meta["sha256"]
                if not isinstance(h,str) or not SHA256.fullmatch(h) or meta["url"]!=url:
                    raise ValueError("Cached source identity mismatch")
                raw=read_bytes(folder/(h+".zip"),OI_LIMIT)
                checksum=read_bytes(folder/(h+".CHECKSUM"),4096)
            else:
                checksum=get(url+".CHECKSUM",4096)
                h=oi_hash(checksum,name)
                raw=get(url,OI_LIMIT)
                meta={"url":url,"sha256":h,"bytes":len(raw),"retrieved_utc":utc(),"terms":OI_TERMS}
            if oi_hash(checksum,name)!=h or hashlib.sha256(raw).hexdigest()!=h or meta["bytes"]!=len(raw):
                raise ValueError("Checksum or cached size mismatch")
            count=oi_zip(raw,name)
            if not reused:
                # Refuse different existing files after an interrupted write.
                for p,content in ((folder/(h+".zip"),raw),(folder/(h+".CHECKSUM"),checksum)):
                    if safe_path(p).exists():
                        if read_bytes(p,OI_LIMIT)!=content:
                            raise ValueError("Existing immutable archive differs")
                    else:
                        new_bytes(p,content)
                new_bytes(receipt,encoded(meta))
            out["days"].append({"date":label,"sha256":h,"bytes":len(raw),"csv_rows":count,
                                "reused":reused,"status":"raw_verified"})
        except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile,csv.Error,RuntimeError,NotImplementedError) as exc:
            row={"date":label,"status":"failed","error_type":type(exc).__name__}
            if isinstance(exc,HTTPError):
                row["http_status"]=exc.code
            out["days"].append(row)
            out["status"]="error"
            break
        d+=timedelta(days=1)
        if len(out["days"])%25==0 or d==b:
            print("OI acquisition:",job["id"],str(len(out["days"]))+"/"+str(expected),flush=True)
    out["finished_utc"]=utc()
    return out


def cloud_result(job, fetch=http):
    """Accept only completed push runs of the fixed workflow on official main."""
    url=("https://api.github.com/repos/"+OFFICIAL+"/actions/workflows/"+WORKFLOW+
         "/runs?event=push&branch=main&head_sha="+job["commit"]+"&per_page=20")
    doc=json.loads(fetch(url))
    runs=doc.get("workflow_runs")
    if not isinstance(runs,list):
        raise ValueError("Unexpected workflow response")
    matches=[x for x in runs if x.get("head_sha")==job["commit"]
             and x.get("head_branch")=="main" and x.get("event")=="push"
             and x.get("path","").split("@")[0]==".github/workflows/"+WORKFLOW]
    if not matches:
        return None
    run=max(matches,key=lambda x:x["id"])
    if run.get("status")!="completed":
        return None
    rid=run["id"]
    if type(rid) is not int or rid<=0:
        raise ValueError("Invalid run id")
    conclusion=run.get("conclusion")
    if not isinstance(conclusion,str):
        raise ValueError("Missing workflow conclusion")
    return {"version":"cloud-check-result-v1",**job,
            "status":"ok" if conclusion=="success" else "error",
            "conclusion":conclusion,"run_id":rid,
            "run_url":"https://github.com/"+OFFICIAL+"/actions/runs/"+str(rid),
            "finished_utc":run.get("updated_at"),
            "note":"Read workflow job logs and market-state artifact via GitHub. No local code executed."}


# Fixed data-only public acquisition, never downloaded code on the host.
ACQUIRE_FILES = 128
ACQUIRE_BYTES = 256 * 1024 * 1024
ACQUIRE_FILE_CAP = 64 * 1024 * 1024
ACQUIRE_SECONDS = 1800
BULK_FILES = 1400
BULK_BYTES = 16 * 1024**3
BULK_SECONDS = 4 * 3600
BULK_MIN_FREE = 8 * 1024**3
BULK_PLAN_LIMIT = 1024 * 1024

class PublicResourceCap(ValueError):
    """A documented response size exceeds the fixed per-resource cap."""

class AcquisitionStop(ValueError):
    """A safe, machine-readable campaign stopping reason."""

def public_url(url):
    if not isinstance(url,str) or not 1<=len(url)<=2048 or any(not 33<=ord(c)<=126 for c in url) or "\\" in url:
        raise ValueError("Invalid public URL")
    p=urlsplit(url)
    host=p.hostname or ""
    if (p.scheme!="https" or p.netloc.lower() not in (host,host+":443")
            or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,62}",host)
            or p.username is not None or p.password is not None or p.fragment
            or p.path.startswith("//")):
        raise ValueError("Only public HTTPS host names on port 443")
    for key,_ in parse_qsl(p.query,keep_blank_values=True,max_num_fields=64):
        if re.search(r"token|secret|password|signature|api[_-]?key|authorization|credential",key,re.I):
            raise ValueError("Credential parameter rejected")
    return p

def public_ipv4(host, resolver=socket.getaddrinfo):
    # Check every returned A address; never resolve again after validation.
    addresses=[]
    for family,kind,proto,canon,address in resolver(host,443,socket.AF_INET,socket.SOCK_STREAM):
        if family!=socket.AF_INET or len(address)!=2 or address[1]!=443:
            raise ValueError("Unexpected DNS address")
        ip=ipaddress.IPv4Address(address[0])
        if (not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback
                or ip.is_link_local or ip.is_unspecified):
            raise ValueError("Nonpublic destination rejected")
        addresses.append(str(ip))
    if not addresses:
        raise ValueError("No public IPv4 destination")
    return addresses[0]

def fetch_public_resource(url,limit):
    p=public_url(url)
    host=p.hostname
    ip=public_ipv4(host)
    context=ssl.create_default_context()
    class PinnedHTTPS(http_client.HTTPSConnection):
        def connect(self):
            sock=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
            try:
                sock.settimeout(30)
                sock.connect((ip,443))
                self.sock=context.wrap_socket(sock,server_hostname=host)
            except BaseException:
                sock.close()
                raise
    conn=PinnedHTTPS(host,443,timeout=30,context=context)
    deadline=time.monotonic()+120
    try:
        target=(p.path or "/")+("?"+p.query if p.query else "")
        conn.request("GET",target,headers={"Accept-Encoding":"identity","User-Agent":"BTC-Lab public data acquisition"})
        with conn.getresponse() as response:
            if response.status!=200:
                raise HTTPError(url,response.status,"Public source request stopped",None,None)
            if response.getheader("Content-Encoding","identity").lower()!="identity":
                raise ValueError("Unexpected HTTP content encoding")
            length=response.getheader("Content-Length")
            if length is not None and (not length.isdecimal() or int(length)>limit):
                raise PublicResourceCap("Public resource exceeds cap")
            body=bytearray()
            while True:
                if time.monotonic()>deadline:
                    raise TimeoutError("Public resource deadline")
                chunk=response.read1(min(65536,limit+1-len(body)))
                if not chunk:
                    break
                body.extend(chunk)
                if len(body)>limit:
                    raise PublicResourceCap("Public resource exceeds cap")
            if length is not None and len(body)!=int(length):
                raise ValueError("Public resource size mismatch")
            return bytes(body)
    finally:
        conn.close()

def acquisition_plan(raw):
    plan=json.loads(raw)
    if (not isinstance(plan,dict) or set(plan)!={"version","items"} or plan["version"] not in ("public-acquire-v1","public-acquire-v2")
            or not isinstance(plan["items"],list)
            or not 1<=len(plan["items"])<=(BULK_FILES if plan["version"]=="public-acquire-v2" else ACQUIRE_FILES)):
        raise ValueError("Invalid acquisition manifest")
    seen=set()
    ids=set()
    for item in plan["items"]:
        if (not isinstance(item,dict) or set(item)!={"id","url","revision","max_bytes","sha256"}
                or not isinstance(item["id"],str) or not ID.fullmatch(item["id"])
                or not isinstance(item["revision"],str) or not ID.fullmatch(item["revision"])
                or type(item["max_bytes"]) is not int or not 1<=item["max_bytes"]<=ACQUIRE_FILE_CAP
                or (item["sha256"] is not None and
                    (not isinstance(item["sha256"],str) or not SHA256.fullmatch(item["sha256"])))):
            raise ValueError("Invalid public resource entry")
        public_url(item["url"])
        identity=(item["url"],item["revision"])
        if identity in seen or item["id"] in ids:
            raise ValueError("Duplicate public resource")
        seen.add(identity);ids.add(item["id"])
    return plan

def public_acquire_result(job,public_reader=public_fetch,getter=fetch_public_resource,wait=time.sleep,stop=None):
    validate_job(job)
    if job["task"]!="public_acquire":
        raise ValueError("Unexpected acquisition task")
    if json.loads(public_reader(PUBLIC_API+"/commits/main")).get("sha")!=job["commit"]:
        raise ValueError("Acquisition must target exact official main")
    raw=public_reader("https://raw.githubusercontent.com/"+OFFICIAL+"/"+job["commit"]+"/autonomy_plan.json",limit=BULK_PLAN_LIMIT)
    plan=acquisition_plan(raw)
    bulk=plan["version"]=="public-acquire-v2"
    if not bulk and len(raw)>256*1024:
        raise ValueError("Legacy manifest exceeds size limit")
    files,byte_budget,seconds,min_free=(BULK_FILES,BULK_BYTES,BULK_SECONDS,BULK_MIN_FREE) if bulk else (ACQUIRE_FILES,ACQUIRE_BYTES,ACQUIRE_SECONDS,512*1024*1024)
    result={"version":"public-acquire-result-v2" if bulk else "public-acquire-result-v1",**job,"status":"ok","started_utc":utc(),
            "manifest_sha256":hashlib.sha256(raw).hexdigest(),"requests":0,"charged_bytes":0,
            "items":[],"research_eligible":False}
    root=safe_path(ROOT/"data"/"autonomous_sources")
    root.mkdir(parents=True,exist_ok=True)
    deadline=time.monotonic()+seconds
    for item in plan["items"]:
        key=hashlib.sha256((item["url"]+"\n"+item["revision"]).encode("ascii")).hexdigest()
        folder=safe_path(root/key)
        receipt=folder/"source.json"
        cap=item["max_bytes"]
        row={"id":item["id"],"cache_key":key}
        try:
            if stop is not None and stop.is_set():
                raise AcquisitionStop("owner_stop")
            if time.monotonic()>deadline:
                raise AcquisitionStop("deadline")
            if shutil.disk_usage(ROOT).free<min_free:
                raise AcquisitionStop("free_space")
            reused=receipt.exists()
            if reused:
                meta=json.loads(read_bytes(receipt,8192))
                h=meta["sha256"]
                if (meta["url"]!=item["url"] or meta["revision"]!=item["revision"]
                        or not isinstance(h,str) or not SHA256.fullmatch(h)
                        or type(meta["bytes"]) is not int or not 0<=meta["bytes"]<=cap):
                    raise ValueError("Cached public resource identity mismatch")
                body=read_bytes(folder/(h+".blob"),cap)
                if len(body)!=meta["bytes"] or hashlib.sha256(body).hexdigest()!=h:
                    raise ValueError("Cached public resource hash mismatch")
            else:
                if folder.exists():
                    raise ValueError("Incomplete prior receipt, inspect before retry")
                if result["requests"]>=files or result["charged_bytes"]+cap>byte_budget:
                    raise AcquisitionStop("campaign_budget")
                if bulk and shutil.disk_usage(ROOT).free<min_free+cap:
                    raise AcquisitionStop("free_space")
                if result["requests"]:
                    wait(1)
                if stop is not None and stop.is_set():
                    raise AcquisitionStop("owner_stop")
                if time.monotonic()>deadline:
                    raise AcquisitionStop("deadline")
                result["requests"]+=1
                result["charged_bytes"]+=cap
                body=getter(item["url"],cap)
                if not isinstance(body,bytes) or len(body)>cap:
                    raise PublicResourceCap("Public resource body cap")
                result["charged_bytes"]-=cap-len(body)
                h=hashlib.sha256(body).hexdigest()
            if item["sha256"] is not None and item["sha256"]!=h:
                raise ValueError("Declared source hash mismatch")
            if not reused:
                new_bytes(folder/(h+".blob"),body)
                new_bytes(receipt,encoded({"url":item["url"],"revision":item["revision"],
                          "sha256":h,"bytes":len(body),"retrieved_utc":utc()}))
            row.update(status="stored",sha256=h,bytes=len(body),reused=reused)
            result["items"].append(row)
            if len(result["items"])%10==0 or len(result["items"])==len(plan["items"]):
                print("Public acquisition:",job["id"],str(len(result["items"]))+"/"+str(len(plan["items"])),flush=True)
        except (OSError,ValueError,KeyError,TypeError,http_client.HTTPException) as exc:
            row.update(status="error",error_type=type(exc).__name__)
            if isinstance(exc,HTTPError):
                row["http_status"]=exc.code
            if bulk:
                if isinstance(exc,AcquisitionStop):
                    row["reason"]=str(exc)
                elif isinstance(exc,PublicResourceCap):
                    row["reason"]="resource_cap"
                elif isinstance(exc,HTTPError):
                    row["reason"]="http_status"
                else:
                    row["reason"]="integrity_or_transport"
                # A single missing dated archive or oversize response is not
                # a rate/authorization refusal. Never retry it automatically.
                if isinstance(exc,PublicResourceCap) or (isinstance(exc,HTTPError) and exc.code in (404,410)):
                    row["status"]="gap"
                    result["items"].append(row)
                    result["status"]="partial"
                    continue
            result["items"].append(row)
            result["status"]="error"
            break
    result.update(expected_items=len(plan["items"]),finished_utc=utc())
    if bulk:
        result["stored_items"]=sum(x["status"]=="stored" for x in result["items"])
        result["gap_items"]=sum(x["status"]=="gap" for x in result["items"])
        result["unattempted_items"]=len(plan["items"])-len(result["items"])
        if len(encoded(result))>MAX_REPORT*2:
            raise ValueError("Bulk result exceeds mailbox limit; local receipts retained")
    return result


def handle(job,cfg,token,relay=None,*,public_reader=public_fetch,stop=None):
    job=validate_job(job)
    repo=cfg["repo"]
    result_path="results/"+job["id"]+".json"
    folder=safe_path(CONTROL/"jobs"/job["id"])
    local=folder/"result.json"
    existing=remote_read(repo,token,result_path)
    if existing is not None:
        if any(existing.get(k)!=v for k,v in job.items()):
            raise ValueError("Remote result ID collision")
        if relay and local.exists():
            if json.loads(read_bytes(local))!=existing:
                raise ValueError("Remote result differs from local")
            relay.publish(job,existing)
        return
    if local.exists():
        result=json.loads(read_bytes(local))
        if any(result.get(k)!=v for k,v in job.items()):
            raise ValueError("Local result ID collision")
    else:
        if job["task"] in ("archive_check","unit_tests","oi_grid_audit","lab_work"):
            if folder.exists():
                result={"version":"docker-job-result-v1",**job,"status":"interrupted",
                        "requires_owner":True,"finished_utc":utc()}
            else:
                folder.mkdir(parents=True,exist_ok=False)
                result=local_docker.run(job,folder,CONTROL,public_reader,utc)
        elif job["task"]=="public_acquire":
            if folder.exists():
                result={"version":"public-acquire-result-v1",**job,"status":"interrupted",
                        "finished_utc":utc(),"note":"Partial immutable receipts retained; inspect first."}
            else:
                folder.mkdir(parents=True,exist_ok=False)
                result=public_acquire_result(job,public_reader=public_reader,stop=stop)
        elif job["task"] in ("oi_archive","oi_archive_batch"):
            if folder.exists():
                result={"version":"oi-archive-result-v1",**job,"status":"interrupted",
                        "finished_utc":utc(),"note":"Partial raw receipts preserved; inspect before a new job."}
            else:
                folder.mkdir(parents=True,exist_ok=False)
                result=oi_archive_result(job,public_reader=public_reader)
        else:
            if job["task"]=="ci_wait":
                try:
                    result=ci_result(job,public_reader)
                except (OSError,ValueError,KeyError,TypeError) as exc:
                    # A refused or mismatched run is a terminal observation, not a retry loop.
                    result={"version":"ci-wait-result-v1",**job,"status":"error",
                            "finished_utc":utc(),"error_type":type(exc).__name__}
                    if isinstance(exc,HTTPError):
                        result["http_status"]=exc.code
            else:
                result=cloud_result(job,public_reader)
            if result is None:
                return
        new_bytes(local,encoded(result))
    if result.get("requires_owner"):
        halt=CONTROL/"needs_owner.json"
        if not halt.exists():
            new_bytes(halt,encoded({"id":job["id"],"utc":utc(),"reason":"Docker container state uncertain"}))
        if relay:
            relay.notify("halt-"+job["id"][:50],"🚨❗ BTC-Lab: проверь завершение контейнера Docker. Новые проверки остановлены.")
    remote_create(repo,token,result_path,result)
    print("Result:",job["id"],result["status"],flush=True)
    if relay:
        relay.publish(job,result)


def setup():
    safe_path(ROOT)
    if CONTROL.exists():
        raise ValueError("Controller already exists. Do not overwrite it automatically.")
    print("Checking Docker Desktop on D:...",flush=True)
    local_docker.preflight()
    repo=input("Private mailbox repo (kh827y/btc-lab-bridge): ").strip()
    token=getpass.getpass("Fine-grained token for mailbox ONLY (hidden): ").strip()
    if not token.startswith("github_pat_"):
        raise ValueError("Use a fine-grained token, not a classic token")
    private_repo(repo,token)
    bot,chat=configure_bot(getpass.getpass)
    key=secrets.token_hex(32)
    CONTROL.mkdir(parents=True,exist_ok=False)
    new_bytes(CONTROL/"controller.py",Path(__file__).read_bytes())
    for name in ("local_relay.py","local_docker.py"):
        new_bytes(CONTROL/name,safe_path(ROOT/name).read_bytes())
    local_docker.install(CONTROL)
    local_docker.prepare_test_image(CONTROL)
    for name in ("manifest.json","popup.html","popup.js","worker.js"):
        new_bytes(CONTROL/"browser_bridge"/name,safe_path(ROOT/"browser_bridge"/name).read_bytes())
    new_bytes(CONTROL/"config.json",encoded({"repo":repo,"relay_key":key,"telegram_chat":chat}))
    new_bytes(CONTROL/"token.dpapi",dpapi(token.encode("utf-8")))
    if bot:
        new_bytes(CONTROL/"telegram.dpapi",dpapi(bot.encode("utf-8")))
    # Owner refresh may replace this launcher; no unattended controller update.
    new_bytes(CONTROL/"start.bat",START_BAT)
    remote_create(repo,token,"ready.json",{"version":"docker-relay-v1","status":"ready",
                  "tasks":sorted(TASKS),"created_utc":utc()})
    print("SETUP OK. Start data\\local_runner\\start.bat")
    print("Load unpacked in Brave:",CONTROL/"browser_bridge")
    print("Local extension pairing key (do not send to anyone):",key)


def listen():
    if Path(__file__).resolve()!=safe_path(CONTROL/"controller.py").resolve():
        raise ValueError("Start the fixed installed controller, not the Git version")
    cfg=json.loads(read_bytes(CONTROL/"config.json",8192))
    token=dpapi(read_bytes(CONTROL/"token.dpapi",8192),True).decode("utf-8")
    private_repo(cfg["repo"],token)
    public_token=load_public_token()
    if public_token is not None and secrets.compare_digest(public_token,token):
        raise ValueError("Public reader must use a separate read-only token")
    def public_reader(url,*,limit=2*1024*1024):
        return public_fetch(url,public_token,limit=limit)
    # Single executor on Windows. No stale lock file after a crash.
    mutex=ctypes.windll.kernel32
    mutex.CreateMutexW.restype=ctypes.c_void_p
    mutex.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
    mutex.CloseHandle.argtypes=[ctypes.c_void_p]
    lock=mutex.CreateMutexW(None,False,"Local\\BTC-Lab-Local-Runner-v1")
    if not lock or mutex.GetLastError()==183:
        raise ValueError("Another executor is running")
    bot_path=CONTROL/"telegram.dpapi"
    bot=dpapi(read_bytes(bot_path,8192),True).decode("utf-8") if bot_path.exists() else None
    relay=Relay(cfg["relay_key"],cfg["repo"],CONTROL,new_bytes,encoded,utc,bot,cfg.get("telegram_chat"))
    server=relay.start()
    stop=threading.Event()
    def keyboard():
        import msvcrt
        while not stop.wait(.2):
            if msvcrt.kbhit():
                key=msvcrt.getwch()
                if key=="0":
                    print("Stop requested. Finishing any active task safely.",flush=True)
                    stop.set()
    threading.Thread(target=keyboard,daemon=True).start()
    last_cloud_check=float("-inf")
    print("Listening. Press 0 to stop safely (no Enter).",flush=True)
    try:
        while not stop.is_set():
            try:
                private_repo(cfg["repo"],token)
                attention=relay.progress(remote_read(cfg["repo"],token,"progress.json"))
                if not attention:
                    job=remote_read(cfg["repo"],token,"job.json")
                    if job is None:
                        relay.pending()
                    else:
                        job=validate_job(job)
                        halt=CONTROL/"needs_owner.json"
                        if not halt.exists() or json.loads(read_bytes(halt,8192)).get("id")==job["id"]:
                            if not relay.pending(job["id"]) and not stop.is_set():
                                # Keep the existing public Actions polling interval.
                                # Already saved results and offline jobs remain responsive.
                                local=safe_path(CONTROL/"jobs"/job["id"]/"result.json")
                                if job["task"] not in CLOUD_TASKS or local.exists():
                                    handle(job,cfg,token,relay,public_reader=public_reader,stop=stop)
                                elif time.monotonic()-last_cloud_check>=CLOUD_POLL_SECONDS:
                                    last_cloud_check=time.monotonic()
                                    handle(job,cfg,token,relay,public_reader=public_reader,stop=stop)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                print("Poll stopped for this iteration:",type(exc).__name__,str(exc)[:180],flush=True)
            stop.wait(POLL_SECONDS)
    finally:
        stop.set()
        server.shutdown()
        server.server_close()
        mutex.CloseHandle(lock)


if __name__=="__main__":
    try:
        if os.name!="nt" or Path.cwd()!=ROOT:
            raise ValueError("Run from D:\\Проекты\\btc-lab on Windows")
        if sys.argv[1:]==["setup"]:
            setup()
        elif sys.argv[1:]==["listen"]:
            listen()
        else:
            raise ValueError("Expected setup or listen")
    except KeyboardInterrupt:
        print("Stopped.")
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print("STOP:",type(exc).__name__,str(exc)[:300])
        sys.exit(1)
