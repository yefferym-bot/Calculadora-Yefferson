"""Reusable same-run candidate gate; never grants production authority."""
import copy,hashlib,json,os,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import quality_checks as gate
from recipe import pair,read,require,file_digest,ROOT,GRADLE
from assets import apk_assets
import analyze
BASE='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
JS='f5aa17f41b8aec66312c407eb6fa81a97f8efd22ecb197d158b37fee90219607'
def decide(e,commit,run,expected):
    b=e['build']
    gate.require(b['commit']==commit and b['run_id']==run and all(b[k]==v for k,v in expected.items()),'Wrong candidate or recipe')
    gate.require(b['release'] is False and b['crc']=='pass' and b['packaged_candidate_verified'] is True and b['wrong_base_rejected'] is True,'Build validation failed')
    gate.require(set(e['android'])=={'29','33','35'},'Missing Android environment')
    for api,x in e['android'].items():
        gate.require(x['identity']==b,'Android identity mismatch')
        f,i,r=x['functional'],x['interaction'],x['performance']
        gate.require(f['api_actual']==f['api_requested']==i['api']==r['api']==int(api),'API mismatch')
        gate.require(f['apk_sha256']==r['apk_sha256']==b['apk_sha256'],'APK mismatch')
        gate.require(f['lab_revision']==i['lab_revision']==r['lab_revision']==165,'Wrong revision')
        gate.require(f['status']==f['interaction_status']==i['status']=='passed' and f['faults']==[] and f['failure_categories']==[],'Functional failure')
        gate.require(f['interaction_cases']==len(i['cases'])==13 and [c['name'] for c in i['cases']]==['01-start','02-next','03-back','04-role','05-admin-home','06-lots','07-lot-form','07b-lot-invalid','08-lot-close','09-inventory','10-agenda','11-finance','12-home'],'Incomplete interactions')
        gate.require(f['cases']==['install','cold-1','resume-1','cold-2','resume-2','cold-3','resume-3'],'Incomplete startup')
        gate.require(all(len(c['visual'])==2 and all(v['passed'] is True for v in c['visual']) for c in i['cases']),'Visual failure')
        gate.require(r['status']=='captured' and len(r['steps'])==4 and r['cleanup'] in (['shell','emulator_root_then_unroot'] if api=='29' else ['shell']),'Trace cleanup failure')
        gate.require(all(r[k]['status']=='captured_structural_check' and r[k]['bytes']>0 and r[k]['packets']>0 for k in ('trace','preflight')),'Trace missing')
    w=e['browser']
    gate.require(e['browser_identity']==b and w['status']=='passed' and w['lab_revision']==165 and w['page_errors']==[] and w['blocked_external_requests']==[],'Browser failed')
    gate.require(len(w['cases'])==13 and [c['name'] for c in w['cases']]==['01-welcome','02-lots-form','03-inventory','04-agenda','05-finance','06-home-reload','07-create-valid-invalid-duplicate','08-daily-losses','09-feed-purchase','10-feed-allocation','11-feed-validation-consumption','12-graph-range-scroll-popup','13-persistence-reload'],'Incomplete browser cases')
    return {'status':'passed','rehearsal_allowed':True,'release_allowed':False,'main_merge_allowed':False,'commit':commit,'run_id':run,'candidate_sha256':b['candidate_sha256'],'recipe_sha256':b['recipe_sha256'],'previous_recipe_sha256':b['previous_recipe_sha256'],'previous_source_sha256':b['previous_source_sha256'],'previous_version_code':b['previous_version_code'],'version_code':b['version_code'],'version_name':b['version_name'],'test_only':b['test_only'],'lab_apk_sha256':b['apk_sha256'],'environments':4,'interactions':52,'trace_checks':6,'signing':'disposable_only'}
