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
  .venv\Scripts\python.exe collect_h41_calendar.py --years %%Y
  if errorlevel 1 set "failed=1"
)
if "%failed%"=="1" (
  echo Some years failed. Send the relevant calendar-report files.
) else (
  echo H41 acquisition completed.
)
pause
exit /b %failed%
