"""Prepare disposable x86_64 test tree. Never alter maintained source."""
import hashlib,os,shutil,subprocess,sys,zipfile
from pathlib import Path
root=Path(os.environ['RUNNER_TEMP'])/'truchapp-lab-src'
assert not root.exists()
source=Path('Calculadora-Yefferson-Proyecto.zip')
assert hashlib.sha256(source.read_bytes()).hexdigest()=='240f2da275ef1a797cb3e7bdf91a693acaa7772e22d044ed89d4fa1d68193f76'
with zipfile.ZipFile(source) as z:
    assert z.testzip() is None and len(z.infolist())==418
    z.extractall(root)
subprocess.run([sys.executable,str(root/'tools/test-lab/android/prepare.py'),str(root)],check=True)
g=root/'app/build.gradle';s=g.read_text()
assert s.count('versionCode 161')==1 and s.count("versionName '4.16.99'")==1
assert s.count('defaultConfig {')==1
s=s.replace('defaultConfig {',"defaultConfig {\n        testInstrumentationRunner 'com.yefferson.calculadora.autolab.UpgradeProbe'",1)
g.write_text(s)
test=root/'app/src/androidTest/java/com/yefferson/calculadora/autolab/UpgradeProbe.java'
test.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile('autolab/upgrade/UpgradeProbe.java',test)
print('Only temporary source tree adapted; source ZIP preserved.')
