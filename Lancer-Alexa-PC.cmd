@echo off
setlocal
cd /d "%~dp0"
echo Studio Maison - Alexa et Qobuz sur ce PC
echo Le lecteur autonome fonctionne sans Chrome. Pour un profil Web, gardez son onglet ouvert.
echo Pour arreter proprement, utilisez Arreter-Alexa-PC.cmd.
py -3 -B -u pilote\alexa_pc.py
if errorlevel 1 (
    echo Consultez le guide ALEXA-PC.md dans ce dossier.
    pause
    exit /b 1
)
