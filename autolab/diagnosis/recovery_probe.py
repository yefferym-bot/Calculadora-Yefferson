"""Controlled fault exercise. Repairs only a deliberately damaged temporary test manifest."""
import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
MAX_CORRECTIONS=3
BASE='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
CANDIDATE_JS='41853db5da12dd33cb32d545b9e30a95e440bd5c98be11585c497330d1db21d6'
def require(ok,message):
    if not ok: raise RuntimeError(message)
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def cycle(attempt,repair):
    events=[]
    for n in range(MAX_CORRECTIONS+1):
        ok,reason=attempt()
        events.append({'attempt':n+1,'result':'pass' if ok else 'fail','reason':reason})
        if ok: return {'status':'passed','corrections':n,'events':events}
        if n==MAX_CORRECTIONS or reason!='synthetic_wrong_base': return {'status':'blocked','corrections':n,'events':events}
        if not repair(): return {'status':'blocked','corrections':n,'events':events}
    raise AssertionError('unreachable')
class PolicyTests(unittest.TestCase):
    def test_success_no_repair(self):
        self.assertEqual(cycle(lambda:(True,'ok'),lambda:self.fail())['corrections'],0)
    def test_unknown_blocked(self):
        self.assertEqual(cycle(lambda:(False,'unknown'),lambda:self.fail())['status'],'blocked')
    def test_limit(self):
        calls=[]
        r=cycle(lambda:(False,'synthetic_wrong_base'),lambda:calls.append(1) or True)
        self.assertEqual((r['status'],len(calls),len(r['events'])),('blocked',3,4))
    def test_refusal(self):
        self.assertEqual(cycle(lambda:(False,'synthetic_wrong_base'),lambda:False)['status'],'blocked')
def exercise(repo):
    source=repo/'Calculadora-Yefferson-Proyecto.zip'
    original=repo/'autolab/transfer/transfer-probe.json'
    script=repo/'autolab/transfer/apply_zip_patch.py'
    require(sha(source)==BASE,'Unexpected original ZIP; block')
    trusted=original.read_bytes()
    manifest=json.loads(trusted)
    require(manifest['base_sha256']==BASE and len(manifest['changes'])==1 and manifest['changes'][0]['after_sha256']==CANDIDATE_JS,'Unexpected trusted fixture')
    require(manifest['changes'][0]['path']=='app/src/main/assets/ui/menu/bottom-nav.js','Unexpected path')
    with tempfile.TemporaryDirectory(prefix='autolab-fault-probe-') as tmp:
        d=Path(tmp);working=d/'manifest.json';out=d/'candidate.zip'
        bad=json.loads(trusted);bad['base_sha256']='0'*64
        injected=json.dumps(bad).encode();working.write_bytes(injected)
        def attempt():
            r=subprocess.run([sys.executable,str(script),str(source),str(working),str(out)],capture_output=True,text=True,timeout=60)
            if r.returncode==0:
                import zipfile
                with zipfile.ZipFile(out) as z:
                    require(z.testzip() is None and len(z.infolist())==418,'Corrupt candidate')
                    require(hashlib.sha256(z.read(manifest['changes'][0]['path'])).hexdigest()==CANDIDATE_JS,'Wrong candidate JS')
                return True,'verified_candidate'
            if working.read_bytes()==injected and 'Wrong base ZIP' in r.stderr and not out.exists():
                return False,'synthetic_wrong_base'
            return False,'unknown'
        def repair():
            if working.read_bytes()!=injected or sha(source)!=BASE or original.read_bytes()!=trusted: return False
            working.write_bytes(trusted)
            return True
        r=cycle(attempt,repair)
        require(r['status']=='passed' and r['corrections']==1,'Controlled correction failed')
        require(sha(source)==BASE and original.read_bytes()==trusted,'Original modified')
        r['candidate_sha256']=sha(out);r['original_unchanged']=True;r['synthetic_only']=True
        return r
if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(PolicyTests)
    require(unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful(),'Policy tests failed')
    r=exercise(Path.cwd());r['policy_tests']=4
    Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(r,indent=2))
