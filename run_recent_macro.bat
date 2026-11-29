@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe collect_recent_macro.py
if errorlevel 1 echo Some series failed. Send the report.
pause
