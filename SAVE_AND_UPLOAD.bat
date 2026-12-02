@echo off
title BeyondSyntax - save and upload
cd /d "%~dp0"
set "MSG=%~1"
if "%MSG%"=="" set /p MSG=Short description of this change (e.g. Schedule #001):
if "%MSG%"=="" set "MSG=Update"
git add -A
git status --short | findstr /i /c:".env" | findstr /v /i /c:".env.example" >nul
if not errorlevel 1 (
  echo STOP: .env is about to be uploaded. Nothing was sent. Ask Claude for help.
  pause
  exit /b 1
)
git commit -m "%MSG%"
echo Getting the latest schedule from GitHub ...
git pull --rebase --autostash
echo Uploading ...
git push
if errorlevel 1 (
  echo Upload failed. Send a screenshot of this window to Claude.
  pause
  exit /b 1
)
echo.
echo Done - GitHub has your changes.
pause
