import copy,unittest
from pathlib import Path
from flow import choose,route_results,check_workflow,MODES,CORE,plan,failure_advice,review_original
from diagnosis import diagnose
ROOT=Path(__file__).resolve().parents[2]
class Tests(unittest.TestCase):
    def decision(self,risk,test_only=False):
        return plan({'asset':(risk,'fixture')},test_only,161,162)
    def mode(self,risk,requested='auto',test_only=False):
        return choose(self.decision(risk,test_only),{'schema_version':1,'requested_mode':requested})
    def test_quick(self):self.assertEqual(self.mode('low'),'quick')
    def test_selective(self):self.assertEqual(self.mode('medium'),'selective')
    def test_high(self):self.assertEqual(self.mode('high'),'integral')
    def test_critical(self):self.assertEqual(self.mode('critical'),'integral')
    def test_experimental(self):self.assertEqual(self.mode('low',test_only=True),'integral')
    def test_escalate(self):self.assertEqual(self.mode('low','integral'),'integral')
    def test_no_downgrade(self):
        with self.assertRaises(ValueError):self.mode('critical','quick')
    def test_production_denied(self):
        d=self.decision('low');d['production_authorized']=True
        with self.assertRaises(ValueError):choose(d,{'schema_version':1,'requested_mode':'auto'})
    def test_release_tasks_immutable(self):
        d=self.decision('low');d['mandatory_before_release']=[]
        with self.assertRaises(ValueError):choose(d,{'schema_version':1,'requested_mode':'auto'})
    def statuses(self,mode):return {k:{'result':'success' if k in MODES[mode]|{'plan'} else 'skipped'} for k in CORE|{'plan'}}
    def test_all_routes(self):
        for mode in MODES:self.assertEqual(route_results(mode,self.statuses(mode))['unexpected'],[])
    def test_missing_api_job(self):
        x=self.statuses('integral');x['android-smoke']['result']='skipped';self.assertIn('android-smoke',route_results('integral',x)['unexpected'])
    def test_unexpected_release(self):
        x=self.statuses('quick');x['release-rehearsal']['result']='success';self.assertIn('release-rehearsal',route_results('quick',x)['unexpected'])
    def test_critical_block(self):self.assertEqual(failure_advice(diagnose(['ValueError: Upgrade changed data'],'failure')),'blocked_integrity_review')
    def test_unknown_review(self):self.assertEqual(failure_advice(diagnose(['exit 1'],'failure')),'manual_review_before_any_retry')
    def test_review_original_rejects_unknown_repository(self):
        with self.assertRaises(ValueError):review_original({}, {}, {}, 'a'*40,'verified_transient')
    def test_reviewed_workflow(self):self.assertEqual(check_workflow(ROOT)['required_artifacts'],8)
if __name__=='__main__':unittest.main(verbosity=2)
