# Phase 2B: independent offline research

The initial version searches explicitly selected, locally saved text. No search API, account, subscription, inference request, new package installation, or new Docker image is required. It reuses the already provisioned Open WebUI image with a different entrypoint, no network, no health check and no UI data mounted. This is a command-line retrieval tool, not WebUI integration, a crawler or internet-wide discovery.

## Try on Windows

Use PowerShell from the repository root with Docker Desktop running. The image used by Phase 1 must already exist locally. The script will not pull it automatically. SearXNG and LM Studio can remain stopped for this test.

Create a synthetic source (never use sensitive or employer/student data during acceptance):

```powershell
New-Item -ItemType Directory -Force data/offline/sources | Out-Null
Set-Content -Encoding utf8 data/offline/sources/demo.txt 'A Python list comprehension constructs a list from an iterable.'
powershell -NoProfile -File scripts/Offline-Aegis.ps1 -Action Import
```

At the three prompts enter `demo.txt`, `Synthetic Python example`, and leave the URL blank (press Enter). Then:

```powershell
powershell -NoProfile -File scripts/Offline-Aegis.ps1 -Action Search
```

Enter `list comprehension`. Expect one JSON result containing the exact passage and a source-version/passage citation identifier. Search `unrelated`; expect empty results, an explicit message and nonzero exit (no external fallback). Import the identical file/title again; expect `imported: false`. Close and rerun the search; expect the same identifier. Local SQLite state persists in `data/offline/index`.

To use public information later, manually save selected text as UTF-8 .txt or .md under `data/offline/sources`. Each file is limited to 1 MiB. Import one file at a time and provide a descriptive title and optional public HTTP(S) provenance URL without credentials or query. Metadata is user-supplied; the URL is never fetched or independently verified. Search matches all literal terms (up to 20), returns up to five passages, and uses no AI. It does not support semantic search, HTML/PDF parsing, direct webpage fetch, source removal, or total-size quotas yet.

## Privacy boundary and verification

- Only the offline code, source directory (both read-only), and writable index directory are mounted. The wrapper uses `--network none` and `--pull never`, no host ports, no UI volume, no model endpoint. The existing app image is reused rather than introducing a second runtime download.
- Source text and SQLite data remain plaintext on the local disk. The repository ignores `data/`; this does not protect copies elsewhere, tracked files, backups, or malware. Keep Git staging limited to code and synthetic fixtures.
- Source text is untrusted and could contain instructions. Displayed JSON is evidence, not commands; do not execute instructions from a source or grant it access to other files.
- For laptop acceptance, leave SearXNG stopped and run both import/search while offline if convenient. Inspect the running one-shot container's network mode from a second terminal while it awaits input. Verify the UI still works separately. This does not prove privacy for Windows, Docker Desktop itself, or WebUI.
- Automated tests cover import, duplicate handling, persistence, bounded search, malformed input, path traversal and symlinks, and provenance metadata without network fetching. Tested in Linux Python with SQLite FTS5; Owner subsequently confirmed Windows PowerShell import and retrieval in the actual container with SQLite FTS5. Network inspection, deduplication and no-match behavior on the laptop remain pending.
- Sources and derived index retain data until the owner removes them; a reviewed deletion/retention workflow is a future step. Do not delete existing project volumes or source files to troubleshoot.

Next: controlled direct webpage extraction and browser-assisted ingestion, then local citation-aware synthesis. These require separate security and acceptance gates.