def main(root,out):
    root,out=map(Path,(root,out));commit=os.environ['GITHUB_SHA'];run=int(os.environ['GITHUB_RUN_ID'])
    gate.require(os.environ['GITHUB_REF']=='refs/heads/autolab/next-candidate' and os.environ['GITHUB_RUN_ATTEMPT']=='1','Wrong run')
    b=gate.read(root/'build/build-report.json')
    e={'build':b,'android':{str(a):{'identity':gate.read(root/str(a)/'source-identity.json'),'functional':gate.read(root/str(a)/'report.json'),'interaction':gate.read(root/str(a)/'interactions/report.json'),'performance':gate.read(root/str(a)/'performance/report.json')} for a in (29,33,35)},'browser':gate.read(root/'browser/report.json'),'browser_identity':gate.read(root/'browser/source-identity.json')}
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        expected=pair('Calculadora-Yefferson-Proyecto.zip',ROOT/'previous.json',ROOT/'candidate.json',t)
    decision=decide(e,commit,run,expected)
    base=Path('Calculadora-Yefferson-Proyecto.zip');candidate=root/'build/candidate-NO-INSTALAR.zip';apk=root/'build/TruchApp-AutoLab-debug-NO-INSTALAR.apk'
    gate.verify_hash(base,BASE);gate.verify_hash(candidate,b['candidate_sha256']);gate.verify_hash(apk,b['apk_sha256'])
    actual_assets=apk_assets(apk);expected_assets=gate.read(root/'build/generated-assets.json')
    gate.require(expected_assets and all(actual_assets.get(n)==h for n,h in expected_assets.items()),'Debug generated assets mismatch')
    with zipfile.ZipFile(candidate) as z,zipfile.ZipFile(apk) as a:
        gate.require(z.testzip() is None and a.testzip() is None and z.read('app/src/main/assets/ui/menu/bottom-nav.js')==a.read('assets/ui/menu/bottom-nav.js'),'APK source mismatch')
    sig=(root/'build/signature-check.txt').read_text()
    gate.require('Verifies' in sig and 'APK Signature Scheme v2): true' in sig,'Debug signature report failed')
    analyze.COMMIT=commit;analyze.APK=b['apk_sha256'];analyze.SOURCE=b['candidate_sha256']
    d=analyze.diagnose(root);d['stage6_run']=run
    (out.parent/'diagnosis.json').write_text(json.dumps(d,indent=2)+'\n')
    tests=[]
    for name,mutate in [('synthetic_source',lambda x:x['build'].update(candidate_sha256='2991994a5861fcd1d475d226f27a6fc069659f5082b35928724fc3b9781aea78')),('wrong_commit',lambda x:x['build'].update(commit='0'*40)),('unexpected_change',lambda x:x['build'].update(changed=['x'])),('missing_api',lambda x:x['android'].pop('29')),('failed_browser',lambda x:x['browser'].update(status='failed')),('failed_cleanup',lambda x:x['android']['29']['performance'].update(cleanup='failed'))]:
        v=copy.deepcopy(e);mutate(v)
        try: decide(v,commit,run,expected)
        except ValueError: tests.append(name)
        else: raise ValueError('Accepted invalid evidence '+name)
    storage=gate.read(root/'upgrade/storage-report.json');upgrade=gate.read(root/'upgrade/upgrade-report.json')
    gate.require(storage=={'tests':24,'failures':0,'errors':0,'skipped':0},'Storage suite failed')
    gate.require(upgrade['status']=='passed' and upgrade['candidate_sha256']==b['candidate_sha256'] and upgrade['previous_source_sha256']==b['previous_source_sha256'] and upgrade['commit']==commit and upgrade['run_id']==run and upgrade['fixture_versions']==[b['previous_version_code'],b['version_code']] and upgrade['uninstall_between_versions'] is False and upgrade['database_snapshot_unchanged'] is True and upgrade['wrong_signer_rejected'] is True and upgrade['same_signer_upgrade_passed'] is True,'Upgrade evidence invalid')
    gate.require(upgrade['before']['snapshot_sha256']==upgrade['after']['snapshot_sha256']==upgrade['after_rejected_update']['snapshot_sha256'],'Upgrade changed data')
    decision.update(storage_tests=24,upgrade_verified=True,negative_tests=tests)
    (out.parent/'upgrade-report.json').write_text(json.dumps(upgrade,indent=2)+'\n')
    (out.parent/'storage-report.json').write_text(json.dumps(storage,indent=2)+'\n')
    out.write_text(json.dumps(decision,indent=2)+'\n');print(json.dumps(decision,indent=2))
if __name__=='__main__': main(*sys.argv[1:])
