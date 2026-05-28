param(
  [int]$BackendPort = 8000,
  [int]$FrontendPort = 5173,
  [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$RuntimeDir = Join-Path $Root ".runtime"
$RuntimeFile = Join-Path $RuntimeDir "app.json"
$Venv = Join-Path $Backend ".venv"
$Python = Join-Path $Venv "Scripts\python.exe"
$Requirements = Join-Path $Backend "requirements.txt"
$BackendOut = Join-Path $Backend "uvicorn.out.log"
$BackendErr = Join-Path $Backend "uvicorn.err.log"
$FrontendOut = Join-Path $Frontend "vite-dev.out.log"
$FrontendErr = Join-Path $Frontend "vite-dev.err.log"

function Assert-Command {
  param(
    [string]$Command,
    [string]$InstallHint
  )
  if (!(Get-Command $Command -ErrorAction SilentlyContinue)) {
    throw "$Command was not found. $InstallHint"
  }
}

function Test-PortOpen {
  param([int]$Port)
  $connection = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  return $null -ne $connection
}

function Find-FreePort {
  param([int]$StartPort)
  $port = $StartPort
  while (Test-PortOpen -Port $port) {
    $port += 1
  }
  return $port
}

function Test-HttpOk {
  param([string]$Url)
  try {
    $client = New-Object System.Net.WebClient
    $client.Encoding = [System.Text.Encoding]::UTF8
    $null = $client.DownloadString($Url)
    return $true
  }
  catch {
    return $false
  }
  finally {
    if ($client) {
      $client.Dispose()
    }
  }
}

function Test-FrontendApp {
  param([string]$Url)
  try {
    $client = New-Object System.Net.WebClient
    $client.Encoding = [System.Text.Encoding]::UTF8
    $content = $client.DownloadString($Url)
    return ($content -like "*/src/main.js*" -or $content -like "*@vite/client*")
  }
  catch {
    return $false
  }
  finally {
    if ($client) {
      $client.Dispose()
    }
  }
}

function Test-BackendApp {
  param([string]$Url)
  try {
    $client = New-Object System.Net.WebClient
    $client.Encoding = [System.Text.Encoding]::UTF8
    $content = $client.DownloadString("$Url/api/config")
    return $content -like "*supported_uploads*"
  }
  catch {
    return $false
  }
  finally {
    if ($client) {
      $client.Dispose()
    }
  }
}

function Wait-HttpOk {
  param(
    [string]$Url,
    [int]$TimeoutSeconds = 45
  )
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    if (Test-HttpOk -Url $Url) {
      return $true
    }
    Start-Sleep -Milliseconds 700
  }
  return $false
}

function Get-FileHashText {
  param([string]$Path)
  return (Get-FileHash -Algorithm SHA256 -Path $Path).Hash
}

function Ensure-BackendDependencies {
  Assert-Command -Command "python" -InstallHint "Install Python 3.11+ and add it to PATH."

  if (!(Test-Path $Python)) {
    Write-Host "Creating Python virtual environment..."
    python -m venv $Venv
  }

  $stamp = Join-Path $Venv ".requirements.sha256"
  $currentHash = Get-FileHashText -Path $Requirements
  $installedHash = if (Test-Path $stamp) { Get-Content -Raw -Encoding UTF8 $stamp } else { "" }

  if ($installedHash.Trim() -ne $currentHash) {
    Write-Host "Installing backend dependencies..."
    & $Python -m pip install --upgrade pip
    & $Python -m pip install -r $Requirements
    Set-Content -Path $stamp -Value $currentHash -Encoding UTF8
  }
  else {
    Write-Host "Backend dependencies are already installed."
  }
}

function Ensure-FrontendDependencies {
  Assert-Command -Command "node" -InstallHint "Install Node.js LTS and make sure node is available in PATH."
  Assert-Command -Command "npm" -InstallHint "Install Node.js LTS and make sure npm is available in PATH."

  if (!(Test-Path (Join-Path $Frontend "node_modules"))) {
    Write-Host "Installing frontend dependencies..."
    Push-Location $Frontend
    try {
      npm install
    }
    finally {
      Pop-Location
    }
  }
  else {
    Write-Host "Frontend dependencies are already installed."
  }
}

New-Item -ItemType Directory -Path $RuntimeDir -Force | Out-Null
if (Test-Path $RuntimeFile) {
  Remove-Item -LiteralPath $RuntimeFile -Force
}

Ensure-BackendDependencies
Ensure-FrontendDependencies

$BackendProcess = $null
$FrontendProcess = $null
$RequestedBackendUrl = "http://127.0.0.1:$BackendPort"

if (Test-BackendApp -Url $RequestedBackendUrl) {
  $ApiBase = $RequestedBackendUrl
  Write-Host "Backend is already running on $ApiBase."
}
else {
  if (Test-PortOpen -Port $BackendPort) {
    throw "Backend port $BackendPort is occupied by another or older service. Stop that service first, then run this launcher again."
  }
  $ApiBase = "http://127.0.0.1:$BackendPort"

  Write-Host "Starting backend on $ApiBase ..."
  $BackendProcess = Start-Process `
    -FilePath $Python `
    -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$BackendPort") `
    -WorkingDirectory $Backend `
    -WindowStyle Hidden `
    -RedirectStandardOutput $BackendOut `
    -RedirectStandardError $BackendErr `
    -PassThru

  if (!(Wait-HttpOk -Url "$ApiBase/health" -TimeoutSeconds 45) -or !(Test-BackendApp -Url $ApiBase)) {
    throw "Backend did not become ready. See $BackendErr"
  }
}
$FrontendUrl = "http://127.0.0.1:$FrontendPort"

if (Test-FrontendApp -Url $FrontendUrl) {
  Write-Host "Frontend is already running on $FrontendUrl."
}
else {
  if (Test-PortOpen -Port $FrontendPort) {
    throw "Frontend port $FrontendPort is occupied by another service. Stop that service first, then run this launcher again."
  }

  Write-Host "Starting frontend on $FrontendUrl ..."
  $env:VITE_API_BASE = $ApiBase
  $ViteBin = Join-Path $Frontend "node_modules\vite\bin\vite.js"
  if (!(Test-Path $ViteBin)) {
    throw "Vite was not found at $ViteBin. Delete frontend\node_modules and run the launcher again."
  }
  $QuotedViteBin = "`"$ViteBin`""
  $FrontendProcess = Start-Process `
    -FilePath "node.exe" `
    -ArgumentList @($QuotedViteBin, "--host", "0.0.0.0", "--port", "$FrontendPort") `
    -WorkingDirectory $Frontend `
    -WindowStyle Hidden `
    -RedirectStandardOutput $FrontendOut `
    -RedirectStandardError $FrontendErr `
    -PassThru

  if (!(Wait-HttpOk -Url $FrontendUrl -TimeoutSeconds 45)) {
    throw "Frontend did not become ready. See $FrontendErr"
  }
}

$runtime = [ordered]@{
  started_at = (Get-Date).ToString("o")
  backend_url = $ApiBase
  frontend_url = $FrontendUrl
  backend_port = $BackendPort
  frontend_port = $FrontendPort
  backend_pid = if ($BackendProcess) { $BackendProcess.Id } else { $null }
  frontend_pid = if ($FrontendProcess) { $FrontendProcess.Id } else { $null }
}
$runtime | ConvertTo-Json | Set-Content -Path $RuntimeFile -Encoding UTF8

Write-Host ""
Write-Host "Batch File Processing App is ready."
Write-Host "Frontend: $FrontendUrl"
Write-Host "Backend:  $ApiBase"
Write-Host "API docs: $ApiBase/docs"
Write-Host "Stop app: double-click stop_app.bat or 停止应用.bat"
Write-Host ""

if (!$NoBrowser) {
  Start-Process $FrontendUrl
}
