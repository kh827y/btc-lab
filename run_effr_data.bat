@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe collect_nyfed_effr.py
if errorlevel 1 echo Some years failed. Send the report.
pause
