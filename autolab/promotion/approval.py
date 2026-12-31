"""Promotion gate: trusted harness, exact candidate, explicit protected-main review."""
import hashlib,json,os,re,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
from recipe import require,read,validate,materialize,file_digest,BASE
ROOT=Path(__file__).resolve().parent
CERT='4e9e5117da74ce74896871d87a2b679489eb633da158d90711b4d9d057750733'
APP='com.yefferson.calculadora'
RECIPE_PATH='autolab/reusable/candidate.json'
PREVIOUS_PATH='autolab/reusable/previous.json'
NAMES={'build':'AutoLab-candidate-build-NO-INSTALAR','gate':'AutoLab-reusable-gate','release':'AutoLab-reusable-ARM-NO-INSTALAR'}
JOBS={'candidate-build','android-smoke (29, 2048M)','android-smoke (33, 3072M)','android-smoke (35, 4096M)','browser-interactions','upgrade-and-storage','release-gate','release-rehearsal'}
def blob(data):
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
def validate_shape(a,c,p):
    require(set(a)=={'schema_version','candidate_run','candidate_commit','artifacts','candidate_sha256','apk_sha256','recipe_sha256','previous_recipe_sha256','version_code','version_name'} and a['schema_version']==1,'Invalid approval fields')
    require(type(a['candidate_run']) is int and a['candidate_run']>0 and isinstance(a['candidate_commit'],str) and re.fullmatch('[0-9a-f]{40}',a['candidate_commit']) is not None,'Invalid run/commit')
    require(set(a['artifacts'])==set(NAMES) and all(type(x) is int and x>0 for x in a['artifacts'].values()) and len(set(a['artifacts'].values()))==3,'Invalid artifacts')
    require(all(isinstance(a[k],str) and re.fullmatch('[0-9a-f]{64}',a[k]) is not None for k in ('candidate_sha256','apk_sha256','recipe_sha256','previous_recipe_sha256')),'Invalid hashes')
    validate(c);validate(p)
    require(p['test_only'] is False,'Previous recipe cannot be experimental')
    require(c['version_code']>p['version_code'] and a['version_code']==c['version_code'] and a['version_name']==c['version_name'],'Downgrade, repeat or wrong version')
def validate_approval(a,c,p):
    validate_shape(a,c,p)
    require(c['test_only'] is False,'Experimental recipe cannot be promoted')
def verify_tree(tree,lock,candidate,previous):
    require(tree.get('truncated') is False,'Truncated tree')
    leaf={x['path']:{k:x[k] for k in ('path','mode','type','sha')} for x in tree['tree'] if x['type']!='tree'}
    for path,data in [(RECIPE_PATH,candidate),(PREVIOUS_PATH,previous)]:
        require(leaf.pop(path,None)=={'path':path,'mode':'100644','type':'blob','sha':blob(data)},'Recipe blob mismatch')
    require(leaf=={x['path']:x for x in lock['files']},'Unreviewed harness or repository change')
def validate_runs(a,run,jobs,artifacts):
    require(run['id']==a['candidate_run'] and run['head_sha']==a['candidate_commit'] and run['head_branch']=='autolab/next-candidate' and run['path']=='.github/workflows/autolab-reusable-candidate.yml' and run['repository']['full_name']==os.environ['GITHUB_REPOSITORY'] and run['event']=='push' and run['status']=='completed' and run['conclusion']=='success' and run['run_attempt']==1,'Wrong or failed candidate run')
    require(jobs['total_count']==len(JOBS) and {x['name'] for x in jobs['jobs']}==JOBS and all(x['status']=='completed' and x['conclusion']=='success' for x in jobs['jobs']),'Candidate jobs incomplete')
    byid={x['id']:x for x in artifacts['artifacts']}
    for k,aid in a['artifacts'].items():require(aid in byid and byid[aid]['name']==NAMES[k] and not byid[aid]['expired'],'Missing/expired/wrong artifact '+k)
