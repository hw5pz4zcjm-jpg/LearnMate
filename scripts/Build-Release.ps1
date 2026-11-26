# Requires PowerShell 7, Git and a Linux amd64 Docker engine. Run from a clean checkout.
[CmdletBinding()]
param([switch] $IncludeAi)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
. (Join-Path $root 'release/Common.ps1')
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Write-Manifest($Destination, $Folder, $Files, $Images) {
    $fileHashes = [ordered]@{}
    foreach ($file in $Files) {
        $fileHashes[$file] = (Get-FileHash -LiteralPath (Join-Path $Folder $file)).Hash.ToLowerInvariant()
    }
    $imageIds = [ordered]@{}
    foreach ($image in $Images) {
        $imageIds[$image] = Invoke-Docker image inspect --platform linux/amd64 --format '{{.Id}}' $image
    }
    [ordered]@{ tag = $tag; commit = $commit; files = $fileHashes; images = $imageIds } |
        ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Destination -Encoding utf8NoBOM
}

function Write-Zip($Source, $Destination) {
    [IO.Compression.ZipFile]::CreateFromDirectory($Source, "$Destination.part", [IO.Compression.CompressionLevel]::Fastest, $false)
    Move-Item -LiteralPath "$Destination.part" -Destination $Destination
}

Push-Location -LiteralPath $root
try {
    $status = git status --porcelain
    if ($LASTEXITCODE -ne 0 -or $status) { throw 'Commit the release source before packaging.' }
    $commit = git rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or $commit -cnotmatch '^[a-f0-9]{40}$') { throw 'Cannot identify the source commit.' }
    $tag = '0.1.0-' + $commit.Substring(0, 8)
    Test-Docker
    $out = Join-Path $root ('releases/LearnMate-' + $tag)
    if (Test-Path -LiteralPath $out) { throw "Release directory already exists: $out" }
    $staging = Join-Path $root ('.cache/release/build-' + [Guid]::NewGuid().ToString('N'))
    $base = Join-Path $staging 'base'
    $model = Join-Path $staging 'ai/models'
    New-Item -ItemType Directory -Path $out, $base | Out-Null

    foreach ($service in @('api', 'web')) {
        Invoke-Docker build --platform linux/amd64 --provenance=false -f "release/Dockerfile.$service" -t "learnmate-${service}:$tag" .
    }
    $databaseImage = 'pgvector/pgvector:pg17@sha256:ac08538c6f8b9904c33c8224c5e5706dbe760aca29db1d096972b4052c22a75d'
    & docker.exe image inspect $databaseImage --format '{{.Id}}' 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { Invoke-Docker pull --platform linux/amd64 $databaseImage }
    Invoke-Docker tag $databaseImage "learnmate-db:$tag"
    $images = @("learnmate-api:$tag", "learnmate-web:$tag", "learnmate-db:$tag")
    Invoke-Docker save --platform linux/amd64 --output (Join-Path $base 'images.tar') @images

    $files = @('Common.ps1', 'Start-LearnMate.ps1', 'Stop-LearnMate.ps1', 'Start-LearnMate.cmd',
               'Stop-LearnMate.cmd', 'compose.yaml', 'START-HERE.md')
    foreach ($name in $files) { Copy-Item -LiteralPath (Join-Path $root "release/$name") -Destination $base }
    $sourceZip = Join-Path $base 'source.zip'
    git archive --format=zip --output=$sourceZip HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Source archive failed.' }
    $sourceArchive = [IO.Compression.ZipFile]::Open($sourceZip, [IO.Compression.ZipArchiveMode]::Update)
    try {
        $course = Get-Content -LiteralPath 'datasets/course.json' -Raw | ConvertFrom-Json
        $banking = Get-Content -LiteralPath 'datasets/banking77.json' -Raw | ConvertFrom-Json
        $offlineFiles = @('.cache/hf-course/LICENSE')
        $offlineFiles += $course.files | ForEach-Object { '.cache/hf-course/' + $_.path.Replace('/', '_') }
        $offlineFiles += $banking.files.PSObject.Properties | ForEach-Object { '.cache/banking77/' + $_.Name.Replace('/', '_') }
        foreach ($path in $offlineFiles) {
            [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($sourceArchive, (Join-Path $root $path), $path) | Out-Null
        }
    } finally { $sourceArchive.Dispose() }
    Write-Manifest (Join-Path $base 'release.json') $base ($files + 'source.zip' + 'images.tar') $images
    Write-Zip $base (Join-Path $out 'LearnMate-Cloud-Windows-x64.zip')

    if ($IncludeAi) {
        $modelMeta = Get-Content -LiteralPath 'datasets/personalization-model.json' -Raw | ConvertFrom-Json
        $weightsName = 'qwen3-4b-instruct-2507-q4_k_m.gguf'
        $weightsPath = Join-Path $root ".cache/models/$weightsName"
        if ((Get-Item -LiteralPath $weightsPath).Length -ne $modelMeta.bytes -or
            (Get-FileHash -LiteralPath $weightsPath).Hash -ne $modelMeta.sha256) {
            throw 'Model weights do not match datasets/personalization-model.json.'
        }
        New-Item -ItemType Directory -Path $model | Out-Null
        Copy-Item -LiteralPath $weightsPath -Destination $model
        $modelUpstream = 'ghcr.io/ggml-org/llama.cpp:server@sha256:8088e24a4a458a35eea1b6b9e9c333876da2a0cf4c77ca8e79fcab7cc4a097c8'
        & docker.exe image inspect $modelUpstream --format '{{.Id}}' 2>$null | Out-Null
        if ($LASTEXITCODE -ne 0) { Invoke-Docker pull --platform linux/amd64 $modelUpstream }
        Invoke-Docker tag $modelUpstream "learnmate-model:$tag"
        Invoke-Docker save --platform linux/amd64 --output (Join-Path $model 'model-image.tar') "learnmate-model:$tag"
        Copy-Item -LiteralPath 'release/AI-NOTICES.md', 'release/llama.cpp-LICENSE.txt' -Destination $model
        Copy-Item -LiteralPath 'release/compose.local-model.yaml' -Destination $model
        Copy-Item -LiteralPath 'datasets/open-bank/licenses/Apache-2.0.txt' -Destination (Join-Path $model 'Qwen-Apache-2.0.txt')
        $modelMeta.runtime = 'llama.cpp b12723 Linux amd64 CPU'
        $modelMeta | ConvertTo-Json -Depth 4 |
            Set-Content -LiteralPath (Join-Path $model 'personalization-model.json') -Encoding utf8NoBOM
        $modelFiles = Get-ChildItem -LiteralPath $model -File | ForEach-Object { 'models/' + $_.Name }
        $modelRoot = Split-Path -Parent $model
        Copy-Item -LiteralPath 'release/Start-with-AI.cmd' -Destination $modelRoot
        Write-Manifest (Join-Path $model 'model-release.json') $modelRoot ($modelFiles + 'Start-with-AI.cmd') @("learnmate-model:$tag")
        Write-Zip $modelRoot (Join-Path $out 'LearnMate-AI-CPU-x64.zip')
    }
    Copy-Item -LiteralPath 'release/START-HERE.md' -Destination $out
    Get-ChildItem -LiteralPath $out -Filter '*.zip' -File | ForEach-Object {
        (Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant() + '  ' + $_.Name
    } | Set-Content -LiteralPath (Join-Path $out 'SHA256SUMS.txt') -Encoding ascii
    Get-ChildItem -LiteralPath $out -File | Select-Object Name, Length
    $stagingRoot = (Resolve-Path -LiteralPath (Join-Path $root '.cache/release')).Path
    $resolvedStaging = (Resolve-Path -LiteralPath $staging).Path
    if ($resolvedStaging.StartsWith($stagingRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        Remove-Item -LiteralPath $resolvedStaging -Recurse -Force
    }
} finally { Pop-Location }
