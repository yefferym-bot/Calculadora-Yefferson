"""Real evidence rehearsal on isolated branch: no production approval or production key."""
import copy,hashlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
from approval import *
from verify_signed import verify_apk,payload
def rejected(fn,reason=None):
    try:fn()
    except ValueError as e:
        require(reason is None or reason in str(e),'Unexpected rejection: '+str(e))
    else:raise ValueError('Invalid case was accepted')
def run(evidence,recipes,out):
    evidence,recipes,out=map(Path,(evidence,recipes,out))
    require(os.environ['GITHUB_REF']=='refs/heads/autolab/reusable-promotion' and os.environ['GITHUB_EVENT_NAME']=='push','Rehearsal branch only')
    require(not (ROOT/'approval.json').exists(),'Production approval must not exist')
    a=read(ROOT/'rehearsal-evidence.json')
    cur=(recipes/RECIPE_PATH).read_bytes();old=(recipes/PREVIOUS_PATH).read_bytes()
    require(old==(ROOT/'current.json').read_bytes(),'Current production recipe changed')
    c,p=json.loads(cur),json.loads(old)
    require(c['test_only'] is True,'Rehearsal requires experimental recipe')
    apk,r=verify_evidence(evidence,a,cur,old,test_only=True)
    # The actual production entry rejects this exact recipe, not a fabricated failure.
    rejected(lambda:validate_approval(a,c,p),'Experimental recipe cannot be promoted')
    rejected(lambda:verify_evidence(evidence,a,cur,old,test_only=False),'Recipe scope mismatch')
    altered=json.dumps({**c,'test_only':False}).encode()
    rejected(lambda:verify_evidence(evidence,a,altered,old,test_only=False),'Approval does not match reviewed recipes')
    rejected(lambda:verify_evidence(evidence,{**a,'apk_sha256':'0'*64},cur,old,test_only=True),'Evidence source or APK mismatch')
    rejected(lambda:verify_evidence(evidence,{**a,'artifacts':{**a['artifacts'],'release':1}},cur,old,test_only=True),'Missing/expired/wrong artifact')
    rejected(lambda:verify_tree(read(evidence/'tree.json'),read(ROOT/'trusted-tree.json'),cur+b' ',old),'Recipe blob mismatch')
    rejected(lambda:main(evidence,out/'forbidden-production'),'Production restricted to main push')
    require(not (out/'forbidden-production').exists(),'Unexpected production output')
    sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    # Verify the original ARM rehearsal's actual signature, before replacing it.
    _,_,_,_,_=verify_apk(apk,apk,r['disposable_certificate_sha256'],a['version_code'],a['version_name'])
    with tempfile.TemporaryDirectory(dir=os.environ['RUNNER_TEMP']) as t:
        t=Path(t);key=t/'disposable.jks';final=t/'NO-INSTALAR.apk'
        subprocess.run(['keytool','-genkeypair','-keystore',str(key),'-storetype','JKS','-storepass','android','-keypass','android','-alias','labonly','-keyalg','RSA','-keysize','2048','-validity','2','-dname','CN=AutoLab Promotion Test Only'],check=True)
        cert=hashlib.sha256(subprocess.check_output(['keytool','-exportcert','-keystore',str(key),'-storepass','android','-alias','labonly'])).hexdigest()
        require(cert not in (CERT,r['disposable_certificate_sha256']),'Not a fresh disposable key')
        subprocess.run([str(sdk/'apksigner'),'sign','--ks',str(key),'--ks-key-alias','labonly','--ks-pass','pass:android','--key-pass','pass:android','--v1-signing-enabled','true','--v2-signing-enabled','true','--v3-signing-enabled','false','--v4-signing-enabled','false','--out',str(final),str(apk)],check=True)
        x,sig,badging,m,abis=verify_apk(apk,final,cert,a['version_code'],a['version_name'])
        rejected(lambda:verify_apk(apk,final,CERT,a['version_code'],a['version_name']),'Invalid final signer')
        rejected(lambda:verify_apk(apk,final,cert,a['version_code']-1,a['version_name']),'Wrong release metadata')
        corrupt=t/'changed.apk'
        with zipfile.ZipFile(final) as src,zipfile.ZipFile(corrupt,'w') as dst:
            for info in src.infolist():dst.writestr(info,src.read(info)+b'changed' if info.filename=='assets/ui/menu/bottom-nav.js' else src.read(info))
        rejected(lambda:verify_apk(apk,corrupt,cert,a['version_code'],a['version_name']),'APK payload changed')
        result={'status':'reusable_promotion_rehearsal_passed','candidate_run':a['candidate_run'],'candidate_commit':a['candidate_commit'],'promotion_run':int(os.environ['GITHUB_RUN_ID']),'promotion_commit':os.environ['GITHUB_SHA'],'source_sha256':a['candidate_sha256'],'input_apk_sha256':a['apk_sha256'],'resigned_apk_sha256':file_digest(final),'version_code':a['version_code'],'version_name':a['version_name'],'test_only':True,'production_approval_rejected':True,'production_branch_guard_passed':True,'real_evidence_verified':True,'negative_tests':10,'payload_entries_unchanged':len(x),'abis':abis,'disposable_certificate_sha256':cert,'permanent_key_used':False,'production_authorized':False,'apk_uploaded':False,'v1_v2_verified':True}
        out.mkdir(exist_ok=True);(out/'rehearsal-report.json').write_text(json.dumps(result,indent=2)+'\n');(out/'signature.txt').write_text(sig);(out/'badging.txt').write_text(badging);print(json.dumps(result,indent=2))
if __name__=='__main__':run(*sys.argv[1:])
