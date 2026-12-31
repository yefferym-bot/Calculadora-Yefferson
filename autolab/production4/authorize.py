"""Protected production verifier. Never checks out or executes candidate code.
Only use from the future reviewed main workflow; no secrets during authorization.
"""
import base64,hashlib,json,os,shutil,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path
from policy import *
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"autolab/promotion"))
import approval
import recipe
import verify_signed
sys.path.insert(0,str(ROOT/"autolab/master"))
import coordinator
import artifacts
sys.path.insert(0,str(ROOT/"autolab/reusable"))
import gate_candidate
import analyze
sys.path.insert(0,str(ROOT/"autolab/intelligence"))
import recovery

def api(path):
    return json.loads(subprocess.check_output(["gh","api",path],timeout=60))
def tree(commit):
    g=api(f"repos/{REPO}/git/commits/{commit}")
    require(g["sha"]==commit and hexstr(g["tree"]["sha"],40),"Invalid commit identity")
    t=api(f"repos/{REPO}/git/trees/{g['tree']['sha']}?recursive=1")
    require(t["sha"]==g["tree"]["sha"],"Invalid tree identity")
    return t
def get_input(t,path):
    item=leaves(t).get(path)
    require(item is not None and item[:2]==("100644","blob"),"Missing candidate input")
    b=api(f"repos/{REPO}/git/blobs/{item[2]}")
    require(b["encoding"]=="base64" and b["size"]<=2*1024**2,"Invalid candidate input")
    raw=base64.b64decode(b["content"])
    require(len(raw)==b["size"] and blob(raw)==item[2],"Candidate input digest mismatch")
    return raw
def unpack(archive,dest,meta):
    archive,dest=Path(archive),Path(dest)
    require(archive.stat().st_size==meta["size_in_bytes"] and sha(archive)==meta["digest"][7:],"Artifact archive digest or size mismatch")
    with zipfile.ZipFile(archive) as z:
        names=[i.filename for i in z.infolist()]
        require(len(names)==len(set(names)) and len(names)<=4000 and sum(i.file_size for i in z.infolist())<=2*1024**3,"Invalid archive inventory")
        for i in z.infolist():
            artifacts.safe_name(i.filename.rstrip("/"))
            mode=i.external_attr>>16
            require(not stat.S_ISLNK(mode) and (stat.S_IFMT(mode) in (0,stat.S_IFREG,stat.S_IFDIR)),"Unsafe archive entry")
        require(z.testzip() is None,"Archive CRC failed")
        dest.mkdir(exist_ok=False)
        z.extractall(dest)
def download(a,dest,tmp):
    archive=tmp/(str(a["id"])+".zip")
    with archive.open("wb") as f:
        subprocess.run(["gh","api",f"repos/{REPO}/actions/artifacts/{a['id']}/zip"],stdout=f,check=True,timeout=180)
    unpack(archive,dest,a)
    archive.unlink()
