@echo off
rem BTC-Lab scientific foundation: offline prototype on synthetic data. No market data, no API calls.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -c "import scipy, statsmodels, arch" 2>nul
if errorlevel 1 (
  echo Installing the pinned lab dependencies from requirements-lab.txt ...
  .venv\Scripts\python.exe -m pip install -r requirements-lab.txt
  if errorlevel 1 (
    echo Installation failed. Send the message above.
    pause
    exit /b 1
  )
)
.venv\Scripts\python.exe -c "from datetime import datetime, timezone; from lab.demo import run_demo; import json; print(json.dumps(run_demo('data/lab/demo-' + datetime.now(timezone.utc).strftime('%%Y%%m%%dT%%H%%M%%S%%fZ')), indent=2))"
if errorlevel 1 echo The demo stopped with an error. Send the message above.
pause
