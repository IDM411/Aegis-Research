# Run from repo root after switching to LM Studio and disabling bootstrap signup.
$ErrorActionPreference = 'Stop'
function Assert-Aegis($condition, $message) {
    if (-not $condition) { throw $message }
}
$raw = docker compose -f compose.yaml -f compose.lmstudio.yaml config --format json
if ($LASTEXITCODE -ne 0) { throw 'Compose configuration failed' }
$ui = ($raw | ConvertFrom-Json).services.webui
$ports = @($ui.ports)
Assert-Aegis ($ports.Count -eq 1 -and $ports[0].host_ip -eq '127.0.0.1' -and $ports[0].published -eq '3000' -and $ports[0].target -eq 8080) 'Unexpected UI port binding'
foreach ($key in @('ENABLE_OLLAMA_API','ENABLE_WEB_SEARCH','ENABLE_COMMUNITY_SHARING','ENABLE_SIGNUP','ENABLE_PERSISTENT_CONFIG','ENABLE_OPENAI_API_PASSTHROUGH')) {
    Assert-Aegis ($ui.environment.$key -eq 'false') "Expected $key=false"
}
foreach ($key in @('ENABLE_OPENAI_API','WEBUI_AUTH','OFFLINE_MODE')) {
    Assert-Aegis ($ui.environment.$key -eq 'true') "Expected $key=true"
}
foreach ($key in @('OPENAI_API_BASE_URL','OPENAI_API_BASE_URLS')) {
    Assert-Aegis ($ui.environment.$key -eq 'http://host.docker.internal:1234/v1') "Unexpected local API URL in $key"
}
Assert-Aegis ($ui.environment.WEBUI_SECRET_KEY -match '^[a-f0-9]{64}$') 'Generate a unique 32-byte hex secret per README'
Assert-Aegis ($ui.environment.OPENAI_API_KEYS -notmatch ';' -and $ui.environment.OPENAI_API_KEY -eq $ui.environment.OPENAI_API_KEYS) 'Expected exactly one local API key or placeholder'
$headers = @{Authorization = "Bearer $($ui.environment.OPENAI_API_KEYS)"}
$local = Invoke-RestMethod -Uri 'http://127.0.0.1:1234/v1/models' -Headers $headers -TimeoutSec 10
Assert-Aegis (@($local.data | Where-Object { $_.id }).Count -gt 0) 'No LM Studio models found'
# Read the actual container environment, not only the rendered Compose config.
$probe = "import os,json,urllib.request; e=os.environ; u='http://host.docker.internal:1234/v1'; assert e.get('OPENAI_API_BASE_URLS') == u and e.get('OPENAI_API_BASE_URL') == u and e.get('ENABLE_OLLAMA_API') == 'false' and e.get('ENABLE_OPENAI_API') == 'true'; r=urllib.request.Request(u+'/models',headers={'Authorization':'Bearer '+e['OPENAI_API_KEYS']}); d=json.load(urllib.request.urlopen(r,timeout=5)); assert d.get('data'), 'No models visible from container'"
docker compose -f compose.yaml -f compose.lmstudio.yaml exec -T webui python -c $probe
if ($LASTEXITCODE -ne 0) { throw 'Container profile or LM Studio connectivity failed' }
$health = Invoke-WebRequest -Uri 'http://127.0.0.1:3000/health' -UseBasicParsing -TimeoutSec 10
Assert-Aegis ($health.StatusCode -eq 200) 'UI health check failed'
Write-Host 'PASS: local LM Studio configuration, model endpoints and UI health. Actual inference and manual security checks remain pending.'
