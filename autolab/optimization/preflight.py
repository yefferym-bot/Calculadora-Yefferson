"""Static validator for the reviewed AutoLab candidate workflow subset. Fail closed."""
import json,re,sys
from pathlib import Path
import yaml
class UniqueLoader(yaml.SafeLoader):pass
def mapping(loader,node,deep=False):
    result={}
    for k,v in node.value:
        key=loader.construct_object(k,deep=deep)
        if key in result:raise ValueError('Duplicate YAML key: '+str(key))
        result[key]=loader.construct_object(v,deep=deep)
    return result
# YAML 1.2-style boolean treatment for GitHub's on key; preserve true/false.
UniqueLoader.yaml_implicit_resolvers={k:[(tag,rx) for tag,rx in v if tag!='tag:yaml.org,2002:bool'] for k,v in yaml.SafeLoader.yaml_implicit_resolvers.items()}
UniqueLoader.add_implicit_resolver('tag:yaml.org,2002:bool',re.compile(r'^(?:true|false)$',re.I),list('tTfF'))
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,mapping)
EXPECTED={
 'candidate-build':set(),
 'android-smoke':{'candidate-build'},
 'browser-interactions':{'candidate-build'},
 'upgrade-and-storage':{'candidate-build'},
 'release-gate':{'candidate-build','android-smoke','browser-interactions','upgrade-and-storage'},
 'release-rehearsal':{'release-gate'},
}
ARTIFACTS={
 'candidate-build':{'AutoLab-candidate-build-NO-INSTALAR'},
 'android-smoke':{'AutoLab-Android-API-29','AutoLab-Android-API-33','AutoLab-Android-API-35'},
 'browser-interactions':{'AutoLab-Playwright'},
 'upgrade-and-storage':{'AutoLab-upgrade-and-storage-evidence'},
 'release-gate':{'AutoLab-reusable-gate'},
 'release-rehearsal':{'AutoLab-reusable-ARM-NO-INSTALAR'},
}
DOWNLOADS={
 'candidate-build':set(),
 'android-smoke':ARTIFACTS['candidate-build'],
 'browser-interactions':ARTIFACTS['candidate-build'],
 'upgrade-and-storage':ARTIFACTS['candidate-build'],
 'release-gate':set.union(*(ARTIFACTS[k] for k in EXPECTED['release-gate'])),
 'release-rehearsal':ARTIFACTS['release-gate']|ARTIFACTS['candidate-build'],
}
FAILURE_ARTIFACTS={'AutoLab-build-failure-logs','AutoLab-release-rehearsal-failure'}
MATRIX=[{'api':29,'ram':'2048M'},{'api':33,'ram':'3072M'},{'api':35,'ram':'4096M'}]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def as_needs(value):
    if value is None:return set()
    if isinstance(value,str):return {value}
    require(isinstance(value,list) and all(isinstance(x,str) for x in value) and len(set(value))==len(value),'Invalid needs')
    return set(value)
def validate(raw,root=None):
    require(len(raw)<=256*1024,'Workflow too large')
    w=yaml.load(raw,Loader=UniqueLoader)
    require(isinstance(w,dict),'Invalid workflow')
    require(w.get('permissions')=={'contents':'read'},'Unexpected permissions')
    require(w.get('on')=={'push':{'branches':['autolab/next-candidate'],'paths':['autolab/reusable/**','.github/workflows/autolab-reusable-candidate.yml']}},'Unexpected triggers')
    require(not re.search(r'\bsecrets\s*(?:[.\[]|\b)',raw,re.I),'Secrets not permitted')
    jobs=w.get('jobs',{});require(set(jobs)==set(EXPECTED),'Unexpected job graph')
    prod={};cons=[];warnings=[]
    for job,desc in jobs.items():
        require(as_needs(desc.get('needs'))==EXPECTED[job],'Unexpected dependencies: '+job)
        require(desc.get('runs-on')=='ubuntu-24.04','Unexpected runner: '+job)
        require('continue-on-error' not in desc and 'permissions' not in desc and 'uses' not in desc,'Unexpected job controls: '+job)
        require(desc.get('if')==("github.ref == 'refs/heads/autolab/next-candidate'" if job=='candidate-build' else None),'Unexpected job condition: '+job)
        matrix=desc.get('strategy',{});require(matrix==({'fail-fast':False,'matrix':{'include':MATRIX}} if job=='android-smoke' else {}),'Unexpected matrix: '+job)
        rows=MATRIX if job=='android-smoke' else [{}]
        require(isinstance(desc.get('steps'),list) and desc['steps'],'Missing steps: '+job)
        downloads=set();uploads=set()
        for step in desc['steps']:
            require('continue-on-error' not in step,'Step may hide failures: '+job)
            use=step.get('uses','')
            if use.startswith('actions/checkout@'):
                require(step.get('with',{}).get('persist-credentials') is False,'Checkout credentials retained')
            if not (use.startswith('actions/upload-artifact@') or use.startswith('actions/download-artifact@')):continue
            opts=step.get('with',{});name=opts.get('name')
            require(isinstance(name,str) and name,'Missing artifact name: '+job)
            require(not set(opts)&{'artifact-ids','run-id','github-token','pattern','merge-multiple'},'Cross-run or dynamic artifact access')
            require(isinstance(opts.get('path'),str) and opts['path'],'Missing artifact path')
            for row in rows:
                n=name.replace('${{ matrix.api }}',str(row.get('api','')))
                require('${{' not in n and re.fullmatch(r'[A-Za-z0-9_.-]+',n) is not None,'Unsupported artifact expression')
                if use.startswith('actions/upload-artifact@'):
                    cond=step.get('if')
                    if cond=='failure()':
                        require(n in FAILURE_ARTIFACTS,'Unexpected failure artifact');continue
                    require(cond in (None,'success()','always()'),'Unexpected upload condition')
                    require(n not in prod,'Duplicate producer: '+n)
                    prod[n]=job;uploads.add(n)
                    if opts.get('if-no-files-found')=='warn':warnings.append(n+' relies on mandatory downstream report verification')
                else:
                    require(step.get('if') is None,'Conditional required download')
                    edge=(job,row.get('api'),n)
                    require(edge not in cons,'Duplicate download: '+job+' '+n)
                    cons.append(edge);downloads.add(n)
        require(uploads==ARTIFACTS[job],'Wrong required outputs: '+job)
        require(downloads==DOWNLOADS[job],'Wrong required inputs: '+job+' '+str(sorted(downloads-DOWNLOADS[job])))
    def ancestors(job):
        result=set()
        for parent in EXPECTED[job]:result.add(parent);result.update(ancestors(parent))
        return result
    for job,api,name in cons:require(name in prod and prod[name] in ancestors(job),'Missing ancestor producer: '+name)
    checked=[]
    if root is not None:
        root=Path(root)
        for path in sorted(set(re.findall(r'autolab/reusable/[\w.-]+\.(?:py|json)',raw))):
            require((root/path).is_file(),'Missing referenced file: '+path);checked.append(path)
        require(len(checked)>=10,'Too few reviewed file references')
    return {'status':'passed','jobs':len(jobs),'matrix_environments':3,'required_artifacts':len(prod),'download_edges':len(cons),'referenced_files':checked,'warnings':sorted(set(warnings)),'static_checks_only':True,'production_authorized':False,'signing_allowed':False}
if __name__=='__main__':
    root=Path(sys.argv[1]);out=Path(sys.argv[2]);raw=(root/'.github/workflows/autolab-reusable-candidate.yml').read_text();result=validate(raw,root);out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
