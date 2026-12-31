"""Bridge the real-candidate coordinator to the reviewed integral laboratory."""
import json, os, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "autolab/master"))
from coordinator import inspect, require

BRANCH = "refs/heads/autolab/master-4"
JOBS = {
    "preflight": set(),
    "candidate-build": {"preflight"},
    "android-smoke": {"preflight", "candidate-build"},
    "browser-interactions": {"preflight", "candidate-build"},
    "upgrade-and-storage": {"preflight", "candidate-build"},
    "release-gate": {"preflight", "candidate-build", "android-smoke", "browser-interactions", "upgrade-and-storage"},
    "release-rehearsal": {"preflight", "release-gate"},
    "summary": {"preflight", "candidate-build", "android-smoke", "browser-interactions", "upgrade-and-storage", "release-gate", "release-rehearsal"},
}
ROUTE = "needs.preflight.outputs.candidate_ready == 'true'"
PLAN = "AutoLab-4-preflight-${{ github.run_id }}-${{ github.run_attempt }}"
def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
def context():
    require(os.environ["GITHUB_REF"] == BRANCH and os.environ["GITHUB_RUN_ATTEMPT"] == "1", "Wrong branch or attempt; start a new run")
    return {"commit": os.environ["GITHUB_SHA"], "run_id": int(os.environ["GITHUB_RUN_ID"]), "attempt": 1, "ref": BRANCH}
def bound_plan():
    return {**inspect(ROOT), **context()}
def plan(out):
    result = bound_plan()
    write(out, result)
    ready = result["status"] == "real_candidate_preflight_passed"
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
        f.write("candidate_ready=" + str(ready).lower() + "\n")
    print(json.dumps(result, indent=2))
def prepare(plan_path):
    p = load(plan_path)
    require(p == bound_plan() and p["status"] == "real_candidate_preflight_passed", "Plan or real candidate identity mismatch")
    for src, dst in [(ROOT / "autolab/promotion/current.json", ROOT / "autolab/reusable/previous.json"),
                     (ROOT / "autolab/master/candidate.json", ROOT / "autolab/reusable/candidate.json")]:
        require(not dst.exists(), "Recipe destination already exists")
        shutil.copyfile(src, dst)
