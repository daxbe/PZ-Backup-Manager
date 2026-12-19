"""Portable per-user settings, file locks and browser launching."""
import json
import locale
import os
from pathlib import Path
import re
import sys
import uuid
import webbrowser

def user_home():
    return Path(os.environ.get("PZBM_HOME") or os.environ.get("USERPROFILE" if os.name == "nt" else "HOME") or Path.home())

def config_directory():
    override = os.environ.get("PZBM_CONFIG_DIR")
    if override:
        return Path(override)
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA") or user_home() / "AppData" / "Local") / "PZBackupManager"
    return Path(os.environ.get("XDG_CONFIG_HOME") or user_home() / ".config") / "pz-backup-manager"

def defaults():
    base = user_home() / "Zomboid"
    language = os.environ.get("LANG", "") or (locale.getlocale()[0] or "")
    return {"saves": str(base/"Saves"/"Sandbox"), "backup": str(base/"Backup"),
            "language": "it" if language.lower().startswith("it") else "en"}

def parse_paths(saves, backup):
    def path(v):
        if not isinstance(v, str) or not v.strip() or "\x00" in v:
            raise ValueError("Invalid path / Percorso non valido.")
        p = Path(os.path.expandvars(v.strip())).expanduser()
        if not p.is_absolute():
            raise ValueError("Use absolute paths / Usa percorsi assoluti.")
        return p.resolve()
    s,b = path(saves),path(backup)
    if s == b or s in b.parents or b in s.parents:
        raise ValueError("Save and backup folders must be separate, not nested / Le cartelle devono essere separate e non annidate.")
    if s == Path(s.anchor) or b == Path(b.anchor):
        raise ValueError("Select a folder, not a drive root / Seleziona una cartella, non la radice del disco.")
    cfg = config_directory().resolve()
    if any(p == cfg or p in cfg.parents or cfg in p.parents for p in (s,b)):
        raise ValueError("Paths must not overlap settings folder / I percorsi non devono sovrapporsi alla configurazione.")
    return s,b

def load_settings():
    data = defaults()
    path = config_directory()/"settings.json"
    if path.exists():
        saved=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(saved,dict):
            raise ValueError("Invalid settings.json")
        data.update({k:saved[k] for k in data if k in saved})
    if data["language"] not in ("it","en"):
        data["language"]="en"
    s,b=parse_paths(data["saves"],data["backup"])
    data.update(saves=str(s),backup=str(b))
    return data

def save_settings(data):
    folder=config_directory()
    folder.mkdir(parents=True,exist_ok=True)
    tmp=folder/(".settings-"+uuid.uuid4().hex)
    try:
        with tmp.open("x",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False,indent=2)
            f.flush();os.fsync(f.fileno())
        os.replace(tmp,folder/"settings.json")
    finally:
        tmp.unlink(missing_ok=True)

class FileLock:
    """Exclusive nonblocking lock on a retained one-byte file handle."""
    def __init__(self,path):
        self.file=open(path,"a+b")
        self.locked=False
        if os.name=="nt":
            self.file.seek(0,2)
            if self.file.tell()==0:
                self.file.write(b"\0");self.file.flush()
    def acquire(self):
        if self.locked:
            return True
        try:
            if os.name=="nt":
                import msvcrt
                self.file.seek(0)
                msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.locked=True
            return True
        except (OSError,BlockingIOError):
            return False
    def close(self):
        self.file.close()
        self.locked=False
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.close()

def valid_local_url(url):
    m=re.fullmatch(r"http://127\.0\.0\.1:(\d{1,5})/([A-Za-z0-9_-]{43})",url)
    return bool(m and 1<=int(m.group(1))<=65535)

def open_browser(url):
    if not valid_local_url(url):
        raise ValueError("Invalid local URL")
    if not webbrowser.open(url,new=2):
        print("Open this address in your browser / Apri questo indirizzo nel browser:",url,flush=True)
