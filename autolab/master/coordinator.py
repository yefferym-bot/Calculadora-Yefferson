"""AutoLab 4.0 stage 1: verify the real base and candidate intent; never authorize signing."""
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path
from recipe import materialize, validate, BASE

BASE_RECIPE_SHA = "34a35c3c41786dff6485a5319b44ff01b441ae34ad1887ac144c62c6de7811ca"
BASE_SOURCE_SHA = "3dd20486b5a374d2b06178e7a02c5c794158b03c733ff547439a6f39b575fbb9"
BASE_VERSION = 164
BASE_NAME = "4.16.102"
GRADLE = "app/build.gradle"
HEX = re.compile(r"[0-9a-f]{64}")
ASSET = "app/src/main/assets/"
def require(condition, message):
    if not condition:
        raise ValueError(message)
def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()
def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def validate_request(request, previous, candidate, previous_hash, candidate_hash):
    require(set(request) == {"schema_version", "intent", "previous_recipe_sha256",
            "candidate_recipe_sha256", "expected_candidate_source_sha256", "changed_assets"},
            "Unexpected request fields")
    require(type(request["schema_version"]) is int and request["schema_version"] == 1
            and request["intent"] == "real_product_change", "No real change requested")
    for field in ("previous_recipe_sha256", "candidate_recipe_sha256", "expected_candidate_source_sha256"):
        require(isinstance(request[field], str) and HEX.fullmatch(request[field]), "Invalid digest")
    require(request["previous_recipe_sha256"] == previous_hash
            and request["candidate_recipe_sha256"] == candidate_hash, "Recipe identity mismatch")
    validate(previous)
    validate(candidate)
    require(previous["test_only"] is False and candidate["test_only"] is False,
            "Experimental candidate is ineligible")
    require(candidate["version_code"] > previous["version_code"]
            and candidate["version_name"] != previous["version_name"], "Version must advance")
    paths = request["changed_assets"]
    require(isinstance(paths, list) and 1 <= len(paths) <= 39
            and all(isinstance(p, str) and p.startswith(ASSET)
                    and p.endswith((".html", ".css", ".js"))
                    and p != ASSET + "ui/shared/storage-boot.js" for p in paths),
            "Invalid declared asset scope")
    require(len(paths) == len(set(paths)), "Duplicate declared path")
    return set(paths)
def check_delta(actual, expected):
    require(GRADLE in actual and len(actual) > 1, "Version-only candidate rejected")
    require(set(actual) - {GRADLE} == set(expected), "Candidate scope mismatch")
def inspect(root):
    root = Path(root)
    base = root / "Calculadora-Yefferson-Proyecto.zip"
    previous = root / "autolab/promotion/current.json"
    master = root / "autolab/master"
    candidate, request = master / "candidate.json", master / "request.json"
    require(sha(base) == BASE, "Historical ZIP identity mismatch")
    require(sha(previous) == BASE_RECIPE_SHA, "Current recipe differs from reviewed 164")
    p = read(previous)
    require(p["version_code"] == BASE_VERSION and p["version_name"] == BASE_NAME
            and p["test_only"] is False, "Unexpected current release")
    report = {"schema_version": 1, "production_base": BASE_VERSION,
              "production_version_name": BASE_NAME, "base_zip_sha256": BASE,
              "previous_recipe_sha256": sha(previous), "signing_allowed": False,
              "production_authorized": False, "apk_compiled": False,
              "full_lab_executed": False}
    with tempfile.TemporaryDirectory() as tmp:
        old_zip = Path(tmp) / "previous.zip"
        materialize(base, previous, old_zip)
        require(sha(old_zip) == BASE_SOURCE_SHA, "Reconstructed 164 source mismatch")
        report["previous_source_sha256"] = sha(old_zip)
        require(candidate.is_file() == request.is_file(), "Incomplete real candidate input")
        if not candidate.is_file():
            report["status"] = "awaiting_real_candidate"
            return report
        c, r = read(candidate), read(request)
        expected = validate_request(r, p, c, sha(previous), sha(candidate))
        new_zip = Path(tmp) / "candidate.zip"
        materialize(base, candidate, new_zip)
        require(sha(new_zip) == r["expected_candidate_source_sha256"],
                "Candidate source identity mismatch")
        with zipfile.ZipFile(old_zip) as old, zipfile.ZipFile(new_zip) as new:
            require(old.namelist() == new.namelist(), "Archive layout changed")
            delta = [name for name in old.namelist() if old.read(name) != new.read(name)]
        check_delta(delta, expected)
        report.update(status="real_candidate_preflight_passed",
                      candidate_version_code=c["version_code"],
                      candidate_version_name=c["version_name"],
                      candidate_recipe_sha256=sha(candidate),
                      candidate_source_sha256=sha(new_zip),
                      changed_assets=sorted(expected))
        return report
if __name__ == "__main__":
    root, output = map(Path, sys.argv[1:])
    result = inspect(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
