# Aegis Research — contributor instructions

## Owner priorities, in order
1. Keep private prompts, files, secrets and histories on owner-controlled hardware by default.
2. Be accurate and honest: distinguish configured, tested, and proven behavior. No privacy or anonymity claims without evidence.
3. Build a useful research workflow using local inference and explicitly controlled public web access.
4. Minimize unnecessary disk, RAM, VRAM, paid dependencies and duplicated models. Start on the Windows RTX 4060 laptop; support Nobara later.
5. Keep the architecture understandable and reproducible; document decisions and verification.

## Workflow
- Read README, ARCHITECTURE, THREAT_MODEL and ROADMAP before changes.
- Prefer small reviewable changes; test negative/security cases as well as success cases. Do not merge future PRs or expand scope without owner approval.
- No destructive operations, credential collection, broad network binding, firewall changes, tunnels, paid API enrollment, external telemetry, or data migration without explicit owner approval.
- Never commit personal research, credentials, model files, local databases, browser profiles, dumps or unredacted logs. This is a public repo.
- No secrets in fixtures, screenshots, comments, or issue reports. Use synthetic inputs.
- Pin upstream releases; review advisories and licenses before upgrades. Keep external services modular.
- Record what was actually tested, environment, results, and remaining risks. Never label planned checks as passed.
