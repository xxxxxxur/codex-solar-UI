@echo off
setlocal
cd /d "%~dp0"
title Orbit - ChatGPT
node launch.mjs
if errorlevel 1 pause
