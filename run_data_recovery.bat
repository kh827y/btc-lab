@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe data_history_recovery.py --capture
if errorlevel 1 echo Recovery failed. Send the error above.
pause
