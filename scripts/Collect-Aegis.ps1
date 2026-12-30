$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$web = Join-Path $root 'web'
$offline = Join-Path $root 'offline'
$stage = Join-Path $root 'data/web/staging'
$index = Join-Path $root 'data/offline/index'
$url = Read-Host 'Enter a public, nonsensitive HTTPS webpage URL (no query or fragment)'
if ($url.Length -gt 2048 -or $url -notmatch '^[\x21-\x7E]+$') { throw 'Invalid URL characters.' }
Write-Host "Exact URL: $url"
Write-Host 'The site and DNS infrastructure may see your IP/domain/request. No VPN enforcement.'
if ((Read-Host 'Type FETCH to approve this one request') -cne 'FETCH') {
    Write-Host 'Cancelled. No fetch attempted.'
    exit 0
}
New-Item -ItemType Directory -Force -Path $stage | Out-Null
$encodedUrl = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($url))
# Online worker gets only code and the public staging directory. No corpus.
$fetchOutput = $encodedUrl | docker run --rm -i --pull never --network bridge --read-only --no-healthcheck `
    --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 64 `
    --env PYTHONDONTWRITEBYTECODE=1 --env PYTHONUTF8=1 `
    --mount "type=bind,source=$web,target=/web,readonly" `
    --mount "type=bind,source=$stage,target=/staging" `
    --entrypoint python ghcr.io/open-webui/open-webui:v0.14.3 /web/fetch_page.py --approved-stdin
if ($LASTEXITCODE -ne 0) { throw 'Fetch failed; no import or external fallback attempted.' }
$metadata = ($fetchOutput -join "`n") | ConvertFrom-Json
if ($metadata.filename -cnotmatch '^[0-9a-f]{64}\.txt$' -or $metadata.source_url -cne $url) {
    throw 'Unexpected staging metadata.'
}
$file = Get-Item -LiteralPath (Join-Path $stage $metadata.filename)
if ($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
    $file.Length -gt 1048576 -or $file.Length -ne $metadata.bytes) {
    throw 'Unexpected staged file.'
}
# Preview only a bounded portion as inert text. Strip terminal escape and format controls.
$preview = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
$preview = $preview.Substring(0, [Math]::Min(800, $preview.Length)) -replace '[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F\p{Cf}]',''
Write-Host ($metadata | ConvertTo-Json -Compress)
Write-Host "`nPreview (first 800 characters; verify full staged text separately):`n$preview"
if ((Read-Host 'Type IMPORT to add this staged webpage to the local index') -cne 'IMPORT') {
    Write-Host 'Left in staging only. No index changes attempted.'
    exit 0
}
New-Item -ItemType Directory -Force -Path $index | Out-Null
$encodedMetadata = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($metadata | ConvertTo-Json -Compress)))
# Separate offline process verifies the content address and imports once.
$encodedMetadata | docker run --rm -i --pull never --network none --read-only --no-healthcheck `
    --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 64 `
    --env PYTHONDONTWRITEBYTECODE=1 --env PYTHONUTF8=1 `
    --mount "type=bind,source=$offline,target=/offline,readonly" `
    --mount "type=bind,source=$stage,target=/staging,readonly" `
    --mount "type=bind,source=$index,target=/index" `
    --entrypoint python ghcr.io/open-webui/open-webui:v0.14.3 /offline/import_staged.py
exit $LASTEXITCODE
