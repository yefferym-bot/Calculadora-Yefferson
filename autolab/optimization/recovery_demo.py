"""Native GitHub retry demonstration. Controlled first-attempt failure, never an APK."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
from recovery import recommendation,REPO
def require(ok,msg):
    if not ok:raise ValueError(msg)
def payload():
    return {'schema_version':1,'run_id':int(os.environ['GITHUB_RUN_ID']),'commit':os.environ['GITHUB_SHA'],'producer_attempt':1,'kind':'synthetic_recovery_probe','test_only':True}
def digest(b):return hashlib.sha256(b).hexdigest()
def encoded(x):return (json.dumps(x,sort_keys=True)+'\n').encode()
def prepare(out):
    require(os.environ['GITHUB_RUN_ATTEMPT']=='1','Prepare must never rerun in this proof')
    out=Path(out);out.mkdir(exist_ok=False)
    raw=encoded(payload());(out/'payload.json').write_bytes(raw);(out/'payload.sha256').write_text(digest(raw)+'\n')
def api(path):return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+path],text=True))
def probe(inp,out):
    inp,out=map(Path,(inp,out));raw=(inp/'payload.json').read_bytes()
    require(raw==encoded(payload()) and digest(raw)==(inp/'payload.sha256').read_text().strip(),'Original producer bytes mismatch')
    attempt=int(os.environ['GITHUB_RUN_ATTEMPT'])
    if attempt==1:
        print('CONTROLLED_RECOVERY_PROBE: intentional failure on first attempt, no production action',flush=True)
        raise SystemExit(17)
    require(attempt==2,'Unexpected attempt')
    run=int(os.environ['GITHUB_RUN_ID'])
    first=api(f'/actions/runs/{run}/attempts/1')
    jobs=api(f'/actions/runs/{run}/attempts/1/jobs?per_page=100')
    arts=api(f'/actions/runs/{run}/artifacts?per_page=100')
    plan=recommendation(first,jobs,arts,os.environ['GITHUB_SHA'],'controlled_demo_failure')
    require(plan['action']=='retry_failed_for_feedback' and plan['retain_jobs']==['prepare'] and plan['repeat_jobs']==['retry-probe'],'Recovery plan not authorized for demonstration')
    ref=plan['retained_artifacts'][0]
    # Check actual downloaded archive digest in addition to deterministic content.
    archive=out.parent/'original-input.zip'
    with archive.open('wb') as f:subprocess.run(['gh','api',f"/repos/{REPO}/actions/artifacts/{ref['artifact_id']}/zip"],stdout=f,check=True)
    require('sha256:'+digest(archive.read_bytes())==ref['digest'],'Original archive digest mismatch')
    import zipfile
    with zipfile.ZipFile(archive) as z:
        require(z.testzip() is None and set(z.namelist())=={'payload.json','payload.sha256'},'Archive contents mismatch')
        require(z.read('payload.json')==raw and z.read('payload.sha256')==(inp/'payload.sha256').read_bytes(),'Archive differs from downloaded producer evidence')
    archive.unlink()
    out.mkdir(exist_ok=False)
    report={'status':'selective_retry_proof_passed','run_id':run,'commit':os.environ['GITHUB_SHA'],'producer_attempt':1,'consumer_attempt':2,'original_producer_job_id':ref['job_id'],'original_artifact_id':ref['artifact_id'],'original_archive_digest':ref['digest'],'payload_sha256':digest(raw),'archive_digest_verified':True,'plan':plan,'test_only':True,'production_authorized':False,'permanent_key_used':False}
    (out/'recovery-report.json').write_bytes(encoded(report));print(json.dumps(report,indent=2))
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare(sys.argv[2])
    elif sys.argv[1]=='probe':probe(*sys.argv[2:])
    else:raise SystemExit('Unknown mode')
