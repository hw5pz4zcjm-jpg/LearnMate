[CmdletBinding()]
param([ValidateRange(1, 65535)][int] $Port, [switch] $Ai, [switch] $NoBrowser)

. (Join-Path $PSScriptRoot 'Common.ps1')
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'release.json') -Raw | ConvertFrom-Json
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
$mapping = & docker.exe @ComposeArgs port web 3100 2>$null
if ($LASTEXITCODE -ne 0 -or $mapping -notcontains "127.0.0.1:$requestedPort") {
    $probe = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, $requestedPort)
    try { $probe.Start() }
    catch { throw "Port $requestedPort is busy. Use Start-LearnMate.cmd -Port 3310 or choose another free port." }
    finally { $probe.Stop() }
}
Confirm-Images $manifest 'images.tar'
if ($Ai) { Confirm-Images $modelManifest 'models/model-image.tar' }
$env:WEB_PORT = [string]$requestedPort
$url = "http://127.0.0.1:$requestedPort"
try {
    if (!$Ai) { Invoke-Docker @ComposeArgs --profile ai stop model }
    Invoke-Docker @ComposeArgs up --detach --no-build --pull never --wait --wait-timeout 150 db init api web
    if ($Ai) {
        Invoke-Docker @ComposeArgs --profile ai up --detach --no-deps --no-build --pull never model
        $deadline = [DateTime]::UtcNow.AddSeconds(120)
        $modelReady = $false
        do {
            $probeModel = & docker.exe @ComposeArgs exec -T api python -c "import json,urllib.request; assert 'learnmate-personalizer' in [m['id'] for m in json.load(urllib.request.urlopen('http://127.0.0.1:8080/v1/models',timeout=2))['data']]" 2>$null
            $modelReady = $LASTEXITCODE -eq 0
            if (!$modelReady) { Start-Sleep -Seconds 2 }
        } until ($modelReady -or [DateTime]::UtcNow -ge $deadline)
        if (!$modelReady) { throw 'Local model failed to start. Run docker logs on the LearnMate model container for details.' }
    }
    $health = Invoke-RestMethod -Uri "$url/api/health" -TimeoutSec 8
    if ($health.database -ne 'ready' -or $health.model -ne $env:MODEL_MODE) { throw 'Unexpected LearnMate API health response.' }
    $state.port = $requestedPort
    $state | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $PSScriptRoot '.release-state.json') -Encoding UTF8
} catch {
    & docker.exe @ComposeArgs --profile ai ps -a | Out-Host
    & docker.exe @ComposeArgs --profile ai logs --tail 20 init api web | Out-Host
    throw
}
Write-Host "LearnMate: $url   Database: $($health.database)   Mode: $($health.model)"
if (!$NoBrowser) { Start-Process $url }
