@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0windows\Studio-Maison.ps1" (
  echo Extrayez tout le ZIP avant de lancer Installer-Studio.cmd.
  pause
  exit /b 1
)
echo Studio maison - Installation locale de Home Assistant OS et assistant audio
echo VirtualBox peut demander les droits administrateur et interrompre le reseau quelques secondes.
echo Utilisez uniquement sur votre reseau domestique de confiance.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0windows\Studio-Maison.ps1"
set "RESULTAT=%ERRORLEVEL%"
if not "%RESULTAT%"=="0" echo Si Windows bloque le script, consultez LIRE-AVANT.txt. Ne desactivez pas la securite de Windows.
pause
exit /b %RESULTAT%
