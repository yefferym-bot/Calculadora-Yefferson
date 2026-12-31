"""Policy and transport tests: metadata and text ZIPs only, never sign or build an APK."""
import copy,json,hashlib,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import policy as m
from authorize import unpack
import sign

ROOT=Path(__file__).resolve().parent
RID=123; COMMIT="a"*40
class Tests(unittest.TestCase):
    def setUp(self):
        self.disabled=m.read(ROOT/"policy.json")
        self.p={**self.disabled,"enabled":True,"trusted_harness_commit":"b"*40,"trusted_actor_ids":[7],
                "key_isolation_verified":True,"action_pins_reviewed":True,"ledger_ready":True}
        self.r={"id":RID,"head_sha":COMMIT,"workflow_id":self.p["workflow_id"],"path":m.WORKFLOW,
                "head_branch":m.BRANCH,"event":"push","repository":{"id":m.REPO_ID,"full_name":m.REPO},
                "head_repository":{"id":m.REPO_ID,"full_name":m.REPO},"run_attempt":1,"status":"completed",
                "conclusion":"success","actor":{"id":7},"triggering_actor":{"id":7}}
        self.jobs={"total_count":len(m.JOBS),"jobs":[{"id":i+1,"name":n,"run_id":RID,"head_sha":COMMIT,
                    "run_attempt":1,"status":"completed","conclusion":"success"} for i,n in enumerate(sorted(m.JOBS))]}
        self.arts={"total_count":len(m.ARTIFACTS),"artifacts":[{"id":i+1,"name":n+"-123-1","expired":False,
                   "size_in_bytes":100,"digest":"sha256:"+"e"*64,"workflow_run":{"id":RID,"head_sha":COMMIT,
                   "head_branch":m.BRANCH,"repository_id":m.REPO_ID,"head_repository_id":m.REPO_ID}}
                   for i,n in enumerate(m.ARTIFACTS.values())]}
    def reject(self,fn,*args):
        with self.assertRaises(ValueError):fn(*args)
    def test_disabled(self):self.reject(m.ready,self.disabled)
    def test_preview(self):self.assertFalse(m.preview(self.disabled)["signing_allowed"])
    def test_enabled_preview(self):self.reject(m.preview,self.p)
    def test_missing_isolation(self):
        self.p["key_isolation_verified"]=False;self.reject(m.ready,self.p)
    def test_missing_ledger(self):
        self.p["ledger_ready"]=False;self.reject(m.ready,self.p)
    def test_missing_pins(self):
        self.p["action_pins_reviewed"]=False;self.reject(m.ready,self.p)
    def test_missing_harness(self):
        self.p["trusted_harness_commit"]=None;self.reject(m.ready,self.p)
    def test_missing_actors(self):
        self.p["trusted_actor_ids"]=[];self.reject(m.ready,self.p)
    def test_run(self):m.run_identity(self.p,self.r,RID,COMMIT)
    def test_fork(self):
        self.r["head_repository"]["id"]=1;self.reject(m.run_identity,self.p,self.r,RID,COMMIT)
    def test_failed_run(self):
        self.r["conclusion"]="failure";self.reject(m.run_identity,self.p,self.r,RID,COMMIT)
    def test_attempt(self):
        self.r["run_attempt"]=2;self.reject(m.run_identity,self.p,self.r,RID,COMMIT)
    def test_wrong_workflow(self):
        self.r["workflow_id"]=1;self.reject(m.run_identity,self.p,self.r,RID,COMMIT)
    def test_wrong_event(self):
        self.r["event"]="workflow_dispatch";self.reject(m.run_identity,self.p,self.r,RID,COMMIT)
    def test_wrong_branch(self):
        self.r["head_branch"]="main";self.reject(m.run_identity,self.p,self.r,RID,COMMIT)
    def test_wrong_actor(self):
        self.r["triggering_actor"]["id"]=8;self.reject(m.run_identity,self.p,self.r,RID,COMMIT)
    def test_wrong_commit(self):self.reject(m.run_identity,self.p,self.r,RID,"c"*40)
    def test_jobs(self):m.verify_jobs(self.jobs,RID,COMMIT)
    def test_missing_job(self):
        self.jobs["jobs"].pop();self.reject(m.verify_jobs,self.jobs,RID,COMMIT)
    def test_skipped_job(self):
        self.jobs["jobs"][0]["conclusion"]="skipped";self.reject(m.verify_jobs,self.jobs,RID,COMMIT)
    def test_stale_job(self):
        self.jobs["jobs"][0]["run_id"]=1;self.reject(m.verify_jobs,self.jobs,RID,COMMIT)
    def test_artifacts(self):self.assertEqual(len(m.select_artifacts(self.arts,RID,COMMIT)),10)
    def test_missing_artifact(self):
        self.arts["artifacts"].pop();self.reject(m.select_artifacts,self.arts,RID,COMMIT)
    def test_expired(self):
        self.arts["artifacts"][0]["expired"]=True;self.reject(m.select_artifacts,self.arts,RID,COMMIT)
    def test_bad_digest(self):
        self.arts["artifacts"][0]["digest"]="not-a-hash";self.reject(m.select_artifacts,self.arts,RID,COMMIT)
    def test_wrong_artifact_run(self):
        self.arts["artifacts"][0]["workflow_run"]["id"]=1;self.reject(m.select_artifacts,self.arts,RID,COMMIT)
    def test_duplicate_artifact(self):
        self.arts["artifacts"][1]["id"]=self.arts["artifacts"][0]["id"];self.reject(m.select_artifacts,self.arts,RID,COMMIT)
    def trees(self):
        a={"truncated":False,"tree":[{"path":"workflow.yml","type":"blob","mode":"100644","sha":"a"*40}]}
        b=copy.deepcopy(a)
        for n,raw in [("candidate.json",b"candidate"),("request.json",b"request")]:
            b["tree"].append({"path":"autolab/master/"+n,"type":"blob","mode":"100644","sha":m.blob(raw)})
        return a,b
    def test_tree(self):m.verify_tree(*self.trees(),b"candidate",b"request")
    def test_changed_harness(self):
        a,b=self.trees();b["tree"][0]["sha"]="c"*40;self.reject(m.verify_tree,a,b,b"candidate",b"request")
    def test_wrong_input_bytes(self):self.reject(m.verify_tree,*self.trees(),b"other",b"request")
    def test_truncated_tree(self):
        a,b=self.trees();b["truncated"]=True;self.reject(m.verify_tree,a,b,b"candidate",b"request")
    def versions(self):
        return ({"version_code":164,"version_name":"4.16.102","test_only":False},
                {"version_code":165,"version_name":"4.16.103","test_only":False})
    def test_version(self):m.verify_version(self.p,*self.versions(),self.p["base_recipe_sha256"],["html"])
    def test_downgrade(self):
        a,b=self.versions();b["version_code"]=164;self.reject(m.verify_version,self.p,a,b,self.p["base_recipe_sha256"],["html"])
    def test_experimental(self):
        a,b=self.versions();b["test_only"]=True;self.reject(m.verify_version,self.p,a,b,self.p["base_recipe_sha256"],["html"])
    def test_no_change(self):self.reject(m.verify_version,self.p,*self.versions(),self.p["base_recipe_sha256"],[])
    def test_old_base(self):self.reject(m.verify_version,self.p,*self.versions(),"0"*64,["html"])
    def summary(self):
        s={"status":"integral_laboratory_passed","candidate_ready":True,"apk_generated":True,"signing_allowed":False,
           "production_authorized":False,"commit":COMMIT,"run_id":RID,"attempt":1,"ref":"refs/heads/"+m.BRANCH,
           "results":{n:"success" for n in ("preflight","candidate-build","android-smoke","browser-interactions","upgrade-and-storage","release-gate","release-rehearsal")}}
        r={"status":"no_failed_jobs_observed","run_id":RID,"commit":COMMIT,"attempt":1,"repository":m.REPO,
           "diagnoses":[],"automatic_patch":False,"automatic_workflow_retry":False,"production_authorized":False,"signing_allowed":False}
        return s,r
    def test_summary(self):m.verify_summary(*self.summary(),RID,COMMIT)
    def test_waiting_candidate(self):
        s,r=self.summary();s["candidate_ready"]=False;self.reject(m.verify_summary,s,r,RID,COMMIT)
    def test_forged_authorization(self):
        s,r=self.summary();s["signing_allowed"]=True;self.reject(m.verify_summary,s,r,RID,COMMIT)
    def test_unresolved_diagnosis(self):
        s,r=self.summary();r["diagnoses"]=[{"category":"unknown_failure"}];self.reject(m.verify_summary,s,r,RID,COMMIT)
    def archive(self,name,damaged=False,duplicate=False):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"text.zip";out=Path(d)/"out"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr(name,"text fixture")
                if duplicate:z.writestr(name,"second")
            meta={"size_in_bytes":p.stat().st_size,"digest":"sha256:"+(("0"*64) if damaged else hashlib.sha256(p.read_bytes()).hexdigest())}
            if name=="report.txt" and not damaged and not duplicate:
                unpack(p,out,meta);self.assertEqual((out/name).read_text(),"text fixture")
            else:self.reject(unpack,p,out,meta)
    def test_zip(self):self.archive("report.txt")
    def test_zip_digest(self):self.archive("report.txt",True)
    def test_zip_traversal(self):self.archive("../report.txt")
    def test_zip_duplicates(self):self.archive("report.txt",duplicate=True)
    def test_signer_wrong_branch(self):
        with patch.dict("os.environ",{"GITHUB_REPOSITORY":m.REPO,"GITHUB_REF":"refs/heads/"+m.BRANCH,
                                      "GITHUB_EVENT_NAME":"workflow_run","GITHUB_RUN_ATTEMPT":"1"}):
            self.reject(sign.trusted_context)
    def test_signer_main_context(self):
        with patch.dict("os.environ",{"GITHUB_REPOSITORY":m.REPO,"GITHUB_REF":"refs/heads/main",
                                      "GITHUB_EVENT_NAME":"workflow_run","GITHUB_RUN_ATTEMPT":"1"}):
            sign.trusted_context()
    def test_reservation_lock(self):
        with patch.object(sign,"check_input"):
            self.reject(sign.sign_exact_after_reservation,None,None,None)
if __name__=="__main__":unittest.main(verbosity=2)
