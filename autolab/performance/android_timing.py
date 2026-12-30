"""Record host/emulator resources and phase durations; keep original smoke and trace workloads."""
import json, os, re, subprocess, sys, time
from pathlib import Path
def commands(api):
    if api not in (29,33,35):raise ValueError('Unexpected API')
    return [
      ('smoke',[sys.executable,'lab-build/smoke.py','--apk','lab-build/TruchApp-AutoLab-debug-NO-INSTALAR.apk','--out','lab-results','--api',str(api),'--interactions']),
      ('performance',[sys.executable,'lab-build/performance.py','--out','lab-results/performance','--functional','lab-results/report.json','--api',str(api)])]
def run(api,out,runner=subprocess.run,query=subprocess.check_output):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    report={'api':api,'requested_cores':3 if api==33 else 2,'status':'failed','steps':[],
            'host_online_cores':len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count()}
    try:
        cpu=query(['adb','shell','cat','/proc/cpuinfo'],text=True,timeout=20)
        report['guest_cpu_count']=len(re.findall(r'^processor\s*:\s*\d+',cpu,re.M))
        if report['guest_cpu_count']!=report['requested_cores']:raise RuntimeError('Guest CPU count differs from experiment')
        for name,cmd in commands(api):
            start=time.monotonic();p=runner(cmd,check=False)
            report['steps'].append({'phase':name,'seconds':round(time.monotonic()-start,3),'exit_code':p.returncode})
            if p.returncode:raise subprocess.CalledProcessError(p.returncode,cmd)
        report['status']='passed'
    finally:
        evidence=out/'environment-stability.json'
        if evidence.is_file():
            samples=json.loads(evidence.read_text())
            if samples:
                report['preflight_seconds']=round(samples[-1]['unix_time']-samples[0]['unix_time'],3)
                report['stable_seconds']=samples[-1]['stable_seconds']
                report['provider_pid_pairs']=len(set((s['gms'],s['persistent']) for s in samples))
        (out/'phase-timings.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    return report
if __name__=='__main__':run(int(sys.argv[1]),'lab-results')
