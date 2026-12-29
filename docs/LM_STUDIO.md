# Optional local LM Studio backend (Windows)

Use this if LM Studio is already installed. It does not download a model or require an OpenAI account. Test with synthetic data only; the profile is not a network isolation guarantee.

1. Quit Ollama from the Windows system tray to free VRAM. Open LM Studio and load one existing model with context initially 4096, GPU offload as fits. Do not load both runtimes simultaneously.
2. In LM Studio's Developer tab, start the local server on 127.0.0.1:1234. Leave Serve on Local Network disabled. If authentication is enabled, generate a local API token and add LM_STUDIO_API_TOKEN to your ignored .env file; never paste it into chat or commit it. This profile defaults to a placeholder for the unauthenticated loopback-only server.
3. Verify the API from Windows (example assumes authentication is disabled):
   ```powershell
   (Invoke-RestMethod http://127.0.0.1:1234/v1/models).data | Select-Object id
   ```
4. If Aegis is already configured with a unique WEBUI_SECRET_KEY and an admin, keep the existing .env and account. From the repository root:
   ```powershell
   Remove-Item Env:AEGIS_BOOTSTRAP_SIGNUP -ErrorAction SilentlyContinue
   docker compose -f compose.yaml -f compose.lmstudio.yaml config --quiet
   docker compose -f compose.yaml -f compose.lmstudio.yaml up -d --force-recreate
   powershell -NoProfile -File scripts/Verify-LMStudio.ps1
   ```
   For a fresh install, create the .env per README and temporarily enable signup only for first admin creation, then disable it and recreate using the same overlay.
5. Open http://127.0.0.1:3000, select the existing LM Studio model and send a synthetic prompt: "Reply with AEGIS_OK." Record time to first token and total time. No personal information.
6. Check port 1234 and 3000 listeners using Get-NetTCPConnection -State Listen; verify non-reachability from another trusted device. If container connectivity fails, troubleshoot Docker Desktop's host gateway without opening LM Studio to the LAN or disabling the firewall.

OpenAI-compatible refers to API format, not cloud access. Only the fixed host-gateway LM Studio URL is configured, and Ollama integration is disabled in this overlay. The app's offline flags are not a firewall. No web search, external tools or paid endpoints should be enabled. Admins can change settings at runtime; do not add remote providers. If LM Studio is stopped, generation should fail, not fall back to a cloud model; test this with synthetic prompts. Restore Ollama by stopping LM Studio and starting Ollama in local-only mode, then using plain docker compose up -d --force-recreate and scripts/Verify-Phase1.ps1. Do not use down -v.

References: https://lmstudio.ai/docs/developer/openai-compat and https://docs.openwebui.com/reference/env-configuration/

## Context troubleshooting and laptop evidence

On the Windows laptop, the local model discovery and container health verifier passed. A new chat with Ornith 1.5 9B initially returned HTTP 400: 11,054 prompt tokens exceeded the loaded 8,192-token context. After the owner adjusted built-in tools, a subsequent screenshot showed a successful greeting with 5 seconds of reported thinking. This is evidence of inference, not a benchmark or network security verification; exact settings and total response time were not measured.

The base profile now sets DEFAULT_MODEL_METADATA to disable built-in tool capability by default. Open WebUI documents this as a baseline rather than enforcement; existing model-specific overrides take precedence. Verify in Admin Panel > Settings > Models > Model Defaults and the model editor. Disable Builtin Tools if already enabled and test a new chat. If the pinned image does not honor the environment default, use the manual settings and report the discrepancy. Do not increase context merely to compensate for unused tool definitions. Use only explicit, tested tools when research is introduced.
