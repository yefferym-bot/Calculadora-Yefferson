import copy,unittest
from cache_bench import counts,compare
def fixture(mode):
    phase={'phase':'clean','seconds':70,'tasks':{'total':1,'executed':1,'up_to_date':0,'from_cache':0},'payload':{'classes.dex':'a'},'generated_assets':{'assets/a':'b'},'signature_verified':True}
    return {'mode':mode,'run_id':1,'commit':'x','source_sha256':'s','recipe_sha256':'r','status':'passed','test_only':True,'production_authorized':False,'permanent_key_used':False,'task_output_cache':False,'configuration_cache':False,'results':[phase,{**copy.deepcopy(phase),'phase':'incremental','seconds':5}]}
class Tests(unittest.TestCase):
    def test_counts(self):self.assertEqual(counts('BUILD SUCCESSFUL\n41 actionable tasks: 20 executed, 21 up-to-date')['up_to_date'],21)
    def test_failed_build(self):
        with self.assertRaises(ValueError):counts('BUILD FAILED')
    def test_wrong_count(self):
        with self.assertRaises(ValueError):counts('BUILD SUCCESSFUL\n41 actionable tasks: 20 executed')
    def test_pair(self):self.assertTrue(compare(fixture('cold'),fixture('readonly'))['payload_equal_across_runners'])
    def test_commit(self):
        b=fixture('readonly');b['commit']='y'
        with self.assertRaises(ValueError):compare(fixture('cold'),b)
    def test_scope(self):
        b=fixture('readonly');b['production_authorized']=True
        with self.assertRaises(ValueError):compare(fixture('cold'),b)
    def test_incremental_changed(self):
        b=fixture('readonly');b['results'][1]['payload']['classes.dex']='c'
        with self.assertRaises(ValueError):compare(fixture('cold'),b)
    def test_cross_runner_changed(self):
        b=fixture('readonly')
        for r in b['results']:r['payload']['classes.dex']='c'
        self.assertEqual(compare(fixture('cold'),b)['recommendation'],'review_payload_differences')
    def test_assets_changed(self):
        b=fixture('readonly');b['results'][0]['generated_assets']['assets/a']='x'
        with self.assertRaises(ValueError):compare(fixture('cold'),b)
    def test_cache_unexpected(self):
        b=fixture('readonly');b['task_output_cache']=True
        with self.assertRaises(ValueError):compare(fixture('cold'),b)
if __name__=='__main__':unittest.main(verbosity=2)
