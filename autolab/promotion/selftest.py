"""Exercise guards with explicit simulated metadata; no signing or release."""
import copy,json,os,sys,unittest
from pathlib import Path
from approval import *
class Tests(unittest.TestCase):
    def setUp(self):
        self.p=read(ROOT/'current.json')
        self.c={**self.p,'version_code':self.p['version_code']+1,'version_name':'4.17.0'}
        self.a={'schema_version':1,'candidate_run':1,'candidate_commit':'a'*40,'artifacts':{'build':1,'gate':2,'release':3},'candidate_sha256':'a'*64,'apk_sha256':'b'*64,'recipe_sha256':'c'*64,'previous_recipe_sha256':'d'*64,'version_code':self.c['version_code'],'version_name':self.c['version_name']}
    def test_valid_shape(self):validate_approval(self.a,self.c,self.p)
    def test_experimental(self):
        with self.assertRaises(ValueError):validate_approval(self.a,{**self.c,'test_only':True},self.p)
    def test_repeat(self):
        with self.assertRaises(ValueError):validate_approval(self.a,self.p,self.p)
    def test_native_change(self):
        with self.assertRaises(ValueError):validate_approval(self.a,{**self.c,'changes':[{'path':'app/src/main/java/Test.java'}]},self.p)
    def test_bad_hash(self):
        with self.assertRaises(ValueError):validate_approval({**self.a,'apk_sha256':'bad'},self.c,self.p)
    def test_wrong_version(self):
        with self.assertRaises(ValueError):validate_approval({**self.a,'version_code':161},self.c,self.p)
    def test_duplicate_artifacts(self):
        with self.assertRaises(ValueError):validate_approval({**self.a,'artifacts':{'build':1,'gate':1,'release':3}},self.c,self.p)
    def test_trusted_tree(self):
        p,c=json.dumps(self.p).encode(),json.dumps(self.c).encode()
        lock=read(ROOT/'trusted-tree.json');files=[*lock['files'],{'path':PREVIOUS_PATH,'mode':'100644','type':'blob','sha':blob(p)},{'path':RECIPE_PATH,'mode':'100644','type':'blob','sha':blob(c)}]
        verify_tree({'truncated':False,'tree':files},lock,c,p)
        with self.assertRaises(ValueError):verify_tree({'truncated':False,'tree':[*files,{'path':'autolab/reusable/evil.py','mode':'100644','type':'blob','sha':'0'*40}]},lock,c,p)
        with self.assertRaises(ValueError):verify_tree({'truncated':False,'tree':files},lock,c+b' ',p)
    def test_bad_job_or_artifact(self):
        r={'id':1,'head_sha':'a'*40,'head_branch':'autolab/next-candidate','path':'.github/workflows/autolab-reusable-candidate.yml','repository':{'full_name':os.environ['GITHUB_REPOSITORY']},'event':'push','status':'completed','conclusion':'success','run_attempt':1}
        jobs={'total_count':len(JOBS),'jobs':[{'name':n,'status':'completed','conclusion':'success'} for n in JOBS]}
        arts={'artifacts':[{'id':self.a['artifacts'][k],'name':n,'expired':False} for k,n in NAMES.items()]}
        validate_runs(self.a,r,jobs,arts)
        with self.assertRaises(ValueError):validate_runs(self.a,{**r,'conclusion':'failure'},jobs,arts)
        with self.assertRaises(ValueError):validate_runs(self.a,r,{'total_count':0,'jobs':[]},arts)
        arts['artifacts'][0]['expired']=True
        with self.assertRaises(ValueError):validate_runs(self.a,r,jobs,arts)
if __name__=='__main__':unittest.main(verbosity=2)
