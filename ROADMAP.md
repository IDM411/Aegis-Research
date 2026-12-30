# Roadmap

All runtime gates start **pending**. Static checks are not proof of privacy.

## Phase 1 — laptop local inference
- [x] Initial architecture and threat model written.
- [x] Compose starter, data volume and local configuration template.
- [ ] Confirm Docker Desktop/WSL2, Windows native Ollama, free storage and one existing model.
- [ ] Restart Ollama in local-only mode and confirm its log.
- [ ] Run Compose validation and deploy UI; run scripts/Verify-Phase1.ps1.
- [ ] Create administrator, disable signup, verify signup cannot be completed from a fresh private browser.
- [ ] Confirm Windows listen addresses for ports 3000 and 11434 are loopback only. From a second trusted device on the same network, confirm neither port is accessible on laptop LAN IP; do not disable firewalls to test.
- [ ] Send synthetic prompt to a known local model; inspect `ollama ps` and verify response.
- [ ] After image/model provisioning, temporarily disconnect internet (only if convenient), retest local chat; no hosted model fallback.
- [ ] Stop/restart UI; verify synthetic chat persists and auth still works.
- [ ] Record disk use, VRAM use, failures, image provenance and any outbound traffic; do not publish logs.
- [x] LM Studio profile verifier passed on the owner's Windows laptop; successful synthetic greeting observed after tool adjustment.
- [ ] Verify the new lightweight model metadata default on the pinned UI image, confirm port 1234 loopback-only, measure inference speed against Ollama, and test no hosted fallback. See docs/LM_STUDIO.md.
- [ ] Review evidence with owner before declaring Phase 1 accepted.

## Phase 2A — optional controlled web search
- [x] Draft pinned opt-in SearXNG profile with no published port and separate bridge; actual container startup pending.
- [x] Implement explicit manual query preview/approval; queries are external data disclosures. Cancellation runtime test pending.
- [x] Implement bounded source metadata output and explicit client-side failure; upstream behavior and search runtime pending.
- [x] Initial SearXNG runtime responds to approved query and reports no results; logs show Wikipedia registration failure (missing contact URL). Replaced with Brave web engine and added coarse upstream diagnostics; retest pending.
- [x] Owner retested both engines: Brave reported rate_limit, DuckDuckGo reported captcha; no usable results. A separate Tavily keyless test also reported IP rate limiting. Do not bypass restrictions or enroll in a paid API.
- [ ] Optional: test successful search results, cancellation, DNS/HTTP routing and unwanted disclosure if access is available. Not a prerequisite for offline work.

## Phase 2B — independent offline research (core)
- [x] Owner direction: no required external search provider or commercial API; SearXNG remains optional.
- [x] Implement explicit UTF-8 text/Markdown import, local SQLite FTS5 retrieval, stable source-version/passage identifiers, bounded results and no fallback.
- [x] Configure one-shot Docker execution with no network, no new image pull, separate local storage and no UI data mount.
- [x] Owner Windows laptop imported synthetic demo.txt and retrieved the exact passage and matching stable citation in a subsequent search container.
- [ ] Laptop: retest duplicate and no-match behavior, confirm no network and no new image pull; test with SearXNG stopped.
- [ ] Add source removal, index size/retention policy and backup/restore before real research imports.
## Phase 2C — optional approved direct retrieval
- [x] Implement single approved public HTTPS GET, IPv4 address validation and pinning, TLS hostname verification, rejection of redirects, bounded extraction, separate staging mount; no automatic or alternative provider requests.
- [x] Mocked tests for approval, URL/DNS validation, TLS hostname and numeric socket pinning, HTTP failure/size handling and extraction; no real HTTP requests in local test environment.
- [x] Owner Windows laptop fetched official Python documentation (25,522 bytes), manually imported 25 passages, then retrieved relevant passages matching the source URL and stable IDs.
- [ ] Test cancellation and invalid/private destination rejection on Windows.
- [ ] Improve text extraction preserving code indentation and passage boundaries; existing corpus remains unchanged until a separately reviewed reimport/version plan.
- [ ] Verify actual DNS/HTTP egress and blocked destinations independently; Docker network bridge does not enforce public-only egress.
- [ ] Add browser-assisted selection; no automatic discovery or crawling until approved and reviewed.

## Phase 3A — local evidence-grounded synthesis
- [x] Implement read-only offline selection, bounded context, explicit local model approval and fixed loopback request without tools or external fallback.
- [x] Attach deterministic source map and check model citation labels; no claim of semantic citation validation.
- [x] Owner Windows laptop used Ornith with four selected passages and received a coherent cited answer using supplied Python documentation and synthetic example; reviewed example claims and exact label matches.
- [ ] Laptop: test no-match behavior, cancellation and stopping server/no fallback.
- [ ] Test adversarial source instructions, network isolation and context/latency; improve extraction and ranking before sensitive or general research.

## Phase 3B — shorter collection and readable output
- [x] Implement sequential FETCH and IMPORT approval, staging integrity verification, separate offline database writer and compact research output with opt-in full evidence JSON.
- [x] Offline unit/static tests for modified metadata, changed content, unsafe paths, exact deduplication and separation of worker mounts.
- [ ] Owner Windows runtime: collect a second public source; cancel one import and verify no write; check regular and -Json research output, compare citations.
- [ ] Improve passage boundaries/formatting, diverse-source ranking and verification; source discovery and dedicated UI remain future steps.

## Phase 3 — deep research
- [ ] Evaluate only optional research/extraction components if needed; confirm resource use and licenses. Core local retrieval and synthesis must not require a hosted provider.
- [ ] Bounded research jobs, source provenance, citations, security controls and cancellation.
- [ ] Reject malicious URLs, redirect/DNS bypasses and page-level prompt injection.

## Phase 4 — enforcement
- [ ] Design dedicated VPN/egress gateway and DNS policy.
- [ ] Verify fail-closed behavior on VPN loss; isolate unrelated applications.
- [ ] Measure and document residual privacy limitations.

## Phase 5 — portability
- [ ] Backup/restore dry run with synthetic data; Nobara runtime profile.
- [ ] Owner-approved remote access, authentication, firewall and migration plan.
