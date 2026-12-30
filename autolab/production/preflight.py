"""Pinned evidence, clean reference, and exact ARM APK preflight; no signing secrets."""
import copy, hashlib, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
def require(ok,msg):
    if not ok: raise ValueError(msg)
def read(path):return json.loads(path.read_text())
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def validate(p,release,gate,storage,upgrade,signature):
    require(release['status']=='release_rehearsal_verified' and release['run_id']==gate['run_id']==p['lab_run'] and release['commit']==gate['commit']==p['lab_commit'],'Wrong lab evidence')
    require(release['source_sha256']==gate['candidate_sha256']==p['source_sha256'] and release['apk_sha256']==p['rehearsal_apk_sha256'],'Wrong candidate')
    require(release['application_id']==p['application_id'] and release['version_code']==p['version_code'] and release['version_name']==p['version_name'] and release['abis']==['arm64-v8a','armeabi-v7a'] and release['debuggable'] is False,'Wrong APK metadata')
    require(release['production_signature'] is False and release['disposable_certificate_sha256']==p['rehearsal_certificate_sha256'] and release['release_allowed'] is False,'Wrong rehearsal signing')
    require(gate['status']=='passed' and gate['rehearsal_allowed'] is True and gate['release_allowed'] is False and gate['environments']==4 and gate['interactions']==52 and gate['trace_checks']==6 and len(gate['negative_tests'])==6 and release['authorization_negative_tests']==4,'Lab gate failed')
    require(storage=={'tests':24,'failures':0,'errors':0,'skipped':0},'Storage suite not passed')
    require(upgrade['status']=='passed' and upgrade['synthetic_data_only'] is True and upgrade['fixture_versions']==[160,161] and upgrade['uninstall_between_versions'] is False and upgrade['same_signer_upgrade_passed'] is True and upgrade['wrong_signer_rejected'] is True and upgrade['database_snapshot_unchanged'] is True,'Upgrade not passed')
    require(upgrade['before']['snapshot_sha256']==upgrade['after']['snapshot_sha256']==upgrade['after_rejected_update']['snapshot_sha256'],'Data changed')
    require(signature['status']=='historical_reference_verified' and signature['reference_certificate_sha256']==p['historical_certificate_sha256'],'Historical signature missing')
    old=[a for a in signature['apks'] if a['label'] in ('latest','previous')]
    require(len(old)==2 and all(a['v2_verified'] is True and a['certificate_sha256']==p['historical_certificate_sha256'] and a['application_id']==p['application_id'] and a['version_code']<=p['version_code'] for a in old),'Historical signer or downgrade')
    require(any(a['label']=='rehearsal' and a['apk_sha256']==p['rehearsal_apk_sha256'] and a['certificate_sha256']==p['rehearsal_certificate_sha256'] and a['v2_verified'] is True for a in signature['apks']),'Rehearsal signature evidence mismatch')
def main(root,out):
    root,out=map(Path,(root,out));p=read(Path('autolab/production/policy.json'))
    require(os.environ['GITHUB_REF'] in ('refs/heads/main','refs/heads/autolab/production-delivery') and os.environ['GITHUB_EVENT_NAME']=='push','Unexpected trigger')
    for name,run,commit,branch in [('lab',p['lab_run'],p['lab_commit'],'autolab/release-check'),('upgrade',p['upgrade_run'],p['upgrade_commit'],'autolab/upgrade-check')]:
        meta=read(root/(name+'-run.json'))
        require(meta['id']==run and meta['head_sha']==commit and meta['head_branch']==branch and meta['repository']['full_name']==os.environ['GITHUB_REPOSITORY'] and meta['status']=='completed' and meta['conclusion']=='success' and meta['run_attempt']==1,'Run identity or status mismatch')
        artifacts=read(root/(name+'-artifacts.json'))
        wanted=[p['artifacts'][k] for k in (('release','gate') if name=='lab' else ('storage','signature'))]
        require(set(wanted)<={a['id'] for a in artifacts['artifacts'] if not a['expired']},'Evidence expired or missing')
    release=read(root/'release/release-report.json');g=read(root/'gate/decision.json')
    require(g==read(root/'release/decision.json'),'Gate differs')
    storage=read(root/'storage/storage-report.json');upgrade=read(root/'storage/upgrade-report.json');signature=read(root/'signature/signature-reference.json')
    validate(p,release,g,storage,upgrade,signature)
    src=Path('Calculadora-Yefferson-Proyecto.zip');apk=root/'release/TruchApp-ARM-REHEARSAL-NO-INSTALAR.apk'
    require(sha(src)==p['source_sha256'] and sha(apk)==p['rehearsal_apk_sha256'],'Source/APK hash mismatch')
    with zipfile.ZipFile(src) as z,zipfile.ZipFile(apk) as a:
        require(z.testzip() is None and a.testzip() is None and len(z.namelist())==418,'CRC failed')
        require(z.read('app/src/main/assets/ui/menu/bottom-nav.js')==a.read('assets/ui/menu/bottom-nav.js') and b'data-autolab-probe' not in a.read('assets/ui/menu/bottom-nav.js') and b'LAB_BOOT' not in a.read('assets/ui/shared/storage-boot.js'),'Lab code in release')
    fixtures=[('wrong_source',0,{'source_sha256':'0'*64}),('wrong_version',0,{'version_code':160}),('failed_gate',1,{'status':'failed'}),('storage_failure',2,{'failures':1}),('data_changed',3,{'database_snapshot_unchanged':False}),('wrong_cert',4,{'reference_certificate_sha256':'0'*64})]
    for name,i,change in fixtures:
        reports=copy.deepcopy([release,g,storage,upgrade,signature]);reports[i].update(change)
        try:validate(p,*reports)
        except ValueError:pass
        else:raise ValueError('Accepted invalid evidence '+name)
    out.mkdir(exist_ok=False)
    shutil.copyfile(apk,out/'input.apk')
    decision={'status':'preflight_passed','run_id':int(os.environ['GITHUB_RUN_ID']),'commit':os.environ['GITHUB_SHA'],'ref':os.environ['GITHUB_REF'],'source_sha256':p['source_sha256'],'input_apk_sha256':p['rehearsal_apk_sha256'],'expected_production_cert':p['historical_certificate_sha256'],'negative_tests':6,'lab_run':p['lab_run'],'upgrade_run':p['upgrade_run'],'physical_ARM_validated':False,'real_data_upgrade_validated':False,'production_eligible_only_on_main':True}
    (out/'decision.json').write_text(json.dumps(decision,indent=2)+'\n')
    print(json.dumps(decision,indent=2))
if __name__=='__main__':main(*sys.argv[1:])
