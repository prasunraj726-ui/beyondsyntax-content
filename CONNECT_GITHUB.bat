@echo off
title BeyondSyntax - upload to GitHub
cd /d "%~dp0"
where git >nul 2>nul
if errorlevel 1 (
  echo Git isn't available in this window. Run SETUP_WINDOWS.bat first, then open this file again.
  pause
  exit /b 1
)
echo ============================================================
echo  Upload this project to your GitHub repository
echo  (create an EMPTY public repo on github.com first)
echo ============================================================
echo.
for /f "delims=" %%n in ('git config --global user.name 2^>nul') do set "GNAME=%%n"
if not defined GNAME (
  set /p GNAME=Your name for commits:
  call git config --global user.name "%%GNAME%%"
)
for /f "delims=" %%e in ('git config --global user.email 2^>nul') do set "GMAIL=%%e"
if not defined GMAIL (
  set /p GMAIL=Your GitHub email:
  call git config --global user.email "%%GMAIL%%"
)
set /p REPO=Paste your repository URL (e.g. https://github.com/you/beyondsyntax-content.git):
if not exist ".git" git init
git add .
echo.
echo Files that will be uploaded (.env with your tokens must NOT be in this list):
git status --short | findstr /i /c:".env" | findstr /v /i /c:".env.example"
if not errorlevel 1 (
  echo STOP: .env is about to be uploaded. Do not continue. Ask Claude for help.
  pause
  exit /b 1
)
echo   OK - .env is excluded.
git commit -m "BeyondSyntax content agent" >nul
git branch -M main
git remote remove origin >nul 2>nul
git remote add origin "%REPO%"
echo.
echo Uploading... a browser window may ask you to log in to GitHub.
git push -u origin main
if errorlevel 1 (
  echo Upload failed. Check the repository URL and that the repo is empty, then try again.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo  Done! Next on github.com, in your repository:
echo   1. Settings ^> Actions ^> General ^> Workflow permissions:
echo      choose "Read and write permissions" and Save
echo   2. Settings ^> Collaborators ^> add your manager
echo ============================================================
pause
