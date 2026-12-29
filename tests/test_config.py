"""Static configuration regression tests; not runtime security evidence."""
from pathlib import Path
import unittest
import json
import yaml

ROOT = Path(__file__).resolve().parents[1]

class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.config = yaml.safe_load((ROOT / "compose.yaml").read_text())
        self.ui = self.config["services"]["webui"]

    def test_phase_one_single_service(self):
        self.assertEqual(set(self.config["services"]), {"webui"})
        self.assertEqual(self.ui["image"], "ghcr.io/open-webui/open-webui:v0.14.3")
        self.assertNotIn("privileged", self.ui)
        self.assertNotIn("network_mode", self.ui)

    def test_loopback_and_existing_ollama(self):
        self.assertEqual(self.ui["ports"], ["127.0.0.1:3000:8080"])
        self.assertEqual(self.ui["environment"]["OLLAMA_BASE_URL"], "http://host.docker.internal:11434")
        self.assertEqual(self.ui["volumes"], ["webui-data:/app/backend/data"])
        self.assertIn("webui-data", self.config["volumes"])

    def test_configuration_security_defaults(self):
        env = self.ui["environment"]
        for name in ("ENABLE_OPENAI_API", "ENABLE_WEB_SEARCH", "ENABLE_COMMUNITY_SHARING", "ENABLE_PERSISTENT_CONFIG"):
            self.assertEqual(env[name], "false")
        for name in ("OFFLINE_MODE", "ENABLE_OLLAMA_API", "WEBUI_AUTH"):
            self.assertEqual(env[name], "true")
        self.assertEqual(env["ENABLE_SIGNUP"], "${AEGIS_BOOTSTRAP_SIGNUP:-false}")
        self.assertTrue(env["WEBUI_SECRET_KEY"].startswith("${WEBUI_SECRET_KEY:?"))
        self.assertIn("no-new-privileges:true", self.ui["security_opt"])

    def test_lightweight_model_default(self):
        self.assertIs(json.loads(self.ui['environment']['DEFAULT_MODEL_METADATA'])['capabilities']['builtin_tools'], False)

    def test_lm_studio_overlay_only_changes_local_provider(self):
        overlay = yaml.safe_load((ROOT / "compose.lmstudio.yaml").read_text())
        self.assertEqual(set(overlay), {"services"})
        self.assertEqual(set(overlay["services"]), {"webui"})
        self.assertEqual(set(overlay["services"]["webui"]), {"environment"})
        env = overlay["services"]["webui"]["environment"]
        self.assertEqual(env, {
            "ENABLE_OLLAMA_API": "false",
            "ENABLE_OPENAI_API": "true",
            "OPENAI_API_BASE_URL": "http://host.docker.internal:1234/v1",
            "OPENAI_API_BASE_URLS": "http://host.docker.internal:1234/v1",
            "OPENAI_API_KEY": "${LM_STUDIO_API_TOKEN:-lm-studio}",
            "OPENAI_API_KEYS": "${LM_STUDIO_API_TOKEN:-lm-studio}",
            "ENABLE_OPENAI_API_PASSTHROUGH": "false",
        })
        merged = {**self.ui["environment"], **env}
        for name in ("ENABLE_WEB_SEARCH", "ENABLE_COMMUNITY_SHARING", "ENABLE_PERSISTENT_CONFIG"):
            self.assertEqual(merged[name], "false")
        self.assertEqual(merged["OFFLINE_MODE"], "true")
        self.assertEqual(merged["WEBUI_AUTH"], "true")

    def test_no_committed_secret(self):
        self.assertIn("WEBUI_SECRET_KEY=\n", (ROOT / ".env.example").read_text())
        ignore = (ROOT / ".gitignore").read_text().splitlines()
        self.assertIn(".env", ignore)
        self.assertIn("!.env.example", ignore)

if __name__ == "__main__":
    unittest.main()
