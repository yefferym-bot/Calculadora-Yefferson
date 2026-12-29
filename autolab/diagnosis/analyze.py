"""Read-only analysis of pinned Stage 6 evidence; no product changes or performance certification."""
import hashlib, json, re, statistics, sys
from pathlib import Path

COMMIT='a22eec2bbdc68110f4b7fb0d3a5933fae98146d4'
APK='ab8e2530b036932273c27da15eb9a650007c15dd37d9b3c57a37729e146290ee'
SOURCE='2991994a5861fcd1d475d226f27a6fc069659f5082b35928724fc3b9781aea78'
def require(ok, message):
    if not ok: raise ValueError(message)
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def metric(raw, name, suffix=''):
    m=re.search(r'^\s*'+re.escape(name)+r':\s*([\d,]+)'+suffix,raw,re.M)
    return int(m[1].replace(',','')) if m else None
def identity(d):
    r=read(d/'source-identity.json')
    require((r['commit'],r['apk_sha256'],r['candidate_sha256'])==(COMMIT,APK,SOURCE),'Wrong evidence identity')
def diagnose(root):
    out={'stage6_run':52609551627,'candidate_sha256':SOURCE,'apk_sha256':APK,'android':[],
         'scope':'debug emulator evidence; no product performance threshold or causal attribution',
         'limitations':['Different API jank definitions; keep legacy separately','Small samples; one navigation workload per API',
         'Ready time begins after am start -W; includes monitor, UIAutomator, ADB and two visible screenshots',
         'Counters may overlap and exceed frame count; not a partition of frames',
         'Trace checksums and structural capture verified; no semantic trace-processor analysis',
         'Two PSS measurements do not prove a leak']}
    for api in (29,33,35):
        d=root/str(api);identity(d)
        f=read(d/'report.json');p=read(d/'performance/report.json')
        require(f['api_actual']==p['api']==api and f['apk_sha256']==p['apk_sha256']==APK,'Wrong API/APK')
        require(f['status']==f['interaction_status']=='passed' and p['status']=='captured','Prior run not passing')
        for key,name in [('trace','navigation.pftrace'),('preflight','probe.pftrace')]:
            path=d/'performance'/name
            require(sha(path)==p[key]['sha256'] and path.stat().st_size==p[key]['bytes'],'Trace identity mismatch')
        raw=(d/'performance/gfxinfo-after.txt').read_text()
        total=metric(raw,'Total frames rendered');jank=metric(raw,'Janky frames')
        require(total==p['frames']['total_frames'] and jank==p['frames']['janky_frames'] and 0<=jank<=total and total>0,'Frame mismatch')
        pct={f'p{i}_ms':metric(raw,f'{i}th percentile','ms') for i in (50,90,95,99)}
        require(all(pct[k]==p['frames'][k] for k in pct),'Percentile mismatch')
        counters={k:metric(raw,'Number '+label) for k,label in [('high_input_latency','High input latency'),('slow_ui_thread','Slow UI thread'),('slow_draw','Slow issue draw commands'),('missed_deadline','Frame deadline missed')]}
        legacy=metric(raw,'Janky frames (legacy)')
        ready={k:[v for name,v in f['ready_seconds'].items() if name.startswith(k+'-')] for k in ('cold','resume')}
        require(all(len(v)==3 and all(isinstance(x,(int,float)) and x>0 for x in v) for v in ready.values()),'Missing ready measurements')
        before=p['memory']['before']['pss_kb'];after=p['memory']['after']['pss_kb']
        out['android'].append({'api':api,'frames':total,'jank':jank,'jank_pct':round(100*jank/total,2),
          'legacy_jank':legacy,'legacy_jank_pct':round(100*legacy/total,2) if legacy is not None else None,**pct,
          'gpu_p95_ms':metric(raw,'95th gpu percentile','ms'),'counters':counters,
          'ready_after_launch_s':{k:round(statistics.mean(v),2) for k,v in ready.items()},
          'pss_delta_kb':after-before,'interactions':f['interaction_cases'],'cleanup':p['cleanup']})
    d=root/'browser';identity(d);r=read(d/'report.json')
    require(r['status']=='passed' and not r['page_errors'],'Browser evidence not passing')
    out['browser']={'status':r['status'],'cases':len(r['cases']),'page_errors':len(r['page_errors'])}
    out['recommendation']='Repeat matched workloads and capture trace-processor slices before changing app code; retain functional and visual checks.'
    return out
if __name__=='__main__':
    result=diagnose(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
