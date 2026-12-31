"""Narrow reviewed bridge for the exact 164 AutoLab 3.0 integral run.
No candidate code executes here; no secrets, signing or automatic promotion.
"""
import hashlib,json,os,re,stat,subprocess,tempfile,zipfile
from pathlib import Path,PurePosixPath
from datetime import datetime
from bridge3_reports import android,browser,build
ROOT=Path(__file__).resolve().parent
LOCK=json.loads((ROOT/'trusted-3-164.json').read_text())
PRODUCERS={
 'AutoLab-3-flow-plan':'plan',
 'AutoLab-candidate-build-NO-INSTALAR':'candidate-build',
 'AutoLab-Playwright':'browser-interactions',
 'AutoLab-upgrade-and-storage-evidence':'upgrade-and-storage',
 'AutoLab-Android-API-29':'android-smoke (29, 2048M)',
 'AutoLab-Android-API-33':'android-smoke (33, 3072M)',
 'AutoLab-Android-API-35':'android-smoke (35, 4096M)',
 'AutoLab-reusable-gate':'release-gate',
 'AutoLab-reusable-ARM-NO-INSTALAR':'release-rehearsal',
 'AutoLab-3-flow-summary':'summary'}
CORE={'candidate-build','browser-interactions','android-smoke','upgrade-and-storage','release-gate','release-rehearsal'}
LABELS={'build':'AutoLab-candidate-build-NO-INSTALAR','gate':'AutoLab-reusable-gate','release':'AutoLab-reusable-ARM-NO-INSTALAR'}
def req(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def matches(a):return a.get('candidate_run')==LOCK['run_id'] or a.get('candidate_commit')==LOCK['commit']
def dt(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def scope(a,cur,old,tree):
    for key in ('version_code','version_name','candidate_sha256','recipe_sha256','previous_recipe_sha256'):
        req(a[key]==LOCK[key],'Unreviewed 3.0 approval '+key)
    req(a['candidate_run']==LOCK['run_id'] and a['candidate_commit']==LOCK['commit'],'Unreviewed 3.0 run')
    req(sha(cur)==LOCK['recipe_sha256'] and sha(old)==LOCK['previous_recipe_sha256'] and json.loads(cur)['test_only'] is False,'Unreviewed 3.0 recipe')
    req(tree['sha']==LOCK['tree_sha'] and tree['truncated'] is False,'Unreviewed 3.0 tree')
    leaves=[{k:x[k] for k in ('path','mode','type','sha')} for x in tree['tree'] if x['type']!='tree']
    req(len(leaves)==len({x['path'] for x in leaves}) and sorted(leaves,key=lambda x:x['path'])==sorted(LOCK['files'],key=lambda x:x['path']),'Unreviewed 3.0 tree contents')
def metadata(a,run,jobs,artifacts):
    L=LOCK;rid=L['run_id'];commit=L['commit'];repo=L['repository_id'];branch=L['branch']
    req(a['candidate_run']==rid and a['candidate_commit']==commit,'Wrong 3.0 approval identity')
    req(run['id']==rid and run['head_sha']==commit and run['head_branch']==branch and run['path']=='.github/workflows/autolab-3-flow.yml' and run['repository']['full_name']==L['repository']==os.environ['GITHUB_REPOSITORY'] and run['repository']['id']==run['head_repository']['id']==repo and run['event']=='push' and run['status']=='completed' and run['conclusion']=='success' and run['run_attempt']==1,'Wrong or incomplete 3.0 run')
    byjob={j['name']:j for j in jobs['jobs']}
    req(jobs['total_count']==len(jobs['jobs'])==len(byjob)==11 and set(byjob)==set(PRODUCERS.values())|{'quick-browser'},'Missing/extra 3.0 jobs')
    req(len({j['id'] for j in byjob.values()})==11,'Duplicate jobs')
    for n,j in byjob.items():
        req(j['run_id']==rid and j['head_sha']==commit and j['head_branch']==branch and j['run_attempt']==1 and j['status']=='completed' and j['conclusion']==('skipped' if n=='quick-browser' else 'success'),'Invalid 3.0 job '+n)
    byname={x['name']:x for x in artifacts['artifacts']}
    req(artifacts['total_count']==len(artifacts['artifacts'])==len(byname)==10 and set(byname)==set(PRODUCERS),'Missing/extra 3.0 artifacts')
    req(len({x['id'] for x in byname.values()})==10,'Duplicate artifacts')
    for n,x in byname.items():
        w=x['workflow_run'];j=byjob[PRODUCERS[n]]
        req(w['id']==rid and w['head_sha']==commit and w['head_branch']==branch and w['repository_id']==w['head_repository_id']==repo and x['expired'] is False,'Invalid 3.0 artifact '+n)
        req(dt(j['started_at'])<=dt(x['created_at'])<=dt(j['completed_at']) and 0<x['size_in_bytes']<=100*1024*1024 and re.fullmatch(r'sha256:[0-9a-f]{64}',x['digest'] or ''),'Invalid artifact window/size/digest '+n)
    req(set(a['artifacts'])==set(LABELS) and all(a['artifacts'][k]==byname[n]['id'] for k,n in LABELS.items()),'Wrong approved 3.0 artifact IDs')
    return byname
def archive(path,meta):
    req(path.stat().st_size==meta['size_in_bytes'] and 'sha256:'+sha(path.read_bytes())==meta['digest'],'Downloaded 3.0 artifact mismatch')
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        req(len(names)==len(set(names)) and sum(x.file_size for x in z.infolist())<=512*1024*1024,'Unsafe artifact size/duplicates')
        for x in z.infolist():
            n=x.filename
            req(n and not PurePosixPath(n).is_absolute() and '\\' not in n and ':' not in n and '\0' not in n and all(y not in ('','.','..') for y in n.rstrip('/').split('/')) and not stat.S_ISLNK(x.external_attr>>16),'Unsafe artifact entry')
        req(z.testzip() is None,'Artifact CRC')
def plan_summary(plan,summary,cur,old):
    L=LOCK;d=plan['classification']
    req(plan['status']=='planned' and plan['run_id']==L['run_id'] and plan['commit']==L['commit'] and plan['mode']=='integral' and plan['fixture'] is None and plan['fixture_route_override'] is False and set(plan['selected_jobs'])==CORE and plan['production_authorized'] is False and plan['signing_allowed'] is False and plan['preflight']['status']=='passed','Wrong integral plan')
    req(d['test_only'] is False and d['previous_version']==161 and d['candidate_version']==164 and d['full_validation_required'] is True and d['production_authorized'] is False and d['signing_allowed'] is False and d['candidate_sha256']==L['candidate_sha256'] and d['candidate_recipe_sha256']==sha(cur) and d['previous_recipe_sha256']==sha(old),'Wrong plan identity')
    req(summary['status']=='feedback_passed' and summary['mode']=='integral' and summary['run_id']==L['run_id'] and summary['commit']==L['commit'] and summary['route']['unexpected']==[] and summary['diagnoses']==[] and summary['partial_evidence'] is None and summary['fixture_only'] is False and summary['retry_automatically'] is False and summary['full_validation_required_before_release'] is True and summary['production_authorized'] is False and summary['signing_allowed'] is False,'Wrong integral summary')
    rows={j['name']:j for j in summary['jobs']}
    expected=set(PRODUCERS.values())-{'summary'}|{'quick-browser'}
    req(len(rows)==len(summary['jobs']) and set(rows)==expected and all(j['conclusion']==('skipped' if n=='quick-browser' else 'success') for n,j in rows.items()),'Summary coverage')
def verify(evidence,a,cur,old):
    evidence=Path(evidence)
    scope(a,cur,old,read(evidence/'tree.json'))
    refs=metadata(a,read(evidence/'run.json'),read(evidence/'jobs.json'),read(evidence/'artifacts.json'))
    with tempfile.TemporaryDirectory() as t:
        paths={}
        for name,x in refs.items():
            p=Path(t)/(str(x['id'])+'.zip')
            with p.open('wb') as f:subprocess.run(['gh','api',f"/repos/{LOCK['repository']}/actions/artifacts/{x['id']}/zip"],stdout=f,check=True)
            archive(p,x);paths[name]=p
        with zipfile.ZipFile(paths['AutoLab-3-flow-plan']) as z:
            req(z.read('candidate.json')==cur,'Generated recipe differs from approval')
            plan=json.loads(z.read('plan.json'))
        with zipfile.ZipFile(paths['AutoLab-3-flow-summary']) as z:summary=json.loads(z.read('summary.json'))
        plan_summary(plan,summary,cur,old)
        with zipfile.ZipFile(paths[LABELS['build']]) as z:b,gen=build(z,plan)
        req(gen==156,'Generated asset count differs')
        with zipfile.ZipFile(paths['AutoLab-Playwright']) as z:
            req(json.loads(z.read('source-identity.json'))==b,'Browser source identity')
            browser(json.loads(z.read('report.json')))
        for api in (29,33,35):
            with zipfile.ZipFile(paths[f'AutoLab-Android-API-{api}']) as z:android(z,b,api)
        # The original production verifier consumes these three extracted archives.
        # Bind every extracted byte to the verified archive, rather than trust the download alone.
        for k,n in LABELS.items():
            with zipfile.ZipFile(paths[n]) as z:
                files={x.filename for x in z.infolist() if not x.is_dir()}
                root=evidence/k
                req({p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}==files,'Extracted evidence file list mismatch '+k)
                for name in files:req((root/name).read_bytes()==z.read(name),'Extracted evidence differs '+name)
    print('AutoLab 3.0: all ten archives and integral route verified; no production authorization by bridge alone')
