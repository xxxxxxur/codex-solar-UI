@echo off
setlocal
cd /d "%~dp0" || exit /b 1
cscript.exe //nologo shortcuts.js uninstall
pause
