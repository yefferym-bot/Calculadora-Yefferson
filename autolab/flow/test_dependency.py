import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from datetime import datetime,timezone
from dependency_retry import dependency_429,retry_delay,execute,URL
from failure_evidence import select,inspect,NAME,STEP
from flow import failure_advice
from diagnosis import diagnose
ROOT=Path(__file__).resolve().parent
HISTORY=(ROOT/'dependency-429.txt').read_text()
class Tests(unittest.TestCase):
    def test_actual_historical(self):self.assertTrue(dependency_429(HISTORY))
    def test_lone_status(self):self.assertFalse(dependency_429('HTTP 429'))
    def test_other_status(self):self.assertFalse(dependency_429(HISTORY.replace('429','403')))
    def test_other_host(self):self.assertFalse(dependency_429(HISTORY.replace('repo.maven.apache.org','example.org')))
    def test_other_task(self):self.assertFalse(dependency_429(HISTORY.replace('testDebugUnitTest','assembleDebug')))
    def test_multiple_failures(self):self.assertFalse(dependency_429(HISTORY+HISTORY))
    def test_data_failure(self):self.assertFalse(dependency_429(HISTORY+'\nValueError: Upgrade changed data'))
    def test_failed_tests(self):self.assertFalse(dependency_429(HISTORY+'\n24 tests completed, 1 failed'))
    def test_extra_cause(self):self.assertFalse(dependency_429(HISTORY.replace('* Try:','> Another failure\n* Try:')))
    def test_delay(self):self.assertEqual(retry_delay(HISTORY),120)
    def test_header(self):self.assertEqual(retry_delay(HISTORY+'\nRetry-After: 180'),180)
    def test_budget(self):self.assertIsNone(retry_delay(HISTORY+'\nRetry-After: 600'))
    def test_invalid_header(self):self.assertIsNone(retry_delay(HISTORY+'\nRetry-After: invalid'))
    def test_date_header(self):self.assertEqual(retry_delay('Retry-After: Wed, 30 Dec 2026 14:20:00 GMT',datetime(2026,12,30,14,17,tzinfo=timezone.utc)),180)
    def scenario(self,outputs,expected,delays):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);work=root/'work';work.mkdir();out=root/'out';calls=[];wait=[]
            def runner(w,p):
                code,log=outputs[len(calls)];calls.append(code);p.write_text(log);return code
            self.assertEqual(execute(work,out,runner,wait.append),expected)
            self.assertEqual(wait,delays);self.assertEqual(len(calls),len(outputs))
            d=json.loads((out/'dependency-retry.json').read_text());self.assertEqual(d['attempts'],len(outputs));self.assertEqual(d['final_exit_code'],expected);self.assertFalse(d['production_authorized'])
            self.assertEqual((out/'storage-tests-first-attempt.log').exists(),len(outputs)==2)
    def test_recovery(self):self.scenario([(1,HISTORY),(0,'BUILD SUCCESSFUL')],0,[120])
    def test_exhaustion(self):self.scenario([(1,HISTORY),(1,HISTORY)],1,[120])
    def test_success_no_retry(self):self.scenario([(0,'BUILD SUCCESSFUL')],0,[])
    def test_unknown_no_retry(self):self.scenario([(1,'generic failure')],1,[])
    def test_existing_results(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'app/build/test-results/testDebugUnitTest';p.mkdir(parents=True);(p/'TEST.xml').write_text('x')
            with self.assertRaises(ValueError):execute(t,Path(t)/'out',lambda *a:self.fail('must not run'))
    def test_diagnosis(self):
        d=diagnose(HISTORY.splitlines(),'failure');self.assertEqual(d['category'],'dependency_rate_limited');self.assertFalse(d['automatic_retry_allowed']);self.assertEqual(failure_advice(d),'review_external_dependency_rate_limit')
    def test_critical_priority(self):self.assertEqual(diagnose(HISTORY.splitlines()+['ValueError: Upgrade changed data'],'failure')['category'],'data_integrity_failure')
    def meta(self):
        j={'name':'upgrade-and-storage','status':'completed','conclusion':'failure','run_id':1,'head_sha':'a'*40,'run_attempt':1,'started_at':'2026-12-30T14:15:00Z','completed_at':'2026-12-30T14:16:00Z','steps':[{'name':STEP,'conclusion':'failure'}]}
        a={'id':2,'name':NAME,'workflow_run':{'id':1,'head_sha':'a'*40,'head_branch':'autolab/optimization-3','repository_id':1408084116,'head_repository_id':1408084116},'expired':False,'created_at':'2026-12-30T14:15:59Z','size_in_bytes':100,'digest':'sha256:'+'b'*64}
        return j,a
    def test_metadata(self):
        j,a=self.meta();self.assertEqual(select({'total_count':1,'artifacts':[a]},j,1,'a'*40,'autolab/optimization-3'),a)
    def test_wrong_commit(self):
        j,a=self.meta();a['workflow_run']['head_sha']='c'*40
        with self.assertRaises(ValueError):select({'total_count':1,'artifacts':[a]},j,1,'a'*40,'autolab/optimization-3')
    def test_wrong_job(self):
        j,a=self.meta();j['conclusion']='success'
        with self.assertRaises(ValueError):select({'total_count':1,'artifacts':[a]},j,1,'a'*40,'autolab/optimization-3')
    def test_archive(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('storage-tests.log',HISTORY)
            a={'size_in_bytes':p.stat().st_size,'digest':'sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()}
            self.assertEqual(diagnose(inspect(p,a),'failure')['category'],'dependency_rate_limited')
            a['digest']='sha256:'+'0'*64
            with self.assertRaises(ValueError):inspect(p,a)
    def test_prior_success_not_failure(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'a.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('storage-tests.log',HISTORY);z.writestr('storage-report.json','{}')
            a={'size_in_bytes':p.stat().st_size,'digest':'sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()}
            with self.assertRaises(ValueError):inspect(p,a)
if __name__=='__main__':unittest.main(verbosity=2)
