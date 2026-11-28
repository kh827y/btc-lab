@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe collect_dvol_data.py
if errorlevel 1 echo DVOL coverage failed. Send data\research\dvol_v1\coverage.json.
pause
