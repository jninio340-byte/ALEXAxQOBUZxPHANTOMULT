@echo off
setlocal
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0windows\Demarrage-Alexa.ps1" -Desactiver
set "resultat=%errorlevel%"
pause
exit /b %resultat%
