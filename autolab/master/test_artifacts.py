"""Exercise artifact transport on tiny text fixtures only; never create an APK."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from artifacts import MANIFEST, SPECS, seal, verify, identity

class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.ctx = {"repository": "test/repo", "ref": "refs/heads/test", "commit": "a"*40,
                    "run_id": 1, "attempt": 1, "previous_recipe_sha256": "b"*64,
                    "candidate_recipe_sha256": None, "candidate_source_sha256": None}
        for name in SPECS["preflight"]:
            (self.root/name).write_text("fixture: "+name)
    def sealed(self):
        seal(self.root, "preflight", self.ctx)
    def rejected(self):
        with self.assertRaises(ValueError):
            verify(self.root, "preflight", self.ctx)
    def test_valid(self):
        self.sealed()
        self.assertEqual(len(verify(self.root, "preflight", self.ctx)["files"]), len(SPECS["preflight"]))
    def test_tampering_same_length(self):
        self.sealed()
        p = self.root/"plan.json"
        p.write_text("x"*p.stat().st_size)
        self.rejected()
    def test_missing_file(self):
        self.sealed()
        (self.root/"plan.json").unlink()
        self.rejected()
    def test_extra_file(self):
        self.sealed()
        (self.root/"extra.txt").write_text("extra")
        self.rejected()
    def test_missing_manifest(self):
        self.rejected()
    def test_wrong_run(self):
        self.sealed()
        self.ctx["run_id"] = 2
        self.rejected()
    def test_wrong_attempt(self):
        self.sealed()
        self.ctx["attempt"] = 2
        self.rejected()
    def test_wrong_commit(self):
        self.sealed()
        self.ctx["commit"] = "c"*40
        self.rejected()
    def test_wrong_repository(self):
        self.sealed()
        self.ctx["repository"] = "other/repo"
        self.rejected()
    def test_wrong_ref(self):
        self.sealed()
        self.ctx["ref"] = "refs/heads/other"
        self.rejected()
    def test_wrong_recipe(self):
        self.sealed()
        self.ctx["previous_recipe_sha256"] = "d"*64
        self.rejected()
    def test_wrong_candidate(self):
        self.sealed()
        self.ctx["candidate_source_sha256"] = "e"*64
        self.rejected()
    def test_wrong_kind(self):
        self.sealed()
        with self.assertRaises(ValueError):
            verify(self.root, "summary", self.ctx)
    def test_symlink(self):
        self.sealed()
        (self.root/"linked.txt").symlink_to(self.root/"plan.json")
        self.rejected()
    def test_hidden_file(self):
        self.sealed()
        (self.root/".hidden").write_text("hidden")
        self.rejected()
    def test_empty_required(self):
        (self.root/"plan.json").write_text("")
        with self.assertRaises(ValueError):
            self.sealed()
    def test_existing_manifest(self):
        self.sealed()
        with self.assertRaises(ValueError):
            self.sealed()
    def test_duplicate_json_key(self):
        self.sealed()
        p=self.root/MANIFEST
        p.write_text(p.read_text().replace('"schema_version": 1','"schema_version": 1, "schema_version": 1'))
        self.rejected()

if __name__ == "__main__":
    unittest.main(verbosity=2)
