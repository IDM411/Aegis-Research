import base64
import io
import pathlib
import tempfile
import unittest
from unittest.mock import patch
from offline import import_staged, local_index
from web import fetch_page


class CollectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.db = local_index.connect(self.root / "test.sqlite3")
        self.addCleanup(self.db.close)
        self.metadata = fetch_page.save(self.root, "https://example.org/docs", "Synthetic",
                                        "Python example\n  indent")

    def test_fetch_output_import_and_dedup(self):
        result = import_staged.import_staged(self.db, self.root, self.metadata)
        self.assertTrue(result["imported"])
        duplicate = import_staged.import_staged(self.db, self.root, self.metadata)
        self.assertFalse(duplicate["imported"])
        manual = local_index.import_source(self.db, self.root, self.metadata["filename"],
                                           self.metadata["title"], self.metadata["source_url"])
        self.assertFalse(manual["imported"])
        self.assertEqual(result["source_id"], manual["source_id"])
        found = local_index.search(self.db, "Python")["results"]
        self.assertEqual(found[0]["source_url"], self.metadata["source_url"])
        self.assertIn("  indent", found[0]["passage"])

    def test_content_tamper_rejected(self):
        path = self.root / self.metadata["filename"]
        data = path.read_bytes()
        path.write_bytes(b"X" + data[1:])
        with self.assertRaises(ValueError):
            import_staged.import_staged(self.db, self.root, self.metadata)
        self.assertEqual(local_index.search(self.db, "Python")["results"], [])

    def test_metadata_tamper_or_path_rejected(self):
        for override in ({"title":"Other"}, {"source_url":"https://example.org/else"},
                         {"filename":"../bad.txt"}, {"bytes":1}, {"bytes":True},
                         {"source_url":"http://example.org/docs"}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                import_staged.import_staged(self.db, self.root, {**self.metadata, **override})

    def test_symlink_rejected(self):
        path = self.root / self.metadata["filename"]
        other = self.root / "other.txt"
        path.rename(other)
        path.symlink_to(other)
        with self.assertRaises(ValueError):
            import_staged.verified_staging(self.root, self.metadata)

    def test_approved_stdin_exact_url_and_validation(self):
        for url in ("https://example.org/docs", "https://localhost/"):
            stream = io.TextIOWrapper(io.BytesIO(base64.b64encode(url.encode()) + b"\n"))
            with patch.object(fetch_page.sys, "stdin", stream):
                if url.endswith("docs"):
                    self.assertEqual(fetch_page.approved_stdin(), url)
                else:
                    with self.assertRaises(ValueError):
                        fetch_page.approved_stdin()

    def test_launcher_preserves_boundaries(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        script = (root / "scripts/Collect-Aegis.ps1").read_text()
        online, offline = script.split("# Separate offline process")
        self.assertIn("Type FETCH", online)
        self.assertIn("--network bridge", online)
        self.assertNotIn("target=/index", online)
        self.assertIn("Type IMPORT", online)
        self.assertIn("--network none", offline)
        self.assertIn("target=/staging,readonly", offline)
        self.assertIn("target=/index", offline)
        self.assertNotIn("target=/web", offline)
        self.assertNotIn("target=/sources", script)

    def test_compact_output_and_json_opt_in(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        script = (root / "scripts/Research-Aegis.ps1").read_text()
        for item in ("[switch]$Json", "if ($Json)", "Safe-TerminalText $answer",
                     "Sources (retrieved passages)", "Use -Json", "Citation check:"):
            self.assertIn(item, script)


if __name__ == "__main__":
    unittest.main()
