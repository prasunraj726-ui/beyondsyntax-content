@echo off
title BeyondSyntax setup
cd /d "%~dp0"
echo ============================================================
echo  BeyondSyntax content agent - one-click setup
echo ============================================================
echo.

rem ---- 1. Python 3.10+ (uses the "py" launcher to avoid the Microsoft Store stub)
set "PY="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul && set "PY=python"
if not defined PY (
  echo [1/4] Installing Python 3.12 ... accept any Windows prompt that appears.
  winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements
  py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul && set "PY=py -3"
)
if not defined PY (
  echo.
  echo Python was installed but this window can't see it yet.
  echo Close this window and double-click SETUP_WINDOWS.bat again.
  pause
  exit /b 1
)
echo [1/4] Python OK:
%PY% --version

rem ---- 2. Git
where git >nul 2>nul
if errorlevel 1 (
  echo [2/4] Installing Git ... accept any Windows prompt that appears.
  winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
  echo Git installed. It will work in new windows.
) else (
  echo [2/4] Git OK:
  git --version
)

rem ---- 3. Project packages in a private environment (.venv)
echo [3/4] Installing project packages (1-2 minutes the first time) ...
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt --quiet
if errorlevel 1 (
  echo Package install failed. Check your internet connection and run this file again.
  pause
  exit /b 1
)

rem ---- 4. Test: render the sample episode and open it
echo [4/4] Drawing the sample episode ...
".venv\Scripts\python.exe" run.py dsa render examples\dsa_002_find_duplicate.json
if errorlevel 1 (
  echo The test render failed. Send the message above to Claude.
  pause
  exit /b 1
)
start "" "output\dsa\002-find-the-duplicate"
echo.
echo ============================================================
echo  All set. The sample slides just opened in a folder window.
echo  Next: create your GitHub repository, then double-click
echo  CONNECT_GITHUB.bat
echo ============================================================
pause
