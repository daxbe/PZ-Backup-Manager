#!/usr/bin/env python3
"""Local Project Zomboid save manager; Python standard library only."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from platform_support import (FileLock, config_directory, defaults, load_settings,
    save_settings, parse_paths, open_browser as launch_browser, valid_local_url)

_default = defaults()
SAVES = Path(_default["saves"])
BACKUP = Path(_default["backup"])
LANGUAGE = _default["language"]

def tr(it, en):
    return it if LANGUAGE == "it" else en
UI = Path(__file__).with_name("interface.html")
LOGO_WEBP = Path(__file__).with_name("logo.webp")
LOGO_PNG = Path(__file__).with_name("logo.png")
MANIFEST = "backup.json"
VERSION = "2.1.0"

def now():
    return dt.datetime.now().astimezone()

def safe_name(name):
    if not isinstance(name, str) or not name or name in (".", "..") or "/" in name or "\\" in name or "\x00" in name or name.startswith("."):
        raise ValueError(tr("Nome non valido.","Invalid name."))
    if os.name == "nt":
        from pathlib import PureWindowsPath
        if PureWindowsPath(name).is_reserved() or any(c in '<>:"|?*' or ord(c)<32 for c in name) or name.endswith((".", " ")):
            raise ValueError(tr("Nome non valido su Windows.", "Invalid Windows folder name."))
    return name

def link_or_reparse(path):
    if path.is_symlink():
        return True
    if os.name == "nt":
        try:
            return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except FileNotFoundError:
            return False
    return False

def directory(path):
    if link_or_reparse(path) or not path.is_dir():
        raise ValueError(tr(f"Cartella non valida: {path}",f"Invalid folder: {path}"))
    return path

def regular_tree(root):
    directory(root)
    dirs, files = [], []
    for current, names, filenames in os.walk(root, followlinks=False, onerror=lambda e: (_ for _ in ()).throw(e)):
        cur = Path(current)
        for name in sorted(names):
            p = cur / name
            directory(p)
            dirs.append(p.relative_to(root))
        for name in sorted(filenames):
            p = cur / name
            s = p.lstat()
            if link_or_reparse(p) or not stat.S_ISREG(s.st_mode):
                raise ValueError(tr(f"File speciale o collegamento non supportato: {p}",f"Unsupported special file or link: {p}"))
            files.append((p.relative_to(root), s.st_size, s.st_mtime_ns))
    return sorted(dirs), sorted(files)

def copy_tree(src, dst, progress, phase):
    dirs, files = regular_tree(src)
    total = sum(f[1] for f in files)
    if shutil.disk_usage(dst.parent).free < total + 1024 * 1024:
        raise OSError(tr("Spazio libero insufficiente per la copia.","Not enough free space for the copy."))
    dst.mkdir()
    for rel in dirs:
        (dst / rel).mkdir()
    done = 0
    progress(0, len(files), phase)
    for i, (rel, size, mtime) in enumerate(files, 1):
        a, b = src / rel, dst / rel
        shutil.copy2(a, b)
        s = a.lstat()
        if s.st_size != size or s.st_mtime_ns != mtime or b.stat().st_size != size:
            raise OSError(tr("Il salvataggio è cambiato durante la copia. Esci dalla partita, torna al menu principale e riprova.","The save changed during copying. Exit the session, return to the main menu and try again."))
        done += size
        if i == len(files) or i % 20 == 0:
            progress(i, len(files), phase)
    if regular_tree(src) != (dirs, files):
        raise OSError(tr("Il contenuto è cambiato durante la copia. Esci dalla partita, torna al menu principale e riprova.","The contents changed during copying. Exit the session, return to the main menu and try again."))
    return total, len(files)

def save_list():
    if not SAVES.exists():
        return []
    directory(SAVES)
    result = []
    for p in sorted(SAVES.iterdir(), key=lambda p:p.name.casefold()):
        if p.name.startswith(".") or link_or_reparse(p) or not p.is_dir():
            continue
        result.append({"name": p.name, "modified": dt.datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds")})
    return result

def read_backup(ident):
    folder = directory(BACKUP / safe_name(ident))
    mpath = folder / MANIFEST
    if link_or_reparse(mpath) or not mpath.is_file():
        raise ValueError(tr("Backup non riconosciuto.","Unrecognized backup."))
    m = json.loads(mpath.read_text(encoding="utf-8"))
    if not isinstance(m,dict):
        raise ValueError(tr("Metadati non validi.","Invalid metadata."))
    safe_name(m["name"])
    if m["version"] != 1 or m["id"] != ident or m["kind"] not in ("manuale", "sicurezza"):
        raise ValueError(tr("Backup non valido.","Invalid backup."))
    if not isinstance(m["bytes"], int) or not isinstance(m["files"], int):
        raise ValueError(tr("Metadati non validi.","Invalid metadata."))
    if not isinstance(m.get("created"),str):
        raise ValueError(tr("Metadati non validi.","Invalid metadata."))
    dt.datetime.fromisoformat(m["created"])
    directory(folder / "save")
    return m, folder

def backup_list():
    result = []
    for p in BACKUP.iterdir():
        if p.name.startswith(".") or not p.is_dir() or link_or_reparse(p):
            continue
        try:
            m, _ = read_backup(p.name)
            result.append(m)
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return sorted(result, key=lambda x:x["created"], reverse=True)

def make_backup(name, progress, kind="manuale"):

    src = directory(directory(SAVES) / safe_name(name))
    stamp = now()
    # Truncate display prefix only; manifest retains exact original name.
    prefix = name.encode("utf-8")[:100].decode("utf-8", errors="ignore")
    ident = f"{prefix}_{stamp:%Y-%m-%d_%H-%M-%S}_{uuid.uuid4().hex[:8]}"
    stage = BACKUP / (".partial-" + uuid.uuid4().hex)
    stage.mkdir()
    try:
        size, count = copy_tree(src, stage / "save", progress, tr("Backup di sicurezza","Safety backup") if kind == "sicurezza" else tr("Copia della partita","Copying save"))
        m = {"version":1,"id":ident,"name":name,"created":stamp.isoformat(timespec="seconds"),"kind":kind,"bytes":size,"files":count}
        (stage / MANIFEST).write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")

        stage.rename(BACKUP / ident)
        return m
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)

def restore_backup(ident, progress):

    m, folder = read_backup(ident)
    SAVES.mkdir(parents=True, exist_ok=True)
    directory(SAVES)
    target = SAVES / m["name"]
    stage = SAVES / (".restore-" + uuid.uuid4().hex)
    old = SAVES / (".rollback-" + uuid.uuid4().hex)
    safety = None
    moved = False
    try:
        size, count = copy_tree(folder / "save", stage, progress, tr("Preparazione del ripristino","Preparing restore"))
        if (size, count) != (m["bytes"], m["files"]):
            raise OSError(tr("Il backup non corrisponde ai metadati: ripristino annullato.","Backup does not match its metadata; restore cancelled."))

        if target.exists() or link_or_reparse(target):
            directory(target)
            safety = make_backup(m["name"], progress, "sicurezza")

            target.rename(old)
            moved = True
        try:
            stage.rename(target)
        except BaseException:
            if moved:
                old.rename(target)
                moved = False
            raise
        warning = ""
        if moved:
            try:
                shutil.rmtree(old)
            except OSError:
                warning = tr(f" Vecchia copia conservata (almeno in parte) in {old}.",f" Previous copy retained (at least partially) in {old}.")
        return tr("Partita ripristinata: ","Save restored: ") + m["name"] + (tr(". Backup di sicurezza creato.",". Safety backup created.") if safety else ".") + warning
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)

def validate_display_name(value):
    if not isinstance(value, str):
        raise ValueError(tr("Il nome del backup non è valido.","Invalid backup name."))
    value = value.strip()
    if not value or len(value) > 120 or any(ord(c) < 32 or 127 <= ord(c) < 160 for c in value):
        raise ValueError(tr("Inserisci un nome del backup di 1–120 caratteri, senza caratteri di controllo.","Enter a backup name of 1–120 characters without control characters."))
    return value

def rename_backup(ident, new_name):
    new_name = validate_display_name(new_name)
    m, folder = read_backup(ident)
    if m["kind"] != "manuale":
        raise ValueError(tr("È possibile rinominare soltanto i backup manuali.","Only manual backups can be renamed."))
    # Only the display label changes. The original save name and identifier
    # are kept intact; restore always uses m["name"].
    m["display_name"] = new_name
    temp = folder / (".backup-name-" + uuid.uuid4().hex + ".tmp")
    try:
        with temp.open("x", encoding="utf-8") as file:
            json.dump(m, file, ensure_ascii=False, indent=2)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, folder / MANIFEST)
    finally:
        temp.unlink(missing_ok=True)
    return tr(f"Backup rinominato: {new_name}. Partita originale: {m['name']}.",f"Backup renamed: {new_name}. Original save: {m['name']}.")

def delete_backup(ident, expected_kind=None):
    m, folder = read_backup(ident)
    if expected_kind is not None and m["kind"] != expected_kind:
        raise ValueError(tr("Il backup non appartiene alla categoria richiesta.","The backup is not in the requested category."))
    trash = BACKUP / (".deleted-" + uuid.uuid4().hex)
    folder.rename(trash)
    shutil.rmtree(trash)
    return tr("Backup eliminato.","Backup deleted.")

def delete_all_safety(progress):
    # The server determines eligibility from validated manifest metadata.
    # No manual backup or save directory is ever passed to the bulk delete.
    ids = [m["id"] for m in backup_list() if m["kind"] == "sicurezza"]
    total = len(ids)
    if not ids:
        return tr("Non ci sono backup di sicurezza da eliminare.","There are no safety backups to delete.")
    removed, failures = 0, []
    phase = tr("Eliminazione backup di sicurezza","Deleting safety backups")
    progress(0, total, phase)
    for i, ident in enumerate(ids, 1):
        try:
            delete_backup(ident, expected_kind="sicurezza")
            removed += 1
        except (OSError, ValueError, KeyError, TypeError) as error:
            failures.append(f"{ident}: {error}")
        progress(i, total, phase)
    if failures:
        raise RuntimeError(tr(f"Eliminati {removed} di {total} backup di sicurezza. Primo errore: {failures[0]}", f"Deleted {removed} of {total} safety backups. First error: {failures[0]}"))
    return tr(f"Eliminati {removed} backup di sicurezza. I backup manuali sono rimasti intatti.",f"Deleted {removed} safety backups. Manual backups were not modified.")

class Job:
    def __init__(self, closing=None):
        self.closing=closing
        self.lock = threading.Lock()
        self.status = {"running":False,"phase":"","done":0,"total":0,"message":"","ok":True,"seq":0}
    def snapshot(self):
        with self.lock:
            return dict(self.status)
    def progress(self, done, total, phase):
        with self.lock:
            self.status.update(done=done,total=total,phase=phase)
    def start(self, action, name, new_name=None):
        with self.lock:
            if self.closing is not None and self.closing.is_set():
                raise RuntimeError(tr("Il gestore si sta chiudendo.", "The manager is shutting down."))
            if self.status["running"]:
                raise RuntimeError(tr("Un'operazione è già in corso.","An operation is already in progress."))
            self.status.update(running=True,phase=tr("Preparazione","Preparing"),done=0,total=0,message="",ok=True,seq=self.status["seq"]+1)
        def run():
            try:
                if action == "backup":
                    m = make_backup(name, self.progress)
                    message = tr(f"Backup completato: {m['name']}.",f"Backup completed: {m['name']}.")
                elif action == "restore":
                    message = restore_backup(name, self.progress)
                elif action == "delete":
                    message = delete_backup(name)
                elif action == "rename":
                    message = rename_backup(name, new_name)
                elif action == "delete_all_safety":
                    message = delete_all_safety(self.progress)
                else:
                    raise ValueError(tr("Operazione sconosciuta.","Unknown operation."))
                ok = True
            except Exception as e:
                message, ok = str(e), False
            with self.lock:
                self.status.update(running=False,message=message,ok=ok)
        threading.Thread(target=run, daemon=False).start()

def serve(open_browser=True):
    global SAVES, BACKUP, LANGUAGE
    cfg = config_directory()
    cfg.mkdir(parents=True, exist_ok=True)
    instance = FileLock(cfg / ".instance.lock")
    info = cfg / ".manager-url"
    if not instance.acquire():
        try:
            for _ in range(25):
                try:
                    url=info.read_text(encoding="utf-8").strip()
                    if valid_local_url(url):
                        if open_browser: launch_browser(url)
                        else: print(url,flush=True)
                        return
                except OSError:
                    pass
                time.sleep(.12)
            raise RuntimeError("Manager is already running / Il gestore è già in esecuzione.")
        finally:
            instance.close()
    try:
        settings = load_settings()
        SAVES, BACKUP = parse_paths(settings["saves"], settings["backup"])
        LANGUAGE = settings["language"]
        BACKUP.mkdir(parents=True, exist_ok=True)
        directory(BACKUP)
        rootlock = FileLock(BACKUP / ".manager.lock")
        if not rootlock.acquire():
            rootlock.close()
            raise RuntimeError(tr("Cartella backup occupata: chiudi il gestore precedente.", "Backup folder is in use: close the previous manager."))
    except BaseException:
        instance.close()
        raise
    def update_settings(body):
        nonlocal rootlock
        global SAVES, BACKUP, LANGUAGE
        lang = body.get("language")
        if lang not in ("it","en"):
            raise ValueError("Invalid language / Lingua non valida.")
        s,b = parse_paths(body.get("saves"),body.get("backup"))
        if s.exists():
            directory(s)
        b.mkdir(parents=True, exist_ok=True)
        directory(b)
        candidate = None
        try:
            if b != BACKUP:
                candidate = FileLock(b / ".manager.lock")
                if not candidate.acquire():
                    raise RuntimeError(tr("Cartella backup già in uso.", "Backup folder is already in use."))
            save_settings({"saves":str(s),"backup":str(b),"language":lang})
        except BaseException:
            if candidate: candidate.close()
            raise
        if candidate:
            rootlock.close()
            rootlock = candidate
        SAVES,BACKUP,LANGUAGE=s,b,lang
        return {"ok":True,"language":lang}
    token = secrets.token_urlsafe(32)
    closing = threading.Event()
    job = Job(closing)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def respond(self, code, payload, typ="application/json; charset=utf-8"):
            if not isinstance(payload, bytes):
                payload = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(payload)
        def valid_host(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
        def auth(self):
            return self.valid_host() and secrets.compare_digest(self.headers.get("X-Backup-Token", ""), token)
        def do_GET(self):
            if not self.valid_host():
                return self.respond(403, {"error":tr("Accesso negato","Access denied")})
            if self.path == "/logo.webp":
                return self.respond(200, LOGO_WEBP.read_bytes(), "image/webp")
            if self.path == "/logo.png":
                return self.respond(200, LOGO_PNG.read_bytes(), "image/png")
            if self.path == "/" + token:
                return self.respond(200, UI.read_text(encoding="utf-8").replace("__TOKEN__", token).replace("__LANG__", LANGUAGE).encode(), "text/html; charset=utf-8")
            if not self.auth():
                return self.respond(403, {"error":tr("Accesso negato","Access denied")})
            try:
                if self.path == "/api/status":
                    return self.respond(200, job.snapshot())
                if self.path == "/api/settings":
                    with job.lock:
                        return self.respond(200, {"language":LANGUAGE,"saves":str(SAVES),"backup":str(BACKUP),"defaults":defaults()})
                if self.path == "/api/list":
                    with job.lock:
                        return self.respond(200, {"version":VERSION,"language":LANGUAGE,"saves":save_list(),"backups":backup_list(),"free":shutil.disk_usage(BACKUP).free,"savesPath":str(SAVES),"backupPath":str(BACKUP)})
                self.respond(404, {"error":tr("Non trovato","Not found")})
            except Exception as e:
                self.respond(500, {"error":str(e)})
        def do_POST(self):
            if not self.auth():
                return self.respond(403, {"error":tr("Accesso negato","Access denied")})
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 8192:
                    raise ValueError(tr("Richiesta non valida.","Invalid request."))
                body = json.loads(self.rfile.read(n))
                if self.path == "/api/settings":
                    with job.lock:
                        if job.status["running"] or closing.is_set():
                            raise RuntimeError(tr("Attendi il completamento dell’operazione.", "Wait for the operation to finish."))
                        return self.respond(200,update_settings(body))
                if self.path == "/api/action":
                    if closing.is_set():
                        raise RuntimeError(tr("Il gestore si sta chiudendo.","The manager is shutting down."))
                    action = body["action"]
                    if action not in ("backup","restore","delete","delete_all_safety","rename"):
                        raise ValueError(tr("Operazione sconosciuta.","Unknown operation."))
                    name = None if action == "delete_all_safety" else safe_name(body["name"])
                    new_name = validate_display_name(body.get("new_name")) if action == "rename" else None
                    job.start(action, name, new_name)
                    return self.respond(202, {"ok":True})
                if self.path == "/api/quit":
                    with job.lock:
                        if job.status["running"]:
                            raise RuntimeError(tr("Attendi il completamento dell'operazione.","Wait for the operation to finish."))
                        closing.set()
                    self.respond(200, {"ok":True})
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                    return
                self.respond(404, {"error":tr("Non trovato","Not found")})
            except Exception as e:
                self.respond(400, {"error":str(e)})
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/{token}"
        fd = os.open(info, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(url)
        print(url, flush=True)
        try:
            if open_browser:
                launch_browser(url)
            server.serve_forever()
        finally:
            # Even a terminal interrupt must not release locks while a copy runs.
            with job.lock:
                closing.set()
            while job.snapshot()["running"]:
                time.sleep(.1)
            info.unlink(missing_ok=True)
            rootlock.close()
            instance.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true", help="Print the local address instead of opening the browser.")
    args = parser.parse_args()
    try:
        serve(not args.no_browser)
    except (OSError,ValueError,RuntimeError) as error:
        print(f"Error / Errore: {error}",flush=True)
        raise SystemExit(1)
