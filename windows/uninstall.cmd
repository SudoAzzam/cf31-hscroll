@echo off
rem Remove cf31-hscroll for the current user.
setlocal
set "DEST=%LOCALAPPDATA%\Programs\cf31-hscroll"
taskkill /im cf31-hscroll.exe /f >nul 2>&1
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v cf31-hscroll /f >nul 2>&1
reg delete "HKCU\Software\cf31-hscroll" /f >nul 2>&1
if exist "%DEST%" rmdir /s /q "%DEST%"
echo cf31-hscroll removed.
