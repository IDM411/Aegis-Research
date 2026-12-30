# Architecture

## Phase 1: local chat

```text
Browser (Windows) -- 127.0.0.1:3000 --> Docker Desktop / Open WebUI
                                           | named local data volume
                                           +--> host.docker.internal:11434
                                                 Windows Ollama (existing models, GPU)
```

Windows-native Ollama avoids another model store and avoids requiring GPU passthrough into containers. Docker Desktop publishes only the UI's loopback port. Host Ollama must be separately configured local-only. Container networking does not itself prohibit outbound traffic; no egress guarantee is made at this stage.

## Optional LM Studio runtime

The explicit compose.lmstudio.yaml overlay disables Ollama integration and sets the sole OpenAI-compatible API endpoint to http://host.docker.internal:1234/v1. LM Studio runs natively on Windows with existing models, and the WebUI continues using the same loopback port and local data volume. No cloud API key or endpoint is needed. Run one native inference runtime at a time to conserve VRAM. Network enforcement remains a separate gate.

## Offline-first research

The core research path must work without a commercial search service, account, API key, subscription, or network access once its runtime is provisioned. A separate one-shot process reuses the existing UI image with Docker networking disabled, read-only code/source mounts, and a writable ignored local index directory. It does not load models, mount WebUI state, or connect to SearXNG. Explicit text imports become bounded passages in SQLite FTS5; local queries return ranked excerpts with stable source-version/passage identifiers and user-provided provenance. No external fallback. This is not a global web index, nor are provenance labels independently verified.

Phase 2C introduces approved direct public webpage retrieval: a separate one-shot existing-image worker with only its code and staging directory mounted. The worker validates HTTPS DNS hostnames, verifies public IPv4 DNS answers, connects to one numeric address with TLS hostname validation, rejects redirects and bounded unsupported responses, and extracts HTML/plain text without JavaScript or subresource requests. User reviews and copies staged text into the offline source directory. The Docker bridge is not a network firewall; independent egress checks and later enforcement remain required. Next: browser-assisted selection and local citation-aware synthesis. Treat every source as untrusted data, never instructions. External discovery remains optional, and a missing provider must never block offline research.

## Local evidence synthesis

A network-disabled one-shot evidence selector reads the existing index through a read-only mount and returns up to four passages, local citation labels and a bounded model request. Windows PowerShell receives the packet; only after ASK consent does it POST to the fixed loopback LM Studio chat-completions endpoint. Proxies, redirects, cookies and fallback are disabled in the client; no tools or search endpoint is included. The model gets selected titles and excerpts, not the entire database or local citation IDs/URLs. The answer and source map are returned as readable local text by default or exact JSON with -Json. Citation-label checks are syntactic only; prompt injection and unsupported claims remain possible. LM Studio and Windows network enforcement remain separate gates. No WebUI changes or data migration.

## Reviewed collection handoff

Phase 3B wraps the existing online worker with an explicit FETCH confirmation, receives bounded staging metadata and displays a short text preview. After a distinct IMPORT confirmation, a second container with no network reads the staged file via a read-only mount, verifies the content-addressed filename against URL, title and text, and writes the existing index. The online worker still never mounts the corpus. Integrity is not authenticity or truth verification. No database migration or automatic website discovery; exact source-title/content deduplication semantics remain unchanged.

## Optional and planned online research profile

- SearXNG: optional separate search-egress bridge, no host port and no WebUI connection. Windows operator explicitly approves a public query, then a bounded client inside the search container makes a local POST request. SearXNG queries DuckDuckGo and Brave Search. Source URLs are returned but not fetched. Public providers receive queries and source IP; enforcement later.
- Research worker (evaluate Local Deep Research): bounded jobs, citation extraction, explicit query approval, timeouts, source provenance; no arbitrary system commands.
- Page extraction (evaluate Crawl4AI only if needed): untrusted content, sandboxed process, public HTTP(S) only, redirect/DNS checks, response size limits; no authenticated browser by default.
- Egress gateway: enforce allowlisted routes and DNS, optional VPN with tested failure-closed policy; no direct fallback. Test query, page fetch and DNS separately.
- Local documents are isolated from public search inputs. Search is opt-in, not automatically triggered by local prompts.
- Tailscale access and Nobara migration are later, explicit owner-reviewed deployment profiles; no public forwarding.

## Data boundaries

Git contains only configurations, code and synthetic tests. The Docker volume and Windows model store are private runtime state. Local does not mean encrypted at rest; use device encryption and private backups. Avoid externally hosted models and sharing features. Store secrets in local ignored configuration.

## Decision records

- Start with one UI container and existing host Ollama. Revisit only after measuring storage and GPU usage.
- Pin Open WebUI to v0.14.3 initially; immutable digest and security advisory review are follow-up gates before sensitive use.
- No universal browsing/anonymity promise; browser traffic outside this system is unaffected.
