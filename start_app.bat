@echo off
setlocal
cd /d "%~dp0"

set "SCRIPT=%~dp0scripts\start_app.ps1"

echo Starting Batch File Processing App...

if not exist "%SCRIPT%" (
  echo.
  echo Startup failed: "%SCRIPT%" was not found.
  echo Please make sure the scripts folder is complete.
  pause
  exit /b 1
)

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" %*
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
  echo.
  echo Startup failed. Check backend\uvicorn.err.log and frontend\vite-dev.err.log for details.
  pause
  exit /b %EXIT_CODE%
)

echo.
echo App started. You can close this window if the browser has opened.
pause
