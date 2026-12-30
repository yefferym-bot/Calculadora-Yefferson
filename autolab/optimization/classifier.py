"""Conservative feedback planner from actual reconstructed bytes; never release authorization."""
import hashlib,json,re,sys,tempfile,zipfile
from pathlib import Path
from difflib import SequenceMatcher
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'promotion'))
from recipe import materialize,read,file_digest
PREFIX='app/src/main/assets/'
GRADLE='app/build.gradle'
LEVELS=('low','medium','high','critical')
ALL=['candidate-build','browser-interactions','android-smoke:29','android-smoke:33','android-smoke:35','upgrade-and-storage','release-gate','release-rehearsal']
SENSITIVE=re.compile(r'financ|finanz|invent|kardex|almac|storage|persist|database|sqlite|room|sync|connect|firebase|firestore|auth|login|backup|restore|encrypt|security|sanidad|mortal|alimento|biomas|calcul|fcr|registro|lote|water|agua|shared|common|bridge|offline|data',re.I)
# Only whole-line, same-property color literals; no selector, layout, URL, or opacity changes.
COLOR=re.compile(r'^(\s*(?:color|background-color|border-color|outline-color|fill|stroke)\s*:\s*)(#[0-9a-fA-F]{6})(\s*;\s*)$')
# Compact single-property rules with unchanged simple class/id selector and property.
COMPACT_COLOR=re.compile(r'^(\s*[.#][A-Za-z_][A-Za-z0-9_-]*(?:(?: +)?[.#][A-Za-z_][A-Za-z0-9_-]*)*\s*\{\s*(?:color|background-color|border-color|outline-color|fill|stroke)\s*:\s*)(#[0-9a-fA-F]{6})(\s*;?\s*\}\s*)
    try:a,b=old.decode('utf-8').splitlines(),new.decode('utf-8').splitlines()
    except UnicodeError:return False
    if len(a)!=len(b) or not a:return False
    changed=False
    for x,y in zip(a,b):
        if x==y:continue
        m,n=COLOR.fullmatch(x),COLOR.fullmatch(y)
        if not m or not n:m,n=COMPACT_COLOR.fullmatch(x),COMPACT_COLOR.fullmatch(y)
        if not m or not n or (m[1],m[3])!=(n[1],n[3]):return False
        changed=True
    return changed
def classify_entry(path,old,new):
    if not path.startswith(PREFIX) or not path.endswith(('.css','.js','.html')):return 'critical','unsupported_or_native'
    rel=path[len(PREFIX):]
    if SENSITIVE.search(rel):return 'critical','sensitive_or_shared_path'
    if rel.endswith('.css') and presentation_only(old,new):return 'low','literal_color_only'
    if rel.endswith('.css'):return 'medium','style_change_requires_visual_interaction'
    # JS and HTML are executable or may change application logic. Unknown modules never low risk.
    return 'high','behavior_or_markup_change'
def plan(entries,test_only,previous_version,version):
    if type(test_only) is not bool or type(previous_version) is not int or type(version) is not int or version<=previous_version:raise ValueError('Invalid candidate identity')
    items=[{'path':p,'risk':r,'reason':why} for p,(r,why) in sorted(entries.items())]
    risk=max((x['risk'] for x in items),key=LEVELS.index,default='high')
    if not items:risk='high'
    mode='integral' if test_only or risk in ('high','critical') else 'quick' if risk=='low' else 'selective'
    feedback=ALL.copy() if mode=='integral' else ['browser-interactions'] if mode=='quick' else ['candidate-build','browser-interactions','android-smoke:29','android-smoke:33','android-smoke:35']
    return {'schema_version':1,'risk':risk,'mode_recommended':mode,'changed_entries':items,'test_only':test_only,'previous_version':previous_version,'candidate_version':version,'feedback_tasks_recommended':feedback,'mandatory_before_release':ALL.copy(),'full_validation_required':True,'production_authorized':False,'signing_allowed':False,'execution_mode':'advisory_only'}
def classify(base,previous,candidate,current):
    base,previous,candidate,current=map(Path,(base,previous,candidate,current))
    if previous.read_bytes()!=current.read_bytes():raise ValueError('Previous recipe differs from approved current')
    p,c=read(previous),read(candidate)
    if p['test_only'] or c['version_code']<=p['version_code']:raise ValueError('Invalid previous/version')
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);a,b=t/'previous.zip',t/'candidate.zip'
        pp,cc=materialize(base,previous,a),materialize(base,candidate,b)
        with zipfile.ZipFile(a) as z,zipfile.ZipFile(b) as y:
            if z.namelist()!=y.namelist():raise ValueError('Archive structure changed')
            changed={n:(z.read(n),y.read(n)) for n in z.namelist() if z.read(n)!=y.read(n)}
            if GRADLE not in changed:raise ValueError('Missing version change')
            del changed[GRADLE]
            entries={n:classify_entry(n,*v) for n,v in changed.items()}
        result=plan(entries,c['test_only'],p['version_code'],c['version_code'])
        result.update(previous_source_sha256=pp['candidate_sha256'],candidate_sha256=cc['candidate_sha256'],previous_recipe_sha256=file_digest(previous),candidate_recipe_sha256=file_digest(candidate))
        return result
