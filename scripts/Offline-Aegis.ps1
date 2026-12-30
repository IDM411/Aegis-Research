param(
    [Parameter(Mandatory=$true)]
    [ValidateSet('Import','Search')]
    [string]$Action
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$sourceDir = Join-Path $root 'data/offline/sources'
$indexDir = Join-Path $root 'data/offline/index'
$codeDir = Join-Path $root 'offline'
New-Item -ItemType Directory -Force -Path $sourceDir,$indexDir | Out-Null
# Reuse the already provisioned UI image, but never start its normal entrypoint.
# No UI volume, host networking, local model, secrets, or search service mounted.
docker run --rm -it --pull never --network none --read-only --no-healthcheck `
    --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 64 `
    --env PYTHONDONTWRITEBYTECODE=1 --env PYTHONUTF8=1 `
    --mount "type=bind,source=$codeDir,target=/offline,readonly" `
    --mount "type=bind,source=$sourceDir,target=/sources,readonly" `
    --mount "type=bind,source=$indexDir,target=/index" `
    --entrypoint python ghcr.io/open-webui/open-webui:v0.14.3 `
    /offline/local_index.py $($Action.ToLowerInvariant())
exit $LASTEXITCODE
