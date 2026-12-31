"""Independent release admission checks, to be run only by reviewed main code."""
import hashlib,json,re,sys
from pathlib import Path
REPO="yefferym-bot/Calculadora-Yefferson"
REPO_ID=1408084116
BRANCH="autolab/master-4"
WORKFLOW=".github/workflows/autolab-master.yml"
ENVIRONMENT="truchapp-production"
CERT="4e9e5117da74ce74896871d87a2b679489eb633da158d90711b4d9d057750733"
APP="com.yefferson.calculadora"
FIELDS={"schema_version","enabled","repository","repository_id","workflow_id","candidate_branch",
        "trusted_harness_commit","trusted_actor_ids","base_recipe_sha256","last_signed_version_code",
        "last_signed_version_name","environment","key_isolation_verified","action_pins_reviewed","ledger_ready"}
INPUTS={"autolab/master/candidate.json","autolab/master/request.json"}
JOBS={"Verify real source and coordinator (no APK)","candidate-build","browser-interactions",
      "android-smoke (29, 2048M)","android-smoke (33, 3072M)","android-smoke (35, 4096M)",
      "upgrade-and-storage","release-gate","release-rehearsal","summary"}
ARTIFACTS={"preflight":"AutoLab-4-preflight","build":"AutoLab-candidate-build-NO-INSTALAR",
           "android-29":"AutoLab-Android-API-29","android-33":"AutoLab-Android-API-33",
           "android-35":"AutoLab-Android-API-35","browser":"AutoLab-Playwright",
           "storage":"AutoLab-upgrade-and-storage-evidence","gate":"AutoLab-reusable-gate",
           "release":"AutoLab-reusable-ARM-NO-INSTALAR","summary":"AutoLab-4-summary"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def hexstr(v,n):
    return isinstance(v,str) and re.fullmatch("[0-9a-f]{"+str(n)+"}",v) is not None
def read(path):
    def unique(pairs):
        d={}
        for k,v in pairs:
            require(k not in d,"Duplicate JSON key")
            d[k]=v
        return d
    return json.loads(Path(path).read_text(encoding="utf-8"),object_pairs_hook=unique)
def sha(path):
    with Path(path).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def shape(p):
    require(set(p)==FIELDS and type(p["schema_version"]) is int and p["schema_version"]==1,"Wrong policy fields")
    require(p["repository"]==REPO and p["repository_id"]==REPO_ID and p["candidate_branch"]==BRANCH
            and p["environment"]==ENVIRONMENT,"Wrong policy scope")
    require(all(type(p[k]) is bool for k in ("enabled","key_isolation_verified","action_pins_reviewed","ledger_ready")),"Invalid policy flags")
    require(type(p["workflow_id"]) is int and p["workflow_id"]>0 and hexstr(p["base_recipe_sha256"],64)
            and type(p["last_signed_version_code"]) is int and 164<=p["last_signed_version_code"]<2100000000
            and isinstance(p["last_signed_version_name"],str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+){2,3}",p["last_signed_version_name"]),"Wrong production baseline")
    require(p["trusted_harness_commit"] is None or hexstr(p["trusted_harness_commit"],40),"Invalid harness commit")
    actors=p["trusted_actor_ids"]
    require(isinstance(actors,list) and all(type(a) is int and a>0 for a in actors) and len(actors)==len(set(actors)),"Invalid actors")
def ready(p):
    shape(p)
    require(p["enabled"] is True,"Automatic production policy disabled")
    require(hexstr(p["trusted_harness_commit"],40) and p["trusted_actor_ids"],"Trusted harness or submitters not approved")
    require(p["key_isolation_verified"] and p["action_pins_reviewed"] and p["ledger_ready"],"Activation prerequisites missing")
def run_identity(p,r,rid,commit):
    ready(p)
    require(type(rid) is int and rid>0 and hexstr(commit,40),"Bad expected run")
    require(r["id"]==rid and r["head_sha"]==commit and r["workflow_id"]==p["workflow_id"]
            and r["path"]==WORKFLOW and r["head_branch"]==BRANCH and r["event"]=="push"
            and r["repository"]["id"]==r["head_repository"]["id"]==REPO_ID
            and r["repository"]["full_name"]==r["head_repository"]["full_name"]==REPO
            and r["run_attempt"]==1 and r["status"]=="completed" and r["conclusion"]=="success","Wrong candidate run")
    require(r["actor"]["id"] in p["trusted_actor_ids"] and r["triggering_actor"]["id"] in p["trusted_actor_ids"],"Unapproved submitter")
def verify_jobs(data,rid,commit):
    rows=data["jobs"]
    require(data["total_count"]==len(rows)==len(JOBS) and {j["name"] for j in rows}==JOBS,"Missing or duplicate required jobs")
    require(len({j["id"] for j in rows})==len(rows),"Duplicate job identity")
    require(all(j["run_id"]==rid and j["head_sha"]==commit and j["run_attempt"]==1
                and j["status"]=="completed" and j["conclusion"]=="success" for j in rows),"Failed, skipped or stale required job")
def select_artifacts(data,rid,commit):
    rows=data["artifacts"];suffix=f"-{rid}-1"
    require(data["total_count"]==len(rows)==len(ARTIFACTS),"Incomplete or unexpected artifact set")
    require(len({x["id"] for x in rows})==len(rows) and len({x["name"] for x in rows})==len(rows),"Duplicate artifact")
    byname={x["name"]:x for x in rows};result={}
    for kind,name in ARTIFACTS.items():
        a=byname.get(name+suffix);require(a is not None,"Missing artifact "+kind)
        r=a["workflow_run"]
        require(type(a["id"]) is int and a["id"]>0 and a["expired"] is False and type(a["size_in_bytes"]) is int
                and 0<a["size_in_bytes"]<=2*1024**3 and isinstance(a["digest"],str)
                and a["digest"].startswith("sha256:") and hexstr(a["digest"][7:],64),"Expired or invalid artifact")
        require(r["id"]==rid and r["head_sha"]==commit and r["head_branch"]==BRANCH
                and r["repository_id"]==r["head_repository_id"]==REPO_ID,"Artifact provenance mismatch")
        result[kind]=a
    return result
def leaves(t):
    require(t["truncated"] is False,"Truncated tree")
    rows=[x for x in t["tree"] if x["type"]!="tree"]
    require(len({x["path"] for x in rows})==len(rows),"Duplicate tree path")
    return {x["path"]:(x["mode"],x["type"],x["sha"]) for x in rows}
def verify_tree(trusted,candidate,recipe,request):
    old,new=leaves(trusted),leaves(candidate)
    require(not (INPUTS & set(old)),"Trusted harness must not contain a candidate")
    for path,raw in [("autolab/master/candidate.json",recipe),("autolab/master/request.json",request)]:
        require(new.pop(path,None)==("100644","blob",blob(raw)),"Candidate input bytes differ")
    require(old==new,"Unreviewed harness, workflow or repository change")
def verify_version(p,previous,current,previous_digest,changed):
    require(previous_digest==p["base_recipe_sha256"] and previous["version_code"]==p["last_signed_version_code"]
            and previous["version_name"]==p["last_signed_version_name"],"Stale production baseline")
    require(previous["test_only"] is False and current["test_only"] is False,"Experimental recipe")
    require(type(current["version_code"]) is int and current["version_code"]>p["last_signed_version_code"]
            and current["version_name"]!=p["last_signed_version_name"] and bool(changed),"Version not advanced or no real change")
def verify_summary(summary,recovery,rid,commit):
    require(summary["status"]=="integral_laboratory_passed" and summary["candidate_ready"] is True
            and summary["apk_generated"] is True and summary["signing_allowed"] is False
            and summary["production_authorized"] is False and summary["commit"]==commit
            and summary["run_id"]==rid and summary["attempt"]==1 and summary["ref"]=="refs/heads/"+BRANCH,"Invalid laboratory summary")
    expected={"preflight","candidate-build","android-smoke","browser-interactions","upgrade-and-storage","release-gate","release-rehearsal"}
    require(set(summary["results"])==expected and all(x=="success" for x in summary["results"].values()),"Incomplete summary")
    require(recovery["status"]=="no_failed_jobs_observed" and recovery["run_id"]==rid and recovery["commit"]==commit
            and recovery["attempt"]==1 and recovery["repository"]==REPO and recovery["diagnoses"]==[]
            and recovery["automatic_patch"] is False and recovery["automatic_workflow_retry"] is False
            and recovery["production_authorized"] is False and recovery["signing_allowed"] is False,"Unresolved diagnostic or invalid recovery")
def preview(p):
    shape(p)
    require(p["enabled"] is False,"Development workflow must never enable signing")
    return {"status":"production_disabled","production_authorized":False,"signing_allowed":False,
            "baseline_code":p["last_signed_version_code"],"required_jobs":len(JOBS),
            "required_artifacts":len(ARTIFACTS),"activation_blockers":["protected_environment_unverified","trusted_harness_and_submitters_not_approved","action_pins_not_reviewed","durable_version_ledger_pending"],
            "physical_ARM_validated":False,"real_data_upgrade_validated":False}
if __name__=="__main__":
    p=read(sys.argv[1]);r=preview(p);Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r))
