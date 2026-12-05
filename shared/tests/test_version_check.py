import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('version_check', HERE.parent / 'scripts/version_check.py')
vc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vc)


class VersionCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.engagement = self.tmp / 'client'
        shutil.copytree(HERE / 'fixtures/engagement', self.engagement)
        self.plugin = self.tmp / 'plugin'
        (self.plugin / '.claude-plugin').mkdir(parents=True)
        self.set_installed('0.3.1')

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def set_installed(self, version):
        (self.plugin / '.claude-plugin/plugin.json').write_text(json.dumps({'name': 'pm-toolkit', 'version': version}))

    def changelog(self, skill, text):
        p = self.plugin / 'skills' / skill / 'CHANGELOG.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def test_current_when_nothing_newer(self):
        self.changelog('digital-audit', '## 0.3.1 - x\n- affects: findings\n- old\n')
        r = vc.check(self.engagement, self.plugin)
        self.assertEqual(r['status'], 'current')
        self.assertEqual(r['installed_version'], '0.3.1')
        self.assertTrue(r['artifacts'])

    def test_relevant_newer_change_reported_irrelevant_ignored(self):
        self.set_installed('0.5.0')
        self.changelog('digital-audit', '## 0.4.0 - 2026-12-01\n- affects: findings\n- Severity scale changed\n')
        self.changelog('copy-reviewer', '## 0.4.0 - 2026-12-01\n- affects: none\n- Wording\n')
        self.changelog('measurement', '## 0.6.0 - future\n- affects: all\n- Not installed yet\n')
        r = vc.check(self.engagement, self.plugin)
        self.assertEqual(r['status'], 'changes_affect_artifacts')
        self.assertEqual({(c['artifact'], c['skill']) for c in r['changes']}, {('findings', 'digital-audit')})
        self.assertIn('Severity scale changed', r['changes'][0]['notes'])

    def test_all_affects_every_artifact(self):
        self.set_installed('0.4.0')
        self.changelog('engagement-lead', '## 0.4.0\n- affects: all\n- Record fields renamed\n')
        r = vc.check(self.engagement, self.plugin)
        self.assertEqual({c['artifact'] for c in r['changes']}, {a['artifact'] for a in r['artifacts']})

    def test_missing_plugin_reports_unknown_and_is_read_only(self):
        before = {p: p.read_bytes() for p in self.engagement.rglob('*') if p.is_file()}
        r = vc.check(self.engagement, None)
        self.assertEqual(r['status'], 'unknown')
        self.assertEqual(before, {p: p.read_bytes() for p in self.engagement.rglob('*') if p.is_file()})

    def test_versions_compare_numerically(self):
        self.assertLess(vc.parse_version('pm-toolkit@0.9.0'), vc.parse_version('0.10.0'))
        with self.assertRaises(ValueError):
            vc.parse_version('latest')


if __name__ == '__main__':
    unittest.main()
