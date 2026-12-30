import pathlib
import tempfile
import unittest
from offline import local_index as idx


class OfflineIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        self.db = idx.connect(self.root / "test.sqlite3")
        self.addCleanup(self.db.close)

    def add(self, name, text, title="Example", url="https://example.org/docs"):
        (self.root / name).write_text(text, encoding="utf-8")
        return idx.import_source(self.db, self.root, name, title, url)

    def test_launcher_isolated_and_private_storage_ignored(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        script = (root / "scripts/Offline-Aegis.ps1").read_text()
        for flag in ("--network none", "--pull never", "--read-only",
                     "--cap-drop ALL", "--security-opt no-new-privileges",
                     "target=/sources,readonly", "target=/offline,readonly",
                     "target=/index", "--entrypoint python"):
            self.assertIn(flag, script)
        for forbidden in ("--privileged", "--publish", "webui-data:", "host.docker.internal"):
            self.assertNotIn(forbidden, script)
        self.assertIn("data/", (root / ".gitignore").read_text().splitlines())

    def test_find_passage_and_citation(self):
        result = self.add("sample.txt", "Python list comprehension creates a list.")
        found = idx.search(self.db, "list comprehension")["results"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["citation"], result["source_id"] + ":1")
        self.assertEqual(found[0]["source_url"], "https://example.org/docs")
        self.assertIn("creates a list", found[0]["passage"])
        self.assertEqual(idx.search(self.db, "unrelated")["results"], [])

    def test_persistent_and_duplicate(self):
        first = self.add("sample.md", "Local synthetic evidence.")
        duplicate = self.add("copy.md", "Local synthetic evidence.")
        self.assertFalse(duplicate["imported"])
        self.assertEqual(first["source_id"], duplicate["source_id"])
        with idx.connect(self.root / "test.sqlite3") as db:
            self.assertEqual(len(idx.search(db, "evidence")["results"]), 1)

    def test_changed_source_gets_distinct_citation(self):
        a = self.add("sample.txt", "Evidence first version")
        b = self.add("sample.txt", "Evidence second version")
        self.assertNotEqual(a["source_id"], b["source_id"])
        self.assertEqual(len(idx.search(self.db, "Evidence")["results"]), 2)

    def test_limit_and_literal_query(self):
        for i in range(8):
            self.add(f"{i}.txt", f"evidence sample {i}")
        self.assertEqual(len(idx.search(self.db, "evidence")["results"]), 5)
        self.assertEqual(idx.search(self.db, 'evidence OR nonexistent')["results"], [])
        for invalid in ("", "!", "x" * 301, "a\nb", "x " * 21):
            with self.assertRaises(ValueError):
                idx.search(self.db, invalid)

    def test_reject_unsafe_imports(self):
        for name in ("../sample.txt", "/sample.txt", "dir\\sample.txt", "sample.html"):
            with self.assertRaises(ValueError):
                idx.read_source(self.root, name)
        (self.root / "big.txt").write_bytes(b"x" * (idx.MAX_BYTES + 1))
        with self.assertRaises(ValueError):
            idx.read_source(self.root, "big.txt")
        (self.root / "empty.txt").write_text(" ")
        with self.assertRaises(ValueError):
            idx.read_source(self.root, "empty.txt")
        (self.root / "bad.txt").write_bytes(b"\xff")
        with self.assertRaises(ValueError):
            idx.read_source(self.root, "bad.txt")

    def test_reject_symlinks(self):
        (self.root / "real.txt").write_text("synthetic")
        (self.root / "link.txt").symlink_to(self.root / "real.txt")
        with self.assertRaises(ValueError):
            idx.read_source(self.root, "link.txt")

    def test_metadata_never_fetches(self):
        item = self.add("url.txt", "synthetic source", url="https://example.invalid/no-network")
        self.assertTrue(item["imported"])
        for url in ("file:///tmp/a", "https://x:y@example.org", "https://example.org/?token=test"):
            with self.assertRaises(ValueError):
                idx.validate_metadata("Title", url)

    def test_bounded_passages_and_bom(self):
        (self.root / "long.txt").write_text("a " * 1000 + "needle", encoding="utf-8-sig")
        result = idx.import_source(self.db, self.root, "long.txt", "Long")
        self.assertGreater(result["passages"], 1)
        hits = idx.search(self.db, "needle")["results"]
        self.assertIn("needle", hits[0]["passage"])
        self.assertLessEqual(len(hits[0]["passage"]), idx.PASSAGE_CHARS)


if __name__ == "__main__":
    unittest.main()
