"""Owner-run update of installed bridge and rotation of its local pairing key."""
import ctypes
import getpass
import json
import os
import secrets
import sys
import subprocess
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from local_runner import (ROOT, CONTROL, safe_path, new_bytes, read_bytes, encoded, START_BAT,
    PUBLIC_TOKEN_FILE, validate_public_token, load_public_token, dpapi)
from local_docker import prepare_test_image

def main():
    if os.name!="nt" or Path.cwd()!=ROOT:
        raise ValueError("Run in the BTC-Lab folder on Windows")
    k=ctypes.windll.kernel32
    k.CreateMutexW.restype=ctypes.c_void_p
    k.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
    k.CloseHandle.argtypes=[ctypes.c_void_p]
    h=k.CreateMutexW(None,False,"Local\\BTC-Lab-Local-Runner-v1")
    err=k.GetLastError()
    if not h or err==183:
        if h:
            k.CloseHandle(h)
        raise ValueError("Stop start.bat before updating the bridge")
    try:
        cfg=json.loads(read_bytes(CONTROL/"config.json",8192))
        if cfg.get("repo")!="kh827y/btc-lab-bridge":
            raise ValueError("Unexpected installed configuration")
        # Explicit owner entry; no token on command line, in config, logs or backups.
        existing=load_public_token()
        entered=getpass.getpass("Separate fine-grained BTC-Lab READ token (hidden; Enter to keep existing): ").strip()
        public_token=entered or existing
        if not public_token:
            raise ValueError("Create the separate read-only token first")
        mailbox_token=dpapi(read_bytes(CONTROL/"token.dpapi",8192),True).decode("utf-8")
        if secrets.compare_digest(public_token,mailbox_token):
            raise ValueError("Do not reuse the private mailbox token")
        validate_public_token(public_token)
        prepare_test_image(CONTROL)
        cfg["relay_key"]=secrets.token_hex(32)
        nonce=secrets.token_hex(8)
        files=[("local_relay.py",read_bytes(ROOT/"local_relay.py",128*1024)),
               ("controller.py",read_bytes(ROOT/"local_runner.py",128*1024)),
               ("local_docker.py",read_bytes(ROOT/"local_docker.py",128*1024)),
               ("start.bat",START_BAT),
               ("browser_bridge/manifest.json",read_bytes(ROOT/"browser_bridge"/"manifest.json",128*1024)),
               ("browser_bridge/worker.js",read_bytes(ROOT/"browser_bridge"/"worker.js",128*1024)),
               ("browser_bridge/popup.js",read_bytes(ROOT/"browser_bridge"/"popup.js",128*1024)),
               ("browser_bridge/popup.html",read_bytes(ROOT/"browser_bridge"/"popup.html",128*1024))]
        for name,raw in files:
            if name.endswith(".py"):
                compile(raw,name,"exec")
        backup=CONTROL/"bridge_backups"/nonce
        staged=[]
        for name,raw in files+[("config.json",encoded(cfg))]:
            dst=safe_path(CONTROL/name)
            previous=read_bytes(dst,128*1024)
            if name!="config.json":
                new_bytes(backup/name,previous)
            tmp=dst.with_name(dst.name+"."+nonce+".new")
            new_bytes(tmp,raw)
            staged.append((tmp,dst))
        if entered:
            # Encrypt before staging, never back up a credential or expose plaintext.
            dst=safe_path(CONTROL/PUBLIC_TOKEN_FILE)
            tmp=dst.with_name(dst.name+"."+nonce+".new")
            new_bytes(tmp,dpapi(public_token.encode("utf-8")))
            staged.append((tmp,dst))
        for tmp,dst in staged:
            os.replace(safe_path(tmp),safe_path(dst))
        # Verify the exact installed browser files, not just the repository.
        for name,raw in files:
            if name.startswith("browser_bridge/") and read_bytes(CONTROL/name,128*1024)!=raw:
                raise ValueError("Installed browser file mismatch: "+name)
        version=json.loads(read_bytes(CONTROL/"browser_bridge"/"manifest.json",128*1024))["version"]
        print("BRIDGE UPDATED. Public read authorization verified; mailbox and Telegram credentials unchanged.")
        print("Installed browser bridge version:",version)
        print("Installed browser files verified. After reload, check version and worker build in popup.")
        print("Reload the fixed Brave extension and bind this chat again.")
        print("New local pairing key (do not share):",cfg["relay_key"])
    finally:
        k.CloseHandle(h)

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        print("STOP:",type(e).__name__,str(e)[:180])
        sys.exit(1)
