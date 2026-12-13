@echo off
setlocal
set "PYTHONPATH=%~dp0clients\textual"
"%~dp0.venv\Scripts\python.exe" -m cdesk
