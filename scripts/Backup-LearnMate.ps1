$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$directory = Join-Path $root 'backups'
New-Item -ItemType Directory -Force -Path $directory | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$destination = Join-Path $directory "learnmate-$stamp-$([guid]::NewGuid().ToString('N').Substring(0,8)).dump"

$start = [Diagnostics.ProcessStartInfo]::new()
$start.FileName = (Get-Command docker.exe).Source
$start.WorkingDirectory = $root
$start.RedirectStandardOutput = $true
$start.RedirectStandardError = $true
$start.UseShellExecute = $false
foreach ($arg in @('compose', 'exec', '-T', 'db', 'pg_dump', '-Fc', '-U', 'learnmate', '-d', 'learnmate')) {
    $start.ArgumentList.Add($arg)
}
$process = [Diagnostics.Process]::Start($start)
$stderr = $process.StandardError.ReadToEndAsync()
$output = [IO.File]::Open("$destination.part", [IO.FileMode]::CreateNew)
try { $process.StandardOutput.BaseStream.CopyTo($output) }
finally { $output.Dispose() }
$process.WaitForExit()
if ($process.ExitCode -ne 0) { throw "pg_dump failed: $($stderr.GetAwaiter().GetResult())" }

$stream = [IO.File]::OpenRead("$destination.part")
try {
    $bytes = [byte[]]::new(5)
    if ($stream.Read($bytes, 0, 5) -ne 5 -or [Text.Encoding]::ASCII.GetString($bytes) -ne 'PGDMP') {
        throw 'Backup does not have a PostgreSQL custom archive header.'
    }
} finally {
    $stream.Dispose()
}
Move-Item -LiteralPath "$destination.part" -Destination $destination
Get-Item -LiteralPath $destination
