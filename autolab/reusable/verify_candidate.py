"""Verify the same-run candidate ZIP and APK before running the lab."""
import hashlib, json, os, stat, sys, zipfile
from pathlib import Path, PurePosixPath

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main(build, dest, report):
    build, dest, report = map(Path, (build, dest, report))
    r = json.loads((build/'build-report.json').read_text())
    candidate = build/'candidate-NO-INSTALAR.zip'
    apk = build/'TruchApp-AutoLab-debug-NO-INSTALAR.apk'
    assert r['commit'] == os.environ['GITHUB_SHA']
    assert r['run_id'] == int(os.environ['GITHUB_RUN_ID']) and os.environ['GITHUB_RUN_ATTEMPT'] == '1'
    assert r['packaged_candidate_verified'] is True and r['release'] is False
    assert r['wrong_base_rejected'] is True
    assert digest(candidate.read_bytes()) == r['candidate_sha256']
    assert digest(apk.read_bytes()) == r['apk_sha256']
    with zipfile.ZipFile(candidate) as z, zipfile.ZipFile(apk) as a:
        assert z.testzip() is None and a.testzip() is None
        assert len(z.infolist()) == r['entries']
        seen=set()
        for i in z.infolist():
            name=i.filename
            assert name and name not in seen and not PurePosixPath(name).is_absolute()
            assert '\\' not in name and ':' not in name and '\x00' not in name
            assert not any(x in ('', '.', '..') for x in name.rstrip('/').split('/'))
            assert not stat.S_ISLNK(i.external_attr >> 16)
            seen.add(name)
        js=z.read('app/src/main/assets/ui/menu/bottom-nav.js')
        assert js == a.read('assets/ui/menu/bottom-nav.js')
        assert digest(js) == r['candidate_js_sha256']
        assert dest.is_dir() and not any(dest.iterdir())
        z.extractall(dest)
    report.write_text(json.dumps(r, indent=2)+'\n', encoding='utf-8')
    print('Exact candidate ZIP and APK verified:',r['candidate_sha256'],r['apk_sha256'])

if __name__ == '__main__':
    main(*sys.argv[1:])
