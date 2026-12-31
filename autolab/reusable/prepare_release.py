"""Extract a gated candidate only; never run Gradle with production secrets."""
import json,os,shutil,sys,zipfile
from pathlib import Path
from recipe import require,file_digest
def main(gate,build,src,out):
    gate,build,src,out=map(Path,(gate,build,src,out))
    g=json.loads(gate.read_text());b=json.loads((build/'build-report.json').read_text())
    def check(x):
        require(x['status']=='passed' and x['rehearsal_allowed'] is True and x['release_allowed'] is False and x['main_merge_allowed'] is False and x['commit']==b['commit']==os.environ['GITHUB_SHA'] and x['run_id']==b['run_id']==int(os.environ['GITHUB_RUN_ID']) and all(x[k]==b[k] for k in ('candidate_sha256','recipe_sha256','previous_recipe_sha256','version_code','version_name','test_only')) and x['lab_apk_sha256']==b['apk_sha256'] and x['environments']==4 and x['interactions']==52 and x['storage_tests']==24 and x['upgrade_verified'] is True and len(x['negative_tests'])==6,'Release authorization rejected')
    check(g)
    for change in ({'release_allowed':True},{'run_id':0},{'candidate_sha256':'0'*64},{'upgrade_verified':False}):
        try:check({**g,**change})
        except ValueError:pass
        else:raise ValueError('Invalid gate accepted')
    candidate=build/'candidate-NO-INSTALAR.zip'
    require(file_digest(candidate)==g['candidate_sha256'] and not any(src.iterdir()),'Source identity')
    with zipfile.ZipFile(candidate) as z:require(z.testzip() is None,'CRC');z.extractall(src)
    shutil.copyfile(gate,out/'decision.json')
if __name__=='__main__':main(*sys.argv[1:])
