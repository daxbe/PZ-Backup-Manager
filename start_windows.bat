@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3 manager.py %*
if errorlevel 1 pause
exit /b
:python
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3.10+ is required / Richiesto Python 3.10+.
  echo https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
python manager.py %*
if errorlevel 1 pause
