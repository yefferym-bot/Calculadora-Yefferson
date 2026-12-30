"""Strict independent partial-mode evidence checks using same-run artifact IDs and bytes."""
import hashlib,io,json,re,subprocess,tempfile,zipfile
from datetime import datetime
from pathlib import Path
REPO='yefferym-bot/Calculadora-Yefferson'
REPO_ID=1408084116
BROWSER_CASES=['01-welcome','02-lots-form','03-inventory','04-agenda','05-finance','06-home-reload','07-create-valid-invalid-duplicate','08-daily-losses','09-feed-purchase','10-feed-allocation','11-feed-validation-consumption','12-graph-range-scroll-popup','13-persistence-reload']
ANDROID_CASES=['01-start','02-next','03-back','04-role','05-admin-home','06-lots','07-lot-form','07b-lot-invalid','08-lot-close','09-inventory','10-agenda','11-finance','12-home']
STARTUP=['install','cold-1','resume-1','cold-2','resume-2','cold-3','resume-3']
APIS={29:'2048M',33:'3072M',35:'4096M'}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(z,n):return json.loads(z.read(n))
def valid_zip(z):
    names=z.namelist()
    require(len(names)==len(set(names)) and sum(x.file_size for x in z.infolist())<=512*1024*1024 and z.testzip() is None,'Archive CRC/size/duplicates')
def browser(r):
    require(r['status']=='passed' and r['lab_revision']==165 and r['page_errors']==[] and r['blocked_external_requests']==[] and [x['name'] for x in r['cases']]==BROWSER_CASES,'Browser coverage or status mismatch')
def android(z,b,api):
    require(read(z,'source-identity.json')==b,'Android identity mismatch')
    f,i,p=(read(z,x) for x in ('report.json','interactions/report.json','performance/report.json'))
    require(f['api_requested']==f['api_actual']==i['api']==p['api']==api and f['abi']=='x86_64' and f['lab_revision']==i['lab_revision']==p['lab_revision']==165,'Wrong Android environment')
    require(f['apk_sha256']==p['apk_sha256']==b['apk_sha256'] and f['status']==f['interaction_status']==i['status']=='passed' and f['faults']==[] and f['failure_categories']==[],'Android status or APK mismatch')
    require(f['cases']==STARTUP and f['interaction_cases']==13 and [c['name'] for c in i['cases']]==ANDROID_CASES and all(len(c['visual'])==2 and all(v['passed'] is True for v in c['visual']) for c in i['cases']),'Android incomplete coverage')
    require(p['status']=='captured' and len(p['steps'])==4 and p['cleanup'] in (('shell','emulator_root_then_unroot') if api==29 else ('shell',)),'Trace status')
    for key,n in [('trace','performance/navigation.pftrace'),('preflight','performance/probe.pftrace')]:
        r=p[key];h=hashlib.sha256();size=0
        with z.open(n) as s:
            for chunk in iter(lambda:s.read(1024*1024),b''):h.update(chunk);size+=len(chunk)
        require(r['status']=='captured_structural_check' and r['packets']>0 and size==r['bytes']>0 and h.hexdigest()==r['sha256'],'Trace hash/size mismatch')
def build(z,p):
    b=read(z,'build-report.json');d=p['classification']
    require(b['run_id']==p['run_id'] and b['commit']==p['commit'] and b['candidate_sha256']==d['candidate_sha256'] and b['recipe_sha256']==d['candidate_recipe_sha256'] and b['previous_recipe_sha256']==d['previous_recipe_sha256'] and b['previous_source_sha256']==d['previous_source_sha256'] and b['test_only']==d['test_only'] and b['release'] is False and b['packaged_candidate_verified'] is True and b['wrong_base_rejected'] is True and b['crc']=='pass' and b['version_code']==d['candidate_version'],'Build report identity mismatch')
    source=z.read('candidate-NO-INSTALAR.zip');apk=z.read('TruchApp-AutoLab-debug-NO-INSTALAR.apk');previous=z.read('previous.zip')
    require(sha(source)==b['candidate_sha256'] and sha(previous)==b['previous_source_sha256'] and sha(apk)==b['apk_sha256'] and len(apk)==b['apk_bytes'],'Build bytes mismatch')
    with zipfile.ZipFile(io.BytesIO(source)) as s,zipfile.ZipFile(io.BytesIO(apk)) as a,zipfile.ZipFile(io.BytesIO(previous)) as old:
        for x in (s,a,old):valid_zip(x)
        require(len(s.namelist())==len(old.namelist())==b['entries'] and s.namelist()==old.namelist(),'Source ZIP structure')
        require(s.read('app/src/main/assets/ui/menu/bottom-nav.js')==a.read('assets/ui/menu/bottom-nav.js') and sha(a.read('assets/ui/menu/bottom-nav.js'))==b['candidate_js_sha256'],'APK source mismatch')
        gen=read(z,'generated-assets.json');require(gen and all(n.startswith('assets/') and sha(a.read(n))==v for n,v in gen.items()),'Generated assets mismatch')
    sig=z.read('signature-check.txt').decode()
    require('Verifies' in sig and 'APK Signature Scheme v2): true' in sig,'Debug signature report mismatch')
    return b,len(gen)
