@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
echo OKX spot archive: last 7 completed file dates, 256 MiB compressed budget.
echo Personal use only. No trading or research execution.
choice /c YN /n /m "Start download? [Y/N]: "
if errorlevel 2 exit /b 0
.venv\Scripts\python.exe okx_local_batch.py
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Batch stopped. See report before continuing.
pause
exit /b %rc%
