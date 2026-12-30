$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$code = Join-Path $root 'web'
$stage = Join-Path $root 'data/web/staging'
New-Item -ItemType Directory -Force -Path $stage | Out-Null
# One-shot online worker; mount staging only, never offline sources/index or WebUI state.
docker run --rm -it --pull never --network bridge --read-only --no-healthcheck `
    --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 64 `
    --env PYTHONDONTWRITEBYTECODE=1 --env PYTHONUTF8=1 `
    --mount "type=bind,source=$code,target=/web,readonly" `
    --mount "type=bind,source=$stage,target=/staging" `
    --entrypoint python ghcr.io/open-webui/open-webui:v0.14.3 /web/fetch_page.py
exit $LASTEXITCODE
