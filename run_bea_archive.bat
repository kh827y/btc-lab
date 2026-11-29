@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
echo BEA archive: 2013 through last completed UTC date.
echo Retains original source files and parsed releases locally.
echo Existing release files are reused. No BTC outcome research.
.venv\Scripts\python.exe collect_bea_bulk.py
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Acquisition incomplete. Check the latest data\bea-bulk-report-*.json.
if "%rc%"=="0" echo Discovered release acquisition completed. Check the report for revision status and coverage limits.
pause
exit /b %rc%
