"""Versioned contextual lookup; recommendations are never executable."""
import json,re,sys
from pathlib import Path
from diagnosis import diagnose,normalized,require
ROOT=Path(__file__).resolve().parent
FIELDS={'id','category','path','job','marker','status','advice','limitations','failure','validation','changed_file','before','after'}
def validate(db):
    require(set(db)=={'schema_version','repository','records'} and db['schema_version']==1 and db['repository']=='yefferym-bot/Calculadora-Yefferson','Wrong database')
    rows=db['records'];require(isinstance(rows,list) and 0<len(rows)<=100,'Invalid record count')
    require(len({r['id'] for r in rows})==len(rows),'Duplicate case')
    for r in rows:
        require(set(r)==FIELDS,'Unknown fields')
        for k in ('id','category','path','job','marker','advice','limitations'):
            require(isinstance(r[k],str) and 0<len(r[k])<=2000,'Invalid field')
        require(r['status'] in ('correction_validated','mitigation_observed','controlled_proof'),'Unknown status')
        for key in ('failure','validation'):
            x=r[key];require(isinstance(x,list) and len(x)==4 and all(type(n) is int and n>0 for n in x[:3]) and isinstance(x[3],str) and re.fullmatch('[0-9a-f]{40}',x[3]) is not None,'Invalid provenance')
        require(r['failure']!=r['validation'],'Missing independent evidence')
        if r['status']=='controlled_proof':
            require(r['category']=='controlled_failure' and r['failure'][0]==r['validation'][0] and r['failure'][3]==r['validation'][3] and r['validation'][1]>r['failure'][1] and all(r[k] is None for k in ('changed_file','before','after')),'Invalid controlled evidence')
        else:
            require(r['failure'][3]!=r['validation'][3] and all(isinstance(r[k],str) and r[k] for k in ('changed_file','before','after')),'Missing correction provenance')
    return rows
def lookup(db,lines,conclusion,context,controlled_fixture=False):
    rows=validate(db);d=diagnose(lines,conclusion,controlled_fixture)
    require(set(context)=={'path','job'} and all(isinstance(v,str) for v in context.values()),'Invalid scope')
    out={'diagnosis':d,'matches':[],'status':'no_applicable_case','requires_review':True,'automatic_patch_allowed':False,'automatic_retry_allowed':False,'production_authorized':False,'signing_allowed':False}
    if conclusion!='failure' or len(d['findings'])!=1:return out
    clean=normalized(lines)
    for r in rows:
        if r['category']!=d['category'] or r['path']!=context['path'] or r['job']!=context['job']:continue
        if not any(r['marker'] in clean[i-1] for i in d['findings'][0]['evidence_line_numbers']):continue
        if r['status']=='controlled_proof' and not controlled_fixture:continue
        out['matches'].append({k:r[k] for k in ('id','status','advice','limitations','failure','validation')})
    if len(out['matches'])==1:out['status']='historical_case_found_review_required'
    elif len(out['matches'])>1:out['status']='ambiguous_review_required'
    return out
def replay(db,history):
    rows={r['id']:r for r in validate(db)};results=[]
    require(set(rows)=={x['id'] for x in history['cases']},'History coverage mismatch')
    for c in history['cases']:
        r=rows[c['id']]
        require(c['run_id']==r['failure'][0] and c['job_id']==r['failure'][2] and c['expected_category']==r['category'],'History identity mismatch')
        result=lookup(db,c['lines'],c['conclusion'],{'path':r['path'],'job':r['job']},c['controlled_fixture'])
        require(result['status']=='historical_case_found_review_required' and result['matches'][0]['id']==r['id'],'Lookup mismatch')
        results.append({'case':r['id'],'result':result})
    return {'status':'passed','cases':len(results),'results':results,'production_authorized':False}
if __name__=='__main__':
    db=json.loads((ROOT/'knowledge.json').read_text());history=json.loads((ROOT/'diagnosis-history.json').read_text())
    result=replay(db,history);Path(sys.argv[1]).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Historical lookup:',result['cases'],'cases passed')
