@echo off
setlocal
cd /d "%~dp0"
echo BeyondSyntax Telegram rehearsal only. Instagram stays off.
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if not exist ".venv\Scripts\python.exe" goto fail
".venv\Scripts\python.exe" -m pip install -r requirements-post.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" telegram_trial.py
if errorlevel 1 goto fail
pause
exit /b 0
:fail
echo Check the error above. Use Python 3.12 or newer and a dedicated bot.
pause
exit /b 1
