"""Build a native Windows x64, one-file standalone executable via PyInstaller."""
import hashlib
import importlib.metadata
import os
from pathlib import Path
import platform
import shutil
import struct
import sys
import zipfile

from manager import VERSION

ROOT = Path(__file__).resolve().parent

def collect_notices():
    notices = ROOT / "build" / "runtime-licenses"
    if notices.exists():
        shutil.rmtree(notices)
    notices.mkdir(parents=True, exist_ok=True)
    license_path = Path(sys.base_prefix) / "LICENSE.txt"
    if not license_path.is_file():
        raise RuntimeError(f"Python runtime license was not found: {license_path}")
    shutil.copyfile(license_path, notices / "Python-LICENSE.txt")
    # Include the packaging tool notices and its installed companion libraries.
    for name in ("pyinstaller", "pyinstaller-hooks-contrib", "altgraph",
                 "packaging", "pefile", "pywin32-ctypes", "setuptools"):
        try:
            dist = importlib.metadata.distribution(name)
        except importlib.metadata.PackageNotFoundError:
            continue
        i = 0
        for item in dist.files or []:
            base = Path(str(item)).name.lower()
            if base.startswith(("license", "copying", "notice")) and not base.endswith(".py"):
                source = Path(dist.locate_file(item))
                if source.is_file():
                    i += 1
                    dest = notices / f"{name}-{i}-{source.name}"
                    shutil.copyfile(source, dest)
    return notices

def main():
    if os.name != "nt" or struct.calcsize("P") != 8 or platform.machine().lower() not in ("amd64","x86_64"):
        raise SystemExit("Build on Windows with an x64 Python interpreter. / Compila su Windows con Python x64.")
    import PyInstaller.__main__
    os.chdir(ROOT)
    notices = collect_notices()
    args = [
        "--noconfirm", "--clean", "--onefile", "--windowed", "--noupx",
        "--name", "PZBackupManager",
        "--icon", str(ROOT / "logo.ico"),
        "--version-file", str(ROOT / "windows_version.txt"),
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build" / "pyinstaller"),
        "--specpath", str(ROOT),
        "--add-data", "build/runtime-licenses:runtime-licenses",
    ]
    for file in ("interface.html", "logo.webp", "logo.png", "LICENSE", "THIRD_PARTY_NOTICES.md"):
        args += ["--add-data", f"{file}:."]
    args += [str(ROOT / "windows_entry.py")]
    PyInstaller.__main__.run(args)

    exe = ROOT / "dist" / "PZBackupManager.exe"
    if not exe.is_file() or exe.stat().st_size < 100_000:
        raise RuntimeError("The executable was not produced.")
    with exe.open("rb") as f:
        if f.read(2) != b"MZ":
            raise RuntimeError("The generated file is not a Windows PE executable.")
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    digest_file = ROOT / "dist" / "PZBackupManager.exe.sha256"
    digest_file.write_text(f"{digest}  PZBackupManager.exe\n", encoding="ascii")
    archive = ROOT / "dist" / f"PZBackupManager_{VERSION}_Windows_x64.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(exe, exe.name)
        z.write(digest_file, digest_file.name)
        for file in ("LICENSE", "README.md", "README.it.md", "THIRD_PARTY_NOTICES.md"):
            z.write(ROOT / file, file)
        for file in sorted(notices.iterdir()):
            z.write(file, f"runtime-licenses/{file.name}")
    print(f"Executable: {exe}\nRelease: {archive}\nSHA-256: {digest}")

if __name__ == "__main__":
    main()
