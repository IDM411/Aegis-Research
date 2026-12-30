# Threat model

## Assets
Prompts, histories, local documents, credentials, search terms, source URLs, device IP/DNS metadata, model files and research exports.

## Boundaries and risks

| Risk | Initial mitigation | Verification / remaining risk |
|---|---|---|
| Public service exposure | Loopback UI publication; host inference backend loopback; authenticated UI | Verify host listeners and non-reachability from another device. Host gateway reachability must be tested. |
| Cloud inference or background calls | Disable OpenAI provider by default; LM Studio overlay enables only its local compatible endpoint; offline mode, community sharing and web search disabled; disable Ollama cloud on Windows | Verify chosen runtime and endpoint; inspect settings and network traffic. App flags alone do not enforce egress. |
| Secret or history committed to public Git | Ignore local secrets and data; review staged files | Inspect git status and staged diff before commits; ignores do not protect tracked files or arbitrary copies. |
| Unauthorized local access | Unique administrator password and secret; disable signup after first account | Verify signup blocked in fresh private browser; device encryption and local malware remain owner concerns. |
| Untrusted upstream image | Version pin and documented provenance | Review advisories, digest and license before sensitive use; no upstream audit yet. |
| Search query and IP exposure | No search in phase 1; opt-in manual query/approval for phase 2A; separate search bridge with no host port | No VPN enforcement yet. Query and IP may be disclosed to DuckDuckGo and Brave Search; verify cancellation, routing and failure behavior. Network bridge is not an outbound allowlist. |
| Prompt injection or SSRF in pages | No research tools or autonomous browsing in phase 1 | Before enabling: untrusted text treatment, no privileged tool access, DNS/redirect validation and blocked private/link-local addresses. |
| Offline corpus exposure | Explicit file imports only; ignored local data directory; separate one-shot container with no network and no WebUI/SearXNG mount | Confirm on laptop; stored text and index are not encrypted by Aegis, source metadata is unverified, no automatic deletion or total-size quota yet. Never import sensitive material during testing. |
| Deletion or disk exhaustion | Named volume and no duplicate model downloads | Monitor Docker disk growth, private backups and restoration tests. |

## Gate
Never test with sensitive personal, employer, or school data. Never submit proprietary employer information to this stack without authorization. Phase 1 is not a VPN, anonymous browser, or complete data-loss-prevention system. No claims of zero external traffic until observed under test and enforced by network policy.
