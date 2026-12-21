@echo off
setlocal
cd /d "%~dp0"
py -3 -c "import sys; sys.exit(not sys.version_info[:2] >= (3, 11))" >nul 2>nul
if not errorlevel 1 (
    py -3 -B pilote\simulateur.py
    goto fin
)
python -c "import sys; sys.exit(not sys.version_info[:2] >= (3, 11))" >nul 2>nul
if not errorlevel 1 (
    python -B pilote\simulateur.py
    goto fin
)
echo Python 3.11 ou plus recent est necessaire. Consultez https://www.python.org/downloads/
pause
exit /b 1
:fin
if errorlevel 1 pause
