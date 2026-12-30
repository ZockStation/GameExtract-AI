@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if not exist Konfiguration\python.txt goto missing
set /p "GX_PY="<Konfiguration\python.txt
"%GX_PY%" -X utf8 -I -B -u Agent\start.py %*
if errorlevel 1 (echo Auftrag angehalten oder Fehler. Siehe Meldung oben.) else (echo Programm beendet.)
goto end
:missing
echo Run Install.cmd first.
:end
pause
