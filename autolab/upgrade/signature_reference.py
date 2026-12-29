"""Read historical signed APKs and the rehearsal without exposing private keys."""
import hashlib,json,re,sys,zipfile,subprocess,os
from pathlib import Path
CERT='4e9e5117da74ce74896871d87a2b679489eb633da158d90711b4d9d057750733'
KNOWN=[('latest',18106568674,'ff0a49ca8d2c321d52d258622a58e7e91645bf3d164aae9a4cfb3929333f3ff3'),('previous',18096846646,'4dfb039f3fa11880c07174d38dcacec3fc5dcfe8eeff8b23e976910c1e753fbd'),('rehearsal',18187588160,'c15efff21d9f0103b1466f76b06cd11ac281af66f0dcbd3d6c453eedba4cad76')]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def main(root,out):
    root,out=map(Path,(root,out));out.mkdir(exist_ok=False)
    sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    report=[]
    for label,aid,expected in KNOWN:
        files=list((root/label).rglob('*.apk'));require(len(files)==1,'Expected one APK')
        apk=files[0];h=hashlib.sha256(apk.read_bytes()).hexdigest();require(h==expected,'Wrong artifact '+label)
        sig=subprocess.check_output([str(sdk/'apksigner'),'verify','--verbose','--print-certs',str(apk)],text=True,stderr=subprocess.STDOUT)
        certs=re.findall(r'Signer #\d+ certificate SHA-256 digest:\s*([0-9a-fA-F]{64})',sig)
        require(len(certs)==1 and 'Verifies' in sig and 'APK Signature Scheme v2): true' in sig,'Invalid signature')
        require(certs[0].lower()==(CERT if label!='rehearsal' else '66a01036b0f93e8d076146035a44fe4b303f9d04a1d5a7d920d8c3245e67bc32'),'Unexpected signer')
        badging=subprocess.check_output([str(sdk/'aapt'),'dump','badging',str(apk)],text=True)
        m=re.search(r"package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'",badging)
        require(m is not None and m[1]=='com.yefferson.calculadora' and 'application-debuggable' not in badging,'Wrong application')
        with zipfile.ZipFile(apk) as z:
            require(z.testzip() is None,'APK CRC')
            abis=sorted({n.split('/')[1] for n in z.namelist() if n.startswith('lib/') and n.endswith('.so')})
            require(abis==['arm64-v8a','armeabi-v7a'],'ARM ABI mismatch')
        report.append({'label':label,'artifact_id':aid,'apk_sha256':h,'certificate_sha256':certs[0].lower(),'version_code':int(m[2]),'version_name':m[3],'application_id':m[1],'abis':abis,'v2_verified':True,'debuggable':False})
    require(report[0]['certificate_sha256']==report[1]['certificate_sha256']!=report[2]['certificate_sha256'],'Signer comparison failed')
    require(report[0]['version_code']<=161 and report[1]['version_code']<=161,'Candidate would downgrade known releases')
    require(report[2]['version_code']==161 and report[2]['version_name']=='4.16.99','Wrong rehearsal')
    r={'status':'historical_reference_verified','reference_certificate_sha256':CERT,'apks':report,'permanent_key_used':False,'rehearsal_install_over_production_allowed':False,'installed_phone_certificate_verified':False}
    (out/'signature-reference.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':main(*sys.argv[1:])
