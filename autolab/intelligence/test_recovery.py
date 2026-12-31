"""Regression fixtures use text and metadata, not APKs."""
import json
import tempfile
import unittest
from pathlib import Path
from recovery import assess, catalog, retry_report, validate_jobs, ROOT
from dependency_retry import dependency_429, retry_delay, execute

HISTORY=(ROOT/"dependency-429.txt").read_text()
PRE="Verify real source and coordinator (no APK)"
class Tests(unittest.TestCase):
    def test_catalog(self):self.assertEqual(sum(len(x) for x in (catalog()[0]["records"],catalog()[1])),10)
    def test_unknown(self):
        self.assertEqual(assess("candidate-build",["exit 1"],"failure")["category"],"unknown_failure")
    def test_integrity(self):
        r=assess("release-gate",["ValueError: Artifact file inventory or SHA256 mismatch","##[error]HTTP 503"],"failure")
        self.assertEqual(r["decision"],"block_integrity");self.assertFalse(r["automatic_retry_allowed"])
    def test_signature(self):
        self.assertEqual(assess("release-rehearsal",["ValueError: Invalid final signer"],"failure")["decision"],"block_integrity")
    def test_data(self):
        self.assertEqual(assess("upgrade-and-storage",["ValueError: Upgrade changed data"],"failure")["decision"],"block_integrity")
    def test_missing_seal(self):
        r=assess(PRE,["ValueError: Missing seal: AutoLab-4-preflight"],"failure")
        self.assertEqual(r["related_cases"][0]["id"],"missing_seal");self.assertFalse(r["automatic_patch_allowed"])
    def test_wrong_job(self):
        self.assertFalse(assess("candidate-build",["ValueError: Missing seal: AutoLab-4-preflight"],"failure")["related_cases"])
    def test_no_raw_secret(self):
        r=assess("candidate-build",["secret=DO_NOT_EMIT"],"failure")
        self.assertNotIn("DO_NOT_EMIT",json.dumps(r))
    def test_exact_429(self):self.assertTrue(dependency_429(HISTORY))
    def test_lone_429(self):self.assertFalse(dependency_429("HTTP 429"))
    def test_other_task(self):self.assertFalse(dependency_429(HISTORY.replace("testDebugUnitTest","assembleDebug")))
    def test_other_host(self):self.assertFalse(dependency_429(HISTORY.replace("repo.maven.apache.org","example.org")))
    def test_conflict_data(self):self.assertFalse(dependency_429(HISTORY+"\nValueError: Upgrade changed data"))
    def test_failed_tests(self):self.assertFalse(dependency_429(HISTORY+"\n24 tests completed, 1 failed"))
    def test_conflict_signature(self):self.assertFalse(dependency_429(HISTORY+"\nValueError: Invalid final signer"))
    def test_conflict_artifact(self):self.assertFalse(dependency_429(HISTORY+"\nValueError: Artifact identity mismatch"))
    def test_delay_limit(self):self.assertIsNone(retry_delay(HISTORY+"\nRetry-After: 600"))
    def scenario(self,outputs,wanted,delays):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);work=root/"work";work.mkdir();out=root/"out";seen=[];wait=[]
            def runner(w,p):
                code,log=outputs[len(seen)];seen.append(code);p.write_text(log);return code
            self.assertEqual(execute(work,out,runner,wait.append),wanted)
            self.assertEqual(wait,delays);self.assertEqual(len(seen),len(outputs))
            return json.loads((out/"dependency-retry.json").read_text())
    def test_recovery(self):
        r=self.scenario([(1,HISTORY),(0,"BUILD SUCCESSFUL")],0,[120])
        self.assertTrue(retry_report(r)["recovered"])
    def test_exhaustion(self):
        r=self.scenario([(1,HISTORY),(1,HISTORY)],1,[120])
        with self.assertRaises(ValueError):retry_report(r)
    def test_no_retry_success(self):
        self.assertFalse(retry_report(self.scenario([(0,"BUILD SUCCESSFUL")],0,[]))["recovered"])
    def test_no_retry_unknown(self):self.scenario([(1,"generic failure")],1,[])
    def test_no_retry_data(self):self.scenario([(1,HISTORY+"\nValueError: Upgrade changed data")],1,[])
    def test_forged_retry(self):
        with self.assertRaises(ValueError):retry_report({"attempts":2,"first_exit_code":1,"retry_reason":"unknown","delay_seconds":120,"final_exit_code":0,"production_authorized":False})
    def test_existing_results(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"app/build/test-results/testDebugUnitTest";p.mkdir(parents=True);(p/"TEST.xml").write_text("x")
            with self.assertRaises(ValueError):execute(t,Path(t)/"out",lambda *a:self.fail("must not run"))
    def job(self):
        return {"id":2,"name":PRE,"run_id":1,"head_sha":"a"*40,"run_attempt":1}
    def test_job_scope(self):
        self.assertEqual(validate_jobs({"total_count":1,"jobs":[self.job()]},1,"a"*40)[0]["id"],2)
    def test_wrong_job_run(self):
        with self.assertRaises(ValueError):validate_jobs({"total_count":1,"jobs":[self.job()]},2,"a"*40)
    def test_wrong_job_attempt(self):
        j=self.job();j["run_attempt"]=2
        with self.assertRaises(ValueError):validate_jobs({"total_count":1,"jobs":[j]},1,"a"*40)
    def test_duplicate_jobs(self):
        with self.assertRaises(ValueError):validate_jobs({"total_count":2,"jobs":[self.job(),self.job()]},1,"a"*40)

if __name__=="__main__":unittest.main(verbosity=2)
