@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto failed
.venv\Scripts\python -m pip install -r desktop-requirements.txt || goto failed
.venv\Scripts\python -m playwright install chromium || goto failed
.venv\Scripts\python desktop.py || goto failed
exit /b 0
:failed
pause
exit /b 1
