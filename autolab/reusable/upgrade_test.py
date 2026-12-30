"""Run a real package update on a disposable x86_64 emulator with synthetic data."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
PKG='com.yefferson.calculadora'
TEST=PKG+'.test/com.yefferson.calculadora.autolab.UpgradeProbe'
def adb(*args,ok=True,timeout=120):
    p=subprocess.run(['adb',*args],text=True,capture_output=True,timeout=timeout)
    if ok and p.returncode!=0:raise RuntimeError(p.stdout+p.stderr)
    return p
def run(root,out,build):
    root,out,build=map(Path,(root,out,build));out.mkdir(parents=True,exist_ok=True)
    identity=json.loads((build/'build-report.json').read_text());assert identity['commit']==os.environ['GITHUB_SHA'] and identity['run_id']==int(os.environ['GITHUB_RUN_ID'])
    old,new=identity['previous_version_code'],identity['version_code']
    assert adb('shell','getprop','ro.kernel.qemu').stdout.strip()=='1'
    assert adb('shell','getprop','ro.build.version.sdk').stdout.strip()=='33'
    assert adb('shell','getprop','ro.product.cpu.abi').stdout.strip()=='x86_64'
    assert not adb('shell','pm','path',PKG,ok=False).stdout.strip()
    def install(file,replace=False,expected_failure=False):
        args=['install']+(['-r'] if replace else [])+[str(root/file)]
        r=adb(*args,ok=not expected_failure)
        log=r.stdout+r.stderr
        (out/(file+'.log')).write_text(log)
        if expected_failure:
            assert r.returncode!=0 and 'INSTALL_FAILED_UPDATE_INCOMPATIBLE' in log
        else: assert r.returncode==0 and 'Success' in log
    def probe(mode,label):
        r=adb('shell','am','instrument','-w','-r','-e','mode',mode,'-e','expectedVersion',str(old if mode=='seed' else new),TEST,timeout=180)
        log=r.stdout+r.stderr;(out/(label+'.txt')).write_text(log)
        match=re.search(r'STAGE11_PASS '+mode+r' version=(\d+) lots=1 water=1 fish=997 mortality=3 oxygen=6.5 snapshot=([0-9a-f]{64})',log)
        assert match and 'STAGE11_FAIL' not in log and 'INSTRUMENTATION_CODE: -1' in log,log
        return {'version_code':int(match[1]),'snapshot_sha256':match[2]}
    install('old.apk');install('old-test.apk')
    seed=probe('seed','before')
    assert seed['version_code']==old
    install('new.apk',replace=True)
    install('new-test.apk',replace=True)
    after=probe('verify','after')
    assert after['version_code']==new and seed['snapshot_sha256']==after['snapshot_sha256']
    install('wrong-signer.apk',replace=True,expected_failure=True)
    again=probe('verify','after-rejected-update')
    assert again==after
    r={'status':'passed','api':33,'abi':'x86_64','synthetic_data_only':True,'fixture_versions':[old,new],'candidate_sha256':identity['candidate_sha256'],'previous_source_sha256':identity['previous_source_sha256'],'commit':identity['commit'],'run_id':identity['run_id'],'same_source_schema':True,'separate_previous_and_candidate_sources':True,'actual_historical_release_update':False,'uninstall_between_versions':False,'same_signer_upgrade_passed':True,'wrong_signer_rejected':True,'database_snapshot_unchanged':True,'before':seed,'after':after,'after_rejected_update':again,'records':{'lots':1,'water':1,'fish':997,'mortality':3,'oxygen':6.5},'physical_ARM_tested':False,'production_signature_used':False}
    (out/'upgrade-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':run(*sys.argv[1:])
