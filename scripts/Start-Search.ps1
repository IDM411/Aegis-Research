# Start only the opt-in research container, without modifying the running WebUI.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (-not (Test-Path .env)) { throw 'Complete Phase 1 and create .env first.' }
$lines = @(Get-Content .env)
if (-not ($lines -cmatch '^SEARXNG_SECRET=[a-f0-9]{64}$')) {
    if ($lines -match '^\s*SEARXNG_SECRET\s*=') { throw 'Existing SEARXNG_SECRET is invalid; edit the ignored .env locally.' }
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    $secret = [System.BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
    Add-Content -Encoding ascii -Path .env -Value ("`r`nSEARXNG_SECRET=$secret")
    Remove-Variable secret,bytes
}
docker compose -f compose.yaml -f compose.lmstudio.yaml -f compose.search.yaml config --quiet
if ($LASTEXITCODE -ne 0) { throw 'Compose config invalid' }
docker compose -f compose.yaml -f compose.lmstudio.yaml -f compose.search.yaml up -d --no-deps searxng
if ($LASTEXITCODE -ne 0) { throw 'Search container startup failed' }
Write-Host 'Search container started. Live search and egress checks are still required.'
