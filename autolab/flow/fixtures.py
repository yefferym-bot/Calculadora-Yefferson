"""Deterministic non-promotable visual fixtures. Never modify committed recipes."""
import base64,hashlib,json,os,sys,zipfile
from pathlib import Path
NORMAL='autolab/optimization-3'
FIXTURES={
'autolab/validation-quick':{'mode':'quick','risk':'low','path':'app/src/main/assets/ui/intro/intro.css','old':'#yb-ob .yb-welcome-sc .yb-welcome-fb .yb-welcome-ey{fill:#073b4c}','new':'#yb-ob .yb-welcome-sc .yb-welcome-fb .yb-welcome-ey{fill:#083c4d}','before':'730eac40e1a5fc2622574adc687ae069265963929c8c90a2692b1eba76ea262f','after':'91a230afb436119a07578cf2a1bf29839e51e01fcdc9d23a57c851b65263ecee'},
'autolab/validation-selective':{'mode':'selective','risk':'medium','path':'app/src/main/assets/ui/menu/bottom-nav.css','old':'#bottomNav .nav-ico svg{display:block;width:25px;height:25px;','new':'#bottomNav .nav-ico svg{display:block;width:24px;height:24px;','before':'c496b4621023989e611eabaf4745774b60b2539d6b2a9506df28c08f7c7187c4','after':'900911b5fce8aef1f1e2d2c4ccebee8e6bdf8590d744838a3e7aa151115bfd3a'}}
BASE='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def branch():
    ref=os.environ['GITHUB_REF'];require(ref.startswith('refs/heads/'),'Wrong ref')
    name=ref[len('refs/heads/'):]
    require(name in {NORMAL,*FIXTURES} and os.environ['GITHUB_RUN_ATTEMPT']=='1','Wrong branch/attempt')
    return name
def prepare(root):
    root=Path(root);name=branch()
    if name==NORMAL:return None
    f=FIXTURES[name];base=root/'Calculadora-Yefferson-Proyecto.zip'
    require(sha(base.read_bytes())==BASE,'Fixture base changed')
    with zipfile.ZipFile(base) as z:
        require(z.testzip() is None,'Fixture ZIP CRC')
        old=z.read(f['path'])
    require(sha(old)==f['before'] and old.count(f['old'].encode())==1,'Fixture original mismatch')
    new=old.replace(f['old'].encode(),f['new'].encode())
    require(sha(new)==f['after'],'Fixture result mismatch')
    p=root/'autolab/reusable/candidate.json'
    recipe={'schema_version':1,'base_sha256':BASE,'version_code':162,'version_name':'4.16.100','test_only':True,'changes':[{'path':f['path'],'before_sha256':f['before'],'after_sha256':f['after'],'content_base64':base64.b64encode(new).decode()}]}
    raw=(json.dumps(recipe,indent=2)+'\n').encode();p.write_bytes(raw)
    return {'branch':name,'mode':f['mode'],'risk':f['risk'],'path':f['path'],'recipe_sha256':sha(raw),'fixture_only':True}
def fixture_mode(d,f,request):
    require(f['branch'] in FIXTURES and f['mode']==FIXTURES[f['branch']]['mode'] and request=={'schema_version':1,'requested_mode':'auto'},'Wrong fixture context')
    require(d['test_only'] is True and d['mode_recommended']=='integral' and d['production_authorized'] is False and d['signing_allowed'] is False and d['full_validation_required'] is True,'Fixture must remain non-promotable')
    require(d['risk']==f['risk']==FIXTURES[f['branch']]['risk'] and d['candidate_recipe_sha256']==f['recipe_sha256'] and len(d['changed_entries'])==1 and d['changed_entries'][0]['path']==f['path']==FIXTURES[f['branch']]['path'] and d['changed_entries'][0]['risk']==f['risk'],'Fixture classification mismatch')
    return f['mode']
if __name__=='__main__':prepare(sys.argv[1])
