"""Prepare separate previous and candidate source trees from verified ZIPs."""
import json,os,shutil,sys,subprocess,zipfile
from pathlib import Path
from recipe import file_digest,require,ROOT
build=Path(sys.argv[1]);which=sys.argv[2]
r=json.loads((build/'build-report.json').read_text());source=build/('previous.zip' if which=='old' else 'candidate-NO-INSTALAR.zip')
require(r['commit']==os.environ['GITHUB_SHA'] and r['run_id']==int(os.environ['GITHUB_RUN_ID']) and file_digest(source)==r['previous_source_sha256' if which=='old' else 'candidate_sha256'],'Upgrade source mismatch')
root=Path(os.environ['RUNNER_TEMP'])/'truchapp-lab-src'
require(not root.exists(),'Temporary tree already exists')
with zipfile.ZipFile(source) as z:require(z.testzip() is None,'CRC');z.extractall(root)
subprocess.run([sys.executable,str(root/'tools/test-lab/android/prepare.py'),str(root)],check=True)
g=root/'app/build.gradle';s=g.read_text();require(s.count('defaultConfig {')==1,'Unexpected Gradle')
g.write_text(s.replace('defaultConfig {',"defaultConfig {\n        testInstrumentationRunner 'com.yefferson.calculadora.autolab.UpgradeProbe'",1))
t=root/'app/src/androidTest/java/com/yefferson/calculadora/autolab/UpgradeProbe.java';t.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'UpgradeProbe.java',t)
