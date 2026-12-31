"""Read-only diagnosis and recovery decisions. Only the fixed Gradle wrapper can retry."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/"flow"))
from dependency_retry import dependency_429, retry_delay
from diagnosis import diagnose, normalized, MAX_LINES, MAX_CHARS
from knowledge import validate, replay

REPO = "yefferym-bot/Calculadora-Yefferson"
BRANCH = "refs/heads/autolab/master-4"
WORKFLOW = ".github/workflows/autolab-master.yml"
MAX_LOG = 2_000_000
FAILURES = {"failure", "timed_out", "cancelled", "action_required", "startup_failure", "stale"}
ACTIONS = {"bounded_storage_retry": 1, "review_existing_cleanup": 0,
           "review_runner_temp": 0, "review_graph_contract": 0}
JOBS = {"Verify real source and coordinator (no APK)", "candidate-build", "android-smoke",
        "android-smoke (29, 2048M)", "android-smoke (33, 3072M)", "android-smoke (35, 4096M)",
        "browser-interactions", "upgrade-and-storage", "release-gate", "release-rehearsal", "summary"}
def require(ok, msg):
    if not ok: raise ValueError(msg)
def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
def write(path, result):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
def catalog():
    old = read(ROOT/"knowledge.json")
    rows = validate(old)
    book = read(ROOT/"casebook.json")
    require(set(book) == {"schema_version","repository","records"} and book["schema_version"] == 1
            and book["repository"] == REPO, "Invalid casebook")
    added = book["records"]
    require(isinstance(added,list) and len(added) <= 100, "Invalid new cases")
    ids = [x["id"] for x in rows+added]
    require(len(ids) == len(set(ids)), "Duplicate knowledge id")
    for x in added:
        require(set(x) == {"id","category","job","marker","status","failure_run","validation_run","action","limit","limitations"}, "Unreviewed field")
        require(x["job"] in JOBS and x["action"] in ACTIONS and type(x["limit"]) is int
                and x["limit"] == ACTIONS[x["action"]], "Unknown recovery action")
        require(type(x["failure_run"]) is int and type(x["validation_run"]) is int
                and 0 < x["failure_run"] != x["validation_run"] > 0, "Missing evidence")
        require(all(isinstance(x[k],str) and 0 < len(x[k]) <= 2000 for k in
                    ("id","category","marker","status","limitations")), "Invalid case fields")
    return old, added
def assess(job, lines, conclusion, scope="bounded_excerpt"):
    require(job in JOBS, "Unexpected job")
    old, added = catalog()
    clean = normalized(lines)
    # The historical classifier remains advisory; current integrity violations have priority.
    d = diagnose(lines, conclusion if conclusion in ("failure","success","cancelled","timed_out","skipped") else "failure")
    explicit = [x for x in clean if re.fullmatch(
        r"(?:ValueError|AssertionError|ERROR): (?:Artifact identity mismatch|Artifact file inventory or SHA256 mismatch|Missing or invalid manifest|Candidate source identity mismatch|Recipe identity mismatch|Wrong run scope|Plan or real candidate identity mismatch|Unsafe or hidden artifact path|Artifact symlink rejected|Required evidence missing: .+|Empty required evidence: .+)",x)]
    if explicit and d["severity"] != "critical":
        d.update(category="artifact_integrity_failure",severity="critical",recommendation="block_and_review_provenance")
    if d["severity"] != "critical" and any(re.fullmatch(r"ValueError: Missing seal: .+", x) for x in clean):
        d.update(category="workflow_validation_failure",severity="high",recommendation="review_graph_contract")
    matches = []
    if conclusion == "failure" and d["severity"] != "critical":
        for x in added:
            if x["job"] == job and any(x["marker"] in line and not line.startswith(("print(","raise ","assert ","echo ","run:")) for line in clean):
                matches.append({"id":x["id"],"status":x["status"],"relationship":"related_historical_case",
                                "failure_run":x["failure_run"],"validation_run":x["validation_run"]})
        for x in validate(old):
            if x["job"] == job and x["category"] == d["category"] and x["status"] != "controlled_proof" and len(d["findings"]) == 1:
                if any(x["marker"] in clean[i-1] for i in d["findings"][0]["evidence_line_numbers"]):
                    matches.append({"id":x["id"],"status":x["status"],"relationship":"related_previous_workflow",
                                    "failure_run":x["failure"][0],"validation_run":x["validation"][0]})
    return {"job":job,"scope":scope,"category":d["category"],"severity":d["severity"],
            "recommendation":d["recommendation"],"related_cases":matches,
            "decision":"block_integrity" if d["severity"]=="critical" else "review_required",
            "automatic_retry_allowed":False,"automatic_patch_allowed":False,"production_authorized":False}
def retry_report(data):
    required = {"attempts","first_exit_code","retry_reason","delay_seconds","final_exit_code","production_authorized"}
    require(set(data)==required and type(data["attempts"]) is int and data["attempts"] in (1,2)
            and data["production_authorized"] is False and type(data["first_exit_code"]) is int
            and type(data["final_exit_code"]) is int and data["final_exit_code"]==0
            and type(data["delay_seconds"]) is int, "Invalid storage recovery evidence")
    if data["attempts"]==1:
        require(data["first_exit_code"]==0 and data["retry_reason"] is None and data["delay_seconds"]==0,"Unexpected retry state")
    else:
        require(data["first_exit_code"]!=0 and data["retry_reason"]=="exact_dependency_http429"
                and 120<=data["delay_seconds"]<=300,"Retry policy violation")
    return {"action":"bounded_storage_retry" if data["attempts"]==2 else "none",
            "attempts":data["attempts"],"recovered":data["attempts"]==2,
            "delay_seconds":data["delay_seconds"],"production_authorized":False}
def bounded_api(path, limit):
    # Temporary raw evidence never enters an artifact. Bound runtime and returned bytes.
    with tempfile.TemporaryFile() as f:
        try:
            r=subprocess.run(["gh","api",path],stdout=f,stderr=subprocess.DEVNULL,timeout=20,check=False)
        except (OSError,subprocess.TimeoutExpired):
            return None
        if r.returncode or f.tell()>limit: return None
        f.seek(0);return f.read(limit+1)
def excerpt(job_id):
    raw=bounded_api(f"repos/{REPO}/actions/jobs/{job_id}/logs",MAX_LOG)
    if raw is None: return [],"log_unavailable_or_oversized"
    lines=raw.decode("utf-8",errors="replace").splitlines()[-MAX_LINES:]
    while sum(map(len,lines))>MAX_CHARS:lines=lines[len(lines)//2:]
    return lines,"bounded_tail_not_complete"
def validate_jobs(meta, run, commit):
    require(type(meta["total_count"]) is int and meta["total_count"]==len(meta["jobs"]) and len(meta["jobs"])<=30,"Incomplete job metadata")
    ids=set(); names=set()
    for j in meta["jobs"]:
        require(j["run_id"]==run and j["head_sha"]==commit and j["run_attempt"]==1
                and type(j["id"]) is int and j["id"]>0 and j["id"] not in ids
                and j["name"] in JOBS and j["name"] not in names,"Job identity mismatch")
        ids.add(j["id"]);names.add(j["name"])
    require("Verify real source and coordinator (no APK)" in names,"Preflight metadata missing")
    return meta["jobs"]
def collect(out, storage_path):
    require(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF"]==BRANCH
            and os.environ["GITHUB_RUN_ATTEMPT"]=="1","Wrong diagnostic scope")
    rid=int(os.environ["GITHUB_RUN_ID"]);commit=os.environ["GITHUB_SHA"]
    result={"schema_version":1,"repository":REPO,"commit":commit,"run_id":rid,"attempt":1,
            "status":"diagnostic_incomplete","diagnoses":[],"observed_jobs":[],"storage_recovery":None,
            "automatic_workflow_retry":False,"automatic_patch":False,"production_authorized":False,
            "signing_allowed":False,"raw_logs_embedded":False,"knowledge_update":"review_and_regression_required"}
    try:
        raw=bounded_api(f"repos/{REPO}/actions/runs/{rid}/attempts/1/jobs?per_page=100",MAX_LOG)
        require(raw is not None,"Job metadata unavailable")
        jobs=validate_jobs(json.loads(raw),rid,commit)
        for j in jobs:
            if j["name"]=="summary":continue
            result["observed_jobs"].append({"id":j["id"],"name":j["name"],"conclusion":j["conclusion"]})
            if j["conclusion"] in FAILURES:
                lines,scope=excerpt(j["id"])
                d=assess(j["name"],lines,j["conclusion"],scope)
                result["diagnoses"].append({"job_id":j["id"],**d})
        if any(j["name"]=="upgrade-and-storage" and j["conclusion"]=="success" for j in jobs):
            result["storage_recovery"]=retry_report(read(storage_path))
        result["status"]="review_required" if result["diagnoses"] else "no_failed_jobs_observed"
        write(out,result)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        # No exception strings from untrusted logs; no success if evidence cannot be checked.
        result["error_type"]=type(exc).__name__;write(out,result);raise
    print(json.dumps(result,ensure_ascii=False))
def replay_all(out):
    old, added=catalog()
    historical=replay(old,read(ROOT/"diagnosis-history.json"))
    raw=(ROOT/"dependency-429.txt").read_text()
    require(dependency_429(raw) and retry_delay(raw)==120,"Historical dependency predicate changed")
    write(out,{"status":"passed","historical_cases":historical["cases"],"catalog_records":len(old["records"])+len(added),
               "dependency_case":"exact_pretest_429","production_authorized":False,
               "scope":"curated historical excerpts, not blind validation"})
if __name__=="__main__":
    if sys.argv[1]=="replay":replay_all(sys.argv[2])
    elif sys.argv[1]=="collect":collect(*sys.argv[2:])
    elif sys.argv[1]=="verify-retry":print(json.dumps(retry_report(read(sys.argv[2]))))
    else:raise ValueError("Unknown command")
