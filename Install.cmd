@echo off
setlocal
cd /d "%~dp0"
py -3.12 -V >nul 2>&1
if errorlevel 1 (set "PY=python") else (set "PY=py -3.12")
%PY% -I -B install.py %*
if errorlevel 1 echo Setup paused. Check the message above and Downloads\sources.html for missing packages.
pause