def check_reports(a,b,g,r,storage,u,expected,*,test_only):
    require(all(b[k]==v for k,v in expected.items()),'Build source identity mismatch')
    require(b['commit']==g['commit']==r['commit']==a['candidate_commit'] and b['run_id']==g['run_id']==r['run_id']==a['candidate_run'],'Evidence commit/run mismatch')
    require(b['candidate_sha256']==g['candidate_sha256']==r['source_sha256']==a['candidate_sha256'] and r['apk_sha256']==a['apk_sha256'],'Evidence source or APK mismatch')
    for k in ('recipe_sha256','previous_recipe_sha256','version_code','version_name'):
        require(b[k]==g[k]==r[k]==a[k],'Evidence recipe/version mismatch')
    require(b['test_only'] is test_only and g['test_only'] is test_only and r['test_only'] is test_only,'Evidence scope mismatch')
    require(b['packaged_candidate_verified'] is True and b['release'] is False and b['wrong_base_rejected'] is True and b['crc']=='pass' and g['status']=='passed' and g['rehearsal_allowed'] is True and g['release_allowed'] is False and g['main_merge_allowed'] is False and g['lab_apk_sha256']==b['apk_sha256'] and g['environments']==4 and g['interactions']==52 and g['trace_checks']==6 and g['storage_tests']==24 and g['upgrade_verified'] is True and len(g['negative_tests'])==6,'Quality gate failed')
    require(r['status']=='release_rehearsal_verified' and r['application_id']==APP and r['abis']==['arm64-v8a','armeabi-v7a'] and r['debuggable'] is False and r['production_signature'] is False and r['release_allowed'] is False and r['authorization_negative_tests']==4 and r['generated_assets_verified']>0,'Wrong ARM Release')
    require(storage=={'tests':24,'failures':0,'errors':0,'skipped':0} and u['status']=='passed' and u['candidate_sha256']==b['candidate_sha256'] and u['previous_source_sha256']==b['previous_source_sha256'] and u['commit']==b['commit'] and u['run_id']==b['run_id'] and u['fixture_versions']==[b['previous_version_code'],b['version_code']] and u['same_signer_upgrade_passed'] is True and u['synthetic_data_only'] is True and u['separate_previous_and_candidate_sources'] is True and u['uninstall_between_versions'] is False and u['wrong_signer_rejected'] is True and u['database_snapshot_unchanged'] is True and u['before']['snapshot_sha256']==u['after']['snapshot_sha256']==u['after_rejected_update']['snapshot_sha256'],'Upgrade evidence failed')
