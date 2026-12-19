"""Entry point for the Windows one-file build."""
import argparse
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path

from platform_support import config_directory
import manager

def main():
    parser = argparse.ArgumentParser(description="PZ Backup Manager")
    parser.add_argument("--no-browser", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    log = None
    try:
        # PyInstaller's windowed bootloader may provide no standard streams.
        # Keep a log outside the temporary unpack directory.
        if sys.stdout is None or sys.stderr is None:
            cfg = config_directory()
            cfg.mkdir(parents=True, exist_ok=True)
            log = (cfg / "manager.log").open("a", encoding="utf-8", buffering=1)
            if sys.stdout is None:
                sys.stdout = log
            if sys.stderr is None:
                sys.stderr = log
            print(f"\n--- {datetime.now().isoformat()} | PZ Backup Manager {manager.VERSION} ---")
        manager.serve(not args.no_browser)
        return 0
    except Exception as error:
        traceback.print_exc()
        if os.name == "nt" and not args.no_browser:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                None,
                f"Unable to start / Impossibile avviare PZ Backup Manager:\n{error}\n\n"
                f"Log: {config_directory() / 'manager.log'}",
                "PZ Backup Manager", 0x10,
            )
        return 1
    finally:
        if log is not None:
            # Leave streams valid for shutdown; interpreter closes the file.
            log.flush()

if __name__ == "__main__":
    raise SystemExit(main())
