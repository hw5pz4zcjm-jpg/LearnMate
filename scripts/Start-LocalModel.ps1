# Start pinned CPU inference on the loopback interface.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Get-PinnedFile($Url, $Path, $Digest) {
    if (!(Test-Path -LiteralPath $Path -PathType Leaf)) {
        $partial = "$Path.part"
        curl.exe --fail --location --silent --show-error --max-time 420 --output $partial $Url
        if ($LASTEXITCODE) { throw "Download failed: $Url" }
        if ((Get-FileHash -LiteralPath $partial).Hash -ne $Digest) { throw "Checksum mismatch: $partial" }
        Move-Item -LiteralPath $partial -Destination $Path
    }
    if ((Get-FileHash -LiteralPath $Path).Hash -ne $Digest) { throw "Checksum mismatch: $Path" }
}

$runtime = Join-Path $root '.cache/llama-b12651'
$weights = Join-Path $root '.cache/models/qwen2.5-0.5b-instruct-q4_k_m.gguf'
$zip = Join-Path $runtime 'win-cpu-x64.zip'
$server = Join-Path $runtime 'llama-server.exe'
$log = Join-Path $root '.cache/model-error.log'
$listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8085 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1
if (!$listener) {
    New-Item -ItemType Directory -Force -Path $runtime, (Split-Path -Parent $weights) | Out-Null
    Get-PinnedFile 'https://github.com/ggml-org/llama.cpp/releases/download/b12651/llama-b12651-bin-win-cpu-x64.zip' $zip 'b2d794fa7587aba29f654d717ff9b73e31caeabf50a7766692903008bbe0855d'
    Get-PinnedFile 'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf' $weights '74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db'
    if (!(Test-Path -LiteralPath $server)) { Expand-Archive -LiteralPath $zip -DestinationPath $runtime }
    $quotedWeights = '"' + $weights + '"'
    Start-Process $server -ArgumentList @('--model', $quotedWeights, '--host', '127.0.0.1', '--port', '8085',
        '--threads', '4', '--ctx-size', '1024', '--parallel', '1', '--alias', 'learnmate-qwen', '--n-gpu-layers', '0') `
        -WorkingDirectory $runtime -WindowStyle Hidden -RedirectStandardOutput (Join-Path $root '.cache/model.log') `
        -RedirectStandardError $log
}

for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try {
        $models = Invoke-RestMethod 'http://127.0.0.1:8085/v1/models' -TimeoutSec 2
        if ('learnmate-qwen' -notin $models.data.id) { throw 'Port 8085 did not return the LearnMate model' }
        return
    } catch {
        if ($attempt -eq 29) { throw "Local model is unavailable. Check $log. $($_.Exception.Message)" }
        Start-Sleep -Milliseconds 500
    }
}
