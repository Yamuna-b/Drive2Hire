param([string]$Boards='stripe',[string]$LeverBoards='palantir')
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$Python=Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$env:PYTHONPATH="$PWD\.runtime-test-packages;$PWD"
$env:PYTHONUTF8='1'
$env:OPPORTUNITY_GREENHOUSE_BOARDS=$Boards
$env:OPPORTUNITY_LEVER_BOARDS=$LeverBoards
& $Python -m alembic upgrade head
if($LASTEXITCODE -ne 0){throw 'Apply the database migration before starting discovery.'}
Write-Host 'Public job discovery worker running. Ctrl+C stops refreshing.'
& $Python -m backend.opportunity_worker
