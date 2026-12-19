"""Install a per-user Linux/SteamOS shortcut without touching saved games."""
from contextlib import ExitStack
from pathlib import Path
import os
import shutil
import subprocess
import sys
from platform_support import config_directory, defaults, user_home, FileLock

SOURCE=Path(__file__).resolve().parent
def install():
    if os.name!="posix":
        raise RuntimeError("Use start_windows.bat on Windows.")
    cfg=config_directory()
    cfg.mkdir(parents=True,exist_ok=True)
    with ExitStack() as stack:
        lock=stack.enter_context(FileLock(cfg/".instance.lock"))
        if not lock.acquire():
            raise RuntimeError("Close the manager first / Chiudi il gestore prima di aggiornare.")
        legacy=Path(defaults()["backup"])
        if legacy.is_dir():
            old=stack.enter_context(FileLock(legacy/".manager.lock"))
            if not old.acquire():
                raise RuntimeError("Close the previous manager (v1.x) first / Chiudi prima il precedente gestore (v1.x).")
        data=Path(os.environ.get("XDG_DATA_HOME") or user_home()/".local"/"share")
        app=data/"pz-backup-manager"
        apps=data/"applications"
        app.mkdir(parents=True,exist_ok=True);apps.mkdir(parents=True,exist_ok=True)
        for f in ("manager.py","platform_support.py","interface.html","logo.png","logo.webp","start_linux.sh"):
            shutil.copyfile(SOURCE/f,app/f)
        (app/"start_linux.sh").chmod(0o755)
        def desktop_quote(s):
            return '"'+str(s).replace("\\","\\\\").replace('"','\\"').replace("`","\\`").replace("$","\\$").replace("%","%%")+'"'
        shortcut=apps/"pz-backup-manager.desktop"
        shortcut.write_text("[Desktop Entry]\nType=Application\nName=PZ Backup Manager\n"
            "Comment=Unofficial Sandbox save backup utility\n"
            "Comment[it]=Gestore non ufficiale dei salvataggi Sandbox\n"
            f"Exec={desktop_quote(sys.executable)} {desktop_quote(app/'manager.py')}\n"
            f"Icon={app/'logo.png'}\nTerminal=false\nCategories=Game;Utility;\nStartupNotify=false\n",encoding="utf-8")
        shortcut.chmod(0o755)
        desktop=user_home()/"Desktop"
        try:
            result=subprocess.run(["xdg-user-dir","DESKTOP"],capture_output=True,text=True,check=True)
            if result.stdout.strip():desktop=Path(result.stdout.strip())
        except (OSError,subprocess.CalledProcessError):
            pass
        if desktop.is_dir() and desktop!=user_home():
            dest=desktop/"PZ Backup Manager.desktop"
            shutil.copyfile(shortcut,dest);dest.chmod(0o755)
        print("Installed / Installato: PZ Backup Manager 2.1.0")
        print(shortcut)
if __name__=="__main__":
    try:install()
    except (OSError,RuntimeError) as error:print(error,file=sys.stderr);sys.exit(1)
