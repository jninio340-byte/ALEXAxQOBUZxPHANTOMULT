@echo off
setlocal
for %%F in (foyer.html foyer.css foyer.js fr-FR.json) do (
    if not exist "%~dp0pilote\%%F" (
        echo Le fichier pilote\%%F est introuvable. Extrayez tout le projet avant de relancer.
        pause
        exit /b 1
    )
)
start "" "%~dp0pilote\foyer.html"
