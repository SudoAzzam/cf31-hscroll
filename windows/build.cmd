@echo off
rem Build cf31-hscroll.exe with the C# compiler that ships with Windows (.NET Framework 4).
setlocal
cd /d "%~dp0"
set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%CSC%" (
    echo The .NET Framework 4 C# compiler was not found. Turn on ".NET Framework 4.8" in Windows Features.
    exit /b 1
)
"%CSC%" /nologo /target:winexe /optimize+ /platform:anycpu /out:cf31-hscroll.exe /r:System.Windows.Forms.dll /r:System.Drawing.dll cf31-hscroll.cs
if errorlevel 1 (
    echo Build failed.
    exit /b 1
)
echo Built %CD%\cf31-hscroll.exe
