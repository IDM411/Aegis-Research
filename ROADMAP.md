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
- [ ] Laptop: import a synthetic source, search, verify persistence/duplicate handling, confirm no network and no new image pull; test with SearXNG stopped.
- [ ] Add source removal, index size/retention policy and backup/restore before real research imports.
- [ ] Add browser-assisted source selection and reviewed direct public webpage retrieval; no automatic discovery or fetch until approval and URL/egress controls pass.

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
