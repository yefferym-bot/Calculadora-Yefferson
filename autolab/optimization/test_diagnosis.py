import json,unittest
from pathlib import Path
from diagnosis import diagnose,replay,MAX_CHARS
ROOT=Path(__file__).resolve().parent
class DiagnosisTests(unittest.TestCase):
    def check(self,line,category):
        r=diagnose([line],'failure');self.assertEqual(r['category'],category)
        for k in ('automatic_retry_allowed','automatic_patch_allowed','production_authorized','signing_allowed','raw_log_embedded'):self.assertFalse(r[k])
        return r
    def test_history(self):self.assertEqual(replay(json.loads((ROOT/'diagnosis-history.json').read_text()))['historical_cases'],6)
    def test_data(self):self.check('ValueError: Upgrade changed data','data_integrity_failure')
    def test_signature(self):self.check('ValueError: Invalid final signer','signature_validation_failure')
    def test_hash(self):self.check('ValueError: Archive digest or size mismatch','artifact_integrity_failure')
    def test_recipe(self):self.check('ValueError: Recipe blob mismatch','artifact_integrity_failure')
    def test_missing(self):self.check('##[error]Unable to download artifact(s): Artifact not found for name: AutoLab-reusable-gate','artifact_missing')
    def test_network(self):self.check('##[error]HTTP 503','network_transient_candidate')
    def test_gradle(self):self.check('FAILURE: Build failed with an exception.','build_or_test_failure')
    def test_unknown(self):self.check('Process completed with exit code 1.','unknown_failure')
    def test_echo(self):self.check("print('ValueError: Invalid final signer')",'unknown_failure')
    def test_source_line(self):self.check("raise ValueError('Invalid final signer')",'unknown_failure')
    def test_success(self):self.assertEqual(diagnose(['BUILD SUCCESSFUL'],'success')['category'],'no_failure_observed')
    def test_cancel(self):self.assertEqual(diagnose([],'cancelled')['category'],'incomplete_execution')
    def test_timeout(self):self.assertEqual(diagnose([],'timed_out')['category'],'incomplete_execution')
    def test_critical_priority(self):
        r=diagnose(['##[error]HTTP 503','ValueError: Upgrade changed data'],'failure')
        self.assertEqual(r['category'],'data_integrity_failure');self.assertEqual(r['severity'],'critical')
    def test_multiple(self):
        r=diagnose(['##[error]HTTP 503','ValueError: Duplicate download: abc'],'failure')
        self.assertEqual(r['recommendation'],'review_multiple_findings')
    def test_conflicting_success(self):
        r=diagnose(['ValueError: Invalid final signer'],'success')
        self.assertEqual(r['recommendation'],'review_conflicting_success_and_failure_evidence')
    def test_controlled_scope(self):
        x=['CONTROLLED_ANDROID_RECOVERY: intentional failure before emulator, experimental feedback only','##[error]Process completed with exit code 17.']
        self.assertEqual(diagnose(x,'failure',False)['category'],'unknown_failure')
        self.assertEqual(diagnose(x,'failure',True)['category'],'controlled_failure')
        self.assertEqual(diagnose(x[:1],'failure',True)['category'],'unknown_failure')
    def test_controlled_cannot_override_integrity(self):
        x=['CONTROLLED_ANDROID_RECOVERY: intentional failure before emulator, experimental feedback only','##[error]Process completed with exit code 17.','ValueError: Archive digest mismatch']
        self.assertEqual(diagnose(x,'failure',True)['category'],'artifact_integrity_failure')
    def test_oversize(self):
        with self.assertRaises(ValueError):diagnose(['x'*(MAX_CHARS+1)],'failure')
    def test_wrong_conclusion(self):
        with self.assertRaises(ValueError):diagnose([],'green')
    def test_no_raw_log(self):
        r=diagnose(['unrelated TOKEN=not-a-real-token','##[error]HTTP 503'],'failure')
        self.assertNotIn('not-a-real-token',json.dumps(r))
    def test_timestamp_ansi(self):
        self.check('2026-12-30T12:00:00Z \x1b[31mValueError: APK payload changed\x1b[0m','artifact_integrity_failure')
    def test_explicit_not_any_timeout(self):self.check('timeout-minutes: 45','unknown_failure')
if __name__=='__main__':unittest.main(verbosity=2)
