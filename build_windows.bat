@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto python
py -3.12-64 -m venv .venv-build
if errorlevel 1 py -3 -m venv .venv-build
if errorlevel 1 goto fail
goto build
:python
where python >nul 2>nul
if errorlevel 1 goto fail
python -m venv .venv-build
if errorlevel 1 goto fail
:build
".venv-build\Scripts\python.exe" -m pip install -r requirements-build.txt
if errorlevel 1 goto fail
".venv-build\Scripts\python.exe" build_windows.py
if errorlevel 1 goto fail
echo.
echo Build complete. See the dist folder.
pause
exit /b 0
:fail
echo.
echo Build failed. Install Python 3.12 x64 for the build computer and retry.
pause
exit /b 1
