"""Patch only a disposable copy of the revision-165 test harness."""
import argparse
from pathlib import Path

HELPER = '''def cleanup_remote(api):
    """Delete only these traces; Q may require the emulator's root ADB daemon."""
    try:
        smoke.adb('shell','rm','-f',REMOTE,PROBE_REMOTE)
        return 'shell'
    except RuntimeError as exc:
        if api != 29 or 'permission denied' not in str(exc).lower():
            raise
    require_emulator(api)
    try:
        smoke.adb('root',timeout=30)
        smoke.adb('wait-for-device',timeout=45)
        require_emulator(api)
        if smoke.adb('shell','id','-u') != '0':
            raise RuntimeError('ADB root no disponible en emulador descartable API 29')
        smoke.adb('shell','rm','-f',REMOTE,PROBE_REMOTE)
    finally:
        smoke.adb('unroot',timeout=30)
        smoke.adb('wait-for-device',timeout=45)
        require_emulator(api)
        if smoke.adb('shell','id','-u') != '2000':
            raise RuntimeError('No se restauró ADB sin privilegios')
    return 'emulator_root_then_unroot'


'''

def patch_harness(root):
    p = root / 'tools/test-lab/android/performance.py'
    s = p.read_text(encoding='utf-8')
    assert 'REVISION = 165' in s and 'def cleanup_remote(' not in s
    pre = "        smoke.adb('shell','rm','-f',REMOTE,PROBE_REMOTE)\n        probe_config="
    post = "                smoke.adb('shell','rm','-f',REMOTE,PROBE_REMOTE)\n            except Exception as exc:"
    for old, new in [(pre, "        report['preflight_cleanup']=cleanup_remote(api)\n        probe_config="), (post, "                report['cleanup']=cleanup_remote(api)\n            except Exception as exc:")]:
        assert s.count(old) == 1
        s = s.replace(old, new, 1)
    assert s.count('def run(out, api, functional):') == 1
    p.write_text(s.replace('def run(out, api, functional):', HELPER+'def run(out, api, functional):', 1), encoding='utf-8')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    patch_harness(parser.parse_args().root)
