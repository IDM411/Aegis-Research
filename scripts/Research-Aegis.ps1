param(
    [ValidatePattern('^[A-Za-z0-9_.:/-]{1,160}$')]
    [string]$Model = 'ornith-1.5-9b',
    [switch]$Json
)
$ErrorActionPreference = 'Stop'
function Safe-TerminalText([string]$Value) {
    return ($Value -replace '[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F\p{Cf}]','')
}
$root = Split-Path -Parent $PSScriptRoot
$code = Join-Path $root 'offline'
$index = Join-Path $root 'data/offline/index'
if (!(Test-Path -LiteralPath (Join-Path $index 'aegis.sqlite3') -PathType Leaf)) {
    throw 'No local index. Import an approved source first.'
}
$query = Read-Host 'Local search keywords (e.g. list comprehension)'
$question = Read-Host 'Research question'
if ($query.Length -gt 300 -or $question.Length -gt 600) { throw 'Input exceeds limit.' }
$inputJson = @{ query=$query; question=$question; model=$Model } | ConvertTo-Json -Compress
$encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($inputJson))
# The selection worker cannot access the network or write to the corpus.
$packetLines = $encoded | docker run --rm -i --pull never --network none --read-only --no-healthcheck `
    --cap-drop ALL --security-opt no-new-privileges --memory 512m --pids-limit 64 `
    --env PYTHONDONTWRITEBYTECODE=1 --env PYTHONUTF8=1 `
    --mount "type=bind,source=$code,target=/offline,readonly" `
    --mount "type=bind,source=$index,target=/index,readonly" `
    --entrypoint python ghcr.io/open-webui/open-webui:v0.14.3 /offline/evidence.py
if ($LASTEXITCODE -ne 0) { throw 'Evidence selection failed. No inference attempted.' }
$packet = ($packetLines -join "`n") | ConvertFrom-Json
if (@($packet.sources).Count -eq 0 -or $null -eq $packet.request) {
    Write-Host 'No matching evidence. No model request or external search attempted.'
    exit 1
}
Write-Host "Selected $(@($packet.sources).Count) local passages for $Model at 127.0.0.1:1234."
foreach ($source in $packet.sources) {
    Write-Host ('[{0}] {1}' -f $source.label,(Safe-TerminalText $source.title))
}
if ((Read-Host 'Type ASK to send selected evidence and question to your local model') -cne 'ASK') {
    Write-Host 'Cancelled. No model request attempted.'
    exit 0
}

Add-Type -AssemblyName System.Net.Http
$handler = New-Object System.Net.Http.HttpClientHandler
$handler.UseProxy = $false
$handler.AllowAutoRedirect = $false
$handler.UseCookies = $false
$client = New-Object System.Net.Http.HttpClient -ArgumentList $handler
$client.Timeout = [TimeSpan]::FromSeconds(180)
$client.MaxResponseContentBufferSize = 1048576
$response = $null
$content = $null
try {
    if ($env:LM_STUDIO_API_TOKEN) {
        $client.DefaultRequestHeaders.Authorization = New-Object System.Net.Http.Headers.AuthenticationHeaderValue -ArgumentList 'Bearer',$env:LM_STUDIO_API_TOKEN
    }
    $body = $packet.request | ConvertTo-Json -Depth 8 -Compress
    $content = New-Object System.Net.Http.StringContent -ArgumentList $body,([Text.Encoding]::UTF8),'application/json'
    # One fixed loopback POST, with no proxy, redirect, tool definitions, or fallback.
    $response = $client.PostAsync('http://127.0.0.1:1234/v1/chat/completions', $content).GetAwaiter().GetResult()
    if ([int]$response.StatusCode -ne 200) {
        throw "Local model returned HTTP $([int]$response.StatusCode)."
    }
    $completion = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult() | ConvertFrom-Json
    if (@($completion.choices).Count -ne 1) { throw 'Unexpected completion.' }
    $choice = $completion.choices[0]
    if ($choice.finish_reason -ne 'stop' -or $choice.message.tool_calls -or $choice.message.function_call) {
        throw 'Incomplete or unsupported model response.'
    }
    $answer = $choice.message.content
    if ($answer -isnot [string] -or [string]::IsNullOrWhiteSpace($answer) -or $answer.Length -gt 20000) {
        throw 'No usable model answer.'
    }
    # Model output is untrusted, not executable. Check reference labels, not factual entailment.
    $labels = @([regex]::Matches($answer, '\[S[0-9]+\]') | ForEach-Object { $_.Value.Substring(1, $_.Value.Length - 2) })
    $available = @($packet.sources | ForEach-Object { $_.label })
    $unknown = @($labels | Where-Object { $_ -cnotin $available })
    if ($labels.Count -eq 0 -or $unknown.Count -gt 0) {
        Write-Warning 'Missing or unknown citation labels. Treat answer as unverified.'
        $state = 'failed'
    } else { $state = 'labels matched; claims not independently verified' }
    # All model text is untrusted. No evaluation or automatic link opening.
    $refs = @($packet.sources | ForEach-Object {
        @{ label=$_.label; citation=$_.citation; title=$_.title; source_url=$_.source_url; passage=$_.passage }
    })
    if ($Json) {
        @{ answer=$answer; citation_check=$state; evidence=$refs; scope='local model; selected local evidence only' } | ConvertTo-Json -Depth 8
    } else {
        Write-Output (Safe-TerminalText $answer)
        Write-Output "`nSources (retrieved passages):"
        foreach ($ref in $refs) {
            $title = Safe-TerminalText $ref.title
            $url = if ($ref.source_url) { Safe-TerminalText $ref.source_url } else { '(local file; no URL)' }
            Write-Output ("[{0}] {1} - {2} (passage {3})" -f $ref.label,$title,$url,$ref.citation)
        }
        Write-Output "`nCitation check: $state"
        Write-Output 'Use -Json for the exact answer and full evidence.'
    }
    if ($state -eq 'failed') { exit 1 }
} catch {
    throw "Local inference failed. No alternate endpoint attempted. $($_.Exception.GetType().Name)"
} finally {
    if ($response) { $response.Dispose() }
    if ($content) { $content.Dispose() }
    $client.Dispose()
}
