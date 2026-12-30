"""Fail-closed recovery advice; no GitHub writes and no production evidence promotion."""
import json,re
from datetime import datetime,timezone
REPO='yefferym-bot/Calculadora-Yefferson'
REPO_ID=1408084116
DEMO='.github/workflows/autolab-3-recovery.yml'
CANDIDATE='.github/workflows/autolab-reusable-candidate.yml'
DEMO_JOBS={'prepare':set(),'retry-probe':{'prepare'}}
DEMO_ARTIFACTS={'prepare':'AutoLab-3-recovery-input','retry-probe':'AutoLab-3-recovery-report'}
CANDIDATE_JOBS={'candidate-build':set(),'browser-interactions':{'candidate-build'},'upgrade-and-storage':{'candidate-build'},'android-smoke (29, 2048M)':{'candidate-build'},'android-smoke (33, 3072M)':{'candidate-build'},'android-smoke (35, 4096M)':{'candidate-build'},'release-gate':{'candidate-build','browser-interactions','upgrade-and-storage','android-smoke (29, 2048M)','android-smoke (33, 3072M)','android-smoke (35, 4096M)'},'release-rehearsal':{'release-gate'}}
CANDIDATE_ARTIFACTS={'candidate-build':'AutoLab-candidate-build-NO-INSTALAR','browser-interactions':'AutoLab-Playwright','upgrade-and-storage':'AutoLab-upgrade-and-storage-evidence','android-smoke (29, 2048M)':'AutoLab-Android-API-29','android-smoke (33, 3072M)':'AutoLab-Android-API-33','android-smoke (35, 4096M)':'AutoLab-Android-API-35','release-gate':'AutoLab-reusable-gate','release-rehearsal':'AutoLab-reusable-ARM-NO-INSTALAR'}
FEEDBACK='.github/workflows/autolab-recovery-feedback.yml'
FEEDBACK_JOBS={'candidate-build':set(),'browser-interactions':{'candidate-build'},'android-smoke (29, 2048M)':{'candidate-build'}}
FEEDBACK_ARTIFACTS={'candidate-build':'AutoLab-candidate-build-NO-INSTALAR','browser-interactions':'AutoLab-Playwright','android-smoke (29, 2048M)':'AutoLab-Android-API-29'}
def dt(s):return datetime.fromisoformat(s.replace('Z','+00:00'))
def require(ok,msg):
    if not ok:raise ValueError(msg)
