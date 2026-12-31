"""Fail-closed gate for pinned laboratory evidence, not a release authorization."""
import copy, hashlib, json, os, sys, tempfile, unittest, zipfile
from pathlib import Path

def require(ok, message):
    if not ok: raise ValueError(message)
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def verify_hash(p, expected):
    require(sha(p)==expected,'SHA-256 mismatch: '+p.name)
def validate_run(r, jobs, artifacts, policy, stage):
    is_lab=stage=='lab'
    run=policy['lab_run' if is_lab else 'diagnosis_run']
    commit=policy['lab_commit' if is_lab else 'diagnosis_commit']
    require(r['id']==run and r['head_sha']==commit and r['repository']['full_name']==policy['repository'],'Run identity mismatch')
    require(r['head_branch']==('autolab/lab-check' if is_lab else 'autolab/diagnosis-check'),'Wrong run branch')
    require(r['status']=='completed' and r['conclusion']=='success' and r['run_attempt']==1,'Run not approved')
    expected=policy['jobs'] if is_lab else ['diagnosis']
    require(jobs['total_count']==len(expected) and sorted(x['name'] for x in jobs['jobs'])==sorted(expected),'Required jobs missing')
    require(all(x['status']=='completed' and x['conclusion']=='success' for x in jobs['jobs']),'Required job failed')
    ids=set(policy['artifacts'].values())-{policy['artifacts']['diagnosis']} if is_lab else {policy['artifacts']['diagnosis']}
    require(ids=={x['id'] for x in artifacts['artifacts'] if not x['expired']},'Required artifacts missing or expired')

def evidence(root):
    return {'build':read(root/'build/build-report.json'),
       'android':{str(a):{'identity':read(root/str(a)/'source-identity.json'),
          'functional':read(root/str(a)/'report.json'),'interaction':read(root/str(a)/'interactions/report.json'),
          'performance':read(root/str(a)/'performance/report.json')} for a in (29,33,35)},
       'browser':read(root/'browser/report.json'),'browser_identity':read(root/'browser/source-identity.json'),
       'diagnosis':read(root/'diagnosis/diagnosis.json'),'recovery':read(root/'diagnosis/recovery.json')}

def decide(e,p,mode):
    require(mode=='laboratory','Production release blocked: no authorized signed release or physical-device certification')
    b=e['build']
    require(b['commit']==p['lab_commit'] and b['base_sha256']==p['base_sha256'] and b['candidate_sha256']==p['candidate_sha256'] and b['apk_sha256']==p['apk_sha256'],'Build identity mismatch')
    require(b['changed']==p['allowed_changes'] and b['entries']==418,'Unapproved scope')
    require(b['release'] is False and b['crc']=='pass' and b['packaged_candidate_verified'] is True and b['wrong_base_rejected'] is True,'Build validation failed')
    require(set(e['android'])=={'29','33','35'},'Missing Android environment')
    for api,x in e['android'].items():
        require(x['identity']==b,'Android identity mismatch '+api)
        f,i,r=x['functional'],x['interaction'],x['performance']
        require(f['api_actual']==f['api_requested']==i['api']==r['api']==int(api),'API mismatch '+api)
        require(f['apk_sha256']==r['apk_sha256']==b['apk_sha256'],'APK mismatch '+api)
        require(f['lab_revision']==i['lab_revision']==r['lab_revision']==165,'Unexpected laboratory revision')
        require(f['status']==f['interaction_status']==i['status']=='passed' and f['faults']==[] and f['failure_categories']==[],'Functional failure '+api)
        require(f['interaction_cases']==len(i['cases'])==13 and len(set(c['name'] for c in i['cases']))==13,'Incomplete interactions '+api)
        require(f['cases']==['install','cold-1','resume-1','cold-2','resume-2','cold-3','resume-3'],'Incomplete startup tests')
        require(all(len(c['visual'])==2 and all(v['passed'] is True for v in c['visual']) for c in i['cases']),'Visual verification failed '+api)
        require(r['status']=='captured' and len(r['steps'])==4 and r['cleanup'] in (['shell','emulator_root_then_unroot'] if api=='29' else ['shell']),'Performance capture/cleanup failed '+api)
        require(all(r[k]['status']=='captured_structural_check' and r[k]['bytes']>0 and r[k]['packets']>0 for k in ('trace','preflight')),'Trace not captured')
    w=e['browser']
    require(e['browser_identity']==b and w['status']=='passed' and w['lab_revision']==165 and w['page_errors']==[] and w['blocked_external_requests']==[],'Browser failed or wrong identity')
    require(len(w['cases'])==13 and len(set(c['name'] for c in w['cases']))==13,'Incomplete browser tests')
    d,r=e['diagnosis'],e['recovery']
    require(d['stage6_run']==p['lab_run'] and d['candidate_sha256']==b['candidate_sha256'] and d['apk_sha256']==b['apk_sha256'],'Diagnosis identity mismatch')
    require(r['status']=='passed' and r['synthetic_only'] is True and r['original_unchanged'] is True and r['candidate_sha256']==b['candidate_sha256'] and 0<=r['corrections']<=p['max_corrections'] and r['policy_tests']==4,'Recovery policy failed')
    return {'laboratory_allowed':True,'release_allowed':False,'main_merge_allowed':False,'scope':'pinned synthetic candidate only','candidate_sha256':b['candidate_sha256'],'apk_sha256':b['apk_sha256'],'environments':4,'interactions':52,'release_blockers':['synthetic debug x86_64 APK','no production signing/approval','physical ARM and local multiuser tests pending','performance investigation unresolved']}

