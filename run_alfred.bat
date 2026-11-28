@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe collect_alfred.py
if errorlevel 1 echo Some series failed. Send only the report path/output, never the API key.
pause
