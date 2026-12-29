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
