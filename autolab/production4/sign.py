"""Prepared signing component. No live entrypoint until durable reservation exists."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
from policy import CERT,REPO,ENVIRONMENT,require,sha,read
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"autolab/promotion"))
import verify_signed

def trusted_context():
    require(os.environ["GITHUB_REPOSITORY"]==REPO and os.environ["GITHUB_REF"]=="refs/heads/main"
            and os.environ["GITHUB_EVENT_NAME"]=="workflow_run" and os.environ["GITHUB_RUN_ATTEMPT"]=="1","Signer must run on trusted main")
def check_input(input_apk,decision):
    trusted_context()
    require(decision["status"]=="eligible_for_reviewed_activation_only" and decision["production_authorized"] is False
            and decision["signing_allowed"] is False and decision["trusted_commit"]==os.environ["GITHUB_SHA"]
            and decision["trusted_run"]==int(os.environ["GITHUB_RUN_ID"]) and decision["expected_production_cert"]==CERT
            and sha(input_apk)==decision["input_apk_sha256"]==decision["candidate"]["apk_sha256"],"Invalid signing handoff")
def sign_exact_after_reservation(input_apk,out,decision):
    """Prepared operation; must only be called by a future verified reservation gate.
    Deliberately not connected to an entrypoint or callable by the current master.
    """
    check_input(input_apk,decision)
    # This helper remains locked until the durable reservation verifier is implemented.
    raise ValueError("Production signing locked: verified version reservation unavailable")
def _prepared_sign_exact(input_apk,out,decision):
    """Reference signing procedure, not invoked by the current workflow."""
    check_input(input_apk,decision)
    p=decision["candidate"];out=Path(out);out.mkdir(exist_ok=False)
    # Environment secrets must be restricted to protected main; not repository-wide.
    names=("KEYSTORE_BASE64","KEYSTORE_PASSWORD","KEY_ALIAS","KEY_PASSWORD")
    import base64,hashlib
    require(all(os.environ.get(k) for k in names),"Signing environment incomplete")
    with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"]) as d:
        k=Path(d)/"production.jks"
        fd=os.open(k,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as f:f.write(base64.b64decode(os.environ["KEYSTORE_BASE64"],validate=True))
        env={k:v for k,v in os.environ.items() if k!="KEYSTORE_BASE64"}
        cert=subprocess.check_output(["keytool","-exportcert","-keystore",str(k),"-storepass:env","KEYSTORE_PASSWORD","-alias",env["KEY_ALIAS"]],env=env)
        require(hashlib.sha256(cert).hexdigest()==CERT,"Original signer mismatch")
        apk=out/"TruchApp-FIRMADO.apk"
        sdk=Path(os.environ["ANDROID_HOME"])/"build-tools/35.0.0"
        subprocess.run([str(sdk/"apksigner"),"sign","--ks",str(k),"--ks-key-alias",env["KEY_ALIAS"],
                        "--ks-pass","env:KEYSTORE_PASSWORD","--key-pass","env:KEY_PASSWORD",
                        "--v1-signing-enabled","true","--v2-signing-enabled","true",
                        "--v3-signing-enabled","false","--v4-signing-enabled","false","--out",str(apk),str(input_apk)],
                       env=env,check=True)
    x,sig,badging,m,abis=verify_signed.verify_apk(input_apk,apk,CERT,p["version_code"],p["version_name"])
    (out/"signature.txt").write_text(sig);(out/"badging.txt").write_text(badging)
    report={"status":"verified_production","apk_sha256":sha(apk),"input_apk_sha256":sha(input_apk),
            "certificate_sha256":CERT,"payload_entries_unchanged":len(x),"version_code":p["version_code"],
            "version_name":p["version_name"],"abis":abis,"candidate_run":p["candidate_run"],
            "candidate_commit":p["candidate_commit"],"physical_ARM_validated":False,"real_data_upgrade_validated":False}
    (out/"release-report.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":
    raise SystemExit("Signing disabled: complete trusted version reservation and environment audit first")
