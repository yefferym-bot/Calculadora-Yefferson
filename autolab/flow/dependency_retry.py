"""Retry only the observed pre-test dependency-resolution failure, once."""
import json,re,subprocess,sys,time
from pathlib import Path
from email.utils import parsedate_to_datetime
from datetime import datetime,timezone
URL='https://repo.maven.apache.org/maven2/org/robolectric/nativeruntime-dist-compat/1.0.16/nativeruntime-dist-compat-1.0.16.jar'
TASK="Execution failed for task ':app:testDebugUnitTest'."
CONFIG="> Could not resolve all files for configuration ':app:debugUnitTestRuntimeClasspath'."
DOWNLOAD='> Could not download nativeruntime-dist-compat-1.0.16.jar (org.robolectric:nativeruntime-dist-compat:1.0.16)'
HTTP=f"> Could not GET '{URL}'. Received status code 429 from server: Too Many Requests"
COMMAND=['gradle',':app:testDebugUnitTest','--tests','com.yefferson.calculadora.data.StorageTest','--no-daemon','--stacktrace']
MAX_LOG=2_000_000
def lines(raw):
    return [re.sub(r'\x1b\[[0-9;]*m','',x).strip() for x in raw.splitlines()]
def dependency_429(raw):
    # Match the complete single Gradle failure explanation, not a lone HTTP status or stack trace.
    if not isinstance(raw,str) or len(raw)>MAX_LOG:return False
    s='\n'.join(lines(raw))
    if s.count('FAILURE: Build failed with an exception.')!=1 or s.count('* What went wrong:')!=1:return False
    if re.search(r'(?im)^(?:.*\b\d+ tests? completed, \d+ failed\b|.*\bFAILED\s*$|FAIL:|.*\bAssertionError:|.*\bStorage suite failed\b|.*\bUpgrade changed data\b|.*\bSignature verification failed\b)',s.replace('BUILD FAILED','BUILD_FAILED').replace('> Task :app:testDebugUnitTest FAILED','> Task :app:testDebugUnitTest TASK_FAILED')):return False
    if re.search(r'(?im)^(?:ValueError|AssertionError|ERROR): (?:Invalid final signer|Wrong release metadata|Invalid disposable signer|Signature verification failed|Artifact identity mismatch|Artifact file inventory or SHA256 mismatch|Missing or invalid manifest|Candidate source identity mismatch|Recipe identity mismatch|Wrong candidate or recipe|Archive digest mismatch|Database snapshot mismatch|Data loss detected|Entry SHA-256 mismatch)\s*$',s):return False
    section=s.split('* What went wrong:',1)[1].split('* Try:',1)
    if len(section)!=2:return False
    block=[x for x in section[0].splitlines() if x]
    return len(block)==6 and block[0]==TASK and block[1]==CONFIG and block[2].startswith('> Failed to transform nativeruntime-dist-compat-1.0.16.jar (org.robolectric:nativeruntime-dist-compat:1.0.16) to match attributes ') and block[3]==DOWNLOAD and block[4]==f"> Could not get resource '{URL}'." and block[5]==HTTP
def retry_delay(raw,now=None):
    # Gradle often omits response headers; use a conservative two-minute delay then.
    now=now or datetime.now(timezone.utc)
    values=re.findall(r'(?im)^\s*(?:<\s*)?Retry-After\s*:\s*([^\r\n]+)\s*$',raw)
    delay=120
    for value in values:
        try:
            value=value.strip()
            n=int(value) if re.fullmatch(r'\d+',value) else (parsedate_to_datetime(value)-now).total_seconds()
            delay=max(delay,int(n)+1 if n%1 else int(n))
        except (TypeError,ValueError,OverflowError):return None
    return delay if delay<=300 else None
def has_test_results(work):
    d=Path(work)/'app/build/test-results/testDebugUnitTest'
    return d.exists() and any(d.rglob('*.xml'))
def bounded_text(path):
    if Path(path).stat().st_size>MAX_LOG:return ''
    return Path(path).read_text(errors='replace')
