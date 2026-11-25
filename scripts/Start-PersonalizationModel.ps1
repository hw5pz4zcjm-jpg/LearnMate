param([switch]$DownloadOnly)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtime = Join-Path $projectRoot '.cache/llama-b12651-cuda'
$weights = Join-Path $projectRoot '.cache/models/qwen3-4b-instruct-2507-q4_k_m.gguf'
New-Item -ItemType Directory -Force -Path $runtime, (Split-Path -Parent $weights) | Out-Null
function Get-PinnedModelFile([string]$Url, [string]$Destination, [string]$Digest) {
    if (!(Test-Path -LiteralPath $Destination)) {
        Write-Output "Downloading $([IO.Path]::GetFileName($Destination))"
        curl.exe --fail --location --range 0- --connect-timeout 20 --max-time 1800 --retry 0 --silent --show-error --output "$Destination.part" $Url
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $Destination" }
        if ((Get-FileHash -LiteralPath "$Destination.part").Hash -ne $Digest) { throw 'Download checksum mismatch' }
        Move-Item -LiteralPath "$Destination.part" -Destination $Destination
    }
    if ((Get-FileHash -LiteralPath $Destination).Hash -ne $Digest) { throw 'Cached file checksum mismatch' }
    Write-Output "Verified $([IO.Path]::GetFileName($Destination))"
}
Get-PinnedModelFile 'https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf?download=true' $weights '3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597'
$server = Join-Path $runtime 'llama-server.exe'
if (!(Test-Path -LiteralPath $server)) {
    $binary = Join-Path $runtime 'llama-cuda.zip'
    $cuda = Join-Path $runtime 'cudart.zip'
    Get-PinnedModelFile 'https://github.com/ggml-org/llama.cpp/releases/download/b12651/llama-b12651-bin-win-cuda-12.4-x64.zip?download=1&source=learnmate-full' $binary '1a6c090f76fab41260b5b7597c6fb1add1fad2efaac692ae2673a22366220a29'
    Get-PinnedModelFile 'https://github.com/ggml-org/llama.cpp/releases/download/b12651/cudart-llama-bin-win-cuda-12.4-x64.zip?download=1&source=learnmate-full' $cuda '8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6'
    Expand-Archive -LiteralPath $binary -DestinationPath $runtime -Force
    Expand-Archive -LiteralPath $cuda -DestinationPath $runtime -Force
}
if ($DownloadOnly) { return }
$listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8086 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if (!$listener) {
    if (!(Get-Command nvidia-smi -ErrorAction SilentlyContinue)) { throw 'An NVIDIA GPU is required for this profile.' }
    $availableVram = [int]((nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | Select-Object -First 1).Trim())
    if ($availableVram -lt 3300) { throw "Insufficient free VRAM: $availableVram MiB" }
    $arguments = @('--model', ('"' + $weights + '"'), '--host', '127.0.0.1', '--port', '8086', '--threads', '4', '--ctx-size', '4096', '--parallel', '1', '--alias', 'learnmate-personalizer', '--n-gpu-layers', '99')
    Start-Process $server -ArgumentList $arguments -WorkingDirectory $runtime -WindowStyle Hidden -RedirectStandardOutput (Join-Path $projectRoot '.cache/personalizer.log') -RedirectStandardError (Join-Path $projectRoot '.cache/personalizer-error.log')
}
for ($attempt = 0; $attempt -lt 60; $attempt++) {
    try {
        $models = Invoke-RestMethod 'http://127.0.0.1:8086/v1/models' -TimeoutSec 2
        if ('learnmate-personalizer' -notin $models.data.id) { throw 'Unexpected model on port 8086' }
        Write-Output 'Local 4B personalizer ready on 127.0.0.1:8086'
        return
    } catch {
        if ($attempt -eq 59) { throw 'Personalizer failed to start; inspect .cache/personalizer-error.log' }
        Start-Sleep -Milliseconds 500
    }
}
