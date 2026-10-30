@echo off
REM Study Buddy launcher (Windows). Uses the project virtualenv if present.
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    set PY=.venv\Scripts\python.exe
) else (
    set PY=python
)
%PY% start_services.py
pause