if __name__=='__main__':
    if len(sys.argv)!=6:raise SystemExit('base previous candidate current output')
    r=classify(*sys.argv[1:5]);Path(sys.argv[5]).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
)
def presentation_only(old,new):
    try:a,b=old.decode('utf-8').splitlines(),new.decode('utf-8').splitlines()
    except UnicodeError:return False
    if len(a)!=len(b) or not a:return False
    changed=False
    for x,y in zip(a,b):
        if x==y:continue
        m,n=COLOR.fullmatch(x),COLOR.fullmatch(y)
        if not m or not n or (m[1],m[3])!=(n[1],n[3]):return False
        changed=True
    return changed
def classify_entry(path,old,new):
    if not path.startswith(PREFIX) or not path.endswith(('.css','.js','.html')):return 'critical','unsupported_or_native'
    rel=path[len(PREFIX):]
    if SENSITIVE.search(rel):return 'critical','sensitive_or_shared_path'
    if rel.endswith('.css') and presentation_only(old,new):return 'low','literal_color_only'
    if rel.endswith('.css'):return 'medium','style_change_requires_visual_interaction'
    # JS and HTML are executable or may change application logic. Unknown modules never low risk.
    return 'high','behavior_or_markup_change'
def plan(entries,test_only,previous_version,version):
    if type(test_only) is not bool or type(previous_version) is not int or type(version) is not int or version<=previous_version:raise ValueError('Invalid candidate identity')
    items=[{'path':p,'risk':r,'reason':why} for p,(r,why) in sorted(entries.items())]
    risk=max((x['risk'] for x in items),key=LEVELS.index,default='high')
    if not items:risk='high'
    mode='integral' if test_only or risk in ('high','critical') else 'quick' if risk=='low' else 'selective'
    feedback=ALL.copy() if mode=='integral' else ['browser-interactions'] if mode=='quick' else ['candidate-build','browser-interactions','android-smoke:29','android-smoke:33','android-smoke:35']
    return {'schema_version':1,'risk':risk,'mode_recommended':mode,'changed_entries':items,'test_only':test_only,'previous_version':previous_version,'candidate_version':version,'feedback_tasks_recommended':feedback,'mandatory_before_release':ALL.copy(),'full_validation_required':True,'production_authorized':False,'signing_allowed':False,'execution_mode':'advisory_only'}
def classify(base,previous,candidate,current):
    base,previous,candidate,current=map(Path,(base,previous,candidate,current))
    if previous.read_bytes()!=current.read_bytes():raise ValueError('Previous recipe differs from approved current')
    p,c=read(previous),read(candidate)
    if p['test_only'] or c['version_code']<=p['version_code']:raise ValueError('Invalid previous/version')
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);a,b=t/'previous.zip',t/'candidate.zip'
        pp,cc=materialize(base,previous,a),materialize(base,candidate,b)
        with zipfile.ZipFile(a) as z,zipfile.ZipFile(b) as y:
            if z.namelist()!=y.namelist():raise ValueError('Archive structure changed')
            changed={n:(z.read(n),y.read(n)) for n in z.namelist() if z.read(n)!=y.read(n)}
            if GRADLE not in changed:raise ValueError('Missing version change')
            del changed[GRADLE]
            entries={n:classify_entry(n,*v) for n,v in changed.items()}
        result=plan(entries,c['test_only'],p['version_code'],c['version_code'])
        result.update(previous_source_sha256=pp['candidate_sha256'],candidate_sha256=cc['candidate_sha256'],previous_recipe_sha256=file_digest(previous),candidate_recipe_sha256=file_digest(candidate))
        return result
if __name__=='__main__':
    if len(sys.argv)!=6:raise SystemExit('base previous candidate current output')
    r=classify(*sys.argv[1:5]);Path(sys.argv[5]).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
