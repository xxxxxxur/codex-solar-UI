@echo off
setlocal
cd /d "%~dp0" || exit /b 1
"%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /codepage:65001 /target:winexe /win32icon:Orbit.ico /reference:System.Windows.Forms.dll /out:"Codex + Orbit.exe" Launcher.cs
exit /b %errorlevel%