def verify_files(root,base,p,e):
    b=e['build']; verify_hash(base,p['base_sha256'])
    candidate=root/'build/candidate-NO-INSTALAR.zip'; apk=root/'build/TruchApp-AutoLab-debug-NO-INSTALAR.apk'
    verify_hash(candidate,b['candidate_sha256']);verify_hash(apk,b['apk_sha256'])
    with zipfile.ZipFile(base) as x,zipfile.ZipFile(candidate) as y,zipfile.ZipFile(apk) as z:
        require(all(a.testzip() is None for a in (x,y,z)),'CRC failed')
        require(x.namelist()==y.namelist() and len(y.namelist())==418,'Unexpected ZIP entries')
        require([n for n in x.namelist() if x.read(n)!=y.read(n)]==p['allowed_changes'],'Unauthorized content difference')
        js=y.read(p['allowed_changes'][0])
        require(js==z.read('assets/ui/menu/bottom-nav.js') and hashlib.sha256(js).hexdigest()==b['candidate_js_sha256'],'APK source mismatch')
    sig=(root/'build/signature-check.txt').read_text()
    require('Verifies' in sig and 'APK Signature Scheme v2): true' in sig,'CI signature report failed')
    for api,x in e['android'].items():
        for key,name in [('trace','navigation.pftrace'),('preflight','probe.pftrace')]:
            r=x['performance'][key];path=root/api/'performance'/name
            verify_hash(path,r['sha256']);require(path.stat().st_size==r['bytes'],'Trace size mismatch')

def negative_tests(e,p):
    tests=[]
    def reject(name,mutate,mode='laboratory'):
        x=copy.deepcopy(e);mutate(x)
        try: decide(x,p,mode)
        except (ValueError,KeyError,TypeError): tests.append(name)
        else: raise RuntimeError('Gate accepted bad case: '+name)
    reject('missing_api',lambda x:x['android'].pop('29'))
    reject('failed_android',lambda x:x['android']['29']['functional'].update(status='failed'))
    reject('wrong_apk',lambda x:x['android']['33']['identity'].update(apk_sha256='0'*64))
    reject('unexpected_changes',lambda x:x['build']['changed'].append('unexpected'))
    reject('missing_interactions',lambda x:x['android']['35']['interaction']['cases'].pop())
    reject('failed_visual',lambda x:x['android']['29']['interaction']['cases'][0]['visual'][0].update(passed=False))
    reject('failed_cleanup',lambda x:x['android']['29']['performance'].update(cleanup='failed'))
    reject('browser_page_error',lambda x:x['browser']['page_errors'].append('test error'))
    reject('retry_limit',lambda x:x['recovery'].update(corrections=4))
    reject('release_not_authorized',lambda x:None,'release')
    with tempfile.TemporaryDirectory() as t:
        x=Path(t)/'corrupted.bin';x.write_bytes(b'corrupt')
        try: verify_hash(x,p['candidate_sha256'])
        except ValueError: tests.append('corrupted_file')
        else: raise RuntimeError('Gate accepted damaged file')
    return tests

def main(root,base,policy,out):
    root,base,policy,out=map(Path,(root,base,policy,out));p=read(policy)
    for stage in ('lab','diagnosis'):
        validate_run(read(root/f'{stage}-run.json'),read(root/f'{stage}-jobs.json'),read(root/f'{stage}-artifacts.json'),p,stage)
    e=evidence(root);decision=decide(e,p,'laboratory');verify_files(root,base,p,e)
    tests=negative_tests(e,p)
    decision.update({'status':'passed','gate_commit':os.environ['GITHUB_SHA'],'lab_run':p['lab_run'],'diagnosis_run':p['diagnosis_run'],'negative_tests':tests,'trace_checks':6,'signature_evidence':'previous CI apksigner report; not production signing'})
    out.write_text(json.dumps(decision,indent=2)+'\n')
    print(json.dumps(decision,indent=2))
if __name__=='__main__': main(*sys.argv[1:])
