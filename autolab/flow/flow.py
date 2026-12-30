"""Coordinated feedback only; original production authorization remains separate."""
import hashlib,json,os,re,subprocess,sys,tempfile,zipfile
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'optimization'))
from classifier import classify,plan,ALL,materialize,file_digest
from diagnosis import diagnose
from knowledge import lookup,replay
from recovery import recommendation
from fixtures import branch,prepare,fixture_mode,NORMAL,FIXTURES
from evidence import browser,verify
from failure_evidence import storage_excerpt
REPO='yefferym-bot/Calculadora-Yefferson'
REF='refs/heads/autolab/performance-3'
FLOW='.github/workflows/autolab-3-flow.yml'
MODES={'quick':{'quick-browser'},'selective':{'candidate-build','browser-interactions','android-smoke'},'integral':{'candidate-build','browser-interactions','android-smoke','upgrade-and-storage','release-gate','release-rehearsal'}}
CORE=set.union(*MODES.values())
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read(p):return json.loads(Path(p).read_text())
def write(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def scope():
    branch()
def choose(d,request):
    require(set(request)=={'schema_version','requested_mode'} and request['schema_version']==1 and request['requested_mode'] in ('auto','integral'),'Only auto or escalation to integral')
    require(d['production_authorized'] is False and d['signing_allowed'] is False and d['mandatory_before_release']==ALL and d['full_validation_required'] is True,'Invalid classification')
    mode=d['mode_recommended'] if request['requested_mode']=='auto' else 'integral'
    require(mode in MODES,'Unknown mode')
    require(not d['test_only'] or mode=='integral','Experimental rehearsal must be integral')
    return mode
def blob(p):
    data=Path(p).read_bytes()
    return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
def check_workflow(root):
    from preflight import validate,UniqueLoader,as_needs
    import yaml
    root=Path(root)
    raw=(root/'autolab/flow/reference-workflow.yml').read_text()
    p=validate(raw,root)
    original=yaml.load(raw,Loader=UniqueLoader)
    text=(root/FLOW).read_text()
    w=yaml.load(text,Loader=UniqueLoader)
    require(w['permissions']=={'contents':'read','actions':'read'} and w['on']['push']['branches']==[NORMAL,*FIXTURES] and not re.search(r'\bsecrets\s*[.\[]',text),'Unsafe workflow scope')
    require(set(w['jobs'])==CORE|{'plan','summary'},'Wrong coordinated jobs')
    expected_needs={'candidate-build':{'plan'},'android-smoke':{'plan','candidate-build'},'browser-interactions':{'plan','candidate-build'},'upgrade-and-storage':{'plan','candidate-build'},'release-gate':{'plan','candidate-build','android-smoke','browser-interactions','upgrade-and-storage'},'release-rehearsal':{'plan','release-gate'}}
    for name,j in original['jobs'].items():
        actual=w['jobs'][name]
        require(as_needs(actual.get('needs'))==expected_needs[name],'Wrong dependency '+name)
        require(actual.get('if')==("needs.plan.outputs.mode != 'quick'" if name in MODES['selective'] else "needs.plan.outputs.mode == 'integral'"),'Wrong mode condition '+name)
        body={k:v for k,v in actual.items() if k not in ('if','needs')}
        if name=='candidate-build':
            steps=list(body['steps']);require(steps.pop(1)=={'name':'Prepare isolated mode fixture','run':'python3 autolab/flow/fixtures.py .'},'Unexpected fixture step');body['steps']=steps
        if name=='upgrade-and-storage':
            steps=list(body['steps']);found=[i for i,x in enumerate(steps) if x.get('name')=='Run unchanged storage tests and build two test versions']
            require(len(found)==1,'Missing storage step')
            index=found[0];step=dict(steps[index])
            wrapped='python3 "$GITHUB_WORKSPACE/autolab/flow/dependency_retry.py" "$D"'
            original_cmd='gradle :app:testDebugUnitTest --tests com.yefferson.calculadora.data.StorageTest --no-daemon --stacktrace 2>&1 | tee "$D/storage-tests.log"'
            require(step['run'].count(wrapped)==1,'Wrong dependency retry wrapper')
            step['run']=step['run'].replace(wrapped,original_cmd);steps[index]=step;body['steps']=steps
        # Only these exact experimental deltas are permitted. Normalize to the
        # immutable original job body before comparing everything else.
        gen='python3 autolab/performance/perf_candidate.py Calculadora-Yefferson-Proyecto.zip autolab/reusable/candidate.json autolab/reusable/candidate.json'
        def edit_step(label,change):
            steps=list(body['steps']);found=[i for i,s in enumerate(steps) if s.get('name')==label]
            require(len(found)==1,'Missing experimental step '+label)
            i=found[0];steps[i]=change(dict(steps[i]));body['steps']=steps
        def remove_generation(step):
            needle=gen+'\n'
            require(step['run'].count(needle)==1,'Missing exact recipe generation')
            step['run']=step['run'].replace(needle,'',1);return step
        if name=='candidate-build':edit_step('Verify manifest and reconstruct candidate',remove_generation)
        if name=='release-gate':edit_step('Validate candidate and same-run laboratory and upgrade',remove_generation)
        if name=='android-smoke':
            def android_delta(step):
                opts=dict(step['with'])
                require(opts['cores']=='${{ matrix.api == 33 && 3 || 2 }}' and opts['script']=='python3 autolab/performance/android_timing.py ${{ matrix.api }}\n','Wrong experimental Android setup')
                opts['cores']=2;opts['script']='python3 lab-build/smoke.py --apk lab-build/TruchApp-AutoLab-debug-NO-INSTALAR.apk --out lab-results --api ${{ matrix.api }} --interactions && python3 lab-build/performance.py --out lab-results/performance --functional lab-results/report.json --api ${{ matrix.api }}\n';step['with']=opts;return step
            edit_step('Run Android and performance against the same APK',android_delta)
        if name=='browser-interactions':
            def browser_delta(step):
                require(step['run']=='python3 autolab/performance/browser_setup.py browser-results/browser-preparation.json\n','Wrong experimental Chromium setup')
                step['run']='python3 -m pip install --disable-pip-version-check playwright==1.57.0\npython3 -m playwright install --with-deps chromium\n'
                return step
            edit_step('Install Playwright and Chromium',browser_delta)
        require(body=={k:v for k,v in j.items() if k not in ('if','needs')},'Original job body changed '+name)
    require(as_needs(w['jobs']['quick-browser']['needs'])=={'plan'} and w['jobs']['quick-browser']['if']=="needs.plan.outputs.mode == 'quick'",'Quick routing')
    require(as_needs(w['jobs']['summary']['needs'])==CORE|{'plan'} and w['jobs']['summary']['if']=='always()','Missing final reporting')
    lock=read(root/'autolab/flow/harness-lock.json')
    require(lock['reference']=='aa1992cb3544579b78b74d7ea16f5d5cd05824c9' and set(lock['files'])=={p.relative_to(root).as_posix() for p in (root/'autolab/reusable').iterdir() if p.is_file() and p.name not in ('candidate.json','previous.json')}|{'autolab/flow/reference-workflow.yml'}|{'autolab/performance/'+name for name in ('perf_candidate.py','browser_setup.py','android_timing.py','test_performance.py')},'Incomplete harness lock')
    for path,h in lock['files'].items():require(blob(root/path)==h,'Harness blob mismatch '+path)
    return p
def make_plan(root,out):
    scope();root,out=map(Path,(root,out))
    p=check_workflow(root)
    f=prepare(root)
    d=classify(root/'Calculadora-Yefferson-Proyecto.zip',root/'autolab/reusable/previous.json',root/'autolab/reusable/candidate.json',root/'autolab/promotion/current.json')
    request=read(root/'autolab/flow/request.json')
    mode=fixture_mode(d,f,request) if f else choose(d,request)
    history=replay(read(ROOT.parent/'optimization/knowledge.json'),read(ROOT.parent/'optimization/diagnosis-history.json'))
    result={'status':'planned','run_id':int(os.environ['GITHUB_RUN_ID']),'commit':os.environ['GITHUB_SHA'],'mode':mode,'classification':d,'preflight':p,'selected_jobs':sorted(MODES[mode]),'fixture':f,'fixture_route_override':f is not None,'history_replay_cases':history['cases'],'cache_policy':'readonly_dependencies_no_persistent_outputs','recovery_policy':'review_completed_run_and_use_separately_validated_recovery_lab','production_authorized':False,'signing_allowed':False}
    write(out/'plan.json',result)
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('mode='+mode+'\n')
    print('Selected mode:',mode,'jobs:',result['selected_jobs'])
def quick_source(root,planpath,dest,out):
    scope();root,dest,out=map(Path,(root,dest,out));p=read(planpath)
    f=prepare(root);require(p.get('fixture')==f,'Wrong quick fixture')
    require(p['mode']=='quick' and p['run_id']==int(os.environ['GITHUB_RUN_ID']) and p['commit']==os.environ['GITHUB_SHA'],'Wrong quick plan')
    with tempfile.TemporaryDirectory() as t:
        target=Path(t)/'source.zip';r=materialize(root/'Calculadora-Yefferson-Proyecto.zip',root/'autolab/reusable/candidate.json',target)
        require(r['candidate_sha256']==p['classification']['candidate_sha256'] and r['recipe_sha256']==p['classification']['candidate_recipe_sha256'],'Source mismatch')
        with zipfile.ZipFile(target) as z:require(z.testzip() is None and not any(dest.iterdir()),'Source integrity');z.extractall(dest)
    write(out/'source-identity.json',{'source_sha256':r['candidate_sha256'],'recipe_sha256':r['recipe_sha256'],'run_id':p['run_id'],'commit':p['commit'],'apk_compiled':False,'production_authorized':False})
def quick_check(out):
    r=read(Path(out)/'report.json')
    browser(r)
def route_results(mode,needs):
    require(mode in MODES and set(needs)==CORE|{'plan'},'Unexpected result graph')
    required=MODES[mode]|{'plan'}
    return {'selected':sorted(required),'unexpected':sorted(k for k,v in needs.items() if (k in required and v['result']!='success') or (k not in required and v['result']!='skipped'))}
def api(path):return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+path],text=True))
def excerpt(job):
    # Never store or emit raw logs. Bounded tail, incomplete by design.
    p=subprocess.Popen(['gh','api',f'/repos/{REPO}/actions/jobs/{job}/logs'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    raw=p.stdout.read(2_000_001)
    if len(raw)>2_000_000:
        p.kill();p.communicate();return [],'oversized_review_required'
    if p.wait()!=0:return [],'log_unavailable'
    lines=raw.decode(errors='replace').splitlines()[-2000:]
    while sum(map(len,lines))>400000:lines=lines[len(lines)//2:]
    return lines,'bounded_excerpt'
def failure_advice(d):
    if d['severity']=='critical':return 'blocked_integrity_review'
    if d['category']=='dependency_rate_limited':return 'review_external_dependency_rate_limit'
    if d['category'] in ('workflow_validation_failure','risk_classification_failure','artifact_missing','build_or_test_failure'):return 'review_correction_new_run_if_changed'
    return 'manual_review_before_any_retry'
def review_original(run,jobs,artifacts,expected_commit,reviewed_category):
    # Same stage-3 planner; no authority to execute, no cross-run reuse.
    return recommendation(run,jobs,artifacts,expected_commit,reviewed_category)
def summary(planpath,out):
    scope();out=Path(out);needs=json.loads(os.environ['NEEDS_JSON']);rid=int(os.environ['GITHUB_RUN_ID']);commit=os.environ['GITHUB_SHA']
    p=read(planpath) if Path(planpath).is_file() else None
    if p is None or needs['plan']['result']!='success':
        route={'selected':['plan'],'unexpected':['plan']};mode='unplanned'
    else:
        require(p['run_id']==rid and p['commit']==commit and p['production_authorized'] is False and p['signing_allowed'] is False,'Plan identity mismatch')
        mode=p['mode'];route=route_results(mode,needs)
    meta=api('/actions/runs/'+str(rid))
    require(meta['id']==rid and meta['head_sha']==commit and meta['head_branch']==branch() and meta['path']==FLOW and meta['run_attempt']==1,'Run identity mismatch')
    data=api(f'/actions/runs/{rid}/attempts/1/jobs?per_page=100')
    require(data['total_count']==len(data['jobs']),'Incomplete job metadata')
    db=read(ROOT.parent/'optimization/knowledge.json');rows=[];diagnoses=[]
    for j in data['jobs']:
        require(j['head_sha']==commit and j['run_id']==rid and j['run_attempt']==1,'Job identity mismatch')
        if j['name']=='summary':continue
        elapsed=None
        if j.get('started_at') and j.get('completed_at'):
            elapsed=(datetime.fromisoformat(j['completed_at'].replace('Z','+00:00'))-datetime.fromisoformat(j['started_at'].replace('Z','+00:00'))).total_seconds()
            if elapsed<0:elapsed=None
        rows.append({'name':j['name'],'id':j['id'],'conclusion':j['conclusion'],'seconds':elapsed})
        if j['conclusion'] in ('failure','timed_out','cancelled'):
            lines,scope_note=excerpt(j['id'])
            d=diagnose(lines,j['conclusion'])
            fallback=None
            if j['name']=='upgrade-and-storage' and j['conclusion']=='failure' and d['category'] in ('unknown_failure','build_or_test_failure'):
                alt,fallback=storage_excerpt(j,rid,commit,branch(),api)
                if alt:
                    alternate=diagnose(alt,j['conclusion'])
                    if alternate['category']!='unknown_failure':
                        lines,d,scope_note=alt,alternate,fallback['scope']
            k=lookup(db,lines,j['conclusion'],{'path':FLOW,'job':j['name']})
            # Related historic cases from the exact reviewed original job body are advisory, never a cause assertion.
            related=lookup(db,lines,j['conclusion'],{'path':'.github/workflows/autolab-reusable-candidate.yml','job':j['name']}) if j['name'] not in ('plan','quick-browser') else None
            diagnoses.append({'job':j['name'],'log_scope':scope_note,'fallback_evidence':fallback,'diagnosis':d,'exact_context_memory':k['matches'],'related_reference_cases':related['matches'] if related else [],'recovery_advice':failure_advice(d)})
    coverage=None
    if not route['unexpected'] and mode in ('quick','selective'):
        try:coverage=verify(p,branch(),data,api)
        except Exception as e:
            coverage={'status':'failed','error_type':type(e).__name__};route['unexpected'].append('partial_evidence')
    status='feedback_passed' if not route['unexpected'] else 'feedback_incomplete'
    r={'status':status,'mode':mode,'run_id':rid,'commit':commit,'route':route,'jobs':rows,'observed_job_seconds':sum(x['seconds'] or 0 for x in rows if x['conclusion']!='skipped'),'diagnoses':diagnoses,'partial_evidence':coverage,'fixture_only':bool(p and p.get('fixture')),'retry_automatically':False,'full_validation_required_before_release':True,'production_authorized':False,'signing_allowed':False,'note':'Feedback only; no production evidence reuse; no automatic rerun. Recovery lab remains separately validated for controlled API29.'}
    write(out/'summary.json',r);print(json.dumps(r,ensure_ascii=False,indent=2));require(status=='feedback_passed','Feedback incomplete')
if __name__=='__main__':
    fn={'plan':make_plan,'quick-source':quick_source,'quick-check':quick_check,'summary':summary}[sys.argv[1]]
    fn(*sys.argv[2:])
