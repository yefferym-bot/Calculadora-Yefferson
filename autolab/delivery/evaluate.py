"""Gate the current CI run; only the approved synthetic fixture is authorized."""
import json, os, shutil, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'quality'))
sys.path.insert(0,str(HERE.parent/'diagnosis'))
import gate, analyze

def main(root,out):
    root,out=map(Path,(root,out))
    commit=os.environ['GITHUB_SHA'];run=int(os.environ['GITHUB_RUN_ID'])
    gate.require(os.environ['GITHUB_REF']=='refs/heads/autolab/delivery-check','Unauthorized branch')
    gate.require(os.environ['GITHUB_RUN_ATTEMPT']=='1','Start a fresh run instead of mixing retries')
    b=gate.read(root/'build/build-report.json')
    p=gate.read(HERE.parent/'quality/policy.json')
    gate.require(b['commit']==commit,'Stale build')
    gate.require(b['candidate_sha256']==p['candidate_sha256'],'Only the authorized synthetic source is supported')
    p.update(lab_commit=commit,lab_run=run,apk_sha256=b['apk_sha256'])
    analyze.COMMIT=commit;analyze.APK=b['apk_sha256'];analyze.SOURCE=b['candidate_sha256']
    d=analyze.diagnose(root);d['stage6_run']=run
    (root/'diagnosis/diagnosis.json').write_text(json.dumps(d,indent=2)+'\n')
    e=gate.evidence(root)
    result=gate.decide(e,p,'laboratory')
    gate.verify_files(root,Path('Calculadora-Yefferson-Proyecto.zip'),p,e)
    tests=gate.negative_tests(e,p)
    gate.require(len(tests)==11,'Negative suite incomplete')
    result.update(status='passed',gate_commit=commit,lab_run=run,negative_tests=tests,
                  scope='same-run authorized synthetic laboratory candidate',trace_checks=6,
                  signature_evidence='apksigner report from same-run build; not production signing')
    (out/'gate.json').write_text(json.dumps(result,indent=2)+'\n')
    for name in ('diagnosis','recovery'):
        shutil.copyfile(root/'diagnosis'/f'{name}.json',out/f'{name}.json')
    for api,x in e['android'].items():
        (out/f'android-{api}.json').write_text(json.dumps(x,indent=2)+'\n')
    (out/'browser.json').write_text(json.dumps(e['browser'],indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__': main(*sys.argv[1:])
