@echo off
setlocal
cd /d "%~dp0"

set "SCRIPT=%~dp0scripts\stop_app.ps1"

if not exist "%SCRIPT%" (
  echo Stop script was not found: "%SCRIPT%"
  pause
  exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" %*
pause