def recommendation(run,jobs,artifacts,expected_commit,category,now=None):
    """Inputs must be trusted API metadata, with failure category reviewed separately."""
    now=now or datetime.now(timezone.utc)
    result={'action':'manual_review','reason':'unclassified','run_id':run.get('id'),'commit':expected_commit,'retain_jobs':[],'repeat_jobs':[],'retained_artifacts':[],'production_authorized':False,'signing_allowed':False,'production_evidence_reuse_allowed':False,'automatic_action':False}
    def stop(action,reason):
        result.update(action=action,reason=reason)
        return result
    require(run.get('repository',{}).get('full_name')==REPO and run['repository'].get('id')==REPO_ID,'Wrong repository')
    require(type(run.get('id')) is int and run['id']>0 and re.fullmatch('[0-9a-f]{40}',expected_commit) is not None,'Bad run identity')
    require(run.get('event')=='push','Wrong trigger')
    if run.get('path')==DEMO:
        graph,outputs,branch=DEMO_JOBS,DEMO_ARTIFACTS,'autolab/optimization-3'
    elif run.get('path')==FEEDBACK:
        graph,outputs,branch=FEEDBACK_JOBS,FEEDBACK_ARTIFACTS,'autolab/recovery-lab'
    elif run.get('path')==CANDIDATE:
        graph,outputs,branch=CANDIDATE_JOBS,CANDIDATE_ARTIFACTS,'autolab/next-candidate'
    else:raise ValueError('Unreviewed workflow')
    require(run.get('head_branch')==branch,'Wrong branch')
    if run.get('head_sha')!=expected_commit:return stop('new_full_run','commit_changed')
    if run.get('status')!='completed':return stop('wait','run_in_progress')
    if run.get('conclusion')=='success':return stop('no_retry','already_passed')
    if run.get('conclusion')!='failure':return stop('manual_review','cancelled_or_other_conclusion')
    if type(run.get('run_attempt')) is not int or run['run_attempt']!=1:return stop('manual_review','retry_budget_or_attempt_not_supported')
    require(jobs['total_count']==len(jobs['jobs'])==len(graph),'Incomplete jobs')
    byname={j['name']:j for j in jobs['jobs']}
    require(set(byname)==set(graph) and len({j['id'] for j in jobs['jobs']})==len(graph),'Wrong or duplicate jobs')
    for j in byname.values():
        require(j['run_id']==run['id'] and j['head_sha']==expected_commit and j['run_attempt']==1 and j['status']=='completed','Wrong job identity')
    failures={n for n,j in byname.items() if j['conclusion']=='failure'}
    require(failures,'No failed job')
    if category in ('workflow_configuration','source_changed','code_failure','integrity_failure','data_loss','signature_failure'):
        return stop('new_full_run' if category in ('workflow_configuration','source_changed','code_failure') else 'blocked',category)
    if category not in ('verified_transient','controlled_demo_failure','controlled_feedback_failure'):return stop('manual_review','failure_cause_not_verified')
    if category=='controlled_demo_failure':
        require(run['path']==DEMO and failures=={'retry-probe'},'Demo category cannot be used elsewhere')
    elif category=='controlled_feedback_failure':
        require(run['path']==FEEDBACK and failures=={'android-smoke (29, 2048M)'},'Wrong controlled feedback failure')
    else:
        # Actual candidate retries cannot satisfy the currently installed attempt-1 production policy.
        require(run['path'] in (CANDIDATE,FEEDBACK),'Transient category not allowed for this workflow')
        if failures & {'release-gate','release-rehearsal'}:return stop('manual_review','release_failure_requires_review')
    affected=set(failures)
    while True:
        expanded=affected|{n for n,deps in graph.items() if deps&affected}
        if expanded==affected:break
        affected=expanded
    retained=set(graph)-affected
    if any(byname[n]['conclusion']!='success' for n in retained):
        return stop('new_full_run','missing_successful_prerequisites')
    # Candidate build retries can generate a new APK; all dependent work must be repeated.
    if not retained:return stop('new_full_run','no_independent_work_to_retain')
    require(artifacts['total_count']==len(artifacts['artifacts']),'Incomplete artifact list')
    require(len({a['id'] for a in artifacts['artifacts']})==len(artifacts['artifacts']),'Duplicate artifact IDs')
    refs=[]
    for name in sorted(retained):
        found=[a for a in artifacts['artifacts'] if a['name']==outputs[name]]
        if len(found)!=1:return stop('new_full_run','missing_or_duplicate_artifact:'+outputs[name])
        a=found[0];identity=a.get('workflow_run',{})
        if identity.get('id')!=run['id'] or identity.get('head_sha')!=expected_commit or identity.get('repository_id')!=REPO_ID or identity.get('head_repository_id')!=REPO_ID or identity.get('head_branch')!=branch:
            return stop('blocked','artifact_identity_mismatch')
        if a.get('expired') is not False or dt(a['expires_at'])<=now:return stop('new_full_run','expired_artifact')
        if not re.fullmatch(r'sha256:[0-9a-f]{64}',a.get('digest') or '') or type(a.get('size_in_bytes')) is not int or a['size_in_bytes']<=0:
            return stop('new_full_run','artifact_digest_or_size_missing')
        # Producer upload must fall within the successful original job window.
        j=byname[name]
        if not dt(j['started_at'])<=dt(a['created_at'])<=dt(j['completed_at']):return stop('blocked','artifact_creation_outside_producer')
        refs.append({'job':name,'job_id':j['id'],'attempt':1,'artifact_id':a['id'],'name':a['name'],'digest':a['digest'],'bytes':a['size_in_bytes']})
    result.update(action='retry_failed_for_feedback',reason=category,retain_jobs=sorted(retained),repeat_jobs=sorted(affected),retained_artifacts=refs,archive_verification_required=True)
    return result
