"""Offline regression test of the public-only environment probe. Requires PyYAML, bash, jq."""
import json, os, subprocess, tempfile, pathlib, yaml, hashlib
p=pathlib.Path(__file__).resolve().parents[2]/'.github/workflows/autolab-security-probe.yml'
raw=p.read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='465cee3b47edd490f4d215014506189d70a39d33'
w=yaml.load(raw,Loader=yaml.BaseLoader)
assert list(w['on'])==['workflow_dispatch'] and w['permissions']=={}
assert list(w['jobs'])==['write-public-probe','verify-public-probe']
assert w['jobs']['verify-public-probe']['needs']=='write-public-probe'
for j in w['jobs'].values():
    assert j['environment']=='truchapp-production' and "github.ref == 'refs/heads/main'" in j['if'] and "inputs.confirm == 'PROBE'" in j['if']
    assert len(j['steps'])==1 and 'uses' not in j['steps'][0]
import re
assert set(re.findall(r'secrets\.([A-Z0-9_]+)',raw.decode()))=={'AUTOLAB4_PROBE_ADMIN','AUTOLAB4_ENV_PROBE_20261231'}
writer=w['jobs']['write-public-probe']['steps'][0]['run']; verify=w['jobs']['verify-public-probe']['steps'][0]['run']
mock='''#!/usr/bin/python3
import os,sys,json,pathlib
p=pathlib.Path(os.environ['MOCK_STATE']); mode=os.environ['MOCK_MODE']; args=sys.argv[1:]; endpoint='repos/yefferym-bot/Calculadora-Yefferson/environments/truchapp-production'
if args==['api',endpoint]:
 if mode=='api_failure':sys.exit(1)
 print(json.dumps({'name':'truchapp-production','deployment_branch_policy':{'custom_branch_policies':mode!='unrestricted','protected_branches':False}}))
elif args==['api',endpoint+'/deployment-branch-policies?per_page=100']:
 r=[{'name':'main','type':'branch'}]
 if mode=='extra_branch':r.append({'name':'dev','type':'branch'})
 if mode=='wrong_branch':r=[{'name':'develop','type':'branch'}]
 print(json.dumps({'total_count':len(r),'branch_policies':r}))
elif args==['api',endpoint+'/secrets?per_page=100']:
 s=['AUTOLAB4_PROBE_ADMIN']
 if mode=='existing' or (p.exists() and mode!='partial'):s.append('AUTOLAB4_ENV_PROBE_20261231')
 if mode=='unexpected_secret':s.append('OTHER')
 print(json.dumps({'total_count':len(s),'secrets':[{'name':n} for n in s]}))
elif args==['secret','set','AUTOLAB4_ENV_PROBE_20261231','--repo','yefferym-bot/Calculadora-Yefferson','--env','truchapp-production']:
 assert sys.stdin.read()=='AUTOLAB4_PUBLIC_TRANSPORT_PROBE_V1'
 if mode=='write_failure':sys.exit(1)
 p.write_text('write')
else:raise AssertionError(args)
'''
base=dict(GITHUB_REPOSITORY='yefferym-bot/Calculadora-Yefferson',GITHUB_REF='refs/heads/main',GITHUB_REF_PROTECTED='true',GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_RUN_ATTEMPT='1',GH_TOKEN='dummy-test-token')
cases=[('success',{},True,True),('unrestricted',{},False,False),('extra_branch',{},False,False),('wrong_branch',{},False,False),('existing',{},False,False),('unexpected_secret',{},False,False),('api_failure',{},False,False),('write_failure',{},False,False),('partial',{},False,True),('wrong_ref',{'GITHUB_REF':'refs/heads/dev'},False,False),('wrong_repo',{'GITHUB_REPOSITORY':'other/repo'},False,False),('not_protected',{'GITHUB_REF_PROTECTED':'false'},False,False),('wrong_event',{'GITHUB_EVENT_NAME':'push'},False,False),('retry',{'GITHUB_RUN_ATTEMPT':'2'},False,False),('empty_token',{'GH_TOKEN':''},False,False)]
for mode,changes,ok,wrote in cases:
 with tempfile.TemporaryDirectory() as tmp:
  d=pathlib.Path(tmp); (d/'gh').write_text(mock);(d/'gh').chmod(0o700);state=d/'state'
  env={**os.environ,**base,**changes,'PATH':str(d)+':'+os.environ['PATH'],'MOCK_STATE':str(state),'MOCK_MODE':mode}
  r=subprocess.run(['bash','-c',writer],env=env,capture_output=True,text=True,timeout=15)
  assert (r.returncode==0)==ok and state.exists()==wrote,(mode,r.returncode,r.stdout,r.stderr,state.exists())
  assert 'dummy-test-token' not in r.stdout+r.stderr
  print('PASS',mode)
for name,changes,ok in [('verified',{'PUBLIC_PROBE':'AUTOLAB4_PUBLIC_TRANSPORT_PROBE_V1'},True),('absent',{'PUBLIC_PROBE':''},False),('different',{'PUBLIC_PROBE':'different'},False),('verify_wrong_branch',{'PUBLIC_PROBE':'AUTOLAB4_PUBLIC_TRANSPORT_PROBE_V1','GITHUB_REF':'refs/heads/dev'},False)]:
 r=subprocess.run(['bash','-c',verify],env={**os.environ,**base,**changes},capture_output=True,text=True,timeout=15);assert (r.returncode==0)==ok,name; print('PASS',name)
print('19/19 mock cases; no network, no real secret, no APK')
