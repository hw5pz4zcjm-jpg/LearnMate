$ErrorActionPreference = 'Stop'

function Invoke-Docker {
    $ErrorActionPreference = 'Continue'
    $PSNativeCommandUseErrorActionPreference = $false
    & docker.exe @args
    if ($LASTEXITCODE -ne 0) { throw "Docker failed ($LASTEXITCODE): $($args[0])" }
}

function Invoke-DockerProbe {
    # Windows PowerShell treats native stderr as an error even when redirected.
    $ErrorActionPreference = 'Continue'
    $PSNativeCommandUseErrorActionPreference = $false
    $output = & docker.exe @args 2>$null
    if ($LASTEXITCODE -eq 0) { return $output }
}

function Test-Docker {
    if (!(Get-Command docker.exe -ErrorAction SilentlyContinue)) { throw 'Install and open Docker Desktop first.' }
    $engine = Invoke-Docker info --format '{{.OSType}}/{{.Architecture}}'
    if ($engine -notin @('linux/x86_64', 'linux/amd64')) { throw 'Use Docker Desktop Linux containers on an x64 computer.' }
    $apiVersion = Invoke-Docker version --format '{{.Server.APIVersion}}'
    if ([version]$apiVersion -lt [version]'1.49') { throw 'Update Docker Desktop. Docker Engine API 1.49 or newer is required.' }
    Invoke-Docker compose version | Out-Host
}

function Read-ReleaseState([switch] $Create, [int] $Port) {
    $path = Join-Path $PSScriptRoot '.release-state.json'
    if (!(Test-Path -LiteralPath $path -PathType Leaf)) {
        if (!$Create) { return }
        $state = @{
            project = 'learnmate-release-' + [Guid]::NewGuid().ToString('N').Substring(0, 12)
            password = [Guid]::NewGuid().ToString('N')
            port = $(if ($Port) { $Port } else { 3100 })
        }
        $file = [IO.File]::Open($path, [IO.FileMode]::CreateNew)
        try {
            $writer = New-Object IO.StreamWriter($file)
            try { $writer.Write(($state | ConvertTo-Json)) } finally { $writer.Dispose() }
        } finally { $file.Dispose() }
    }
    $state = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    if ($state.project -cnotmatch '^learnmate-release-[a-f0-9]{12}$' -or
        $state.password -cnotmatch '^[a-f0-9]{32}$' -or $state.port -lt 1 -or $state.port -gt 65535) {
        throw 'Invalid .release-state.json. Keep the original state to retain access to your learning records.'
    }
    return $state
}

function Initialize-Compose($Manifest, $State, [bool] $Ai) {
    if ($Manifest.tag -cnotmatch '^0\.1\.0-[a-f0-9]{7,12}$') { throw 'Invalid release tag.' }
    $env:LEARNMATE_RELEASE_TAG = $Manifest.tag
    $env:RELEASE_DB_PASSWORD = $State.password
    $env:WEB_PORT = [string]$State.port
    Remove-Item Env:COMPOSE_PROFILES -ErrorAction SilentlyContinue
    $script:ComposeArgs = @('compose', '--project-name', $State.project, '--file', (Join-Path $PSScriptRoot 'compose.yaml'))
    if ($Ai) { $script:ComposeArgs += @('--file', (Join-Path $PSScriptRoot 'models/compose.local-model.yaml')) }
}

function Test-ReleasePort([int] $Port) {
    $listener = New-Object Net.Sockets.TcpListener([Net.IPAddress]::Loopback, $Port)
    try { $listener.Start(); return $true }
    catch [Net.Sockets.SocketException] { return $false }
    finally { $listener.Stop() }
}

function Assert-PackageFiles($Manifest) {
    $sha256 = [Security.Cryptography.SHA256]::Create()
    try {
        foreach ($entry in $Manifest.files.PSObject.Properties) {
            if ($entry.Name -cnotmatch '^[\w./-]+$' -or $entry.Name -match '(^|/)\.\.(/|$)' -or $entry.Name.StartsWith('/')) {
                throw 'Invalid path in release manifest.'
            }
            $file = Join-Path $PSScriptRoot $entry.Name
            if (!(Test-Path -LiteralPath $file -PathType Leaf)) {
                throw "Missing or damaged release file: $($entry.Name)"
            }
            $stream = [IO.File]::OpenRead($file)
            try { $hash = [BitConverter]::ToString($sha256.ComputeHash($stream)).Replace('-', '') }
            finally { $stream.Dispose() }
            if ($hash -ne $entry.Value) { throw "Missing or damaged release file: $($entry.Name)" }
        }
    } finally { $sha256.Dispose() }
}

function Confirm-Images($Manifest, [string] $Archive) {
    $images = $Manifest.images.PSObject.Properties
    $load = $false
    foreach ($entry in $images) {
        $imageId = Invoke-DockerProbe image inspect --platform linux/amd64 --format '{{.Id}}' $entry.Name
        if ($imageId -ne $entry.Value) { $load = $true; break }
    }
    if ($load) { Invoke-Docker load --input (Join-Path $PSScriptRoot $Archive) | Out-Host }
    foreach ($entry in $images) {
        if ((Invoke-Docker image inspect --platform linux/amd64 --format '{{.Id}}' $entry.Name) -ne $entry.Value) {
            throw "Image checksum mismatch: $($entry.Name)"
        }
    }
}
