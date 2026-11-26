[CmdletBinding()]
param([ValidateRange(1, 65535)][int] $Port, [switch] $Ai, [switch] $NoBrowser)

. (Join-Path $PSScriptRoot 'Common.ps1')
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'release.json') -Raw | ConvertFrom-Json
$overlay = Join-Path $PSScriptRoot 'models/compose.local-model.yaml'
if ($Ai) {
    $modelManifestPath = Join-Path $PSScriptRoot 'models/model-release.json'
    if (!(Test-Path -LiteralPath $modelManifestPath -PathType Leaf)) { throw 'Extract the matching LearnMate AI ZIP into this folder first.' }
    $modelManifest = Get-Content -LiteralPath $modelManifestPath -Raw | ConvertFrom-Json
    if ($modelManifest.tag -cne $manifest.tag) { throw 'AI package version does not match this release.' }
    Assert-PackageFiles $modelManifest
}
Assert-PackageFiles $manifest
Test-Docker
$state = Read-ReleaseState -Create -Port $Port
$requestedPort = if ($Port) { $Port } else { $state.port }
Initialize-Compose $manifest $state $Ai.IsPresent
$mapping = Invoke-DockerProbe @ComposeArgs port web 3100
if ($mapping -notcontains "127.0.0.1:$requestedPort" -and !(Test-ReleasePort $requestedPort)) {
    if ($Port) { throw "Port $Port is busy. Run Start-LearnMate.cmd without -Port to select a free one." }
    $available = $null
    for ($candidate = $requestedPort + 1; $candidate -le [Math]::Min(65535, $requestedPort + 20); $candidate++) {
        if (Test-ReleasePort $candidate) { $available = $candidate; break }
    }
    if (!$available) { throw 'No nearby port is available. Use Start-LearnMate.cmd -Port 3310 or choose another free port.' }
    Write-Host "Port $requestedPort is busy. Using $available."
    $requestedPort = $available
}
Confirm-Images $manifest 'images.tar'
if ($Ai) { Confirm-Images $modelManifest 'models/model-image.tar' }
$env:WEB_PORT = [string]$requestedPort
$url = "http://127.0.0.1:$requestedPort"
try {
    if (!$Ai -and (Test-Path -LiteralPath $overlay -PathType Leaf)) {
        Invoke-Docker @ComposeArgs --file $overlay --profile ai stop model
    }
    Invoke-Docker @ComposeArgs up --detach --no-build --pull never --wait --wait-timeout 150 db init api web
    if ($Ai) {
        Invoke-Docker @ComposeArgs --profile ai up --detach --no-deps --no-build --pull never model
        $deadline = [DateTime]::UtcNow.AddSeconds(120)
        $modelReady = $false
        do {
            $probeModel = Invoke-DockerProbe @ComposeArgs exec -T api python -c "import json,urllib.request; assert 'learnmate-personalizer' in [m['id'] for m in json.load(urllib.request.urlopen('http://127.0.0.1:8080/v1/models',timeout=2))['data']]; print('ready')"
            $modelReady = $probeModel -contains 'ready'
            if (!$modelReady) { Start-Sleep -Seconds 2 }
        } until ($modelReady -or [DateTime]::UtcNow -ge $deadline)
        if (!$modelReady) { throw 'Local model failed to start. Run docker logs on the LearnMate model container for details.' }
    }
    $health = Invoke-RestMethod -Uri "$url/api/health" -TimeoutSec 8
    $expectedMode = if ($Ai) { 'LOCAL' } else { 'DEMO' }
    if ($health.database -ne 'ready' -or $health.model -ne $expectedMode) { throw 'Unexpected LearnMate API health response.' }
    $state.port = $requestedPort
    $state | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot '.release-state.json') -Encoding UTF8
} catch {
    & docker.exe @ComposeArgs --profile ai ps -a | Out-Host
    & docker.exe @ComposeArgs --profile ai logs --tail 20 init api web | Out-Host
    throw
}
Write-Host "LearnMate: $url   Database: $($health.database)"
if (!$Ai) { Write-Host 'For cloud AI, sign in and open AI Settings.' }
if (!$NoBrowser) { Start-Process $url }
