# Phase 3A — local research synthesis

A first command-line evidence-grounded answer workflow. It uses the existing local SQLite database and existing LM Studio Windows model. No new packages, model downloads, web search, Open WebUI changes, cloud account or image pull. It does not autonomously discover new sources.

## Windows acceptance

Start LM Studio's local developer server at 127.0.0.1:1234 with the existing local model `ornith-1.5-9b` loaded (or pass the exact installed local model ID using -Model). Leave LAN serving disabled. If the server uses authentication, supply the existing token privately as the LM_STUDIO_API_TOKEN environment variable for this session; never share or commit it. Use only synthetic/public material during acceptance.

From the repository root:

```powershell
powershell -NoProfile -File scripts/Research-Aegis.ps1
```

Enter search keywords `list comprehension`, then the separate question `Explain Python list comprehensions and give a simple example using the evidence.` Review source labels and type ASK. The command performs a single chat-completions request at the fixed local address. It may take time depending on model settings; 180-second request timeout. Context is limited to four ranked excerpts and 1,024 generated tokens; use a suitable existing model context. No tool schemas sent.

Expect readable answer text, source list and citation status. Use -Json for the exact answer, citation_check and full evidence JSON. The answer should refer to [S1] etc.; the evidence map contains source URL, stable source-version/passsage identifier and exact excerpt. The model only sees labels, titles and text; citation IDs and URLs remain in the local source map. A label match does not prove that the claim is supported: check the actual excerpt. Missing/unknown exact citation labels yield a warning and nonzero exit, not an automatic retry. Incomplete model output or tool calls are rejected. No matching evidence means no model invocation. If LM Studio fails, stop; no hosted or alternative fallback.

To test cancellation, type NO instead of ASK. To test no-match, use a nonsense keyword. Stop LM Studio and repeat a public query to verify failure without external fallback. Inspect network behavior separately, including the LM Studio process itself.

## Boundaries and limitations

- The selector reads existing SQLite only and is configured with no Docker network; no read access to original files or staged web data. It sends the bounded packet through stdout to PowerShell. No file/database writes; the host inference script uses a fixed numeric loopback address, no proxy, redirects, cookies, or fallback. The process does not enforce a firewall for LM Studio or Windows; no privacy guarantee yet.
- Source text and model output are untrusted; the model can still be induced to ignore instructions or cite unrelated evidence. Output is not executed or sent to a browser. Inspect claims and citations; the current label check is syntactic, not semantic verification.
- Keyword lookup requires all words and may miss relevant passages. Existing passages may cut mid-word and current HTML text extraction loses indentation. No automatic reimport or mutation of existing citations; improve these in a follow-up reviewed change.
- Tested offline in Linux with unit tests for evidence limits, source mapping, prompt separation, read-only selection and no-match handling, and static checks for the PowerShell launcher. No actual PowerShell/LM Studio inference or packet inspection in this environment.
- Local API format reference: https://lmstudio.ai/docs/developer/openai-compat and https://lmstudio.ai/docs/developer/openai-compat/chat-completions.
