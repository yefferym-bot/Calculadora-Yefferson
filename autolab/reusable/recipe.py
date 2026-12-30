"""Cumulative, hash-checked web asset replacements over an immutable base ZIP."""
import base64,hashlib,json,os,re,shutil,sys,tempfile,zipfile
from pathlib import Path
from apply_zip_patch import apply_patch,require,digest,file_digest
ROOT=Path(__file__).resolve().parent
BASE='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
ASSET='app/src/main/assets/'
GRADLE='app/build.gradle'
def read(p):return json.loads(Path(p).read_text())
def validate(r):
    require(set(r)=={'schema_version','base_sha256','version_code','version_name','test_only','changes'} and r['schema_version']==1 and r['base_sha256']==BASE,'Invalid recipe')
    require(type(r['version_code']) is int and 161<=r['version_code']<=2100000000 and isinstance(r['version_name'],str) and re.fullmatch(r'[0-9]+(?:\.[0-9]+){2,3}',r['version_name']) is not None and type(r['test_only']) is bool,'Invalid version or scope')
    require(isinstance(r['changes'],list) and len(r['changes'])<=39,'Too many replacements')
    for c in r['changes']:
        path=c['path'];require(path.startswith(ASSET) and path.endswith(('.js','.css','.html')) and path!=ASSET+'ui/shared/storage-boot.js','Unsupported replacement: '+path)
    require(len({c['path'] for c in r['changes']})==len(r['changes']),'Duplicate replacement')
    require(r['version_code']>161 or (not r['changes'] and r['version_name']=='4.16.99'),'Version 161 is immutable')
def materialize(base,recipe,out):
    base,recipe,out=map(Path,(base,recipe,out));r=read(recipe);validate(r)
    require(file_digest(base)==BASE,'Base ZIP changed')
    with zipfile.ZipFile(base) as z:
        old=z.read(GRADLE)
        require(old.count(b'versionCode 161')==1 and old.count(b"versionName '4.16.99'")==1,'Unexpected Gradle')
        new=old.replace(b'versionCode 161',f"versionCode {r['version_code']}".encode()).replace(b"versionName '4.16.99'",f"versionName '{r['version_name']}'".encode())
    changes=list(r['changes'])
    if new!=old:changes.append({'path':GRADLE,'before_sha256':digest(old),'after_sha256':digest(new),'content_base64':base64.b64encode(new).decode()})
    require(not out.exists(),'Output already exists')
    if changes:
        with tempfile.TemporaryDirectory() as d:
            patch=Path(d)/'patch.json';patch.write_text(json.dumps({'schema_version':1,'base_sha256':BASE,'changes':changes}))
            report=apply_patch(base,patch,out)
    else:
        shutil.copyfile(base,out);report={'base_sha256':BASE,'candidate_sha256':file_digest(out),'entries':418,'changed':[],'crc':'pass','output_bytes':out.stat().st_size}
    with zipfile.ZipFile(out) as z:
        require(z.testzip() is None and len(z.infolist())==418,'Candidate CRC or entries')
        report['candidate_js_sha256']=digest(z.read(ASSET+'ui/menu/bottom-nav.js'))
    report.update(recipe_sha256=file_digest(recipe),version_code=r['version_code'],version_name=r['version_name'],test_only=r['test_only'])
    return report
def pair(base,previous,current,out):
    out=Path(out);out.mkdir(exist_ok=True)
    p,c=read(previous),read(current);validate(p);validate(c)
    require(not p['test_only'] and c['version_code']>p['version_code'],'Candidate must increase previous approved version')
    a=materialize(base,previous,out/'previous.zip');b=materialize(base,current,out/'candidate-NO-INSTALAR.zip')
    with zipfile.ZipFile(out/'previous.zip') as x,zipfile.ZipFile(out/'candidate-NO-INSTALAR.zip') as y:
        delta=[n for n in x.namelist() if x.read(n)!=y.read(n)]
    b.update(previous_recipe_sha256=a['recipe_sha256'],previous_source_sha256=a['candidate_sha256'],previous_version_code=a['version_code'],delta_paths=delta,commit=os.environ['GITHUB_SHA'],run_id=int(os.environ['GITHUB_RUN_ID']))
    require(GRADLE in delta,'Version not increased')
    # Genuine rejected reconstruction: wrong base hash cannot produce a ZIP.
    with tempfile.TemporaryDirectory() as t:
        bad=Path(t)/'bad.json';bad.write_text(json.dumps({**c,'base_sha256':'0'*64}))
        target=Path(t)/'bad.zip'
        try:materialize(base,bad,target)
        except ValueError:require(not target.exists(),'Rejected recipe created output')
        else:raise ValueError('Invalid base accepted')
    b['wrong_base_rejected']=True
    (out/'transfer.json').write_text(json.dumps(b,indent=2)+'\n')
    return b
if __name__=='__main__':
    print(json.dumps(pair(*sys.argv[1:]),indent=2))
