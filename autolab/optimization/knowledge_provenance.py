"""Read-only verification of run/job identity and source markers, not causal proof."""
import base64,json,subprocess,sys
from pathlib import Path
from knowledge import validate,require
ROOT=Path(__file__).resolve().parent
REPO='yefferym-bot/Calculadora-Yefferson'
def api(path):return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+path],text=True))
def check_ref(r,key):
    run,attempt,job,sha=r[key]
    meta=api(f'/actions/runs/{run}/attempts/{attempt}')
    require(meta['id']==run and meta['head_sha']==sha and meta['run_attempt']==attempt and meta['path']==r['path'] and meta['repository']['full_name']==REPO and meta['status']=='completed','Wrong run identity: '+r['id'])
    jobs=api(f'/actions/runs/{run}/attempts/{attempt}/jobs?per_page=100')
    require(jobs['total_count']==len(jobs['jobs']),'Incomplete jobs')
    found=[j for j in jobs['jobs'] if j['id']==job];require(len(found)==1,'Missing job')
    j=found[0]
    require(j['name']==r['job'] and j['head_sha']==sha and j['run_attempt']==attempt and j['run_id']==run and j['status']=='completed' and j['conclusion']==('failure' if key=='failure' else 'success'),'Wrong job identity')
    return {'run_id':run,'attempt':attempt,'job_id':job,'commit':sha,'job_conclusion':j['conclusion'],'run_conclusion':meta['conclusion']}
def main(out):
    results=[]
    for r in validate(json.loads((ROOT/'knowledge.json').read_text())):
        result={'id':r['id'],'failure':check_ref(r,'failure'),'validation':check_ref(r,'validation'),'source_markers_verified':False}
        if r['changed_file']:
            for key,marker in [('failure','before'),('validation','after')]:
                x=api('/contents/'+r['changed_file']+'?ref='+r[key][3])
                require(x['encoding']=='base64' and r[marker] in base64.b64decode(x['content']).decode(),'Source marker mismatch')
            result['source_markers_verified']=True
        results.append(result)
    Path(out).write_text(json.dumps({'status':'passed','cases':len(results),'results':results,'production_authorized':False},indent=2)+'\n')
    print('Verified',len(results),'historical failure/validation pairs')
if __name__=='__main__':main(sys.argv[1])
