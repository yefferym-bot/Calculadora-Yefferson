"""Rehearse exact 164 promotion using only a new disposable signing key."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from approval import ROOT,CERT,verify_evidence,main,validate_approval
from bridge3 import LOCK,LABELS,req,read
from verify_signed import verify_apk
def run(evidence,out):
    evidence,out=map(Path,(evidence,out))
    req(os.environ['GITHUB_REF']=='refs/heads/autolab/promotion-3-review' and os.environ['GITHUB_EVENT_NAME']=='push','Review branch only')
    req(not (ROOT/'approval.json').exists(),'No production approval in review branch')
    cur=(evidence/'plan/candidate.json').read_bytes();old=(ROOT/'current.json').read_bytes()
    arts={x['name']:x['id'] for x in read(evidence/'artifacts.json')['artifacts']}
    r=read(evidence/'release/release-report.json')
    a={'schema_version':1,'candidate_run':LOCK['run_id'],'candidate_commit':LOCK['commit'],'artifacts':{k:arts[n] for k,n in LABELS.items()},**{k:LOCK[k] for k in ('candidate_sha256','recipe_sha256','previous_recipe_sha256','version_code','version_name')},'apk_sha256':r['apk_sha256']}
    validate_approval(a,json.loads(cur),json.loads(old))
    apk,report=verify_evidence(evidence,a,cur,old,test_only=False)
    try:main(evidence,out/'forbidden')
    except ValueError as e:req('Production restricted to main push' in str(e),'Wrong production guard')
    else:raise ValueError('Production branch guard failed')
    req(not (out/'forbidden').exists(),'Unexpected signing input')
    verify_apk(apk,apk,report['disposable_certificate_sha256'],a['version_code'],a['version_name'])
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as t:
        t=Path(t);key=t/'temporary.jks';target=t/'NO-INSTALAR.apk'
        subprocess.run(['keytool','-genkeypair','-keystore',str(key),'-storetype','JKS','-storepass','android','-keypass','android','-alias','review','-keyalg','RSA','-keysize','2048','-validity','2','-dname','CN=AutoLab Review Only'],check=True)
        cert=hashlib.sha256(subprocess.check_output(['keytool','-exportcert','-keystore',str(key),'-storepass','android','-alias','review'])).hexdigest()
        req(cert not in (CERT,report['disposable_certificate_sha256']),'Wrong disposable certificate')
        sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
        subprocess.run([str(sdk/'apksigner'),'sign','--ks',str(key),'--ks-key-alias','review','--ks-pass','pass:android','--key-pass','pass:android','--v1-signing-enabled','true','--v2-signing-enabled','true','--v3-signing-enabled','false','--v4-signing-enabled','false','--out',str(target),str(apk)],check=True)
        payload,sig,badging,_,abis=verify_apk(apk,target,cert,a['version_code'],a['version_name'])
        try:verify_apk(apk,target,CERT,a['version_code'],a['version_name'])
        except ValueError as e:req('Invalid final signer' in str(e),'Wrong signer guard')
        else:raise ValueError('Disposable accepted as permanent')
        result={'status':'bridge3_rehearsal_passed','candidate_run':a['candidate_run'],'candidate_commit':a['candidate_commit'],'review_commit':os.environ['GITHUB_SHA'],'review_run':int(os.environ['GITHUB_RUN_ID']),'approval_proposal':a,'payload_entries_unchanged':len(payload),'abis':abis,'v1_v2_verified':True,'production_guard_passed':True,'permanent_key_used':False,'production_authorized':False,'apk_uploaded':False}
        out.mkdir(exist_ok=True);(out/'rehearsal.json').write_text(json.dumps(result,indent=2)+'\n');(out/'signature.txt').write_text(sig);(out/'badging.txt').write_text(badging);print(json.dumps(result,indent=2))
if __name__=='__main__':run(*sys.argv[1:])
