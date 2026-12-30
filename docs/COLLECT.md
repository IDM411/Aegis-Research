# Phase 3B: simpler collection and research output

Run Docker Desktop. From the repository root:

```powershell
powershell -NoProfile -File scripts/Collect-Aegis.ps1
```

Enter a public HTTPS URL without query or fragment, for example `https://docs.python.org/3/tutorial/controlflow.html`. Type FETCH after reviewing the exact external destination. The same bounded public-HTTPS retrieval worker writes extracted text to staging. The wrapper displays source metadata and up to 800 characters of preview. When appropriate type IMPORT to add the exact staged text to the index; type anything else to leave the file staged without writing the index. Review the complete staged text locally if needed. No credentials, private sources or sensitive data during acceptance.

The new importer checks the content-addressed filename against the supplied URL/title/text and exact byte count. It imports through a separate network-disabled process, without changing the existing schema. Exact title/URL/text duplicates retain the existing citation ID; different titles or changed content are distinct versions. The same webpage previously imported under a different title can therefore appear twice. No source deletion or migration. Hash consistency checks local integrity, not publisher authenticity or factual truth.

For local answers, start the existing LM Studio server and run:
```powershell
powershell -NoProfile -File scripts/Research-Aegis.ps1
```

Enter keywords (e.g. `range function`), a specific question (e.g. `Explain how range works using the evidence.`), and ASK. Expect the answer and compact citation list. Full evidence remains available with:
```powershell
powershell -NoProfile -File scripts/Research-Aegis.ps1 -Json
```

## Verification and boundaries

- Cancel FETCH: no worker is started. Cancel IMPORT after successful fetch: staging persists but no index writer starts.
- Online worker mounts only public staging and code. Offline worker mounts staging read-only, code read-only, index writable; Docker network none. No model request at ingestion. No automated follow-up fetch, crawler, or search provider.
- Test exact duplicate imports, mismatched metadata, and modified staged bytes; rejection must not import text. The local tests use synthetic fixtures. Windows execution of the new wrapper/compact output is pending.
- Text content/model output is untrusted. Compact output strips terminal control/format characters, does not open links or execute text, and does not semantically verify claims. Full JSON is for local inspection only.
- No VPN enforcement, no automatic source discovery, no improvements to existing source chunking/formatting. No new packages or image pulls. Keep staged and indexed text private and ignored by Git.
