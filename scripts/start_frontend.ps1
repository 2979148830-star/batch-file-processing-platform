param(
  [int]$Port = 5173,
  [string]$ApiBase = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Frontend = Join-Path $Root "frontend"

Push-Location $Frontend
try {
  if (!(Test-Path "node_modules")) {
    npm install
  }
  $env:VITE_API_BASE = $ApiBase
  npm run dev -- --port $Port
}
finally {
  Pop-Location
}