def verify_graph(path):
    import yaml
    class UniqueLoader(yaml.BaseLoader):
        pass
    def mapping(loader, node):
        result = {}
        for key, value in node.value:
            k = loader.construct_object(key)
            require(k not in result, "Duplicate YAML key " + str(k))
            result[k] = loader.construct_object(value)
        return result
    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    raw = Path(path).read_text()
    w = yaml.load(raw, Loader=UniqueLoader)
    require(w["permissions"] == {"contents": "read"}, "Unexpected permissions")
    require(w["on"]["push"]["branches"] == ["autolab/master-4"], "Unexpected branch trigger")
    require(not re.search(r"\bsecrets\s*[.\[]|secrets:\s*inherit", raw), "Secret reference forbidden")
    require(set(w["jobs"]) == set(JOBS), "Unexpected job graph")
    for name, expected in JOBS.items():
        job = w["jobs"][name]
        needs = job.get("needs", [])
        if isinstance(needs, str): needs = [needs]
        require(set(needs) == expected and len(needs) == len(expected), "Wrong dependencies: " + name)
        if name not in ("preflight", "summary"):
            require(job.get("if") == ROUTE, "Missing real-candidate guard: " + name)
        require(not any(k in job for k in ("environment", "uses", "secrets")), "Unexpected trust boundary: " + name)
        if name == "summary":
            require(job.get("permissions") == {"contents": "read", "actions": "read"}, "Unexpected diagnostic permissions")
        else:
            require("permissions" not in job, "Unexpected job permissions")
    require(w["jobs"]["preflight"]["if"] == "github.ref == 'refs/heads/autolab/master-4'", "Wrong preflight scope")
    require(w["jobs"]["summary"]["if"] == "always()", "Missing summary")
    matrix = w["jobs"]["android-smoke"]["strategy"]
    require(matrix["fail-fast"] == "false" and matrix["matrix"]["include"] == [
        {"api": "29", "ram": "2048M"}, {"api": "33", "ram": "3072M"}, {"api": "35", "ram": "4096M"}], "Matrix changed")
    # Verify the transport contract, not just the graph.
    suffix = "-${{ github.run_id }}-${{ github.run_attempt }}"
    kind_names = {
        "AutoLab-4-preflight": "preflight",
        "AutoLab-candidate-build-NO-INSTALAR": "build",
        "AutoLab-Android-API-${{ matrix.api }}": "android-${{ matrix.api }}",
        "AutoLab-Android-API-29": "android-29",
        "AutoLab-Android-API-33": "android-33",
        "AutoLab-Android-API-35": "android-35",
        "AutoLab-Playwright": "browser",
        "AutoLab-upgrade-and-storage-evidence": "storage",
        "AutoLab-reusable-gate": "gate",
        "AutoLab-reusable-ARM-NO-INSTALAR": "release",
        "AutoLab-4-summary": "summary",
    }
    def kind(artifact):
        require(artifact.endswith(suffix), "Missing run/attempt in artifact name")
        return kind_names.get(artifact[:-len(suffix)])
    def command(action, k, folder):
        return f'python3 autolab/master/artifacts.py {action} "{k}" "{folder.rstrip("/")}"'
    producers = {}
    seals = 0
    for name, job in w["jobs"].items():
        steps = job["steps"]
        for i, step in enumerate(steps):
            if step.get("uses", "").startswith("actions/upload-artifact@"):
                artifact = step["with"]["name"]
                k = kind(artifact)
                if k:
                    folder = step["with"]["path"]
                    require(i > 0 and steps[i-1].get("run") == command("seal", k, folder)
                            and steps[i-1].get("if") == "success()", "Missing seal: " + artifact)
                    seals += 1
                else:
                    require(step.get("if") == "failure()", "Unsealed successful artifact")
                for n in ([artifact.replace("${{ matrix.api }}", a) for a in ("29","33","35")] if "matrix.api" in artifact else [artifact]):
                    require(n not in producers, "Duplicate artifact: " + n)
                    producers[n] = name
    def ancestors(name):
        return JOBS[name] | set().union(*(ancestors(n) for n in JOBS[name]))
    edges = 0
    for name, job in w["jobs"].items():
        steps = job["steps"]
        for i, step in enumerate(steps):
            if step.get("uses", "").startswith("actions/download-artifact@"):
                inputs = step["with"]
                require(set(inputs) == {"name", "path"}, "Unexpected cross-run download")
                k = kind(inputs["name"])
                require(k and producers.get(inputs["name"]) in ancestors(name), "Artifact producer mismatch: " + name)
                require(i+1 < len(steps) and steps[i+1].get("run") == command("verify", k, inputs["path"])
                        and steps[i+1].get("if") == step.get("if"), "Missing consumer integrity check: " + name)
                edges += 1
    require(edges == 16 and seals == 8, "Unexpected artifact contract count")
    diagnostic = [s for s in w["jobs"]["summary"]["steps"] if s.get("name") == "Diagnose completed jobs and check recovery evidence"]
    require(len(diagnostic) == 1 and diagnostic[0].get("if") == "always()" and diagnostic[0].get("env") == {"GH_TOKEN": "${{ github.token }}"} and diagnostic[0].get("run") == "python3 autolab/intelligence/recovery.py collect master-summary/recovery.json master-storage/dependency-retry.json", "Missing read-only diagnosis")
    require("python3 autolab/intelligence/recovery.py verify-retry evidence/upgrade/dependency-retry.json" in raw, "Missing storage retry gate")
    require("python3 autolab/production4/test_policy.py" in raw and "python3 autolab/production4/policy.py autolab/production4/policy.json master-results/production-policy.json" in raw, "Missing disabled production policy verification")
    require("autolab/production4/authorize.py" not in raw and "autolab/production4/sign.py" not in raw, "Development must never invoke production verifier or signer")
    print(json.dumps({"jobs": len(JOBS), "android_matrix": 3, "artifact_download_edges": edges,
                      "sealed_artifact_producers": seals, "production_secrets": False,
                      "real_candidate_required": True}, indent=2))

def summary(out):
    needs = json.loads(os.environ["NEEDS_JSON"])
    require(set(needs) == JOBS["summary"], "Unexpected result graph")
    ready = needs["preflight"]["outputs"].get("candidate_ready") == "true"
    expected = JOBS["summary"] if ready else {"preflight"}
    statuses = {n: v["result"] for n, v in needs.items()}
    valid = all(v == ("success" if n in expected else "skipped") for n, v in statuses.items())
    result = {**context(), "status": ("integral_laboratory_passed" if ready else "awaiting_real_candidate") if valid else "blocked",
              "candidate_ready": ready, "results": statuses, "apk_generated": statuses["candidate-build"] == "success",
              "production_authorized": False, "signing_allowed": False}
    write(out, result)
    print(json.dumps(result, indent=2))
    require(valid, "Incomplete or failed workflow")
if __name__ == "__main__":
    command, path = sys.argv[1:]
    {"plan": plan, "prepare": prepare, "graph": verify_graph, "summary": summary}[command](path)
