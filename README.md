# Aegis Research

A personal, laptop-first, local AI research environment. The objective is to control where prompts, documents, histories, and network requests go—not to promise anonymity.

**Status:** Local LM Studio chat demonstrated on the Windows laptop; full security acceptance remains pending. Optional SearXNG ran but upstreams blocked automated requests. Offline import and retrieval demonstrated on the laptop; direct webpage retrieval and manual offline indexing of the page demonstrated; local evidence synthesis demonstrated with Ornith on Windows; no VPN enforcement yet.

## Quick start (Windows)

Prerequisites: Git, current Docker Desktop with Linux containers and Compose v2 (WSL2 backend), and an existing Windows Ollama installation with at least one downloaded local model. Do not install a duplicate Ollama instance or download models unnecessarily.

From PowerShell:

```powershell
git clone https://github.com/IDM411/Aegis-Research.git
cd Aegis-Research
Copy-Item .env.example .env
ollama list
docker version
docker compose version
```

1. Set `OLLAMA_NO_CLOUD=1` in your Windows user environment and fully quit/restart Ollama. In PowerShell: `[Environment]::SetEnvironmentVariable('OLLAMA_NO_CLOUD','1','User')`. Confirm `Ollama cloud disabled: true` in `%LOCALAPPDATA%\Ollama\server.log`. Keep Ollama on its default loopback listener; never solve a connection issue by exposing port 11434 broadly.
2. Generate a unique local WebUI signing secret by running:
   ```powershell
   $bytes = New-Object byte[] 32
   $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
   $rng.GetBytes($bytes)
   $rng.Dispose()
   $secret = [System.BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
   (Get-Content .env) -replace '^WEBUI_SECRET_KEY=.*$', "WEBUI_SECRET_KEY=$secret" | Set-Content -Encoding ascii .env
   Remove-Variable secret,bytes
   ```
3. Check free disk space before downloading. The UI image and data take additional space; Docker's virtual disk can grow. `docker system df` shows Docker usage; never prune other projects blindly.
4. Start the UI (first boot enables local account signup temporarily):
   ```powershell
   $env:AEGIS_BOOTSTRAP_SIGNUP = 'true'
   docker compose config --quiet
   docker compose up -d
   ```
5. Open **http://127.0.0.1:3000**. Create your first administrator account immediately with a unique password; do not enter a work or school password. Then close signup:
   ```powershell
   Remove-Item Env:AEGIS_BOOTSTRAP_SIGNUP
   docker compose up -d --force-recreate
   ```
6. Run `powershell -NoProfile -File scripts/Verify-Phase1.ps1`. Select an existing local model in WebUI; send a harmless test prompt, such as "Reply with AEGIS_OK." Confirm the UI returns an answer, then run `ollama ps` to examine processor use. Never use sensitive material during acceptance.
7. Follow the remaining manual checks in [ROADMAP.md](ROADMAP.md).

If the container cannot reach Ollama, check that Ollama is running and `http://127.0.0.1:11434/api/version` works on Windows. The container connects through Docker Desktop's `host.docker.internal`. If that route fails, stop and troubleshoot the host networking/firewall without disabling security controls or exposing Ollama to the LAN. Do not add a second model installation as a workaround.

## Optional LM Studio runtime

If you already have LM Studio and local models, see [LM Studio setup](docs/LM_STUDIO.md) for the opt-in profile and verification. The default remains Ollama. Both profiles reuse the same local WebUI storage; run only one inference runtime at a time on the laptop.

## Offline research (no search provider required)

[Phase 2B: local research index](docs/OFFLINE.md) imports explicitly selected UTF-8 text or Markdown files and searches them using SQLite full-text search. It reuses the existing UI image in a separate network-disabled process; no external API, model download, or search container is required. The first version exposes a PowerShell command-line workflow, not automatic WebUI integration. Only use synthetic/public material until the privacy checks pass.

## Optional direct webpage retrieval

[Phase 2C: approved webpage retrieval](docs/FETCH.md) adds a one-shot HTTPS text fetch worker, separate from the local corpus and AI. It requires an explicit URL and confirmation, stages extracted text for manual review and never automatically searches or follows redirects. The owner demonstrated public page retrieval and subsequent local indexing/search; independent egress checks remain pending; no VPN enforcement.

## Local evidence-grounded answers

[Phase 3A: local research synthesis](docs/RESEARCH.md) selects up to four passages offline with the index mounted read-only, then asks the existing Windows LM Studio server on loopback after explicit approval. No web access, tools, cloud provider or new image required by this path. Citation labels map to the retrieved passages, not independent fact verification. Owner demonstrated a cited answer on Windows. Broader quality and privacy acceptance remains pending.

## Shorter research workflow

[Phase 3B: collection and readable answers](docs/COLLECT.md) adds one command to approve a public URL, stage the content and approve local import without manually copying files. The online and offline workers remain separated. Research answers default to readable text and source labels; use -Json for full evidence. Windows runtime tests for these changes remain pending.

## Optional manual public search

[Phase 2A: SearXNG](docs/SEARCH.md) adds a separate explicitly approved command-line search profile. No automatic AI browsing or VPN protection yet; upstream rate limits and CAPTCHA can make results unavailable. This is not a requirement for offline research. The search service is not published to the host.

## Operations

- Stop while keeping conversations: `docker compose down`.
- Resume: `docker compose up -d`.
- Inspect local service status: `docker compose ps`.
- Review logs locally: `docker compose logs --tail 50`. Do not paste logs publicly without redaction.
- Do not run `down -v` unless you intend to irreversibly delete the UI volume; back it up privately first.
- The default deployment keeps UI data in a named Docker volume. Windows Ollama keeps its existing model files outside this repository.

Phase 1 configures only a local inference endpoint (Ollama by default, LM Studio via explicit overlay), disables web search, community sharing, and automatic downloads/checks through app configuration. These are not a network kill switch; Docker and Windows can still communicate externally. Sensitive use is out of scope until separate egress tests and privacy review pass. Document uploads/RAG, external tools, autonomous browsing, and remote access are deliberately deferred.

## Project references

- [Architecture](ARCHITECTURE.md)
- [Threat model](THREAT_MODEL.md)
- [Roadmap and acceptance checks](ROADMAP.md)
- [Contributor rules](AGENTS.md)
- [Open WebUI release](https://github.com/open-webui/open-webui/releases/tag/v0.14.3) and [configuration docs](https://docs.openwebui.com/reference/env-configuration/)
- [Open WebUI networking](https://docs.openwebui.com/getting-started/advanced-topics/network-diagrams/)
- [Ollama local-only configuration](https://docs.ollama.com/faq)
- [Docker Desktop networking](https://docs.docker.com/desktop/features/networking/networking-how-tos/)
