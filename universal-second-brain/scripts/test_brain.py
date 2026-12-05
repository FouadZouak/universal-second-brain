import tempfile
import unittest
from pathlib import Path
from brain import Brain


class BrainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.b = Brain(str(Path(self.tmp.name) / "brain"))
        self.b.init("Synthetic project")
        self.source = self.b.raw / "note.txt"
        self.source.write_text("Pilot in June", encoding="utf-8")

    def page(self, pid="pilot"):
        s = next(iter(self.b.sources().values()))
        return {"id": pid, "title": "Pilot", "summary": "Pilot June", "claims": [{"text": "Pilot in June", "status": "reported", "evidence": [{"source_id": s["source_id"], "sha256": s["sha256"], "locator": "line 1"}]}]}

    def test_init_idempotent(self):
        self.assertEqual(self.b.init("Synthetic project")["sources"], 1)
        with self.assertRaises(ValueError):
            self.b.init("Another scope")

    def test_put_and_search(self):
        p = self.page()
        self.assertTrue(self.b.put(p)["changed"])
        self.assertFalse(self.b.put(p)["changed"])
        self.assertEqual(self.b.status()["pages"], 1)
        self.assertEqual(self.b.search("June")[0]["id"], "pilot")
        self.assertEqual(self.source.read_text(), "Pilot in June")

    def test_stale_and_removed(self):
        p = self.page()
        self.b.put(p)
        self.source.write_text("Pilot in July")
        self.assertEqual(self.b.inspect()[2][0]["issue"], "stale_or_missing_evidence")
        with self.assertRaises(ValueError):
            self.b.put(p)
        self.source.unlink()
        self.assertTrue(self.b.inspect()[2])

    def test_links(self):
        self.b.put(self.page())
        p = self.page("launch")
        p["links"] = [{"target": "pilot", "relation": "depends_on"}]
        self.b.put(p)
        self.assertEqual(self.b.status()["links"], 1)
        p["links"][0]["target"] = "missing"
        with self.assertRaises(ValueError):
            self.b.put(p)

    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            self.b.put(self.page("../escape"))

    def test_missing_evidence(self):
        p = self.page()
        p["claims"][0]["evidence"] = []
        with self.assertRaises(ValueError):
            self.b.put(p)

    def test_read_only(self):
        self.b.put(self.page())
        before = {p: p.read_bytes() for p in self.b.wiki.rglob("*") if p.is_file()}
        self.b.search("pilot")
        self.b.inspect()
        self.b.status()
        self.assertEqual(before, {p: p.read_bytes() for p in self.b.wiki.rglob("*") if p.is_file()})

    def test_lock(self):
        with self.b.locked():
            with self.assertRaises(ValueError):
                self.b.put(self.page())

    def test_conflict_flag(self):
        p = self.page()
        p["claims"][0]["status"] = "conflicting"
        self.b.put(p)
        self.assertEqual(self.b.inspect()[2][0]["issue"], "declared_conflict")

    def test_rebuild(self):
        self.b.put(self.page())
        (self.b.wiki / "INDEX.md").unlink()
        self.b.rebuild()
        self.assertIn("pilot.md", (self.b.wiki / "INDEX.md").read_text())


if __name__ == "__main__":
    unittest.main()
