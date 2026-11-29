@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
echo Offline derivation from existing Binance minute archives. No network.
.venv\Scripts\python.exe binance_minute_hourly.py
if errorlevel 1 echo Some hours unavailable or reference discrepancies. See local reports.
pause
