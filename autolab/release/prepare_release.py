"""Fail closed before release compilation; no production credentials."""
import hashlib,json,os,shutil,sys,zipfile
from pathlib import Path
BASE='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
def authorize(g,b,commit,run):
    if not (g['status']=='passed' and g['rehearsal_allowed'] is True and g['release_allowed'] is False and g['main_merge_allowed'] is False and g['signing']=='disposable_only' and g['commit']==b['commit']==commit and g['run_id']==run and g['candidate_sha256']==b['candidate_sha256']==BASE and g['lab_apk_sha256']==b['apk_sha256'] and g['environments']==4 and g['interactions']==52 and len(g['negative_tests'])==6): raise ValueError('Release rehearsal authorization rejected')
def main(gate,build,src,out):
    gate,build,src,out=map(Path,(gate,build,src,out))
    g=json.loads(gate.read_text());b=json.loads((build/'build-report.json').read_text())
    commit=os.environ['GITHUB_SHA'];run=int(os.environ['GITHUB_RUN_ID'])
    authorize(g,b,commit,run)
    for change in ({'release_allowed':True},{'run_id':run+1},{'rehearsal_allowed':False},{'candidate_sha256':'0'*64}):
        try: authorize({**g,**change},b,commit,run)
        except ValueError: pass
        else: raise ValueError('Unauthorized case accepted')
    candidate=build/'candidate-NO-INSTALAR.zip'
    assert hashlib.sha256(candidate.read_bytes()).hexdigest()==BASE
    assert not any(src.iterdir())
    with zipfile.ZipFile(candidate) as z:
        assert z.testzip() is None and len(z.infolist())==418
        z.extractall(src)
    assert "ndk { abiFilters 'armeabi-v7a', 'arm64-v8a' }" in (src/'app/build.gradle').read_text()
    shutil.copyfile(gate,out/'decision.json')
    print('Clean source, same-run gate and 4 authorization negatives verified. Disposable signature only.')
if __name__=='__main__':main(*sys.argv[1:])
