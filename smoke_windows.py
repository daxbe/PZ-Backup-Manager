"""Smoke-test the built EXE on Windows; --source exercises the same test locally."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from manager import VERSION

ROOT = Path(__file__).resolve().parent

def run_smoke(command):
    with tempfile.TemporaryDirectory(prefix="pz-exe-smoke-") as temp:
        root=Path(temp)
        saves=root/"Zomboid"/"Saves"/"Sandbox"
        save=saves/"Example"
        save.mkdir(parents=True)
        (save/"players.db").write_bytes(b"original")
        env=dict(os.environ,PZBM_HOME=str(root),PZBM_CONFIG_DIR=str(root/"config"),LANG="en_US.UTF-8")
        p=subprocess.Popen(command+["--no-browser"],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            info=root/"config"/".manager-url"
            for _ in range(600):
                if p.poll() is not None:
                    raise RuntimeError(f"Program exited early: {p.returncode}")
                if info.exists() and info.read_text(encoding="utf-8").strip():
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("Manager did not start in 60 seconds")
            url=info.read_text(encoding="utf-8").strip()
            base,token=url.rsplit("/",1)
            def get(path):
                return urllib.request.urlopen(base+path,timeout=10)
            def api(path,body=None):
                raw=json.dumps(body).encode() if body is not None else None
                req=urllib.request.Request(base+path,data=raw,headers={"X-Backup-Token":token,"Content-Type":"application/json"})
                return json.load(urllib.request.urlopen(req,timeout=10))
            def action(kind,name):
                api("/api/action",{"action":kind,"name":name})
                for _ in range(200):
                    j=api("/api/status")
                    if not j["running"]:
                        if not j["ok"]: raise RuntimeError(j["message"])
                        return j
                    time.sleep(.05)
                raise RuntimeError("Operation timed out")
            info_json=api("/api/list")
            assert info_json["version"]==VERSION and info_json["language"]=="en"
            assert any(x["name"]=="Example" for x in info_json["saves"])
            with get("/"+token) as page:
                html=page.read().decode()
                assert "PZ Backup Manager" in html and 'href="/logo.png"' in html
            with get("/logo.png") as icon:
                assert icon.headers.get_content_type()=="image/png"
                assert icon.read()==(ROOT/"logo.png").read_bytes()
            action("backup","Example")
            backup=api("/api/list")["backups"][0]
            (save/"players.db").write_bytes(b"changed")
            action("restore",backup["id"])
            assert (save/"players.db").read_bytes()==b"original"
            assert any(x["kind"]=="sicurezza" for x in api("/api/list")["backups"])
            assert api("/api/quit",{})["ok"]
            assert p.wait(timeout=30)==0
            print("Startup, resources, backup, restore, safety backup, shutdown: PASS")
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait()

def validate_pe(path):
    with path.open("rb") as f:
        assert f.read(2)==b"MZ","Not a PE executable"
        f.seek(0x3c)
        offset=struct.unpack("<I",f.read(4))[0]
        f.seek(offset)
        assert f.read(4)==b"PE\0\0","Missing PE signature"
        assert struct.unpack("<H",f.read(2))[0]==0x8664,"Expected Windows x64"
    print("Windows x64 PE header verified")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--source",action="store_true",help="Run the same smoke test against the Python entry point")
    parser.add_argument("exe",nargs="?",default="dist/PZBackupManager.exe")
    args=parser.parse_args()
    if args.source:
        run_smoke([sys.executable,str(ROOT/"windows_entry.py")])
    else:
        if os.name!="nt":
            raise SystemExit("Windows is required for executable smoke testing.")
        exe=Path(args.exe).resolve()
        validate_pe(exe)
        run_smoke([str(exe)])
