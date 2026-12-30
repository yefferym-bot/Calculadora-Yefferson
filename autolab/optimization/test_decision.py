import copy,json,os,tempfile,unittest
from pathlib import Path
from classifier import classify_entry,plan,classify,ALL,PREFIX
from preflight import validate
ROOT=Path(os.environ['CANDIDATE_REFERENCE'])
RAW=(ROOT/'.github/workflows/autolab-reusable-candidate.yml').read_text()
class Tests(unittest.TestCase):
    def test_color(self):
        self.assertEqual(classify_entry(PREFIX+'ui/theme.css',b'  color: #123456;\n',b'  color: #abcdef;\n')[0],'low')
    def test_layout_not_low(self):
        self.assertEqual(classify_entry(PREFIX+'ui/theme.css',b'color: #123456;',b'display: none;')[0],'medium')
    def test_css_structure_not_low(self):
        self.assertEqual(classify_entry(PREFIX+'ui/theme.css',b'color: #123456;',b'color: #abcdef;\n*{display:none}')[0],'medium')
    def test_sensitive_color(self):
        self.assertEqual(classify_entry(PREFIX+'ui/finanzas/theme.css',b'color: #123456;',b'color: #abcdef;')[0],'critical')
    def test_unknown_js(self):
        self.assertEqual(classify_entry(PREFIX+'new.js',b'1',b'2')[0],'high')
    def test_native(self):
        self.assertEqual(classify_entry('app/src/main/java/X.java',b'a',b'b')[0],'critical')
    def test_escalation(self):
        p=plan({'a':('low','color'),'b':('critical','data')},False,161,162)
        self.assertEqual(p['mode_recommended'],'integral')
        self.assertEqual(p['mandatory_before_release'],ALL)
        self.assertFalse(p['signing_allowed'])
    def test_quick_feedback(self):
        p=plan({'a':('low','color')},False,161,162)
        self.assertEqual(p['mode_recommended'],'quick');self.assertEqual(p['mandatory_before_release'],ALL)
        self.assertFalse(p['production_authorized'])
    def test_selective(self):
        p=plan({'a':('medium','css')},False,161,162)
        self.assertEqual(p['mode_recommended'],'selective');self.assertEqual(p['mandatory_before_release'],ALL)
    def test_test_only_integral(self):
        self.assertEqual(plan({'a':('low','color')},True,161,162)['mode_recommended'],'integral')
    def test_version_only(self):
        self.assertEqual(plan({},False,161,162)['mode_recommended'],'integral')
    def test_repeat_version(self):
        with self.assertRaises(ValueError):plan({},False,161,161)
    def test_real_candidate(self):
        p=classify(ROOT/'Calculadora-Yefferson-Proyecto.zip',ROOT/'autolab/reusable/previous.json',ROOT/'autolab/reusable/candidate.json',Path('autolab/promotion/current.json'))
        self.assertEqual(p['candidate_sha256'],'395354b81dfa17cf3d06171533e17a794d1850d33bd62d2a4d49cca0378a8162')
        self.assertEqual(p['mode_recommended'],'integral')
        self.assertEqual([e['path'] for e in p['changed_entries']],[PREFIX+'ui/menu/bottom-nav.js'])
    def test_previous_changed(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'previous.json';p.write_text('{}')
            with self.assertRaises(ValueError):classify(ROOT/'Calculadora-Yefferson-Proyecto.zip',p,ROOT/'autolab/reusable/candidate.json',Path('autolab/promotion/current.json'))
    def test_real_workflow(self):
        self.assertEqual(validate(RAW,ROOT)['required_artifacts'],8)
    def test_historical_artifact_typo(self):
        with self.assertRaises(ValueError):validate(RAW.replace('name: AutoLab-reusable-gate\n          path: gate','name: AutoLab-release-rehearsal-gate\n          path: gate'))
    def test_gate_bypass(self):
        with self.assertRaises(ValueError):validate(RAW.replace('needs: [candidate-build, android-smoke, browser-interactions, upgrade-and-storage]','needs: [candidate-build]'))
    def test_matrix_removed(self):
        with self.assertRaises(ValueError):validate(RAW.replace('          - api: 33\n            ram: 3072M\n',''))
    def test_cross_run(self):
        with self.assertRaises(ValueError):validate(RAW.replace('path: gate','path: gate\n          run-id: 123'))
    def test_failure_suppressed(self):
        with self.assertRaises(ValueError):validate(RAW.replace('    timeout-minutes: 45','    continue-on-error: true\n    timeout-minutes: 45',1))
    def test_duplicate_key(self):
        with self.assertRaises(ValueError):validate(RAW.replace('permissions:\n','permissions:\n  contents: write\n',1))
    def test_secrets(self):
        with self.assertRaises(ValueError):validate(RAW+'\n# secrets.KEYSTORE_BASE64\n')
    def test_missing_script(self):
        with self.assertRaises(ValueError):validate(RAW.replace('autolab/reusable/prepare_release.py','autolab/reusable/missing.py'),ROOT)
    def test_bad_trigger(self):
        with self.assertRaises(ValueError):validate(RAW.replace("branches: ['autolab/next-candidate']","branches: ['main']"))
if __name__=='__main__':unittest.main(verbosity=2)
