"""Deterministic experimental 163 recipe. Never change the approved base ZIP."""
import base64, hashlib, json, sys, zipfile
from pathlib import Path
BASE='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
PREFIX='app/src/main/assets/ui/'
EXPECTED='cd2b009f18655eb32af742dfb2a07ea9bd9e77d0bb4b02080e833e2f726a67f6'
PATCHES={
'dashboard/dashboard.js':[
("  function render(){\n    const root=document.getElementById('dashboardRoot');if(!root || dialog)return;", "  let lastMarkup=null,lastHome=null;\n  function render(reuse=false){\n    const root=document.getElementById('dashboardRoot');if(!root || dialog)return;"),
('    root.innerHTML='+chr(96)+'<div class="op-home home125">','    const markup='+chr(96)+'<div class="op-home home125">'),
('    opened.forEach(([id,isOpen])=>', '''    // Re-entering an unchanged, read-only view needs no DOM replacement. Explicit
    // renders still refresh all content. Preserve form reset and live announcements.
    if(reuse===true&&lastMarkup===markup&&root.firstElementChild===lastHome&&root.children.length===1&&!root.querySelector('input,textarea,[contenteditable]')&&!root.querySelector('#opAnnouncement')?.textContent)return;
    root.innerHTML=markup;lastMarkup=markup;lastHome=root.firstElementChild;
    opened.forEach(([id,isOpen])=>'''),
('  window.renderDashboard=()=>{if(!ready)init();else render();};','  window.renderDashboard=()=>{if(!ready)init();else render(true);};'),
],
'lotes/lotes.js':[
('  let lotListScrollRoot = null;','  let lotListScrollRoot = null;\n  let lotListScreen = null;'),
('''    if (!header || !lotListScrollRoot || !header.getClientRects().length) return;
    const top = lotListScrollRoot.getBoundingClientRect().top + lotListScrollRoot.clientTop + (parseFloat(getComputedStyle(lotListScrollRoot).paddingTop) || 0);
    header.classList.toggle('is-stuck', lotListScrollRoot.scrollTop > 0 && header.getBoundingClientRect().top <= top + 1);''','''    if (!header || !lotListScrollRoot || !lotListScreen?.classList.contains('active')) return;
    if (lotListScrollRoot.scrollTop <= 0) { if (header.classList.contains('is-stuck')) header.classList.remove('is-stuck'); return; }
    if (!header.getClientRects().length) return;
    const top = lotListScrollRoot.getBoundingClientRect().top + lotListScrollRoot.clientTop + (parseFloat(getComputedStyle(lotListScrollRoot).paddingTop) || 0);
    const stuck = header.getBoundingClientRect().top <= top + 1;
    if (header.classList.contains('is-stuck') !== stuck) header.classList.toggle('is-stuck', stuck);'''),
('    if (!lotListPinFrame) lotListPinFrame = requestAnimationFrame(updateLotListPin);',"    if (lotListScreen?.classList.contains('active') && !lotListPinFrame) lotListPinFrame = requestAnimationFrame(updateLotListPin);"),
("    if (!lotListScrollRoot) return;\n    lotListScrollRoot.addEventListener('scroll', scheduleLotListPin, { passive: true });", "    lotListScreen = $(rootId)?.closest('.screen');\n    if (!lotListScrollRoot || !lotListScreen) return;\n    lotListScrollRoot.addEventListener('scroll', scheduleLotListPin, { passive: true });\n    if (typeof MutationObserver === 'function') new MutationObserver(scheduleLotListPin).observe(lotListScreen, {attributes:true,attributeFilter:['class']});"),
],
}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def generate(base, prior, out):
    base,prior,out=map(Path,(base,prior,out));require(sha(base.read_bytes())==BASE,'Wrong immutable base')
    previous=json.loads(prior.read_text())
    require(previous['base_sha256']==BASE and previous['test_only'] is True and previous['version_code'] in (162,163),'Wrong candidate seed')
    changes=[x for x in previous['changes'] if x['path']==PREFIX+'menu/bottom-nav.js']
    require(len(changes)==1 and changes[0]['before_sha256']=='f5aa17f41b8aec66312c407eb6fa81a97f8efd22ecb197d158b37fee90219607' and changes[0]['after_sha256']=='da37e4bdb5f5a5d59fc148070ba57bbc26cb894297bbe3bcd6f933f2604947da' and changes[0].get('append_utf8')=='\n/* AutoLab reusable pipeline rehearsal: no functional change. */\n','Wrong cumulative seed')
    with zipfile.ZipFile(base) as z:
        require(z.testzip() is None,'Base CRC')
        for name,edits in PATCHES.items():
            path=PREFIX+name;old=z.read(path);new=old
            for a,b in edits:
                a,b=a.encode(),b.encode();require(new.count(a)==1,'Unexpected patch anchor: '+name);new=new.replace(a,b,1)
            require(new!=old,'No change: '+name)
            changes.append({'path':path,'before_sha256':sha(old),'after_sha256':sha(new),'content_base64':base64.b64encode(new).decode('ascii')})
    candidate={'schema_version':1,'base_sha256':BASE,'version_code':163,'version_name':'4.16.101','test_only':True,'changes':changes}
    raw=json.dumps(candidate,indent=2)+'\n'
    require(sha(raw.encode())==EXPECTED,'Recipe differs from locally reviewed candidate')
    if previous['version_code']==163:require(prior.read_text()==raw,'Generated recipe mismatch')
    out.write_text(raw);print('Experimental recipe:',sha(raw.encode()),[(c['path'],c['after_sha256']) for c in changes])
    return candidate
if __name__=='__main__':generate(*sys.argv[1:])
