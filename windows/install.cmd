@echo off
rem Install cf31-hscroll for the current user and start it at every sign-in. No admin rights needed.
setlocal
cd /d "%~dp0"
if not exist cf31-hscroll.exe (
    call build.cmd || exit /b 1
)
set "DEST=%LOCALAPPDATA%\Programs\cf31-hscroll"
taskkill /im cf31-hscroll.exe /f >nul 2>&1
if not exist "%DEST%" mkdir "%DEST%"
copy /y cf31-hscroll.exe "%DEST%\cf31-hscroll.exe" >nul || exit /b 1
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v cf31-hscroll /t REG_SZ /d "\"%DEST%\cf31-hscroll.exe\"" /f >nul || exit /b 1
start "" "%DEST%\cf31-hscroll.exe"
echo Installed to %DEST% and started. It runs from the tray and starts at sign-in.
echo Slide along the bottom edge of the touchpad to scroll sideways.
