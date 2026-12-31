"""Unit tests exercise policy metadata, not artificial APKs."""
import copy
import unittest
from coordinator import validate_request, check_delta, BASE, GRADLE, ASSET

class PlanTests(unittest.TestCase):
    def setUp(self):
        self.path = ASSET + "ui/lotes/detail/index.html"
        self.previous = {"schema_version": 1, "base_sha256": BASE, "version_code": 164,
                         "version_name": "4.16.102", "test_only": False, "changes": []}
        self.candidate = dict(self.previous, version_code=165, version_name="4.16.103")
        self.request = {"schema_version": 1, "intent": "real_product_change",
                        "previous_recipe_sha256": "a"*64, "candidate_recipe_sha256": "b"*64,
                        "expected_candidate_source_sha256": "c"*64, "changed_assets": [self.path]}
    def check(self):
        return validate_request(self.request, self.previous, self.candidate, "a"*64, "b"*64)
    def test_valid_metadata(self):
        self.assertEqual(self.check(), {self.path})
    def test_experimental(self):
        self.candidate["test_only"] = True
        with self.assertRaises(ValueError): self.check()
    def test_stale_recipe(self):
        self.request["previous_recipe_sha256"] = "d"*64
        with self.assertRaises(ValueError): self.check()
    def test_bad_digest(self):
        self.request["expected_candidate_source_sha256"] = "not-a-hash"
        with self.assertRaises(ValueError): self.check()
    def test_version_not_increased(self):
        self.candidate["version_code"] = 164
        with self.assertRaises(ValueError): self.check()
    def test_version_name_not_changed(self):
        self.candidate["version_name"] = self.previous["version_name"]
        with self.assertRaises(ValueError): self.check()
    def test_no_real_intent(self):
        self.request["intent"] = "test_only"
        with self.assertRaises(ValueError): self.check()
    def test_empty_scope(self):
        self.request["changed_assets"] = []
        with self.assertRaises(ValueError): self.check()
    def test_unapproved_extra_field(self):
        self.request["production_authorized"] = True
        with self.assertRaises(ValueError): self.check()
    def test_storage_boot_protected(self):
        self.request["changed_assets"] = [ASSET + "ui/shared/storage-boot.js"]
        with self.assertRaises(ValueError): self.check()
    def test_duplicate_scope(self):
        self.request["changed_assets"] = [self.path, self.path]
        with self.assertRaises(ValueError): self.check()
    def test_version_only_delta(self):
        with self.assertRaises(ValueError): check_delta([GRADLE], {self.path})
    def test_unexpected_asset(self):
        with self.assertRaises(ValueError): check_delta([GRADLE, self.path, ASSET+"extra.js"], {self.path})
    def test_exact_delta(self):
        check_delta([GRADLE, self.path], {self.path})

if __name__ == "__main__":
    unittest.main(verbosity=2)
