"""Deliver only a same-run approved debug package and a mobile-friendly offline panel."""
import copy, hashlib, html, json, os, shutil, sys, tempfile, zipfile
from pathlib import Path
def require(ok,message):
    if not ok: raise ValueError(message)
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def authorize(g,b,commit,run):
    require(g['status']=='passed' and g['laboratory_allowed'] is True,'No laboratory approval')
    require(g['release_allowed'] is False and g['main_merge_allowed'] is False and b['release'] is False,'Production not allowed')
    require(g['gate_commit']==b['commit']==commit and g['lab_run']==run,'Gate is stale or belongs to another run')
    require(g['candidate_sha256']==b['candidate_sha256'] and g['apk_sha256']==b['apk_sha256'],'Gate hash mismatch')
    require(g['environments']==4 and g['interactions']==52 and len(g['negative_tests'])==11,'Incomplete approval')
def negative(g,b,commit,run):
    cases=[('no approval',{'laboratory_allowed':False}),('stale gate',{'lab_run':run+1}),('wrong candidate',{'candidate_sha256':'0'*64}),('production requested',{'release_allowed':True})]
    for name,change in cases:
        try: authorize({**g,**change},b,commit,run)
        except ValueError: pass
        else: raise ValueError('Delivery accepted invalid gate: '+name)
    return len(cases)
def main(approved,build,out):
    approved,build,out=map(Path,(approved,build,out))
    g=read(approved/'gate.json');b=read(build/'build-report.json')
    commit=os.environ['GITHUB_SHA'];run=int(os.environ['GITHUB_RUN_ID'])
    authorize(g,b,commit,run)
    tests=negative(g,b,commit,run)
    out.mkdir(exist_ok=False)
    for filename,key in [('candidate-NO-INSTALAR.zip','candidate_sha256'),('TruchApp-AutoLab-debug-NO-INSTALAR.apk','apk_sha256')]:
        src=build/filename
        require(sha(src)==g[key],'Wrong file: '+filename)
        with zipfile.ZipFile(src) as z: require(z.testzip() is None,'Corrupt file')
        shutil.copyfile(src,out/filename)
        require(sha(out/filename)==g[key],'Copy verification failed')
    for name in ['gate.json','diagnosis.json','recovery.json','android-29.json','android-33.json','android-35.json','browser.json']:
        shutil.copyfile(approved/name,out/name)
    for name in ['build-report.json','transfer.json','signature-check.txt','gradle.log']:
        shutil.copyfile(build/name,out/name)
    url=f'https://github.com/{os.environ["GITHUB_REPOSITORY"]}/actions/runs/{run}'
    manifest={'status':'laboratory_delivery_approved','run_id':run,'commit':commit,'run_url':url,
         'candidate_sha256':g['candidate_sha256'],'apk_sha256':g['apk_sha256'],'release_allowed':False,
         'main_merge_allowed':False,'delivery_negative_tests':tests,'gate_negative_tests':len(g['negative_tests']),
         'environments':g['environments'],'interactions':g['interactions'],'artifact_retention_days':7}
    (out/'delivery.json').write_text(json.dumps(manifest,indent=2)+'\n')
    d=read(approved/'diagnosis.json')
    rows=''.join(f"<tr><td>API {int(x['api'])}</td><td>13/13</td><td>{float(x['jank_pct']):.1f}%</td><td>{int(x['p95_ms'])} ms</td></tr>" for x in d['android'])
    rows+='<tr><td>Chromium</td><td>13/13</td><td>—</td><td>—</td></tr>'
    panel=f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TruchApp AutoLab</title>
<style>body{{margin:0;background:#f4f7f6;color:#163c36;font:16px system-ui}}main{{max-width:760px;margin:auto;padding:20px}}header,section{{background:white;border:1px solid #dce7e2;border-radius:16px;padding:18px;margin-bottom:12px}}h1,h2{{margin:0 0 12px}}h1{{font-size:25px}}h2{{font-size:18px}}.ok{{color:#087858;font-weight:700}}.warn{{color:#9a3412}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{padding:9px 4px;border-bottom:1px solid #ddd;text-align:left}}code{{overflow-wrap:anywhere;font-size:12px}}a{{color:#056a59}}small{{color:#42534f}}</style>
<main><header><small>TRUCHAPP / AUTOLAB 2.0</small><h1>Entrega de laboratorio</h1><p class="ok">Aprobada: 4 entornos · 52 interacciones</p><p class="warn">No instalar. Producción y fusión en main bloqueadas.</p><a href="{html.escape(url)}">Ejecución GitHub {run}</a></header>
<section><h2>Resultados funcionales y rendimiento</h2><table><thead><tr><th>Entorno</th><th>Casos</th><th>Jank</th><th>P95</th></tr></thead><tbody>{rows}</tbody></table><p><small>Mediciones diagnósticas en emuladores; no certifican fluidez ni dispositivos físicos.</small></p></section>
<section><h2>Identidad del candidato</h2><p>Commit<br><code>{html.escape(commit)}</code></p><p>ZIP SHA-256<br><code>{g['candidate_sha256']}</code></p><p>APK SHA-256<br><code>{g['apk_sha256']}</code></p></section>
<section><h2>Archivos y evidencias</h2><p><a href="delivery.json">Informe de entrega</a> · <a href="gate.json">Quality Gate</a> · <a href="diagnosis.json">Diagnóstico</a></p><p><a href="SHA256SUMS.txt">Huellas verificables</a></p><p>11 controles negativos de calidad y {tests} controles de entrega rechazados. Los archivos ZIP y APK están en el mismo paquete de laboratorio.</p><small>Artefacto temporal de GitHub: 7 días. No es una versión de producción.</small></section></main></html>'''
    (out/'panel.html').write_text(panel,encoding='utf-8')
    hashes={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()}
    (out/'SHA256SUMS.txt').write_text(''.join(f'{h}  {n}\n' for n,h in hashes.items()))
    require(all(sha(out/n)==h for n,h in hashes.items()),'Package integrity failed')
    print(json.dumps(manifest,indent=2))
if __name__=='__main__': main(*sys.argv[1:])
