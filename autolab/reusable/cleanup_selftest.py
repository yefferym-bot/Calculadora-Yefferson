"""Tests for the bounded cleanup fallback; no emulator or physical device needed."""
import sys, unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv.pop(1)) / 'tools/test-lab/android'))
import performance as p

class CleanupTests(unittest.TestCase):
    def test_normal_no_root(self):
        with patch.object(p.smoke, 'adb') as adb, patch.object(p,'require_emulator') as guard:
            self.assertEqual(p.cleanup_remote(29), 'shell')
            adb.assert_called_once_with('shell','rm','-f',p.REMOTE,p.PROBE_REMOTE)
            guard.assert_not_called()
    def test_q_denial_cleanup_and_unroot(self):
        with patch.object(p.smoke,'adb',side_effect=[RuntimeError('Permission denied'),'','','0','','','','2000']) as adb, patch.object(p,'require_emulator') as guard:
            self.assertEqual(p.cleanup_remote(29),'emulator_root_then_unroot')
            self.assertEqual(guard.call_count,3)
            self.assertEqual([c.args[0] for c in adb.call_args_list],['shell','root','wait-for-device','shell','shell','unroot','wait-for-device','shell'])
    def test_other_failure_not_ignored(self):
        for api,err in [(29,'transport failed'),(33,'Permission denied'),(35,'Permission denied')]:
            with self.subTest(api=api),patch.object(p.smoke,'adb',side_effect=RuntimeError(err)) as adb,patch.object(p,'require_emulator') as guard:
                with self.assertRaises(RuntimeError): p.cleanup_remote(api)
                self.assertEqual(adb.call_count,1); guard.assert_not_called()
    def test_refuse_non_emulator(self):
        with patch.object(p.smoke,'adb',side_effect=RuntimeError('Permission denied')) as adb,patch.object(p,'require_emulator',side_effect=RuntimeError('not emulator')):
            with self.assertRaises(RuntimeError): p.cleanup_remote(29)
            self.assertEqual(adb.call_count,1)
    def test_failed_root_cleanup_still_unroots(self):
        with patch.object(p.smoke,'adb',side_effect=[RuntimeError('Permission denied'),'','','0',RuntimeError('Permission denied'),'','','2000']) as adb,patch.object(p,'require_emulator'):
            with self.assertRaisesRegex(RuntimeError,'Permission denied'): p.cleanup_remote(29)
            self.assertIn('unroot',[c.args[0] for c in adb.call_args_list])
    def test_failed_unroot_is_failure(self):
        with patch.object(p.smoke,'adb',side_effect=[RuntimeError('Permission denied'),'','','0','','','','0']),patch.object(p,'require_emulator'):
            with self.assertRaisesRegex(RuntimeError,'No se restauró'): p.cleanup_remote(29)

if __name__ == '__main__': unittest.main(verbosity=2)
