@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
set "failed=0"
for /L %%Y in (2013,1,2023) do (
  .venv\Scripts\python.exe collect_h10_calendar.py --year %%Y --policy
  if errorlevel 1 set "failed=1"
)
if "%failed%"=="1" echo Some archives failed. Send relevant calendar-report files.
pause
exit /b %failed%
