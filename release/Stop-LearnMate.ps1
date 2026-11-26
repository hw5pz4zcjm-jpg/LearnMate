. (Join-Path $PSScriptRoot 'Common.ps1')
$state = Read-ReleaseState
if ($null -eq $state) { Write-Host 'This copy of LearnMate has not been started.'; return }
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'release.json') -Raw | ConvertFrom-Json
Test-Docker
Initialize-Compose $manifest $state (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'models/compose.local-model.yaml') -PathType Leaf)
Invoke-Docker @ComposeArgs --profile ai stop
Write-Host 'LearnMate stopped. Learning records are saved.'
