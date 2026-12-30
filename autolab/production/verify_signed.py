"""Compare exact APK payload and verify Android signatures after re-signing."""
import hashlib,json,os,re,subprocess,sys,zipfile
from pathlib import Path
def req(ok,msg):
    if not ok:raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def signature_entry(n):
    return bool(re.fullmatch(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC)|SIG-[^/]+)',n,re.I))
def payload(p):
    with zipfile.ZipFile(p) as z:
        names=z.namelist()
        req(len(names)==len(set(names)) and z.testzip() is None,'Corrupt or duplicate APK entries')
        return {n:hashlib.sha256(z.read(n)).hexdigest() for n in names if not signature_entry(n)}
def check(input_apk,output_apk,decision,expected_cert,mode,out):
    p=json.loads(Path('autolab/production/policy.json').read_text());d=json.loads(Path(decision).read_text())
    a,b=map(Path,(input_apk,output_apk));out=Path(out)
    req(d['status']=='preflight_passed' and d['commit']==os.environ['GITHUB_SHA'] and d['run_id']==int(os.environ['GITHUB_RUN_ID']) and d['ref']==os.environ['GITHUB_REF'],'Stale preflight')
    req(sha(a)==d['input_apk_sha256']==p['rehearsal_apk_sha256'] and d['source_sha256']==p['source_sha256'],'Wrong input')
    req(mode in ('rehearsal','production'),'Unknown signing mode')
    if mode=='production':
        req(os.environ['GITHUB_REF']=='refs/heads/main' and expected_cert==p['historical_certificate_sha256'],'Unauthorized production')
    else:req(os.environ['GITHUB_REF']=='refs/heads/autolab/production-delivery' and expected_cert not in (p['historical_certificate_sha256'],p['rehearsal_certificate_sha256']),'Wrong rehearsal signer')
    x,y=payload(a),payload(b);req(x==y,'APK payload changed')
    sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    sig=subprocess.check_output([str(sdk/'apksigner'),'verify','--verbose','--print-certs',str(b)],text=True,stderr=subprocess.STDOUT)
    certs=re.findall(r'Signer #\d+ certificate SHA-256 digest:\s*([0-9a-fA-F]{64})',sig)
    req(len(certs)==1 and certs[0].lower()==expected_cert and 'Verifies' in sig and 'APK Signature Scheme v2): true' in sig,'Invalid final signer')
    badging=subprocess.check_output([str(sdk/'aapt'),'dump','badging',str(b)],text=True)
    m=re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'",badging)
    req(m is not None and (m[1],int(m[2]),m[3])==(p['application_id'],p['version_code'],p['version_name']) and 'application-debuggable' not in badging,'Wrong release metadata')
    abis=sorted({n.split('/')[1] for n in y if n.startswith('lib/') and n.endswith('.so')})
    req(abis==['arm64-v8a','armeabi-v7a'],'ARM ABI mismatch')
    r={'status':'verified_'+mode,'mode':mode,'run_id':d['run_id'],'commit':d['commit'],'source_sha256':d['source_sha256'],'input_apk_sha256':sha(a),'apk_sha256':sha(b),'apk_bytes':b.stat().st_size,'certificate_sha256':expected_cert,'payload_entries_unchanged':len(x),'application_id':m[1],'version_code':int(m[2]),'version_name':m[3],'abis':abis,'v2_verified':True,'production_signature':mode=='production','physical_ARM_validated':False,'real_data_upgrade_validated':False,'requires_backup_and_physical_validation':True}
    (out/'signature.txt').write_text(sig);(out/'badging.txt').write_text(badging);(out/'release-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':check(*sys.argv[1:])
