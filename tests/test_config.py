"""Static configuration regression tests; not runtime security evidence."""
from pathlib import Path
import unittest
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

    def test_no_committed_secret(self):
        self.assertIn("WEBUI_SECRET_KEY=\n", (ROOT / ".env.example").read_text())
        ignore = (ROOT / ".gitignore").read_text().splitlines()
        self.assertIn(".env", ignore)
        self.assertIn("!.env.example", ignore)

if __name__ == "__main__":
    unittest.main()
