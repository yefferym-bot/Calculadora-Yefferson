"""Read-only same-run storage failure evidence; never return unverified logs."""
import re,subprocess,tempfile,zipfile,hashlib
from pathlib import Path
from evidence import dt,REPO,REPO_ID,require,valid_zip
NAME='AutoLab-upgrade-and-storage-evidence'
STEP='Run unchanged storage tests and build two test versions'
LIMIT=2_000_000
def select(data,j,run,commit,branch):
    require(j['name']=='upgrade-and-storage' and j['status']=='completed' and j['conclusion']=='failure' and j['run_id']==run and j['head_sha']==commit and j['run_attempt']==1,'Wrong storage producer')
    require(any(s['name']==STEP and s['conclusion']=='failure' for s in j['steps']),'Wrong failing step')
    require(data['total_count']==len(data['artifacts']),'Incomplete artifact listing')
    rows=[a for a in data['artifacts'] if a['name']==NAME];require(len(rows)==1,'Missing or ambiguous storage evidence')
    a=rows[0];r=a['workflow_run']
    require(r['id']==run and r['head_sha']==commit and r['head_branch']==branch and r['repository_id']==r['head_repository_id']==REPO_ID,'Wrong artifact origin')
    require(a['expired'] is False and dt(j['started_at'])<=dt(a['created_at'])<=dt(j['completed_at']),'Wrong artifact window')
    require(type(a['size_in_bytes']) is int and 0<a['size_in_bytes']<=LIMIT and re.fullmatch(r'sha256:[0-9a-f]{64}',a['digest'] or ''),'Missing digest or oversized archive')
    return a
def inspect(path,a):
    p=Path(path)
    require(p.stat().st_size==a['size_in_bytes'] and 'sha256:'+hashlib.sha256(p.read_bytes()).hexdigest()==a['digest'],'Archive digest mismatch')
    with zipfile.ZipFile(p) as z:
        require(sum(x.file_size for x in z.infolist())<=LIMIT,'Oversized log archive');valid_zip(z)
        require('storage-report.json' not in z.namelist(),'Storage tests already passed; do not diagnose later failure from prior log')
        n='storage-tests.log';require(n in z.namelist() and z.getinfo(n).file_size<=LIMIT,'Missing bounded storage log')
        raw=z.read(n).decode(errors='replace')
    # Prefer complete failure section and first exception; retain bounded tail if no Gradle section.
    if 'FAILURE: Build failed with an exception.' in raw:
        raw=raw[raw.index('FAILURE: Build failed with an exception.'):]
    lines=raw.splitlines()[:2000]
    while sum(map(len,lines))>400000:lines=lines[:len(lines)//2]
    return lines
def storage_excerpt(j,run,commit,branch,api):
    try:
        a=select(api(f'/actions/runs/{run}/artifacts?per_page=100'),j,run,commit,branch)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'storage.zip'
            with p.open('wb') as f:subprocess.run(['gh','api',f"/repos/{REPO}/actions/artifacts/{a['id']}/zip"],stdout=f,stderr=subprocess.DEVNULL,check=True,timeout=30)
            result=inspect(p,a)
        return result,{'scope':'verified_storage_artifact','artifact_id':a['id'],'digest':a['digest']}
    except (ValueError,KeyError,TypeError,OSError,zipfile.BadZipFile,subprocess.SubprocessError):
        return [],{'scope':'storage_artifact_unavailable_or_invalid'}
