@echo off
setlocal
cd /d "%~dp0\.."

if not exist ".venv\Scripts\python.exe" (
    echo Ambiente virtual nao encontrado.
    echo Execute: python -m venv .venv
    exit /b 1
)

".venv\Scripts\python.exe" scripts\healthcheck.py
if errorlevel 1 exit /b 1

".venv\Scripts\python.exe" run.py