def verify_evidence(p,e,ctx,cur,old,request):
    e=Path(e);rid=ctx["run_id"];commit=ctx["commit"]
    for kind in ARTIFACTS:artifacts.verify(e/kind,kind,ctx)
    summary=read(e/"summary/summary.json");rec=read(e/"summary/recovery.json")
    verify_summary(summary,rec,rid,commit)
    require(recovery.retry_report(read(e/"storage/dependency-retry.json"))==rec["storage_recovery"],"Recovery report differs")
    plan=read(e/"preflight/plan.json")
    require(plan["status"]=="real_candidate_preflight_passed" and plan["commit"]==commit and plan["run_id"]==rid
            and plan["attempt"]==1 and plan["candidate_recipe_sha256"]==ctx["candidate_recipe_sha256"]
            and plan["candidate_source_sha256"]==ctx["candidate_source_sha256"]
            and plan["previous_recipe_sha256"]==ctx["previous_recipe_sha256"]
            and plan["signing_allowed"] is False and plan["production_authorized"] is False,"Invalid candidate plan")
    prev,now=recipe.read(old),recipe.read(cur);req=read(request)
    changes=coordinator.validate_request(req,prev,now,sha(old),sha(cur))
    verify_version(p,prev,now,sha(old),changes)
    require(set(plan["changed_assets"])==changes and plan["candidate_version_code"]==now["version_code"]
            and plan["candidate_version_name"]==now["version_name"],"Plan scope mismatch")
    b=read(e/"build/build-report.json");g=read(e/"gate/decision.json");r=read(e/"release/release-report.json")
    require(g==read(e/"release/decision.json"),"Release decision differs")
    storage=read(e/"storage/storage-report.json");u=read(e/"storage/upgrade-report.json")
    require(storage==read(e/"gate/storage-report.json") and u==read(e/"gate/upgrade-report.json"),"Storage evidence differs")
    with tempfile.TemporaryDirectory() as t:
        t=Path(t)
        pp=recipe.materialize(ROOT/"Calculadora-Yefferson-Proyecto.zip",old,t/"previous.zip")
        cc=recipe.materialize(ROOT/"Calculadora-Yefferson-Proyecto.zip",cur,t/"candidate.zip")
        with zipfile.ZipFile(t/"previous.zip") as x,zipfile.ZipFile(t/"candidate.zip") as y:
            require(x.namelist()==y.namelist(),"Archive layout changed")
            delta=[n for n in x.namelist() if x.read(n)!=y.read(n)]
        coordinator.check_delta(delta,changes)
        cc.update(previous_recipe_sha256=pp["recipe_sha256"],previous_source_sha256=pp["candidate_sha256"],previous_version_code=pp["version_code"],delta_paths=delta)
        require(cc["candidate_sha256"]==ctx["candidate_source_sha256"] and pp["candidate_sha256"]==plan["previous_source_sha256"],"Reconstructed source mismatch")
        require(sha(e/"build/candidate-NO-INSTALAR.zip")==cc["candidate_sha256"] and sha(e/"build/previous.zip")==pp["candidate_sha256"],"Source ZIP differs")
        a={"candidate_run":rid,"candidate_commit":commit,"candidate_sha256":cc["candidate_sha256"],
           "apk_sha256":r["apk_sha256"],"recipe_sha256":cc["recipe_sha256"],"previous_recipe_sha256":pp["recipe_sha256"],
           "version_code":now["version_code"],"version_name":now["version_name"]}
        approval.check_reports(a,b,g,r,storage,u,cc,test_only=False)
        lab={"build":b,"android":{str(api):{"identity":read(e/f"android-{api}/source-identity.json"),
             "functional":read(e/f"android-{api}/report.json"),"interaction":read(e/f"android-{api}/interactions/report.json"),
             "performance":read(e/f"android-{api}/performance/report.json")} for api in (29,33,35)},
             "browser":read(e/"browser/report.json"),"browser_identity":read(e/"browser/source-identity.json")}
        independent=gate_candidate.decide(lab,commit,rid,cc)
        require(all(g[k]==v for k,v in independent.items()),"Independent laboratory gate disagrees")
        for api,report in lab["android"].items():
            for key,name in [("trace","navigation.pftrace"),("preflight","probe.pftrace")]:
                f=e/f"android-{api}/performance/{name}";v=report["performance"][key]
                require(sha(f)==v["sha256"] and f.stat().st_size==v["bytes"],"Trace bytes differ")
    debug=e/"build/TruchApp-AutoLab-debug-NO-INSTALAR.apk";apk=e/"release/TruchApp-ARM-REHEARSAL-NO-INSTALAR.apk"
    require(sha(debug)==b["apk_sha256"] and sha(apk)==r["apk_sha256"] and apk.stat().st_size==r["apk_bytes"],"APK bytes differ")
    expected=read(e/"release/generated-assets.json");d=read(e/"build/generated-assets.json")
    diagnostic="assets/ui/shared/storage-boot.js"
    require({n:h for n,h in expected.items() if n!=diagnostic}=={n:h for n,h in d.items() if n!=diagnostic},"Debug/release assets differ")
    with zipfile.ZipFile(apk) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())) and len(expected)==r["generated_assets_verified"]
                and all(n.startswith("assets/") and hashlib.sha256(z.read(n)).hexdigest()==h for n,h in expected.items()),"Release assets differ")
    cert=r["disposable_certificate_sha256"]
    require(hexstr(cert,64) and cert!=CERT,"Invalid disposable signer")
    # Verify the actual rehearsal certificate, version, ABI and APK rather than trusting its text report.
    verify_signed.verify_apk(apk,apk,cert,now["version_code"],now["version_name"])
    return a,apk,cert
