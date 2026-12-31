"""Same-run artifact integrity contract; not a production trust or signature authority."""
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath

MANIFEST = "artifact-manifest.json"
ROOT = Path(__file__).resolve().parents[2]
BRANCH = "refs/heads/autolab/master-4"
MAX_FILES = 2000
MAX_BYTES = 2 * 1024**3
HEX = re.compile(r"[0-9a-f]{64}")
SPECS = {
    "preflight": {"plan.json", "graph.json", "tests.txt", "artifact-tests.txt", "diagnosis-tests.txt", "knowledge-tests.txt", "recovery-tests.txt", "knowledge-replay.json", "production-policy-tests.txt", "production-policy.json"},
    "build": {"candidate-NO-INSTALAR.zip", "previous.zip", "build-report.json", "transfer.json",
              "TruchApp-AutoLab-debug-NO-INSTALAR.apk", "generated-assets.json", "signature-check.txt"},
    "android-29": {"source-identity.json", "report.json", "interactions/report.json",
                   "performance/report.json", "performance/navigation.pftrace", "performance/probe.pftrace"},
    "android-33": {"source-identity.json", "report.json", "interactions/report.json",
                   "performance/report.json", "performance/navigation.pftrace", "performance/probe.pftrace"},
    "android-35": {"source-identity.json", "report.json", "interactions/report.json",
                   "performance/report.json", "performance/navigation.pftrace", "performance/probe.pftrace"},
    "browser": {"source-identity.json", "report.json"},
    "storage": {"storage-report.json", "upgrade-report.json", "dependency-retry.json",
                "TEST-com.yefferson.calculadora.data.StorageTest.xml"},
    "gate": {"decision.json", "diagnosis.json", "storage-report.json", "upgrade-report.json"},
    "release": {"release-report.json", "decision.json", "TruchApp-ARM-REHEARSAL-NO-INSTALAR.apk",
                "generated-assets.json", "signature.txt", "badging.txt", "disposable-cert-sha256.txt"},
    "summary": {"summary.json", "recovery.json"},
}
def require(ok, msg):
    if not ok:
        raise ValueError(msg)
def digest(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()
def read(path):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            require(k not in d, "Duplicate JSON key")
            d[k] = v
        return d
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)
def identity(root):
    root = Path(root)
    require(os.environ["GITHUB_REF"] == BRANCH and os.environ["GITHUB_RUN_ATTEMPT"] == "1", "Wrong run scope")
    candidate, request = root/"autolab/master/candidate.json", root/"autolab/master/request.json"
    require(candidate.is_file() == request.is_file(), "Incomplete candidate input")
    recipe_hash = source_hash = None
    if candidate.is_file():
        r = read(request)
        recipe_hash, source_hash = digest(candidate), r["expected_candidate_source_sha256"]
        require(recipe_hash == r["candidate_recipe_sha256"] and HEX.fullmatch(source_hash), "Candidate identity mismatch")
    return {"repository": os.environ["GITHUB_REPOSITORY"], "ref": BRANCH,
            "commit": os.environ["GITHUB_SHA"], "run_id": int(os.environ["GITHUB_RUN_ID"]),
            "attempt": 1, "previous_recipe_sha256": digest(root/"autolab/promotion/current.json"),
            "candidate_recipe_sha256": recipe_hash, "candidate_source_sha256": source_hash}
def safe_name(name):
    p = PurePosixPath(name)
    require(name and not p.is_absolute() and "\\" not in name and ":" not in name
            and not any(x in ("", ".", "..") or x.startswith(".") for x in name.split("/")),
            "Unsafe or hidden artifact path")
def inventory(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), "Missing artifact directory")
    files, total = {}, 0
    for p in sorted(root.rglob("*")):
        name = p.relative_to(root).as_posix()
        safe_name(name)
        mode = p.lstat().st_mode
        require(not stat.S_ISLNK(mode), "Artifact symlink rejected")
        if stat.S_ISDIR(mode):
            continue
        require(stat.S_ISREG(mode), "Unexpected file type")
        if name == MANIFEST:
            continue
        size = p.stat().st_size
        total += size
        require(len(files) < MAX_FILES and total <= MAX_BYTES, "Artifact exceeds bounded inventory")
        files[name] = {"bytes": size, "sha256": digest(p)}
    return files
def check_required(kind, files):
    require(kind in SPECS, "Unknown artifact type")
    require(SPECS[kind] <= set(files), "Required evidence missing: " + kind)
    require(all(files[n]["bytes"] > 0 for n in SPECS[kind]), "Empty required evidence: " + kind)
def seal(root, kind, ctx):
    root = Path(root)
    require(not (root/MANIFEST).exists() and not (root/MANIFEST).is_symlink(), "Existing manifest")
    files = inventory(root)
    check_required(kind, files)
    require(kind in ("preflight", "summary") or ctx["candidate_source_sha256"] is not None,
            "Real candidate identity required")
    data = {"schema_version": 1, "kind": kind, "identity": ctx, "files": files}
    (root/MANIFEST).write_text(json.dumps(data, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return data
def verify(root, kind, ctx):
    root = Path(root)
    manifest = root/MANIFEST
    require(manifest.is_file() and not manifest.is_symlink() and manifest.stat().st_size <= 2*1024**2,
            "Missing or invalid manifest")
    data = read(manifest)
    require(set(data) == {"schema_version", "kind", "identity", "files"}
            and type(data["schema_version"]) is int and data["schema_version"] == 1
            and data["kind"] == kind and data["identity"] == ctx, "Artifact identity mismatch")
    require(kind in ("preflight", "summary") or ctx["candidate_source_sha256"] is not None,
            "Real candidate identity required")
    files = inventory(root)
    check_required(kind, files)
    require(data["files"] == files, "Artifact file inventory or SHA256 mismatch")
    return data
if __name__ == "__main__":
    action, kind, folder = sys.argv[1:]
    result = {"seal": seal, "verify": verify}[action](folder, kind, identity(ROOT))
    print(json.dumps({"artifact": kind, "action": action, "files": len(result["files"]),
                      "run_id": result["identity"]["run_id"], "manifest_sha256": digest(Path(folder)/MANIFEST)}))
