"""Feedback only. Verify same-run retained archives before the Android retry."""
import hashlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
from recovery import recommendation,REPO,REPO_ID
ROOT=Path(__file__).resolve().parent
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text())
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def api(path):return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+path],text=True))
def initial():
    require(os.environ['GITHUB_REF']=='refs/heads/autolab/recovery-lab','Feedback branch only')
    require(os.environ['GITHUB_RUN_ATTEMPT']=='1','No rebuild under a retained attempt')
    c=read('autolab/reusable/candidate.json')
    require(c['test_only'] is True,'Experimental recipe required')
    cfg=read(ROOT/'config.json')
    require(set(cfg)=={'schema_version','controlled_failure'} and cfg['schema_version']==1 and type(cfg['controlled_failure']) is bool,'Invalid config')
    return cfg
def checked_build(build):
    b=read(Path(build)/'build-report.json')
    require(b['commit']==os.environ['GITHUB_SHA'] and b['run_id']==int(os.environ['GITHUB_RUN_ID']) and b['test_only'] is True and b['release'] is False and b['packaged_candidate_verified'] is True,'Wrong feedback build')
    require(sha(Path(build)/'TruchApp-AutoLab-debug-NO-INSTALAR.apk')==b['apk_sha256'] and sha(Path(build)/'candidate-NO-INSTALAR.zip')==b['candidate_sha256'],'Build bytes mismatch')
    return b
def validate_browser(b,w,identity):
    require(identity==b and w['status']=='passed' and w['lab_revision']==165 and w['page_errors']==[] and w['blocked_external_requests']==[],'Browser identity or status mismatch')
    names=['01-welcome','02-lots-form','03-inventory','04-agenda','05-finance','06-home-reload','07-create-valid-invalid-duplicate','08-daily-losses','09-feed-purchase','10-feed-allocation','11-feed-validation-consumption','12-graph-range-scroll-popup','13-persistence-reload']
    require([x['name'] for x in w['cases']]==names,'Missing browser coverage')
def archive(ref,dest):
    require(ref['bytes']<=100*1024*1024,'Archive too large')
    with dest.open('wb') as f:subprocess.run(['gh','api',f"/repos/{REPO}/actions/artifacts/{ref['artifact_id']}/zip"],stdout=f,check=True)
    require(dest.stat().st_size==ref['bytes'] and 'sha256:'+sha(dest)==ref['digest'],'Archive digest or size mismatch')
    with zipfile.ZipFile(dest) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'Archive CRC/duplicates')
    return dest
def android(build,out):
    build,out=map(Path,(build,out));b=checked_build(build)
    require(os.environ['GITHUB_REF']=='refs/heads/autolab/recovery-lab','Feedback branch only')
    cfg=read(ROOT/'config.json');attempt=int(os.environ['GITHUB_RUN_ATTEMPT'])
    if attempt==1:
        if cfg['controlled_failure']:
            print('CONTROLLED_ANDROID_RECOVERY: intentional failure before emulator, experimental feedback only',flush=True);raise SystemExit(17)
        return
    require(attempt==2,'Retry limit reached')
    run=int(os.environ['GITHUB_RUN_ID'])
    first=api(f'/actions/runs/{run}/attempts/1')
    jobs=api(f'/actions/runs/{run}/attempts/1/jobs?per_page=100')
    arts=api(f'/actions/runs/{run}/artifacts?per_page=100')
    # This trial permits only the exact intentionally induced failure. Unknown real failures fail closed.
    require(cfg['controlled_failure'] is True,'Real transient cause review not automated')
    plan=recommendation(first,jobs,arts,os.environ['GITHUB_SHA'],'controlled_feedback_failure')
    require(plan['action']=='retry_failed_for_feedback' and plan['retain_jobs']==['browser-interactions','candidate-build'] and plan['repeat_jobs']==['android-smoke (29, 2048M)'],'Unsafe recovery plan')
    refs={x['job']:x for x in plan['retained_artifacts']}
    with tempfile.TemporaryDirectory() as t:
        t=Path(t)
        with zipfile.ZipFile(archive(refs['candidate-build'],t/'build.zip')) as z:
            require(json.loads(z.read('build-report.json'))==b,'Retained build report mismatch')
            for name in ('TruchApp-AutoLab-debug-NO-INSTALAR.apk','candidate-NO-INSTALAR.zip','previous.zip','generated-assets.json'):
                require(hashlib.sha256(z.read(name)).hexdigest()==sha(build/name),'Retained build bytes mismatch: '+name)
        with zipfile.ZipFile(archive(refs['browser-interactions'],t/'browser.zip')) as z:
            validate_browser(b,json.loads(z.read('report.json')),json.loads(z.read('source-identity.json')))
    report={'status':'retained_feedback_verified','run_id':run,'commit':os.environ['GITHUB_SHA'],'attempt':2,'candidate_sha256':b['candidate_sha256'],'apk_sha256':b['apk_sha256'],'plan':plan,'archive_digests_verified':2,'test_only':True,'production_authorized':False,'signing_allowed':False}
    (out/'recovery-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
def browser(build,out):
    b=checked_build(build);out=Path(out);validate_browser(b,read(out/'report.json'),read(out/'source-identity.json'))
if __name__=='__main__':
    action=sys.argv[1]
    if action=='initial':initial()
    elif action=='android':android(*sys.argv[2:])
    elif action=='browser':browser(*sys.argv[2:])
    else:raise SystemExit('Unknown action')
