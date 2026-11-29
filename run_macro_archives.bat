@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  exit /b 1
)
echo 1 - Offline local archive inventory
echo 2 - Download all verified macro archives, then inventory
echo 0 - Exit
choice /c 120 /n /m "Choose: "
if errorlevel 3 exit /b 0
if errorlevel 2 (
  .venv\Scripts\python.exe collect_macro_archives.py --download
) else (
  .venv\Scripts\python.exe collect_macro_archives.py
)
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Some commands or integrity checks failed. See the report.
pause
exit /b %rc%
