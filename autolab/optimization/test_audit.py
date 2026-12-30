"""Deterministic tests using frozen public run metadata."""
import copy,json,unittest
from pathlib import Path
from audit import seconds,summarize,audit
ROOT=Path(__file__).resolve().parent
class AuditTests(unittest.TestCase):
    def setUp(self):self.data=json.loads((ROOT/'baseline-metadata.json').read_text())
    def test_wall_vs_sum(self):
        r=audit(self.data);b=r['baseline']
        self.assertEqual(b['wall_seconds'],1097)
        self.assertEqual(b['observed_job_seconds'],2517)
        self.assertEqual(b['android_smoke_seconds'],1617)
        self.assertEqual(b['jobs_passed'],8)
        self.assertEqual(r['critical_dependency_chain_seconds'],1083)
        self.assertEqual(r['pre_release_job_seconds'],2216)
    def test_negative_and_missing(self):
        self.assertIsNone(seconds('2026-12-30T00:00:02Z','2026-12-30T00:00:01Z'))
        self.assertIsNone(seconds(None,'2026-12-30T00:00:01Z'))
    def test_cancelled_partial(self):
        r=summarize(self.data['runs'][0]);self.assertEqual(r['conclusion'],'cancelled');self.assertFalse(r['complete_job_timing']);self.assertTrue(r['timing_issues'])
    def test_failed_baseline_rejected(self):
        d=copy.deepcopy(self.data);d['runs'][2]['conclusion']='failure'
        with self.assertRaises(ValueError):audit(d)
    def test_duplicate_job_rejected(self):
        d=copy.deepcopy(self.data);d['runs'][2]['jobs'].append(d['runs'][2]['jobs'][0])
        with self.assertRaises(ValueError):audit(d)
    def test_incomplete_run_rejected(self):
        d=copy.deepcopy(self.data);d['runs'][2]['status']='in_progress'
        with self.assertRaises(ValueError):audit(d)
    def test_missing_timing_rejected(self):
        d=copy.deepcopy(self.data);d['runs'][2]['jobs'][0]['completed_at']=None
        with self.assertRaises(ValueError):audit(d)
    def test_wrong_repository(self):
        d=copy.deepcopy(self.data);d['repository']='other/repo'
        with self.assertRaises(ValueError):audit(d)
if __name__=='__main__':unittest.main(verbosity=2)
