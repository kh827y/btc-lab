@echo off
setlocal
cd /d "%~dp0"
:menu
echo.
echo BTC-Lab - main menu
echo 1. Update official code ^(close panel first^)
echo 2. Start market panel
echo 3. Manage private workspace copies
echo 4. Run synthetic lab demo ^(may install dependencies^)
echo 5. Local data inventory ^(writes local catalog^)
echo 6. Show launcher index
echo 7. Download reviewed recent archives ^(explicit confirmation^)
echo 8. Offline reviewed archive coverage report
echo 9. Download staged Binance market history and audit coverage
echo S. Download supplemental OI and OKX archives
echo 0. Exit
choice /c 123456789S0 /n /m "Choose: "
if errorlevel 255 exit /b 1
if errorlevel 11 exit /b 0
if errorlevel 10 goto supplemental
if errorlevel 9 goto market_history
if errorlevel 8 goto coverage
if errorlevel 7 goto acquire
if errorlevel 6 goto index
if errorlevel 5 goto inventory
if errorlevel 4 goto demo
if errorlevel 3 goto transport
if errorlevel 2 goto panel
if errorlevel 1 goto update
exit /b 1
:update
call update.bat
goto menu
:panel
call start_windows.bat
goto menu
:transport
call hoplite_multi.bat
goto menu
:demo
call run_lab_demo.bat
goto menu
:inventory
call run_data_catalog.bat
goto menu
:index
type docs\LAUNCHERS.md
pause
goto menu
:acquire
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  goto menu
)
.venv\Scripts\python.exe -B collect_local_acquisition.py
echo This downloads only the listed archives into local data folders.
echo Some sources may fail or return incomplete data.
choice /c YN /n /m "Start download? [Y/N] "
if errorlevel 2 goto menu
if errorlevel 1 (
  .venv\Scripts\python.exe -B collect_local_acquisition.py --download
  pause
)
goto menu
:coverage
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  goto menu
)
.venv\Scripts\python.exe -B audit_local_acquisition.py
pause
goto menu
:market_history
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  goto menu
)
.venv\Scripts\python.exe -B collect_market_history.py --compare-minutes
if errorlevel 1 (
  pause
  goto menu
)
echo This acquires the listed compact archives and compares two local minute months.
echo No minute downloads. No automatic retries. Read the plan before confirming.
choice /c YN /n /m "Start download? [Y/N] "
if errorlevel 2 goto menu
if errorlevel 1 (
  .venv\Scripts\python.exe -B collect_market_history.py --download --compare-minutes
  pause
)
goto menu
:supplemental
if not exist .venv\Scripts\python.exe (
  echo Run start_windows.bat first.
  pause
  goto menu
)
.venv\Scripts\python.exe -B collect_supplemental_history.py
if errorlevel 1 (
  pause
  goto menu
)
echo Supplemental archives only. Existing caches reused. No automatic retries.
echo Read the fixed plan and limits before confirming.
choice /c YN /n /m "Start download? [Y/N] "
if errorlevel 2 goto menu
if errorlevel 1 (
  .venv\Scripts\python.exe -B collect_supplemental_history.py --download
  pause
)
goto menu
