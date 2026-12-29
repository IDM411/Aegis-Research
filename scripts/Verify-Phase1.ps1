# Run from repository root after bootstrap, with signup disabled.
$ErrorActionPreference = 'Stop'
function Assert-Aegis($condition, $message) {
    if (-not $condition) { throw $message }
}
$raw = docker compose config --format json
if ($LASTEXITCODE -ne 0) { throw 'Compose configuration failed' }
$config = $raw | ConvertFrom-Json
$ui = $config.services.webui
$port = @($ui.ports)
Assert-Aegis ($port.Count -eq 1 -and $port[0].host_ip -eq '127.0.0.1' -and $port[0].published -eq '3000' -and $port[0].target -eq 8080) 'UI must publish only the expected loopback port'
foreach ($name in @('ENABLE_OPENAI_API','ENABLE_WEB_SEARCH','ENABLE_COMMUNITY_SHARING','ENABLE_SIGNUP','ENABLE_PERSISTENT_CONFIG')) {
    Assert-Aegis ($ui.environment.$name -eq 'false') "Expected $name=false"
}
Assert-Aegis ($ui.environment.WEBUI_AUTH -eq 'true' -and $ui.environment.OFFLINE_MODE -eq 'true') 'Expected auth and offline mode'
Assert-Aegis ($ui.environment.WEBUI_SECRET_KEY -match '^[a-f0-9]{64}$') 'Generate a unique 32-byte hex secret per README'
$local = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 10
Assert-Aegis (@($local.models | Where-Object { $_.name }).Count -gt 0) 'No model found; check existing local Ollama setup'
docker compose exec -T webui python -c "import json,urllib.request; u='http://host.docker.internal:11434/api/tags'; d=json.load(urllib.request.urlopen(u,timeout=5)); assert d.get('models'), 'No models visible from container'"
if ($LASTEXITCODE -ne 0) { throw 'UI container cannot reach existing Ollama model list' }
$health = Invoke-WebRequest -Uri 'http://127.0.0.1:3000/health' -UseBasicParsing -TimeoutSec 10
Assert-Aegis ($health.StatusCode -eq 200) 'UI health check failed'
Write-Host 'PASS: rendered config, model endpoints, and UI health. Manual security and actual inference checks are still required (ROADMAP.md).'