def dt(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def artifacts_for(mode):
    if mode=='quick':return {'AutoLab-3-flow-plan':'plan','AutoLab-3-quick-browser':'quick-browser'}
    require(mode=='selective','Partial mode only')
    return {'AutoLab-3-flow-plan':'plan','AutoLab-candidate-build-NO-INSTALAR':'candidate-build','AutoLab-Playwright':'browser-interactions',**{f'AutoLab-Android-API-{a}':f'android-smoke ({a}, {r})' for a,r in APIS.items()}}
def archive_metadata(data,jobs,p,branch):
    expected=artifacts_for(p['mode'])
    require(data['total_count']==len(data['artifacts'])==len(expected),'Incomplete/extra artifacts')
    require(len({a['id'] for a in data['artifacts']})==len(expected) and {a['name'] for a in data['artifacts']}==set(expected),'Artifact names/IDs')
    refs={}
    for a in data['artifacts']:
        j=jobs[expected[a['name']]];identity=a['workflow_run']
        require(j['conclusion']=='success' and j['status']=='completed' and j['head_sha']==p['commit'] and j['run_id']==p['run_id'] and j['run_attempt']==1,'Producer identity')
        require(identity['id']==p['run_id'] and identity['head_sha']==p['commit'] and identity['head_branch']==branch and identity['repository_id']==identity['head_repository_id']==REPO_ID,'Artifact identity')
        require(a['expired'] is False and dt(j['started_at'])<=dt(a['created_at'])<=dt(j['completed_at']),'Artifact validity/window')
        require(0<a['size_in_bytes']<=100*1024*1024 and re.fullmatch(r'sha256:[0-9a-f]{64}',a['digest'] or ''),'Artifact size/digest')
        refs[a['name']]=a
    return refs
def verify(p,branch,jobdata,api):
    data=api(f"/actions/runs/{p['run_id']}/artifacts?per_page=100")
    jobs={j['name']:j for j in jobdata['jobs']}
    require(len(jobs)==len(jobdata['jobs']),'Duplicate job names')
    refs=archive_metadata(data,jobs,p,branch)
    with tempfile.TemporaryDirectory() as tmp:
        paths={}
        for name,a in refs.items():
            path=Path(tmp)/(str(a['id'])+'.zip')
            with path.open('wb') as f:subprocess.run(['gh','api',f"/repos/{REPO}/actions/artifacts/{a['id']}/zip"],stdout=f,check=True)
            require(path.stat().st_size==a['size_in_bytes'] and 'sha256:'+sha(path.read_bytes())==a['digest'],'Downloaded archive digest mismatch')
            with zipfile.ZipFile(path) as z:valid_zip(z)
            paths[name]=path
        with zipfile.ZipFile(paths['AutoLab-3-flow-plan']) as z:require(read(z,'plan.json')==p,'Plan archive mismatch')
        if p['mode']=='quick':
            with zipfile.ZipFile(paths['AutoLab-3-quick-browser']) as z:
                browser(read(z,'report.json'))
                require(read(z,'source-identity.json')=={'source_sha256':p['classification']['candidate_sha256'],'recipe_sha256':p['classification']['candidate_recipe_sha256'],'run_id':p['run_id'],'commit':p['commit'],'apk_compiled':False,'production_authorized':False},'Quick source mismatch')
            counts={'interactions':13,'android_environments':0,'trace_hash_checks':0,'apk_compiled':False}
        else:
            with zipfile.ZipFile(paths['AutoLab-candidate-build-NO-INSTALAR']) as z:b,gen=build(z,p)
            with zipfile.ZipFile(paths['AutoLab-Playwright']) as z:
                require(read(z,'source-identity.json')==b,'Browser identity mismatch');browser(read(z,'report.json'))
            for a in APIS:
                with zipfile.ZipFile(paths[f'AutoLab-Android-API-{a}']) as z:android(z,b,a)
            counts={'interactions':52,'android_environments':3,'startup_cases':21,'trace_hash_checks':6,'apk_compiled':True,'generated_assets_verified':gen,'apk_sha256':b['apk_sha256']}
    return {'status':'passed','archives_verified':len(refs),'artifact_ids':{n:a['id'] for n,a in refs.items()},**counts,'production_authorized':False}
