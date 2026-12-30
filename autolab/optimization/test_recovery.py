import copy,unittest
from datetime import datetime,timezone
from recovery import *
SHA='a'*40
START='2026-12-30T12:00:00Z'
END='2026-12-30T12:00:20Z'
NOW=datetime(2026,12,30,12,1,tzinfo=timezone.utc)
class Tests(unittest.TestCase):
    def setUp(self):
        self.r={'id':123,'repository':{'full_name':REPO,'id':REPO_ID},'head_sha':SHA,'head_branch':'autolab/optimization-3','path':DEMO,'event':'push','status':'completed','conclusion':'failure','run_attempt':1}
        self.j={'total_count':2,'jobs':[{'name':n,'id':i,'run_id':123,'head_sha':SHA,'run_attempt':1,'status':'completed','conclusion':c,'started_at':START,'completed_at':END} for n,i,c in [('prepare',1,'success'),('retry-probe',2,'failure')]]}
        self.a={'total_count':1,'artifacts':[{'name':DEMO_ARTIFACTS['prepare'],'id':3,'expired':False,'expires_at':'2027-01-01T12:00:00Z','created_at':'2026-12-30T12:00:10Z','size_in_bytes':100,'digest':'sha256:'+'b'*64,'workflow_run':{'id':123,'head_sha':SHA,'repository_id':REPO_ID,'head_repository_id':REPO_ID,'head_branch':'autolab/optimization-3'}}]}
    def p(self,category='controlled_demo_failure',commit=SHA):return recommendation(self.r,self.j,self.a,commit,category,NOW)
    def test_valid(self):
        r=self.p();self.assertEqual(r['action'],'retry_failed_for_feedback');self.assertEqual(r['retain_jobs'],['prepare']);self.assertEqual(r['repeat_jobs'],['retry-probe']);self.assertTrue(r['archive_verification_required']);self.assertFalse(r['production_evidence_reuse_allowed']);self.assertFalse(r['signing_allowed'])
    def test_commit_change(self):self.assertEqual(self.p(commit='c'*40)['action'],'new_full_run')
    def test_active(self):self.r['status']='in_progress';self.assertEqual(self.p()['action'],'wait')
    def test_success(self):self.r['conclusion']='success';self.assertEqual(self.p()['action'],'no_retry')
    def test_cancelled(self):self.r['conclusion']='cancelled';self.assertEqual(self.p()['action'],'manual_review')
    def test_attempt_limit(self):self.r['run_attempt']=2;self.assertEqual(self.p()['action'],'manual_review')
    def test_unknown(self):self.assertEqual(self.p('unknown')['action'],'manual_review')
    def test_config(self):self.assertEqual(self.p('workflow_configuration')['action'],'new_full_run')
    def test_data_loss(self):self.assertEqual(self.p('data_loss')['action'],'blocked')
    def test_signature_failure(self):self.assertEqual(self.p('signature_failure')['action'],'blocked')
    def test_wrong_repository(self):
        self.r['repository']['id']=999
        with self.assertRaises(ValueError):self.p()
    def test_wrong_branch(self):
        self.r['head_branch']='main'
        with self.assertRaises(ValueError):self.p()
    def test_wrong_workflow(self):
        self.r['path']='unreviewed.yml'
        with self.assertRaises(ValueError):self.p()
    def test_wrong_job_attempt(self):
        self.j['jobs'][0]['run_attempt']=2
        with self.assertRaises(ValueError):self.p()
    def test_duplicate_job(self):
        self.j['jobs'][0]['id']=2
        with self.assertRaises(ValueError):self.p()
    def test_missing_artifact(self):
        self.a={'total_count':0,'artifacts':[]};self.assertEqual(self.p()['action'],'new_full_run')
    def test_expired(self):
        self.a['artifacts'][0]['expires_at']=START;self.assertEqual(self.p()['action'],'new_full_run')
    def test_wrong_artifact_commit(self):
        self.a['artifacts'][0]['workflow_run']['head_sha']='c'*40;self.assertEqual(self.p()['action'],'blocked')
    def test_wrong_artifact_run(self):
        self.a['artifacts'][0]['workflow_run']['id']=999;self.assertEqual(self.p()['action'],'blocked')
    def test_digest_missing(self):
        self.a['artifacts'][0]['digest']=None;self.assertEqual(self.p()['action'],'new_full_run')
    def test_upload_outside_job(self):
        self.a['artifacts'][0]['created_at']='2026-12-30T12:00:30Z';self.assertEqual(self.p()['action'],'blocked')
    def test_duplicate_artifact_name(self):
        a=copy.deepcopy(self.a['artifacts'][0]);a['id']=4;self.a['artifacts'].append(a);self.a['total_count']=2;self.assertEqual(self.p()['action'],'new_full_run')
    def test_candidate_config_no_retry(self):
        self.r.update(path=CANDIDATE,head_branch='autolab/next-candidate')
        self.j={'total_count':8,'jobs':[{**self.j['jobs'][0],'name':n,'id':i+1,'conclusion':'failure' if n=='release-rehearsal' else 'success'} for i,n in enumerate(CANDIDATE_JOBS)]}
        self.assertEqual(self.p('workflow_configuration')['action'],'new_full_run')
        self.assertEqual(self.p('verified_transient')['action'],'manual_review')
        with self.assertRaises(ValueError):self.p('controlled_demo_failure')
    def test_candidate_build_failure_no_retention(self):
        self.r.update(path=CANDIDATE,head_branch='autolab/next-candidate')
        self.j={'total_count':8,'jobs':[{**self.j['jobs'][0],'name':n,'id':i+1,'conclusion':'failure' if n=='candidate-build' else 'skipped'} for i,n in enumerate(CANDIDATE_JOBS)]}
        self.assertEqual(self.p('verified_transient')['action'],'new_full_run')
if __name__=='__main__':unittest.main(verbosity=2)
