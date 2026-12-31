import copy,json,os,unittest
from bridge3 import *
class Tests(unittest.TestCase):
    def setUp(self):
        L=LOCK;os.environ['GITHUB_REPOSITORY']=L['repository']
        self.a={'candidate_run':L['run_id'],'candidate_commit':L['commit'],'artifacts':{}}
        self.r={'id':L['run_id'],'head_sha':L['commit'],'head_branch':L['branch'],'path':'.github/workflows/autolab-3-flow.yml','repository':{'id':L['repository_id'],'full_name':L['repository']},'head_repository':{'id':L['repository_id']},'event':'push','status':'completed','conclusion':'success','run_attempt':1}
        self.j={'total_count':11,'jobs':[{'id':i+1,'name':n,'run_id':L['run_id'],'head_sha':L['commit'],'head_branch':L['branch'],'run_attempt':1,'status':'completed','conclusion':'skipped' if n=='quick-browser' else 'success','started_at':'2026-12-31T03:00:00Z','completed_at':'2026-12-31T04:00:00Z'} for i,n in enumerate([*PRODUCERS.values(),'quick-browser'])]}
        self.z={'total_count':10,'artifacts':[{'id':i+100,'name':n,'expired':False,'size_in_bytes':10,'digest':'sha256:'+'a'*64,'created_at':'2026-12-31T03:10:00Z','workflow_run':{'id':L['run_id'],'head_sha':L['commit'],'head_branch':L['branch'],'repository_id':L['repository_id'],'head_repository_id':L['repository_id']}} for i,n in enumerate(PRODUCERS)]}
        self.a['artifacts']={k:next(x['id'] for x in self.z['artifacts'] if x['name']==n) for k,n in LABELS.items()}
    def check(self):return metadata(self.a,self.r,self.j,self.z)
    def test_valid(self):self.assertEqual(len(self.check()),10)
    def invalid(self):
        with self.assertRaises(ValueError):self.check()
    def test_running(self):self.r['status']='in_progress';self.invalid()
    def test_rerun(self):self.r['run_attempt']=2;self.invalid()
    def test_other_branch(self):self.r['head_branch']='main';self.invalid()
    def test_fork(self):self.r['head_repository']['id']=1;self.invalid()
    def test_failed_job(self):self.j['jobs'][0]['conclusion']='failure';self.invalid()
    def test_missing_job(self):self.j['jobs'].pop();self.invalid()
    def test_quick_ran(self):self.j['jobs'][-1]['conclusion']='success';self.invalid()
    def test_cross_run_job(self):self.j['jobs'][0]['run_id']=1;self.invalid()
    def test_expired(self):self.z['artifacts'][0]['expired']=True;self.invalid()
    def test_wrong_artifact(self):self.a['artifacts']['release']=1;self.invalid()
    def test_cross_run_artifact(self):self.z['artifacts'][0]['workflow_run']['id']=1;self.invalid()
    def test_artifact_time(self):self.z['artifacts'][0]['created_at']='2027-01-01T00:00:00Z';self.invalid()
    def test_artifact_digest(self):self.z['artifacts'][0]['digest']=None;self.invalid()
    def test_extra_artifact(self):self.z['artifacts'].append(copy.deepcopy(self.z['artifacts'][0]));self.invalid()
    def test_unknown_commit(self):self.a['candidate_commit']='0'*40;self.invalid()
    def test_matches_partial(self):self.assertTrue(matches({'candidate_run':LOCK['run_id'],'candidate_commit':'0'*40}))
if __name__=='__main__':unittest.main(verbosity=2)
