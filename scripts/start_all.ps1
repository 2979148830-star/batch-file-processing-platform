param(
  [int]$BackendPort = 8000,
  [int]$FrontendPort = 5173
)

$ErrorActionPreference = "Stop"
$BackendScript = Join-Path $PSScriptRoot "start_backend.ps1"
$FrontendScript = Join-Path $PSScriptRoot "start_frontend.ps1"

Start-Process powershell -ArgumentList @(
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-File", $BackendScript,
  "-Port", $BackendPort
)

Start-Sleep -Seconds 2

Start-Process powershell -ArgumentList @(
  "-NoExit",
  "-ExecutionPolicy", "Bypass",
  "-File", $FrontendScript,
  "-Port", $FrontendPort,
  "-ApiBase", "http://127.0.0.1:$BackendPort"
)

Write-Host "后端: http://127.0.0.1:$BackendPort"
Write-Host "前端: http://127.0.0.1:$FrontendPort"
