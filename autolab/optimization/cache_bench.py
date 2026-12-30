"""Measure clean and incremental debug builds. No persistent outputs or signing keys."""
import hashlib,json,os,re,subprocess,sys,time,zipfile
from pathlib import Path
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def counts(text):
    m=re.findall(r'(\d+) actionable tasks?: ([^\r\n]+)',text)
    require('BUILD SUCCESSFUL' in text and len(m)==1,'Missing successful Gradle summary')
    total=int(m[0][0]);v={k:int(n) for n,k in re.findall(r'(\d+) (executed|up-to-date|from cache)',m[0][1])}
    require(sum(v.values())==total,'Unaccounted Gradle tasks')
    return {'total':total,'executed':v.get('executed',0),'up_to_date':v.get('up-to-date',0),'from_cache':v.get('from cache',0)}
def payload(apk):
    with zipfile.ZipFile(apk) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'APK CRC/duplicates')
        return {n:sha(z.read(n)) for n in z.namelist() if not n.endswith('/') and not re.fullmatch(r'META-INF/(?:MANIFEST\.MF|[^/]+\.(?:SF|RSA|DSA|EC))',n,re.I)}
def measure(root,out,mode,source):
    root,out=map(Path,(root,out));out.mkdir(exist_ok=False)
    require(os.environ['GITHUB_REF']=='refs/heads/autolab/optimization-3' and os.environ['GITHUB_RUN_ATTEMPT']=='1','Experimental run only')
    require(mode in ('cold','readonly'),'Unknown mode')
    b=read(source)
    require(b['test_only'] is True and b['version_code']==162 and b['candidate_sha256']=='395354b81dfa17cf3d06171533e17a794d1850d33bd62d2a4d49cca0378a8162','Unexpected source')
    require(not (root/'app/build').exists(),'Clean workspace required')
    sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/35.0.0'
    results=[]
    for label in ('clean','incremental'):
        start=time.monotonic()
        p=subprocess.run(['gradle','assembleDebug','--no-daemon','--no-build-cache','--no-configuration-cache','--console=plain','--stacktrace'],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        elapsed=round(time.monotonic()-start,3)
        (out/(label+'.log')).write_text(p.stdout)
        require(p.returncode==0,'Gradle failed; inspect '+label+'.log')
        t=counts(p.stdout)
        require(t['from_cache']==0,'Task output cache unexpectedly enabled')
        apk=root/'app/build/outputs/apk/debug/app-debug.apk'
        sig=subprocess.check_output([str(sdk/'apksigner'),'verify','--verbose','--print-certs',str(apk)],text=True)
        require('Verifies' in sig and 'APK Signature Scheme v2): true' in sig,'Invalid debug signature')
        bad=subprocess.check_output([str(sdk/'aapt'),'dump','badging',str(apk)],text=True)
        pkg=re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",bad)
        require(pkg and pkg.groups()==('com.yefferson.calculadora','162','4.16.100') and 'application-debuggable' in bad,'Unexpected APK metadata')
        entries=payload(apk)
        generated={'assets/'+x.relative_to(root/'app/build/generated/webviewAssets').as_posix():sha(x.read_bytes()) for x in (root/'app/build/generated/webviewAssets').rglob('*') if x.is_file()}
        require(len(generated)>0 and all(entries.get(n)==v for n,v in generated.items()) and entries.get('assets/ui/menu/bottom-nav.js')==b['candidate_js_sha256'],'Source or generated asset mismatch')
        results.append({'phase':label,'seconds':elapsed,'tasks':t,'apk_sha256':sha(apk.read_bytes()),'apk_bytes':apk.stat().st_size,'payload':entries,'generated_assets':generated,'signature_verified':True})
        print(mode,label,elapsed,t,flush=True)
    require(results[0]['payload']==results[1]['payload'],'Incremental APK payload changed')
    report={'schema_version':1,'status':'passed','mode':mode,'run_id':int(os.environ['GITHUB_RUN_ID']),'commit':os.environ['GITHUB_SHA'],'source_sha256':b['candidate_sha256'],'recipe_sha256':b['recipe_sha256'],'dependency_cache':mode=='readonly','task_output_cache':False,'configuration_cache':False,'results':results,'test_only':True,'production_authorized':False,'permanent_key_used':False}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
def compare(a,b):
    require(a['mode']=='cold' and b['mode']=='readonly','Wrong pair')
    for k in ('run_id','commit','source_sha256','recipe_sha256'):
        require(a[k]==b[k],'Different experiment identity: '+k)
    for r in (a,b):
        require(r['status']=='passed' and r['test_only'] is True and r['production_authorized'] is False and r['permanent_key_used'] is False and r['task_output_cache'] is False and r['configuration_cache'] is False,'Wrong experiment scope')
        require([x['phase'] for x in r['results']]==['clean','incremental'],'Missing phases')
        require(all(x['signature_verified'] is True and x['seconds']>0 and x['tasks']['from_cache']==0 for x in r['results']),'Invalid measurement')
        require(r['results'][0]['payload']==r['results'][1]['payload'],'Incremental payload mismatch')
    x,y=a['results'][0],b['results'][0]
    diff=sorted(k for k in set(x['payload'])|set(y['payload']) if x['payload'].get(k)!=y['payload'].get(k))
    require(x['generated_assets']==y['generated_assets'],'Cross-runner web asset mismatch')
    return {'status':'comparison_complete','run_id':a['run_id'],'commit':a['commit'],'source_sha256':a['source_sha256'],'clean_cold_seconds':x['seconds'],'clean_readonly_seconds':y['seconds'],'incremental_cold_seconds':a['results'][1]['seconds'],'incremental_readonly_seconds':b['results'][1]['seconds'],'clean_delta_seconds':round(x['seconds']-y['seconds'],3),'payload_differences':diff,'payload_equal_across_runners':not diff,'generated_assets_equal':True,'generated_assets_count':len(x['generated_assets']),'sample_count_per_mode':1,'recommendation':'review_payload_differences' if diff else 'retain_readonly_cache_and_reuse_workspace_for_feedback','production_authorized':False,'wall_time_savings_certified':False}
if __name__=='__main__':
    if sys.argv[1]=='measure':measure(*sys.argv[2:])
    elif sys.argv[1]=='compare':
        result=compare(read(sys.argv[2]),read(sys.argv[3]));Path(sys.argv[4]).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
    else:raise SystemExit('Unknown command')
