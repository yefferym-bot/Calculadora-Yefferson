"""Reconstruct exact user-approved visual patch 164, from immutable 161."""
import base64,hashlib,json,sys,zipfile,tempfile
from pathlib import Path
BASE='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
SOURCE='3dd20486b5a374d2b06178e7a02c5c794158b03c733ff547439a6f39b575fbb9'
RECIPE='34a35c3c41786dff6485a5319b44ff01b441ae34ad1887ac144c62c6de7811ca'
PREFIX='app/src/main/assets/ui/lotes/'
ALLOC='''
/* TruchApp 164 — contraste aprobado en muestra Alimentación V4. Solo presentación. */

html:not([data-theme="dark"]) .laSummary{--la-line:#9fbdb1;--la-muted:#405f54;--la-ink:#173e35;border-width:1.3px}
html:not([data-theme="dark"]) .laSummary .laStats>div{border-color:#a8c2b8;border-width:1.3px}
html:not([data-theme="dark"]) .laSummary .laHeading span,html:not([data-theme="dark"]) .laSummary .laStats small{color:#405f54;font-weight:450}
html:not([data-theme="dark"]) .laSummary .laButton:not(.secondary){background:#176e62;font-weight:750}
html:not([data-theme="dark"]) .laSummary .laButton:not(.secondary):active{background:#104e47}
html:not([data-theme="dark"]) .laDialog{--la-line:#a2beb3;--la-muted:#405f54;--la-ink:#173e35}
html:not([data-theme="dark"]) .laListDialog{--bag-muted:#405f54;--bag-line:#a7c0b7;--bag-brand:#176e62}
html:not([data-theme="dark"]) .laListDialog .laList{border-color:var(--bag-line);border-width:1.3px}

'''
PREMIUM='''
/* TruchApp 164 — contraste aprobado en muestra Alimentación V4. Solo presentación. */
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfPlan,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfCard{border-color:#9ebbb0;border-width:1.3px}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfHero p,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfPlan>p,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfPlanStats span,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfSectionHead p,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfFacts span,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfStockStats span,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfStockStats small,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfScenario,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfGlobal p,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfGlobal small,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfBatches small,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfEmpty,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfHistoryRow time,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfHistoryRow>span,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfGuide p{color:#405d52;font-weight:450}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfFootnote{color:#405d52!important;font-weight:450}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfEyebrow,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfSelectLabel,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfBatchesTitle{color:#345b4d}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfMode,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfGlobal,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion #lotFeedProduct{border-color:#a7c0b7}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfPlanStats>div+div,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfStockStats>div+div,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfPlan .lfActions,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfPlan .lfActions button+button,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfFacts>div,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfBatches>div,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfHistoryRow,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfGuide a{border-color:#b4c9bf}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfNotice{border-color:#cbb578;color:#68501f}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfNotice .textbtn{color:#68501f}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion .lfPlan .lfActions button{color:#17675b}
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion button:focus-visible,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion summary:focus-visible,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion input:focus-visible,
html:not([data-theme="dark"]) #detailPanel #pane-alimentacion select:focus-visible{outline:2px solid #107b6a;outline-offset:2px}
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard{--s1-ink:#173d34;--s1-muted:#405e53;--s1-line:#a7c0b7;--s1-soft:#edf6f3;--pv3-label:#405e53;--pv82-title:#173f36;--v-missing:#50655e;--pv-shadow:0 3px 13px #183f3510;border-color:#9ebbb0;border-width:1.3px}
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .s1metric small,
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .pvCopy small,
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .s1note,
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .s2coverage p,
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .s2coverageRow>div:first-child,
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .s2check span{color:#405e53;font-weight:450}
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .s2state[data-tone=missing]{color:#4d615b}
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .s2state[data-tone=warn]{color:#865611}
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard .s1panel{border-color:#a7c0b7}
html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard button:focus-visible,html:not([data-theme="dark"]) #detailPanel #pane-resumen #feedingEfficiencyCard summary:focus-visible{outline:2px solid #107b6a;outline-offset:2px}

'''
FOOD='''
/* TruchApp 164: V4 contrast for the existing native food-lot view. */
html:not([data-theme="dark"]){--mu:#405f54;--line:#a7c0b7}
html:not([data-theme="dark"]) .card{border-color:#9ebbb0;border-width:1.3px}
html:not([data-theme="dark"]) .warn{border-color:#cbb578;color:#68501f}
'''
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def generate(root):
    root=Path(root);base=root/'Calculadora-Yefferson-Proyecto.zip';out=root/'autolab/reusable/candidate.json'
    require(sha(base.read_bytes())==BASE,'Immutable base mismatch')
    specs={
     'detail/index.html':('85e882daf83f78c0b80d3f8f5a6d7ca0fcc61a70800bfcb3e0d76eb20ea0e36f','920cdcbf89c5aa1743c7a1753d3397dbafed9a5d72f9372b6b871cd6beea39ed'),
     'allocations/allocation.css':('a0ba260bf865f7e63f4f18475bf83cfa0c6f4babb703a1e93bf3ee8dc8f478c0','b21fe2cd09def5ebd24f5b493d9b98da9d1338006d4c678cecb11461bb4f0436'),
     'allocations/food-lot.html':('a29df588d91168d49638efc8459034cd27481dba1cfe871c2bf90499e7688b78','cf9b2382820195eac244b94e2045466063303fdc6c67e64dceaa1f9277f906fb'),
     'detail/premium.css':('326248856ab88a0f4059956eef4755a3936382102d1d334b539e85d7deb6f866','0bbf3c7f70a207e3696b840fb87d3e0459c4acdc32db29ee78f79aec329eb9eb')}
    changes=[]
    with zipfile.ZipFile(base) as z:
        require(z.testzip() is None and len(z.namelist())==418,'Base archive')
        for name,(before,after) in specs.items():
            path=PREFIX+name;old=z.read(path);require(sha(old)==before,'Original asset '+name)
            if name=='detail/index.html':
                a=b'<div class="s1panel" id="s1capacity"></div></details></section>\n    <section class="s1section pvCard">'
                require(old.count(a)==1,'Efficiency anchor')
                new=old.replace(a,a.replace(b'<section class=',b'<section id="feedingEfficiencyCard" class='),1)
            elif name=='allocations/food-lot.html':
                a=b'\n</style></head><body>';require(old.count(a)==1,'Food style anchor')
                new=old.replace(a,b'\n'+FOOD.encode()+a[1:],1)
            else:new=old+(ALLOC if name.startswith('allocations') else PREMIUM).encode()
            require(sha(new)==after,'Approved asset differs: '+name+' '+sha(new))
            changes.append({'path':path,'before_sha256':before,'after_sha256':after,**({'append_utf8':new[len(old):].decode()} if new.startswith(old) else {'content_base64':base64.b64encode(new).decode()})})
    raw=(json.dumps({'schema_version':1,'base_sha256':BASE,'version_code':164,'version_name':'4.16.102','test_only':False,'changes':changes},indent=2)+'\n').encode()
    require(sha(raw)==RECIPE,'Approved recipe mismatch '+sha(raw))
    out.write_bytes(raw)
    sys.path.insert(0,str(root/'autolab/reusable'))
    from recipe import materialize
    with tempfile.TemporaryDirectory() as t:
        report=materialize(base,out,Path(t)/'candidate.zip')
        require(report['candidate_sha256']==SOURCE,'Exact source ZIP mismatch')
    print('Exact approved 164 reconstructed',SOURCE,RECIPE)
if __name__=='__main__':generate(sys.argv[1])
