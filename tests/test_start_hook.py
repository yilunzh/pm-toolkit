import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'adapters/hooks'))
import start_hook  # noqa: E402

TODAY = date(2026, 11, 30)


def plugin(root, version, changelog):
    (root / '.claude-plugin').mkdir(parents=True)
    (root / '.claude-plugin/plugin.json').write_text(json.dumps({'name': 'pm-toolkit', 'version': version}))
    skill = root / 'skills/digital-audit'
    (skill / 'shared/scripts').mkdir(parents=True)
    (skill / 'CHANGELOG.md').write_text(changelog)
    (skill / 'shared/scripts/version_check.py').write_text((ROOT / 'shared/scripts/version_check.py').read_text())
    return root


def client(root, record=None, findings=None, weekly=None):
    (root / 'workspace').mkdir(parents=True)
    (root / 'workspace/record.json').write_text(json.dumps(record or {'next_action': None, 'authorizations': []}))
    if findings is not None:
        (root / '01-audit').mkdir()
        (root / '01-audit/findings.json').write_text(json.dumps(findings))
    if weekly is not None:
        (root / 'notes').mkdir()
        (root / 'notes/weekly.md').write_text(weekly)
    return root


class StartHookTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.plugin = plugin(self.base / 'plugin', '0.13.0',
                             '# Changelog\n\n## 0.13.0 - 2026-11-30\n- affects: findings\n- Findings now rank by impact.\n')

    def tearDown(self):
        self.tmp.cleanup()

    def context(self, cwd):
        out = start_hook.handle({'cwd': str(cwd)}, self.plugin, TODAY)
        return out['hookSpecificOutput']['additionalContext'] if out else None

    def test_no_client_repo_says_nothing(self):
        (self.base / 'work').mkdir()
        self.assertIsNone(self.context(self.base / 'work'))

    def test_clean_repo_says_nothing(self):
        client(self.base / 'acme', weekly='## 2026-11-28\nAll fine.\n')
        self.assertIsNone(self.context(self.base))

    def test_changed_artifacts_old_weekly_and_expired_send(self):
        record = {'next_action': 'Design the booking fix.', 'authorizations': [
            {'action': 'test send of booking emails', 'granted_by': 'owner', 'granted_at': '2026-10-01', 'expires': '2026-11-15'}]}
        findings = {'stamp': {'plugin_version': 'pm-toolkit@0.12.3', 'skill': 'digital-audit'},
                    'not_assessed': ['Email follow-up after booking (needs a test send)']}
        client(self.base / 'acme', record, findings, weekly='## 2026-11-20\nNotes.\n')
        text = self.context(self.base)  # found one level down, as in a cloud session
        self.assertIn('Client repository acme', text)
        self.assertIn('affecting findings', text)
        self.assertIn('10 days ago', text)
        self.assertIn('expired on 2026-11-15', text)
        self.assertIn('Next action in the record: Design the booking fix.', text)

    def test_next_action_alone_is_reported(self):
        client(self.base / 'acme', {'next_action': 'Confirm scope.', 'authorizations': []})
        self.assertEqual(self.context(self.base / 'acme').splitlines()[-1], '- Next action in the record: Confirm scope.')

    def test_unexpired_or_assessed_follow_up_is_quiet(self):
        record = {'next_action': None, 'authorizations': [
            {'action': 'test send', 'granted_by': 'o', 'granted_at': '2026-10-01', 'expires': '2026-12-15'}]}
        client(self.base / 'acme', record, {'not_assessed': ['follow-up emails']})
        self.assertIsNone(self.context(self.base / 'acme'))


if __name__ == '__main__':
    unittest.main()
