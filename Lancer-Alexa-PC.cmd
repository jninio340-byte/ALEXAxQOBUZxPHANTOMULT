@echo off
setlocal
cd /d "%~dp0"
echo Studio Maison - session de developpement Alexa sur ce PC
echo Gardez le lecteur Web Music Assistant ouvert dans Chrome.
echo Pour arreter proprement, utilisez Arreter-Alexa-PC.cmd.
py -3 -B -u pilote\alexa_pc.py
if errorlevel 1 (
    echo Consultez le guide ALEXA-PC.md dans ce dossier.
    pause
    exit /b 1
)
