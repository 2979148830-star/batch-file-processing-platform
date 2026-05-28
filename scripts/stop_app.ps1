$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Root = Split-Path -Parent $PSScriptRoot
$RuntimeFile = Join-Path $Root ".runtime\app.json"

if (!(Test-Path $RuntimeFile)) {
  Write-Host "No runtime file found. The app may not have been started by start_app.bat."
  exit 0
}

$runtime = Get-Content -Raw -Encoding UTF8 $RuntimeFile | ConvertFrom-Json

function Stop-ProcessTree {
  param([int]$RootProcessId)

  $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$RootProcessId" -ErrorAction SilentlyContinue
  foreach ($child in $children) {
    Stop-ProcessTree -RootProcessId $child.ProcessId
  }

  $process = Get-Process -Id $RootProcessId -ErrorAction SilentlyContinue
  if ($process) {
    Write-Host "Stopping process $RootProcessId ..."
    Stop-Process -Id $RootProcessId -Force
  }
}

function Stop-ListenerOnPort {
  param([int]$Port)
  $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
  foreach ($connection in $connections) {
    Stop-ProcessTree -RootProcessId $connection.OwningProcess
  }
}

$pids = @($runtime.frontend_pid, $runtime.backend_pid) | Where-Object { $_ }

foreach ($processId in $pids) {
  $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
  if ($process) {
    Stop-ProcessTree -RootProcessId $processId
  }
}

if ($runtime.frontend_pid -and $runtime.frontend_port) {
  Stop-ListenerOnPort -Port ([int]$runtime.frontend_port)
}

if ($runtime.backend_pid -and $runtime.backend_port) {
  Stop-ListenerOnPort -Port ([int]$runtime.backend_port)
}

Remove-Item -LiteralPath $RuntimeFile -Force
Write-Host "Batch File Processing App has been stopped."