def run_once(work,log):
    with Path(log).open('wb') as out:
        p=subprocess.Popen(COMMAND,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        for chunk in iter(p.stdout.readline,b''):
            out.write(chunk);sys.stdout.buffer.write(chunk);sys.stdout.buffer.flush()
        return p.wait()
def execute(work,out,runner=run_once,sleep=time.sleep):
    work,out=Path(work),Path(out);out.mkdir(parents=True,exist_ok=True)
    log=out/'storage-tests.log';report=out/'dependency-retry.json'
    if log.exists() or report.exists() or has_test_results(work):raise ValueError('Storage run must start without previous results')
    code=runner(work,log)
    decision={'attempts':1,'first_exit_code':code,'retry_reason':None,'delay_seconds':0,'final_exit_code':code,'production_authorized':False}
    if code!=0:
        raw=bounded_text(log)
        if not has_test_results(work) and dependency_429(raw):
            delay=retry_delay(raw)
            if delay is not None:
                log.rename(out/'storage-tests-first-attempt.log')
                decision.update(attempts=2,retry_reason='exact_dependency_http429',delay_seconds=delay)
                print('Dependency HTTP 429 before tests; one bounded retry after',delay,'seconds',flush=True)
                sleep(delay)
                code=runner(work,log)
                decision['final_exit_code']=code
            else:decision['retry_reason']='server_delay_unavailable_or_exceeds_budget'
    report.write_text(json.dumps(decision,indent=2)+'\n')
    return code
if __name__=='__main__':sys.exit(execute(Path.cwd(),sys.argv[1]))
,s):return False
    section=s.split('* What went wrong:',1)[1].split('* Try:',1)
    if len(section)!=2:return False
    block=[x for x in section[0].splitlines() if x]
    return len(block)==6 and block[0]==TASK and block[1]==CONFIG and block[2].startswith('> Failed to transform nativeruntime-dist-compat-1.0.16.jar (org.robolectric:nativeruntime-dist-compat:1.0.16) to match attributes ') and block[3]==DOWNLOAD and block[4]==f"> Could not get resource '{URL}'." and block[5]==HTTP
def retry_delay(raw,now=None):
    # Gradle often omits response headers; use a conservative two-minute delay then.
    now=now or datetime.now(timezone.utc)
    values=re.findall(r'(?im)^\s*(?:<\s*)?Retry-After\s*:\s*([^\r\n]+)\s*$',raw)
    delay=120
    for value in values:
        try:
            value=value.strip()
            n=int(value) if re.fullmatch(r'\d+',value) else (parsedate_to_datetime(value)-now).total_seconds()
            delay=max(delay,int(n)+1 if n%1 else int(n))
        except (TypeError,ValueError,OverflowError):return None
    return delay if delay<=300 else None
def has_test_results(work):
    d=Path(work)/'app/build/test-results/testDebugUnitTest'
    return d.exists() and any(d.rglob('*.xml'))
def bounded_text(path):
    if Path(path).stat().st_size>MAX_LOG:return ''
    return Path(path).read_text(errors='replace')
def run_once(work,log):
    with Path(log).open('wb') as out:
        p=subprocess.Popen(COMMAND,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        for chunk in iter(p.stdout.readline,b''):
            out.write(chunk);sys.stdout.buffer.write(chunk);sys.stdout.buffer.flush()
        return p.wait()
def execute(work,out,runner=run_once,sleep=time.sleep):
    work,out=Path(work),Path(out);out.mkdir(parents=True,exist_ok=True)
    log=out/'storage-tests.log';report=out/'dependency-retry.json'
    if log.exists() or report.exists() or has_test_results(work):raise ValueError('Storage run must start without previous results')
    code=runner(work,log)
    decision={'attempts':1,'first_exit_code':code,'retry_reason':None,'delay_seconds':0,'final_exit_code':code,'production_authorized':False}
    if code!=0:
        raw=bounded_text(log)
        if not has_test_results(work) and dependency_429(raw):
            delay=retry_delay(raw)
            if delay is not None:
                log.rename(out/'storage-tests-first-attempt.log')
                decision.update(attempts=2,retry_reason='exact_dependency_http429',delay_seconds=delay)
                print('Dependency HTTP 429 before tests; one bounded retry after',delay,'seconds',flush=True)
                sleep(delay)
                code=runner(work,log)
                decision['final_exit_code']=code
            else:decision['retry_reason']='server_delay_unavailable_or_exceeds_budget'
    report.write_text(json.dumps(decision,indent=2)+'\n')
    return code
if __name__=='__main__':sys.exit(execute(Path.cwd(),sys.argv[1]))
