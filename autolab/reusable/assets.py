"""Bind generated WebView assets to APKs, allowing only the known debug diagnostic difference."""
import hashlib,json,sys,zipfile
from pathlib import Path
from recipe import require,ASSET
def digest(b):return hashlib.sha256(b).hexdigest()
def generated(path):
    return {'assets/'+p.relative_to(path).as_posix():digest(p.read_bytes()) for p in path.rglob('*') if p.is_file()}
def apk_assets(apk):
    with zipfile.ZipFile(apk) as z:
        require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),'APK CRC')
        return {n:digest(z.read(n)) for n in z.namelist() if n.startswith('assets/') and not n.endswith('/')}
def check(apk,path):
    expected=generated(Path(path));actual=apk_assets(Path(apk))
    require(expected and all(actual.get(n)==h for n,h in expected.items()),'Generated assets differ from APK')
    return expected
if __name__=='__main__':
    apk,path,out=sys.argv[1:];Path(out).write_text(json.dumps(check(apk,path),sort_keys=True,indent=2)+'\n')
