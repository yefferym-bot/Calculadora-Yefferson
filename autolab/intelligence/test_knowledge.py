import copy,json,unittest
from pathlib import Path
from knowledge import validate,lookup,replay
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.db=json.loads((ROOT/'knowledge.json').read_text());self.h=json.loads((ROOT/'diagnosis-history.json').read_text())
        self.r=self.db['records'][1];self.c=self.h['cases'][1]
    def find(self,lines=None,conclusion='failure',context=None):
        return lookup(self.db,self.c['lines'] if lines is None else lines,conclusion,context or {'path':self.r['path'],'job':self.r['job']})
    def test_replay(self):self.assertEqual(replay(self.db,self.h)['cases'],6)
    def test_exact(self):self.assertEqual(self.find()['matches'][0]['id'],'artifact_name')
    def test_other_job(self):self.assertEqual(self.find(context={'path':self.r['path'],'job':'candidate-build'})['matches'],[])
    def test_other_path(self):self.assertEqual(self.find(context={'path':'other.yml','job':self.r['job']})['matches'],[])
    def test_other_artifact(self):self.assertEqual(self.find(['##[error]Unable to download artifact(s): Artifact not found for name: another'])['matches'],[])
    def test_unknown(self):self.assertEqual(self.find(['Process completed with exit code 1.'])['matches'],[])
    def test_success_conflict(self):self.assertEqual(self.find(conclusion='success')['matches'],[])
    def test_multiple(self):self.assertEqual(self.find(self.c['lines']+['ValueError: Upgrade changed data'])['matches'],[])
    def test_marker_echo(self):self.assertEqual(self.find(['print("'+self.r['marker']+'")','##[error]Unable to download artifact(s): Artifact not found for name: another'])['matches'],[])
    def test_permissions(self):
        r=self.find();self.assertTrue(r['requires_review'])
        for k in ('automatic_patch_allowed','automatic_retry_allowed','production_authorized','signing_allowed'):self.assertFalse(r[k])
    def test_controlled_scope(self):
        c=self.h['cases'][-1];r=self.db['records'][-1];ctx={'path':r['path'],'job':r['job']}
        self.assertEqual(lookup(self.db,c['lines'],'failure',ctx,False)['matches'],[])
        self.assertEqual(lookup(self.db,c['lines'],'failure',ctx,True)['matches'][0]['status'],'controlled_proof')
    def test_mitigation_distinct(self):
        c=self.h['cases'][0];r=self.db['records'][0]
        self.assertEqual(lookup(self.db,c['lines'],'failure',{'path':r['path'],'job':r['job']})['matches'][0]['status'],'mitigation_observed')
    def test_duplicate(self):
        self.db['records'].append(copy.deepcopy(self.r))
        with self.assertRaises(ValueError):validate(self.db)
    def test_unknown_field(self):
        self.r['command']='not permitted'
        with self.assertRaises(ValueError):validate(self.db)
    def test_bad_provenance(self):
        self.r['validation'][3]='bad'
        with self.assertRaises(ValueError):validate(self.db)
    def test_same_evidence(self):
        self.r['validation']=self.r['failure']
        with self.assertRaises(ValueError):validate(self.db)
    def test_missing_source(self):
        self.r['changed_file']=None
        with self.assertRaises(ValueError):validate(self.db)
    def test_bad_controlled(self):
        self.db['records'][-1]['validation'][1]=1
        with self.assertRaises(ValueError):validate(self.db)
    def test_ambiguous(self):
        x=copy.deepcopy(self.r);x['id']='other-case';self.db['records'].append(x)
        self.assertEqual(self.find()['status'],'ambiguous_review_required')
    def test_history_identity(self):
        self.c['job_id']=1
        with self.assertRaises(ValueError):replay(self.db,self.h)
if __name__=='__main__':unittest.main(verbosity=2)
