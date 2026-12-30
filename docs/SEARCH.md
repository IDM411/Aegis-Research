# Phase 2A: manual public search

This profile adds SearXNG on a separate Docker bridge network with no published port or connection to Open WebUI. It intentionally keeps autonomous or AI-generated searches OFF. The selected public upstreams are DuckDuckGo and Brave Search; query disclosure and network metadata remain visible to those providers. No VPN enforcement exists yet. This is not an anonymous browsing solution. Use only harmless public test queries.

## Start (Windows, from repository root)

Keep the existing LM Studio profile running. Execute:

```powershell
powershell -NoProfile -File scripts/Start-Search.ps1
```

The script adds a separate randomly generated SearXNG signing secret to the ignored .env if missing, validates the configuration, and starts only the additional service. It does not recreate the running WebUI. It pulls a pinned Linux amd64 image; no new AI models are downloaded. The image is AGPL-3.0 upstream; upstream security audit and runtime acceptance remain pending.

Wait for initialization and run:

```powershell
powershell -NoProfile -File scripts/Search-Aegis.ps1
```

Enter a synthetic public query (e.g. "Python official documentation list comprehension"). Review the exact query and type SEARCH only if you wish to send it externally. Results display titles, URLs, snippets, engine names and upstream-error status. Results are untrusted data; links and page text are not automatically opened, fetched or sent to your model. Review them manually. Do not cite a source without checking it. Search failures remain explicit; no client-level automatic alternate provider or invented results.

## Check and stop

```powershell
docker compose -f compose.yaml -f compose.lmstudio.yaml -f compose.search.yaml ps
docker compose -f compose.yaml -f compose.lmstudio.yaml -f compose.search.yaml port searxng 8080
docker compose -f compose.yaml -f compose.lmstudio.yaml -f compose.search.yaml stop searxng
```

The port command should report no published port. Check that WebUI remains up. Test cancellation (type anything other than SEARCH) before an actual query and inspect outbound traffic using only synthetic data. Never send personal or employer data. If the service fails to initialize, inspect logs locally using docker compose with the same three files and logs --tail 50 searxng; do not post unredacted logs. The image, actual search and egress checks are not verified until tested on the laptop.

## Next gates

- Verify both engines and partial/complete upstream failure with safe queries.
- Verify no new host listener and no direct service network membership for WebUI.
- Compare network observations against the exact user-approved query. No hidden query rewriting from the model.
- Add AI source summarization only after a reviewed consent workflow; do not enable the default automatic Open WebUI search toggle as a shortcut.

Upstream references: https://docs.searxng.org/admin/installation-docker ; https://docs.searxng.org/admin/settings/settings.html ; https://docs.searxng.org/dev/search_api.html ; https://github.com/searxng/searxng/pkgs/container/searxng

## Laptop incident: upstream engine unavailable

Initial deployment succeeded, but the first approved synthetic query returned no results. Runtime logs explicitly reported that Wikipedia requires general.contact_url; it never registered. Rather than sharing a personal/project contact URL, replace Wikipedia with SearXNG's Brave web engine (not the paid Brave API). The exact selected providers are displayed before approval. No search is issued automatically. A separate bot-detection message about missing forwarded headers appeared; that alone does not establish the reason for DuckDuckGo failure. The client now reports coarse upstream categories without echoing raw error messages. If both fail, diagnose one at a time:

```powershell
powershell -NoProfile -File scripts/Search-Aegis.ps1 -Engine Brave
powershell -NoProfile -File scripts/Search-Aegis.ps1 -Engine DuckDuckGo
```

Restart only SearXNG after updating the branch so it reloads settings:

```powershell
docker compose -f compose.yaml -f compose.lmstudio.yaml -f compose.search.yaml up -d --no-deps --force-recreate searxng
```

The replacement engine is not yet runtime-verified; if upstreams deny automated access, respect that failure rather than evading restrictions.

Owner follow-up: direct Brave and DuckDuckGo tests returned rate_limit and captcha respectively. A separate Tavily keyless request was also IP-rate-limited. Respect upstream restrictions. Do not add a mandatory search API or automatic fallback. The [offline research index](OFFLINE.md) is now the core path; this profile remains optional.
