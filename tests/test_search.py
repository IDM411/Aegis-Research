"""Offline tests: configuration and manual client request/response boundaries."""
import pathlib
import sys
import unittest
import urllib.parse
import yaml
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import search_client

class SearchTests(unittest.TestCase):
    def test_isolated_profile(self):
        cfg = yaml.safe_load((ROOT / "compose.search.yaml").read_text())
        self.assertEqual(set(cfg["services"]), {"searxng"})
        svc = cfg["services"]["searxng"]
        self.assertEqual(svc["networks"], ["search-egress"])
        self.assertNotIn("ports", svc)
        self.assertNotIn("network_mode", svc)
        self.assertNotIn("privileged", svc)
        self.assertIn("@sha256:", svc["image"])
        self.assertIn("./research:/aegis:ro", svc["volumes"])
        self.assertTrue(svc["environment"]["SEARXNG_SECRET"].startswith("${SEARXNG_SECRET:?"))

    def test_explicit_engines_and_formats(self):
        cfg = yaml.safe_load((ROOT / "research/settings.yml").read_text())
        self.assertEqual(cfg["use_default_settings"]["engines"]["keep_only"], ["duckduckgo", "wikipedia"])
        self.assertFalse(cfg["general"]["debug"])
        self.assertEqual(cfg["search"]["autocomplete"], "")
        self.assertIn("json", cfg["search"]["formats"])

    def test_query_is_local_post_and_encoded(self):
        req = search_client.make_request("test & format=other")
        self.assertEqual(req.full_url, "http://127.0.0.1:8080/search")
        self.assertEqual(req.get_method(), "POST")
        data = urllib.parse.parse_qs(req.data.decode())
        self.assertEqual(data["q"], ["test & format=other"])
        self.assertEqual(data["format"], ["json"])
        self.assertEqual(data["engines"], ["duckduckgo,wikipedia"])

    def test_reject_bad_query_and_response(self):
        for q in ("", "x" * 301, "hello\nworld"):
            with self.assertRaises(ValueError):
                search_client.make_request(q)
        with self.assertRaises(ValueError):
            search_client.clean_results({"results": None})
        self.assertEqual(search_client.clean_results({"results": []})["results"], [])

    def test_only_bounded_http_links_and_no_query_echo(self):
        rows = [{"url": "file:///etc/passwd"}, {"url": "https://user:pass@example.org"}]
        rows.extend({"url": f"https://example.org/{i}", "title": "T" * 400, "content": "x" * 600} for i in range(12))
        output = search_client.clean_results({"query": "private", "results": rows, "unresponsive_engines": ["mock"]})
        self.assertEqual(len(output["results"]), 8)
        self.assertNotIn("query", output)
        self.assertTrue(output["upstream_reported_errors"])
        self.assertEqual(len(output["results"][0]["title"]), 300)
        self.assertEqual(len(output["results"][0]["snippet"]), 500)

if __name__ == "__main__":
    unittest.main()
