[CmdletBinding()]
param([switch] $LocalModel, [switch] $PersonalizedModel, [switch] $SkipInstall)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $root

function Invoke-Step([scriptblock] $Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $Command" }
}

function Wait-Service($Uri, $Log) {
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        try { return (Invoke-WebRequest -Uri $Uri -TimeoutSec 3) }
        catch {
            if ($attempt -eq 29) { throw "Service did not start. Check $Log. $($_.Exception.Message)" }
            Start-Sleep -Milliseconds 500
        }
    }
}

try {
    foreach ($command in @('uv', 'npm.cmd', 'node.exe', 'docker.exe')) { Get-Command $command | Out-Null }
    if (!(Test-Path -LiteralPath '.env')) { Copy-Item -LiteralPath '.env.example' -Destination '.env' }
    $webPath = Join-Path $root 'apps/web'
    $apiPath = Join-Path $root 'services/api'
    $cache = Join-Path $root '.cache'
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    $env:UV_CACHE_DIR = Join-Path $cache 'uv'
    $env:npm_config_cache = Join-Path $cache 'npm'
    $webLog = Join-Path $cache 'web-error.log'
    $apiLog = Join-Path $cache 'api-error.log'
    $webListener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 3100 -State Listen -ErrorAction SilentlyContinue
    $apiListener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1

    if (!$SkipInstall) {
        if (!$webListener) { Invoke-Step { npm.cmd --prefix apps/web ci --no-audit --no-fund } }
        if (!$apiListener) { Invoke-Step { uv sync --project services/api --locked } }
    }
    if (!(Test-Path -LiteralPath 'apps/web/node_modules/next') -or !(Test-Path -LiteralPath 'services/api/.venv')) {
        throw 'Dependencies are missing. Rerun without -SkipInstall.'
    }
    $null = docker info --format '{{.ServerVersion}}' 2>$null
    if ($LASTEXITCODE) { Invoke-Step { docker desktop start --timeout 45 } }
    Invoke-Step { docker compose up -d --wait }
    Invoke-Step { uv run --directory services/api --locked alembic upgrade head }
    Invoke-Step { uv run --directory services/api --locked python -m app.seed }
    Invoke-Step { uv run --directory services/api --locked python -m app.course }
    Invoke-Step { uv run --directory services/api --locked python -m app.public_bank }
    Invoke-Step { uv run --directory services/api --locked python -m app.curriculum }
    Invoke-Step { uv run --directory services/api --locked python -m app.open_bank }
    Invoke-Step { uv run --directory services/api --locked python -m app.knowledge }
    Invoke-Step { uv run --directory services/api --locked python -m app.evaluation_data }
    Invoke-Step { uv run --directory services/api --locked python -m app.teaching_evaluation ../../datasets/teaching.synthetic.json }

    if ($PersonalizedModel) {
        & (Join-Path $PSScriptRoot 'Start-PersonalizationModel.ps1')
        $env:LEARNMATE_MODEL_MODE = 'LOCAL'
        $env:LEARNMATE_MODEL_PROTOCOL = 'openai-compatible'
        $env:LEARNMATE_MODEL_URL = 'http://127.0.0.1:8086/v1'
        $env:LEARNMATE_MODEL_NAME = 'learnmate-personalizer'
        $env:LEARNMATE_MODEL_REVISION = 'a06e946bb6b655725eafa393f4a9745d460374c9'
        $env:LEARNMATE_PERSONALIZATION_MODEL_URL = $env:LEARNMATE_MODEL_URL
        $env:LEARNMATE_PERSONALIZATION_MODEL_NAME = $env:LEARNMATE_MODEL_NAME
        $env:LEARNMATE_PERSONALIZATION_MODEL_REVISION = $env:LEARNMATE_MODEL_REVISION
        if ($apiListener) {
            $owner = Get-CimInstance Win32_Process -Filter "ProcessId=$($apiListener.OwningProcess)"
            $logged = Select-String -LiteralPath $apiLog -Pattern 'Started server process' -ErrorAction SilentlyContinue
            if ($owner.CommandLine -notmatch 'uvicorn app\.main:app' -or $logged.Line -notmatch "\[$($owner.ProcessId)\]") { throw 'Unexpected API process; stop it explicitly before changing model profile.' }
            Stop-Process -Id $owner.ProcessId
            $apiListener = $null
        }
    } elseif ($LocalModel) {
        & (Join-Path $PSScriptRoot 'Start-LocalModel.ps1')
        $env:LEARNMATE_MODEL_MODE = 'LOCAL'
        $env:LEARNMATE_MODEL_PROTOCOL = 'openai-compatible'
        $env:LEARNMATE_MODEL_URL = 'http://127.0.0.1:8085/v1'
        $env:LEARNMATE_MODEL_NAME = 'learnmate-qwen'
        $env:LEARNMATE_MODEL_REVISION = '9217f5db79a29953eb74d5343926648285ec7e67'
        if ($apiListener) {
            $existing = Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 4
            if ($existing.model -ne 'LOCAL') {
                $owner = Get-CimInstance Win32_Process -Filter "ProcessId=$($apiListener.OwningProcess)"
                $logged = Select-String -LiteralPath $apiLog -Pattern 'Started server process'
                if ($owner.CommandLine -notmatch 'uvicorn app\.main:app' -or $logged.Line -notmatch "\[$($owner.ProcessId)\]") {
                    throw 'Port 8000 is occupied by a process outside this LearnMate launch.'
                }
                Stop-Process -Id $owner.ProcessId
                $apiListener = $null
            }
        }
    }
    if (!$apiListener) {
        $python = Join-Path $apiPath '.venv/Scripts/python.exe'
        Start-Process $python -ArgumentList @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000') `
            -WorkingDirectory $apiPath -WindowStyle Hidden -RedirectStandardOutput (Join-Path $cache 'api.log') `
            -RedirectStandardError $apiLog
    }
    $health = (Wait-Service 'http://127.0.0.1:8000/api/health' $apiLog).Content | ConvertFrom-Json
    if ($health.database -ne 'ready') { throw 'LearnMate database is not ready.' }
    if ($PersonalizedModel) {
        $oldListener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8085 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($oldListener) {
            $oldModel = Get-CimInstance Win32_Process -Filter "ProcessId=$($oldListener.OwningProcess)"
            if ($oldModel.CommandLine -like "*$root*" -and $oldModel.CommandLine -like '*qwen2.5-0.5b-instruct-q4_k_m.gguf*' -and $oldModel.CommandLine -like '*--alias learnmate-qwen*') { Stop-Process -Id $oldModel.ProcessId }
        }
    }


    if (!$webListener) {
        Start-Process node.exe -ArgumentList @('node_modules/next/dist/bin/next', 'dev', '--hostname', '127.0.0.1', '--port', '3100') `
            -WorkingDirectory $webPath -WindowStyle Hidden -RedirectStandardOutput (Join-Path $cache 'web.log') `
            -RedirectStandardError $webLog
    }
    $web = Wait-Service 'http://127.0.0.1:3100/' $webLog
    if ($web.Content -notmatch 'LearnMate') { throw 'Port 3100 did not return LearnMate.' }
    "LearnMate: http://127.0.0.1:3100/ | Database: $($health.database) | Model: $($health.model)"
} finally {
    Pop-Location
}