def main(out):
    require(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF"]=="refs/heads/main"
            and os.environ["GITHUB_EVENT_NAME"]=="workflow_run" and os.environ["GITHUB_RUN_ATTEMPT"]=="1","Trusted main workflow only")
    p=read(Path(__file__).with_name("policy.json"));ready(p)
    # Durable reservation must be implemented and independently verified before activation.
    # This phase intentionally has no live authorization path yet.
    raise ValueError("Production activation locked: durable version reservation not implemented")
def evaluate(out,p):
    """Prepared verifier for future activation after version reservation is implemented."""
    event=read(os.environ["GITHUB_EVENT_PATH"])["workflow_run"]
    rid,commit=event["id"],event["head_sha"]
    require(type(rid) is int and rid>0 and hexstr(commit,40),"Invalid event identity")
    run=api(f"repos/{REPO}/actions/runs/{rid}")
    run_identity(p,run,rid,commit)
    require(api(f"repos/{REPO}/branches/{BRANCH}")["commit"]["sha"]==commit,"Candidate is no longer current")
    verify_jobs(api(f"repos/{REPO}/actions/runs/{rid}/attempts/1/jobs?per_page=100"),rid,commit)
    selected=select_artifacts(api(f"repos/{REPO}/actions/runs/{rid}/artifacts?per_page=100"),rid,commit)
    candidate=tree(commit);trusted=tree(p["trusted_harness_commit"])
    raw_cur=get_input(candidate,"autolab/master/candidate.json");raw_req=get_input(candidate,"autolab/master/request.json")
    verify_tree(trusted,candidate,raw_cur,raw_req)
    old=ROOT/"autolab/promotion/current.json"
    require(sha(old)==p["base_recipe_sha256"],"Production recipe changed")
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);cur=t/"candidate.json";cur.write_bytes(raw_cur);req=t/"request.json";req.write_bytes(raw_req)
        ctx={"repository":REPO,"ref":"refs/heads/"+BRANCH,"commit":commit,"run_id":rid,"attempt":1,
             "previous_recipe_sha256":sha(old),"candidate_recipe_sha256":sha(cur),"candidate_source_sha256":read(req)["expected_candidate_source_sha256"]}
        e=t/"evidence";e.mkdir()
        for kind,meta in selected.items():download(meta,e/kind,t)
        a,apk,cert=verify_evidence(p,e,ctx,cur,old,req)
        out=Path(out);out.mkdir(exist_ok=False)
        shutil.copyfile(apk,out/"input.apk")
        decision={"status":"eligible_for_reviewed_activation_only","production_authorized":False,"signing_allowed":False,
                  "input_apk_sha256":sha(apk),"candidate":a,"rehearsal_cert":cert,"expected_production_cert":CERT,
                  "trusted_commit":os.environ["GITHUB_SHA"],"trusted_run":int(os.environ["GITHUB_RUN_ID"]),
                  "physical_ARM_validated":False,"real_data_upgrade_validated":False}
        (out/"decision.json").write_text(json.dumps(decision,indent=2)+"\n")
if __name__=="__main__":main(sys.argv[1])
