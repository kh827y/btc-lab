@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe spot_hourly_archive.py --start 2023-11-01 --end 2023-12-01
if errorlevel 1 echo Spot pilot failed. Send the error above.
pause
