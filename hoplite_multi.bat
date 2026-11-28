@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe hoplite_multi.py
if errorlevel 1 echo Stopped. Send the error to ChatGPT if needed.
pause
