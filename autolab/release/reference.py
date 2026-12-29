"""Clean reference fixture: never promote the synthetic Stage 9 ZIP."""
import hashlib,json,shutil,subprocess,sys,zipfile,os
from pathlib import Path
BASE='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
JS='f5aa17f41b8aec66312c407eb6fa81a97f8efd22ecb197d158b37fee90219607'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
d,src=map(Path,sys.argv[1:])
base=Path('Calculadora-Yefferson-Proyecto.zip')
assert sha(base)==BASE
p=json.loads(Path('autolab/transfer/transfer-probe.json').read_text())
p['base_sha256']='0'*64
bad=d/'bad-manifest.json';bad.write_text(json.dumps(p))
out=d/'must-not-exist.zip'
r=subprocess.run([sys.executable,'autolab/transfer/apply_zip_patch.py',str(base),str(bad),str(out)],capture_output=True,text=True)
assert r.returncode!=0 and not out.exists() and 'Wrong base ZIP' in r.stderr
bad.unlink()
candidate=d/'candidate-NO-INSTALAR.zip';shutil.copyfile(base,candidate)
assert sha(candidate)==BASE
with zipfile.ZipFile(candidate) as z:
    assert z.testzip() is None and len(z.infolist())==418
    js=z.read('app/src/main/assets/ui/menu/bottom-nav.js')
    assert hashlib.sha256(js).hexdigest()==JS and b'data-autolab-probe' not in js
    z.extractall(src)
report={'base_sha256':BASE,'candidate_sha256':BASE,'changed':[],'entries':418,'crc':'pass','output_bytes':candidate.stat().st_size,'candidate_js_sha256':JS,'wrong_base_rejected':True,'commit':os.environ['GITHUB_SHA'],'reference_only':True}
(d/'transfer.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
