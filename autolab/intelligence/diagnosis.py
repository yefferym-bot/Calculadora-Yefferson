"""Conservative, deterministic diagnosis of bounded log excerpts.
Never executes commands, alters code, grants retry authorization, or signs.
"""
import json,re,sys
from pathlib import Path
MAX_LINES=2000
MAX_CHARS=400000
# Prefer explicit diagnostic evidence, not command echoes or source code.
RULES=[
 ('data_integrity_failure','critical','block_and_review_data',r'(?:ValueError|AssertionError|ERROR): (?:Upgrade changed data|Database snapshot mismatch|Data loss detected|Storage suite failed)\s*$'),
 ('signature_validation_failure','critical','block_and_review_signature',r'(?:ValueError|AssertionError|ERROR): (?:Invalid final signer|Wrong release metadata|Invalid disposable signer|Signature verification failed)\s*$'),
 ('artifact_integrity_failure','critical','block_and_review_provenance',r'(?:ValueError|AssertionError|ERROR): (?:Archive digest or size mismatch|APK payload changed|Wrong candidate or recipe|Evidence commit/run mismatch|Entry SHA-256 mismatch|Build bytes mismatch|Recipe blob mismatch|Archive digest mismatch)\s*$'),
 ('risk_classification_failure','high','correct_and_run_new_commit',r"AssertionError: 'low' != 'critical'\s*$"),
 ('workflow_validation_failure','high','correct_and_run_new_commit',r'ValueError: (?:Duplicate download: [^\r\n]+|Unexpected dependencies: [^\r\n]+|Wrong required inputs: [^\r\n]+|Missing referenced file: [^\r\n]+|Unexpected matrix: [^\r\n]+)\s*$'),
 ('artifact_missing','high','review_producer_consumer_and_expiry',r'##\[error\]Unable to download artifact\(s\): Artifact not found for name: [A-Za-z0-9_.-]+\s*$'),
 ('external_provider_death','medium','review_environment_then_consider_feedback_retry',r'ActivityManager: Killing [^\r\n]+com\.yefferson\.calculadora[^\r\n]+depends on provider com\.google\.android\.gms/\.fonts\.provider\.FontsProvider in dying proc com\.google\.android\.gms\.persistent'),
 ('network_transient_candidate','medium','review_network_then_consider_feedback_retry',r'(?:##\[error\]|ERROR: )(?:(?:Connection timed out|Connection reset by peer|Temporary failure in name resolution)\s*|HTTP (?:502|503|504)\s*)$'),
 ('dependency_rate_limited','high','review_dependency_rate_limit_and_bounded_retry',r"^(?:>\s*|Caused by: org\.gradle\.internal\.resource\.transport\.http\.HttpErrorStatusCodeException: )?Could not GET 'https://repo\.maven\.apache\.org/maven2/[^'\s]+'. Received status code 429 from server: Too Many Requests\s*$"),
 ('build_or_test_failure','high','inspect_first_failing_task',r'(?:^FAILURE: Build failed with an exception\.|^BUILD FAILED(?: in [^\r\n]+)?$|^FAIL: test_[A-Za-z0-9_]+(?: .*)?$)'),
]
def require(ok,msg):
    if not ok:raise ValueError(msg)
def normalized(lines):
    require(isinstance(lines,list) and len(lines)<=MAX_LINES and all(isinstance(x,str) for x in lines),'Invalid or oversized log')
    require(sum(map(len,lines))<=MAX_CHARS,'Oversized log')
    return [re.sub(r'^\d{4}-\d\d-\d\dT\S+\s+','',re.sub(r'\x1b\[[0-9;]*m','',x)).strip() for x in lines]
def diagnose(lines,conclusion,controlled_fixture=False):
    require(conclusion in ('success','failure','cancelled','timed_out','skipped'),'Unsupported conclusion')
    require(type(controlled_fixture) is bool,'Invalid fixture scope')
    lines=normalized(lines)
    findings=[]
    for category,severity,action,pattern in RULES:
        matches=[i+1 for i,x in enumerate(lines) if re.search(pattern,x) and not x.startswith(('print(', 'raise ', 'assert ', 'echo ', 'run:','> Task'))]
        if matches:findings.append({'category':category,'severity':severity,'recommendation':action,'evidence_line_numbers':matches[:8]})
    controlled=controlled_fixture and conclusion=='failure' and any(x=='CONTROLLED_ANDROID_RECOVERY: intentional failure before emulator, experimental feedback only' for x in lines) and any(x=='##[error]Process completed with exit code 17.' for x in lines)
    if controlled:findings.append({'category':'controlled_failure','severity':'info','recommendation':'verify_fixture_identity_then_review_retry','evidence_line_numbers':[i+1 for i,x in enumerate(lines) if x.startswith('CONTROLLED_ANDROID_RECOVERY:') or x=='##[error]Process completed with exit code 17.'][:8]})
    rank={'critical':4,'high':3,'medium':2,'info':1}
    findings.sort(key=lambda x:rank[x['severity']],reverse=True)
    if findings:
        category=findings[0]['category'];severity=findings[0]['severity'];action=findings[0]['recommendation']
        if conclusion=='success':action='review_conflicting_success_and_failure_evidence'
        if len({x['category'] for x in findings})>1 and severity!='critical':action='review_multiple_findings'
    elif conclusion=='success':category,severity,action='no_failure_observed','info','no_retry'
    elif conclusion in ('cancelled','timed_out','skipped'):category,severity,action='incomplete_execution','high','review_execution_state'
    else:category,severity,action='unknown_failure','high','manual_review'
    return {'schema_version':1,'category':category,'severity':severity,'recommendation':action,'findings':findings,'conclusion':conclusion,'confidence':'matched_pattern_requires_context' if findings else 'insufficient_evidence' if conclusion!='success' else 'no_failure_in_supplied_excerpt','automatic_retry_allowed':False,'automatic_patch_allowed':False,'production_authorized':False,'signing_allowed':False,'raw_log_embedded':False}
def replay(data):
    require(data['schema_version']==1 and isinstance(data['cases'],list),'Invalid replay input')
    require(len({c['id'] for c in data['cases']})==len(data['cases']),'Duplicate case')
    results=[]
    for c in data['cases']:
        r=diagnose(c['lines'],c['conclusion'],c['controlled_fixture'])
        require(r['category']==c['expected_category'],'Historical replay mismatch: '+c['id'])
        results.append({'case':c['id'],'run_id':c['run_id'],'job_id':c['job_id'],'result':r})
    return {'status':'passed','historical_cases':len(results),'results':results,'scope':'curated_historical_excerpts_not_blind_validation','production_authorized':False,'automatic_action':False}
if __name__=='__main__':
    data=json.loads(Path(sys.argv[1]).read_text());result=replay(data);Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
