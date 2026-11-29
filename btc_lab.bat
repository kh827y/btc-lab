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
echo 0. Exit
choice /c 1234560 /n /m "Choose: "
if errorlevel 255 exit /b 1
if errorlevel 7 exit /b 0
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