def verify_evidence(evidence,a,cur,old,*,test_only):
    evidence=Path(evidence);c=json.loads(cur);p=json.loads(old)
    validate_shape(a,c,p)
    require(c['test_only'] is test_only,'Recipe scope mismatch')
    require(hashlib.sha256(cur).hexdigest()==a['recipe_sha256'] and hashlib.sha256(old).hexdigest()==a['previous_recipe_sha256'],'Approval does not match reviewed recipes')
    import bridge3
    if bridge3.matches(a):
        require(test_only is False,'3.0 bridge does not accept experimental promotion')
        bridge3.verify(evidence,a,cur,old)
    else:
        verify_tree(read(evidence/'tree.json'),read(ROOT/'trusted-tree.json'),cur,old)
        validate_runs(a,read(evidence/'run.json'),read(evidence/'jobs.json'),read(evidence/'artifacts.json'))
    b=read(evidence/'build/build-report.json');g=read(evidence/'gate/decision.json');r=read(evidence/'release/release-report.json');u=read(evidence/'gate/upgrade-report.json');s=read(evidence/'gate/storage-report.json')
    require(g==read(evidence/'release/decision.json'),'Gate not identical')
    src=Path('Calculadora-Yefferson-Proyecto.zip')
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);(t/'previous.json').write_bytes(old);(t/'candidate.json').write_bytes(cur)
        pp=materialize(src,t/'previous.json',t/'previous.zip');cc=materialize(src,t/'candidate.json',t/'candidate.zip')
        with zipfile.ZipFile(t/'previous.zip') as x,zipfile.ZipFile(t/'candidate.zip') as y:delta=[n for n in x.namelist() if x.read(n)!=y.read(n)]
        cc.update(previous_recipe_sha256=pp['recipe_sha256'],previous_source_sha256=pp['candidate_sha256'],previous_version_code=pp['version_code'],delta_paths=delta)
        check_reports(a,b,g,r,s,u,cc,test_only=test_only)
        require(file_digest(evidence/'build/candidate-NO-INSTALAR.zip')==cc['candidate_sha256'] and file_digest(evidence/'build/previous.zip')==pp['candidate_sha256'],'Candidate ZIP bytes mismatch')
    apk=evidence/'release/TruchApp-ARM-REHEARSAL-NO-INSTALAR.apk'
    require(file_digest(apk)==a['apk_sha256'] and apk.stat().st_size==r['apk_bytes'],'Release bytes mismatch')
    require(file_digest(evidence/'build/TruchApp-AutoLab-debug-NO-INSTALAR.apk')==b['apk_sha256'],'Debug APK hash mismatch')
    expected=read(evidence/'release/generated-assets.json')
    debug=read(evidence/'build/generated-assets.json'); diagnostic='assets/ui/shared/storage-boot.js'
    require({n:h for n,h in expected.items() if n!=diagnostic}=={n:h for n,h in debug.items() if n!=diagnostic},'Debug and Release assets differ')
    require(re.fullmatch('[0-9a-f]{64}',r['disposable_certificate_sha256']) is not None and r['disposable_certificate_sha256']!=CERT,'Invalid disposable signer')
    with zipfile.ZipFile(apk) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())) and len(expected)==r['generated_assets_verified'] and all(n.startswith('assets/') and hashlib.sha256(z.read(n)).hexdigest()==h for n,h in expected.items()),'APK generated assets mismatch')
    return apk,r
def main(evidence,out):
    evidence,out=map(Path,(evidence,out))
    require(os.environ['GITHUB_REF']=='refs/heads/main' and os.environ['GITHUB_EVENT_NAME']=='push','Production restricted to main push')
    event=read(os.environ['GITHUB_EVENT_PATH']);before=event['before']
    require(not event['forced'] and event['after']==os.environ['GITHUB_SHA'] and subprocess.check_output(['git','rev-parse','HEAD^1'],text=True).strip()==before,'Unexpected approval history')
    old=subprocess.check_output(['git','show',before+':autolab/promotion/current.json'])
    cur=(ROOT/'current.json').read_bytes();a=read(ROOT/'approval.json')
    c=json.loads(cur);p=json.loads(old);validate_approval(a,c,p)
    apk,r=verify_evidence(evidence,a,cur,old,test_only=False)
    out.mkdir(exist_ok=False);shutil.copyfile(apk,out/'input.apk')
    d={'status':'preflight_passed','run_id':int(os.environ['GITHUB_RUN_ID']),'commit':os.environ['GITHUB_SHA'],'ref':os.environ['GITHUB_REF'],'input_apk_sha256':a['apk_sha256'],'source_sha256':a['candidate_sha256'],'recipe_sha256':a['recipe_sha256'],'previous_recipe_sha256':a['previous_recipe_sha256'],'version_code':a['version_code'],'version_name':a['version_name'],'candidate_run':a['candidate_run'],'candidate_commit':a['candidate_commit'],'expected_production_cert':CERT,'rehearsal_cert':r['disposable_certificate_sha256'],'physical_ARM_validated':False,'real_data_upgrade_validated':False,'test_only':False}
    (out/'decision.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
if __name__=='__main__':main(*sys.argv[1:])
