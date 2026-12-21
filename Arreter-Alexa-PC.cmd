@echo off
setlocal
cd /d "%~dp0"
py -3 -B -u pilote\alexa_pc.py --arreter
if errorlevel 1 (
    echo Consultez le guide ALEXA-PC.md dans ce dossier.
    pause
    exit /b 1
)
