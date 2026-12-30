import copy,unittest
from pathlib import Path
from flow import choose,route_results,check_workflow,MODES,CORE,plan,failure_advice,review_original
from diagnosis import diagnose
from classifier import classify_entry,PREFIX
from fixtures import fixture_mode,FIXTURES
from evidence import browser,BROWSER_CASES,artifacts_for,archive_metadata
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
    def test_compact_color(self):
        self.assertEqual(classify_entry(PREFIX+'ui/intro/intro.css',b'#a .b{fill:#123456}',b'#a .b{fill:#abcdef}')[0],'low')
    def test_changed_selector_not_low(self):
        self.assertEqual(classify_entry(PREFIX+'ui/intro/intro.css',b'#a .b{fill:#123456}',b'#a .c{fill:#abcdef}')[0],'medium')
    def test_changed_property_not_low(self):
        self.assertEqual(classify_entry(PREFIX+'ui/intro/intro.css',b'#a .b{fill:#123456}',b'#a .b{color:#abcdef}')[0],'medium')
    def test_compact_sensitive(self):
        self.assertEqual(classify_entry(PREFIX+'ui/finanzas/intro.css',b'#a{fill:#123456}',b'#a{fill:#abcdef}')[0],'critical')
    def test_fixture_routes(self):
        for name,f in FIXTURES.items():
            d=plan({f['path']:(f['risk'],'fixture')},True,161,162);d['candidate_recipe_sha256']='x'
            context={'branch':name,'mode':f['mode'],'risk':f['risk'],'path':f['path'],'recipe_sha256':'x'}
            self.assertEqual(fixture_mode(d,context,{'schema_version':1,'requested_mode':'auto'}),f['mode'])
            d['risk']='critical'
            with self.assertRaises(ValueError):fixture_mode(d,context,{'schema_version':1,'requested_mode':'auto'})
    def test_browser_exact(self):
        r={'status':'passed','lab_revision':165,'page_errors':[],'blocked_external_requests':[],'cases':[{'name':n} for n in BROWSER_CASES]}
        browser(r);r['cases'][1]=r['cases'][0]
        with self.assertRaises(ValueError):browser(r)
    def test_partial_artifact_sets(self):
        self.assertEqual(len(artifacts_for('quick')),2);self.assertEqual(len(artifacts_for('selective')),6)
        with self.assertRaises(ValueError):archive_metadata({'total_count':0,'artifacts':[]},{},{'mode':'selective'},'branch')
if __name__=='__main__':unittest.main(verbosity=2)
