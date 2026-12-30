"""Install the exact Playwright headless browser; verify runtime, otherwise original full setup."""
import json, subprocess, sys, time
from pathlib import Path
PY=sys.executable
PIP=[PY,'-m','pip','install','--disable-pip-version-check','playwright==1.57.0']
SHELL=[PY,'-m','playwright','install','--only-shell','chromium']
FULL=[PY,'-m','playwright','install','--with-deps','chromium']
PROBE=[PY,'-c',"""from importlib.metadata import version
from playwright.sync_api import sync_playwright
assert version('playwright')=='1.57.0'
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page()
    page.set_content('<main>AutoLab runtime probe</main>')
    assert page.locator('main').inner_text()=='AutoLab runtime probe'
    assert page.screenshot().startswith(b'\\x89PNG\\r\\n\\x1a\\n')
    print('Headless Chromium ready:',browser.version)
    browser.close()
"""]
def prepare(out,runner=subprocess.run):
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    report={'status':'failed','playwright':'1.57.0','fallback':False,'steps':[]}
    def run(name,cmd,required=True):
        start=time.monotonic();result=runner(cmd,check=False)
        report['steps'].append({'name':name,'seconds':round(time.monotonic()-start,3),'exit_code':result.returncode})
        if required and result.returncode:raise subprocess.CalledProcessError(result.returncode,cmd)
        return result.returncode
    try:
        run('python-package',PIP)
        failed=run('headless-shell',SHELL,False)
        if not failed:failed=run('runtime-probe',PROBE,False)
        if failed:
            report['fallback']=True
            run('original-full-install',FULL)
            run('runtime-probe-after-fallback',PROBE)
        report['status']='passed'
    finally:
        out.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    return report
if __name__=='__main__':prepare(sys.argv[1])
