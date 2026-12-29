# Manual, explicit search approval. Query is passed to the container on stdin, not command arguments.
param([ValidateSet('Both','DuckDuckGo','Brave')][string]$Engine = 'Both')
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
$query = (Read-Host 'Enter a public, nonsensitive search query').Trim()
if (-not $query -or $query.Length -gt 300 -or $query -match '[\x00-\x1f]') { throw 'Enter a printable query of 1–300 characters.' }
Write-Host "Query: $query"
$providers = switch ($Engine) {
    Both { 'DuckDuckGo and Brave Search' }
    DuckDuckGo { 'DuckDuckGo' }
    Brave { 'Brave Search' }
}
Write-Host "This exact query will be sent to $providers via SearXNG. Public providers may see your IP and retain searches. No VPN enforcement yet."
if ((Read-Host 'Type SEARCH to approve external disclosure') -cne 'SEARCH') {
    Write-Host 'Cancelled; no query submitted.'
    return
}
$encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($query))
$encoded | docker compose -f compose.yaml -f compose.lmstudio.yaml -f compose.search.yaml exec -T searxng python3 /aegis/search_client.py $($Engine.ToLowerInvariant())
if ($LASTEXITCODE -ne 0) { throw 'Search did not succeed; no automatic provider fallback.' }
