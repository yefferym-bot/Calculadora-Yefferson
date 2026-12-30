"""Read-only, standard-library timing audit. No release decisions or credential access."""
import argparse,json,statistics
from datetime import datetime
from pathlib import Path
def seconds(start,end):
    if not start or not end:return None
    delta=(datetime.fromisoformat(end.replace('Z','+00:00'))-datetime.fromisoformat(start.replace('Z','+00:00'))).total_seconds()
    return int(delta) if delta>=0 else None
def summarize(run):
    if run['status']!='completed':raise ValueError('Only completed runs are baselines')
    jobs=run['jobs']
    if not jobs or len({j['id'] for j in jobs})!=len(jobs):raise ValueError('Missing/duplicate jobs')
    elapsed=seconds(run['created_at'],run['updated_at'])
    if elapsed is None:raise ValueError('Invalid run timing')
    rows=[];issues=[]
    for j in jobs:
        d=seconds(j['started_at'],j['completed_at'])
        if d is None:issues.append({'job':j['name'],'reason':'missing_or_negative_duration'})
        steps=[{'name':s['name'],'seconds':seconds(s.get('started_at'),s.get('completed_at')),'conclusion':s['conclusion']} for s in j['steps']]
        rows.append({'name':j['name'],'conclusion':j['conclusion'],'seconds':d,'longest_steps':sorted((s for s in steps if s['seconds'] is not None),key=lambda s:s['seconds'],reverse=True)[:5]})
    total=sum(j['seconds'] or 0 for j in rows)
    passed=sum(j['conclusion']=='success' for j in rows)
    android=sum(j['seconds'] or 0 for j in rows if j['name'].startswith('android-smoke ('))
    result={'run_id':run['id'],'commit':run['head_sha'],'conclusion':run['conclusion'],'wall_seconds':elapsed,'observed_job_seconds':total,'complete_job_timing':not issues,'timing_issues':issues,'jobs_passed':passed,'jobs_total':len(rows),'android_smoke_seconds':android,'android_smoke_share_percent':round(100*android/total,2) if total else None,'artifact_bytes_at_collection':sum(a['size_in_bytes'] for a in run['artifacts']),'jobs':sorted(rows,key=lambda r:r['seconds'] if r['seconds'] is not None else -1,reverse=True)}
    return result
def audit(data):
    if data['schema_version']!=1 or data['repository']!='yefferym-bot/Calculadora-Yefferson':raise ValueError('Wrong snapshot')
    runs=data['runs']
    if len({r['id'] for r in runs})!=len(runs):raise ValueError('Duplicate run')
    results=[summarize(r) for r in runs]
    byid={r['run_id']:r for r in results}
    baseline=byid[52649781162]
    if baseline['conclusion']!='success' or baseline['jobs_passed']!=8 or baseline['jobs_total']!=8 or not baseline['complete_job_timing']:raise ValueError('Baseline not fully verified')
    names={j['name']:j for j in baseline['jobs']}
    expected={'candidate-build','browser-interactions','upgrade-and-storage','android-smoke (29, 2048M)','android-smoke (33, 3072M)','android-smoke (35, 4096M)','release-gate','release-rehearsal'}
    if set(names)!=expected:raise ValueError('Wrong baseline jobs')
    # Dependency chain from reviewed 2.1 workflow, not an inferred bill.
    parallel=max(names[n]['seconds'] for n in expected-{'candidate-build','release-gate','release-rehearsal'})
    chain=names['candidate-build']['seconds']+parallel+names['release-gate']['seconds']+names['release-rehearsal']['seconds']
    return {'schema_version':1,'baseline_run':52649781162,'baseline':baseline,'other_runs':[r for r in results if r['run_id']!=52649781162],'critical_dependency_chain_seconds':chain,'remaining_wall_seconds':baseline['wall_seconds']-chain,'pre_release_job_seconds':baseline['observed_job_seconds']-names['release-rehearsal']['seconds'],'notes':['Parallel job seconds are not elapsed seconds or billing minutes.','Incomplete/cancelled run timings are partial, never a success baseline.','Artifact sizes are observed metadata, not download durations.','No reuse across commits or attempts is authorized by this audit.','One successful full baseline; no guaranteed savings or physical performance conclusion.']}
def main():
    p=argparse.ArgumentParser();p.add_argument('snapshot',type=Path);p.add_argument('output',type=Path);args=p.parse_args()
    r=audit(json.loads(args.snapshot.read_text()));args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(r,indent=2)+'\n')
    b=r['baseline'];print(f"PASS: baseline {b['run_id']} {b['jobs_passed']}/{b['jobs_total']} jobs; wall {b['wall_seconds']} s; summed jobs {b['observed_job_seconds']} s")
if __name__=='__main__':main()
