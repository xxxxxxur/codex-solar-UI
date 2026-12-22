@echo off
setlocal
cd /d "%~dp0" || exit /b 1
node launch.mjs --check
if errorlevel 1 goto done
cscript.exe //nologo shortcuts.js install
:done
pause
