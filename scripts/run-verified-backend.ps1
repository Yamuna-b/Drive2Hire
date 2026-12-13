param([int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path $PSScriptRoot -Parent
Set-Location $ProjectRoot
$Python = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$Packages = Join-Path $ProjectRoot '.runtime-test-packages'
if (!(Test-Path -LiteralPath $Python) -or !(Test-Path -LiteralPath $Packages)) {
    throw 'Verified workspace runtime is unavailable. Create a Python virtual environment and install backend/requirements.txt.'
}
$env:PYTHONPATH = "$Packages;$ProjectRoot"
$env:PYTHONUTF8 = '1'
# Start only the existing loopback development cluster when .env explicitly selects it.
$LocalConfig = if (Test-Path -LiteralPath '.env') { Get-Content -LiteralPath '.env' -Raw } else { '' }
if ($LocalConfig -match '127\.0\.0\.1:55432/drive2hire') {
    $PgControl = 'C:\Program Files\PostgreSQL\18\bin\pg_ctl.exe'
    $PgData = Join-Path $ProjectRoot 'tmp\pg-test'
    if (!(Test-Path -LiteralPath $PgControl) -or !(Test-Path -LiteralPath $PgData)) { throw 'Local development database is missing.' }
    & $PgControl -D $PgData status *> $null
    if ($LASTEXITCODE -ne 0) {
        & $PgControl -D $PgData -l (Join-Path $ProjectRoot 'tmp\postgres-dev.log') -o '-h 127.0.0.1 -p 55432' -w start
        if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL could not start.' }
    }
}
& $Python -m alembic upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }
Write-Host "Drive2Hire: http://127.0.0.1:$Port/app/focusbar.html"
& $Python -m uvicorn backend.main:app --host 127.0.0.1 --port $Port --no-access-log
