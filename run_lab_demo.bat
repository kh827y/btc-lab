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
.venv\Scripts\python.exe -m lab demo --out data\lab\demo
if errorlevel 1 echo The demo stopped with an error. Send the message above.
pause
