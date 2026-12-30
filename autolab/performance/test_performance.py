import base64,json,subprocess,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from perf_candidate import generate,sha,EXPECTED,BASE
from browser_setup import prepare
from android_timing import run,commands
ROOT=Path(__file__).resolve().parents[2]
class Tests(unittest.TestCase):
    def test_recipe(self):
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);r=t/'candidate.json';base=ROOT/'Calculadora-Yefferson-Proyecto.zip'
            c=generate(base,ROOT/'autolab/reusable/candidate.json',r)
            self.assertEqual(sha(r.read_bytes()),EXPECTED)
            self.assertEqual(sha(base.read_bytes()),BASE)
            self.assertEqual((c['version_code'],c['test_only'],len(c['changes'])),(163,True,3))
            for i,x in enumerate(c['changes'][1:]):
                p=t/f'{i}.js';p.write_bytes(base64.b64decode(x['content_base64']))
                subprocess.run(['node','--check',str(p)],check=True)
            self.assertEqual(generate(base,r,r),c)
    def test_bad_base(self):
        with tempfile.TemporaryDirectory() as t:
            t=Path(t);p=t/'bad';p.write_text('wrong')
            with self.assertRaises(ValueError):generate(p,ROOT/'autolab/reusable/candidate.json',t/'out')
            self.assertFalse((t/'out').exists())
    def browser(self,codes):
        with tempfile.TemporaryDirectory() as t:
            it=iter(codes);out=Path(t)/'setup.json'
            try:prepare(out,lambda *a,**k:SimpleNamespace(returncode=next(it)))
            except subprocess.CalledProcessError:pass
            return json.loads(out.read_text())
    def test_browser_fast(self):
        x=self.browser([0,0,0]);self.assertEqual((x['status'],x['fallback']),('passed',False))
        self.assertEqual(len(x['steps']),3)
    def test_browser_fallback(self):
        x=self.browser([0,0,1,0,0]);self.assertEqual((x['status'],x['fallback']),('passed',True))
        self.assertEqual(x['steps'][-1]['name'],'runtime-probe-after-fallback')
    def test_browser_fails_closed(self):
        x=self.browser([0,0,1,0,1]);self.assertEqual(x['status'],'failed')
    def test_android_keeps_original_cases(self):
        for a in (29,33,35):
            with tempfile.TemporaryDirectory() as t:
                called=[];n=3 if a==33 else 2
                def fake(cmd,check):called.append(cmd);return SimpleNamespace(returncode=0)
                x=run(a,t,fake,lambda *a,**k:'\n'.join(f'processor : {i}' for i in range(n)))
                self.assertEqual(called,[c for _,c in commands(a)])
                self.assertEqual(x['status'],'passed')
    def test_android_does_not_continue_after_failure(self):
        with tempfile.TemporaryDirectory() as t:
            called=[]
            def fake(cmd,check):called.append(cmd);return SimpleNamespace(returncode=7)
            with self.assertRaises(subprocess.CalledProcessError):run(33,t,fake,lambda *a,**k:'processor : 0\nprocessor : 1\nprocessor : 2')
            self.assertEqual(len(called),1)
            self.assertEqual(json.loads((Path(t)/'phase-timings.json').read_text())['status'],'failed')
    def test_android_cpu_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(RuntimeError):run(33,t,lambda *a,**k:self.fail('Executed workload with wrong CPU'),lambda *a,**k:'processor : 0')
if __name__=='__main__':unittest.main(verbosity=2)
