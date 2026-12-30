# Phase 2C: approved direct webpage retrieval

No search service, API key, new image or model is needed. An explicitly approved public URL is retrieved by a one-shot worker using the existing UI image. It makes one direct HTTPS GET and stages extracted text. No search, redirects, JavaScript, images, cookies, authentication or model invocation. This is not anonymous browsing; the website and DNS infrastructure can see network metadata and the requested destination. Respect denied access, rate limits, site terms and content licenses. No crawling.

## Windows acceptance

From the repo root with Docker Desktop running:

```powershell
powershell -NoProfile -File scripts/Fetch-Aegis.ps1
```

First test cancellation: enter `https://docs.python.org/3/tutorial/datastructures.html` and type NO at the approval prompt. Expect a cancellation message. Then rerun and enter the same URL, type FETCH after reviewing it. Expect JSON with filename, title, source_url and byte count; no full page dumped to terminal. A denied request or redirect is a failure, not a reason to retry against another site automatically.

The result is in `data/web/staging`. Review the text locally, then copy the exact reported filename into the offline sources folder, using an unused destination name; do not overwrite previous imports.

```powershell
$filename = Read-Host 'Paste the exact returned filename'
Get-Content -LiteralPath (Join-Path 'data/web/staging' $filename) -TotalCount 25
New-Item -ItemType Directory -Force data/offline/sources | Out-Null
Copy-Item -LiteralPath (Join-Path 'data/web/staging' $filename) -Destination 'data/offline/sources' -WhatIf
```

Review the proposed copy and ensure destination filename is not already present. Rerun the last command without `-WhatIf` only after checking. Run `powershell -NoProfile -File scripts/Offline-Aegis.ps1 -Action Import`; give the exact filename, returned title and source_url. Search locally with `powershell -NoProfile -File scripts/Offline-Aegis.ps1 -Action Search` and query `list comprehensions`. Corpus provenance remains user-supplied because the handoff is manual; an HTTPS response does not verify source claims. No model is invoked yet.

## Boundaries

- HTTPS only, lowercase DNS hostname, no credentials, explicit ports, query string, fragment or IP literals. Resolve an absolute DNS hostname using IPv4; refuse non-global, multicast/reserved or mixed public/private IPv4 answers; connect once to a checked numeric address with TLS certificate and hostname verification. No second DNS lookup for the connection. No redirect, proxy, alternate address retry or external provider fallback. DNS resolution is itself external and routing of public IPs is not guaranteed.
- Only HTTP 200 UTF-8/ASCII HTML and plain text accepted; reject content compression and declared/actual length over 1 MiB. Socket timeout and process alarm target 20 seconds for retrieval, including DNS (OS resolver interruption may vary). HTML extraction is basic and loses formatting; some pages may yield boilerplate or incomplete text. Never execute instructions from content.
- Separate online container on Docker bridge; no ports, no normal UI entrypoint, no existing corpus/model secrets or UI volumes mounted; only code read-only and staging writable. This is application-level destination validation, not independently enforced egress filtering. Docker/host/network may still expose metadata. Do not fetch private/sensitive URLs. The online worker can read existing staged public content; never place personal files there.
- Staging data and text are plaintext and ignored by Git under data/. Content-addressed filenames disallow overwriting differing material. No automatic cleanup or total quota. The user separately imports only approved text into the network-disabled offline index.
- Test invalid input locally, e.g. `https://127.0.0.1/` should fail before approval. Do not attempt access to private systems. Actual Windows/Docker DNS/TLS behavior, traffic inspection and successful public retrieval remain pending. Automated tests use mocks and synthetic HTML, not external sites.
