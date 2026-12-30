"""Verify the actual ARM release APK, including disposable signing identity."""
import hashlib,json,re,sys,zipfile
from pathlib import Path
from recipe import file_digest,require
from assets import check,apk_assets
out,source,generated,debug_assets=map(Path,sys.argv[1:])
apk=out/'TruchApp-ARM-REHEARSAL-NO-INSTALAR.apk'
g=json.loads((out/'decision.json').read_text());sig=(out/'signature.txt').read_text();badging=(out/'badging.txt').read_text()
cert=(out/'disposable-cert-sha256.txt').read_text().strip()
assert re.search(r'Signer #1 certificate SHA-256 digest:\s*'+re.escape(cert)+r'\b',sig,re.I)
assert 'Verifies' in sig and 'APK Signature Scheme v2): true' in sig
assert f"package: name='com.yefferson.calculadora' versionCode='{g['version_code']}' versionName='{g['version_name']}'" in badging
assert 'application-debuggable' not in badging
with zipfile.ZipFile(apk) as a,zipfile.ZipFile(source) as z:
    assert a.testzip() is None
    abis=sorted({n.split('/')[1] for n in a.namelist() if n.startswith('lib/') and n.endswith('.so')})
    assert abis==['arm64-v8a','armeabi-v7a']
    for abi,cls,machine in [('armeabi-v7a',1,40),('arm64-v8a',2,183)]:
        h=a.read(f'lib/{abi}/libyefferson_ai.so')[:20]
        assert h[:4]==b'\x7fELF' and h[4]==cls and h[5]==1 and int.from_bytes(h[18:20],'little')==machine
    js=a.read('assets/ui/menu/bottom-nav.js')
    assert js==z.read('app/src/main/assets/ui/menu/bottom-nav.js') and b'data-autolab-probe' not in js
    assert b'LAB_BOOT' not in a.read('assets/ui/shared/storage-boot.js')
assert file_digest(source)==g['candidate_sha256']
expected=check(apk,generated);debug=json.loads(debug_assets.read_text())
diagnostic='assets/ui/shared/storage-boot.js'
assert {n:h for n,h in expected.items() if n!=diagnostic}=={n:h for n,h in debug.items() if n!=diagnostic},'Debug/Release generated assets mismatch'
(out/'generated-assets.json').write_text(json.dumps(expected,indent=2,sort_keys=True)+'\n')
r={'recipe_sha256':g['recipe_sha256'],'previous_recipe_sha256':g['previous_recipe_sha256'],'test_only':g['test_only'],'generated_assets_verified':len(expected),'status':'release_rehearsal_verified','run_id':g['run_id'],'commit':g['commit'],'source_sha256':g['candidate_sha256'],'apk_sha256':hashlib.sha256(apk.read_bytes()).hexdigest(),'apk_bytes':apk.stat().st_size,'abis':abis,'application_id':'com.yefferson.calculadora','version_code':g['version_code'],'version_name':g['version_name'],'debuggable':False,'disposable_certificate_sha256':cert,'production_signature':False,'install_over_existing_allowed':False,'release_allowed':False,'authorization_negative_tests':4}
(out/'release-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
