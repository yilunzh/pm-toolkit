from pathlib import Path
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('apply_client_template', ROOT/'templates/apply_client_template.py')
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)


class TemplateTests(unittest.TestCase):
    def test_template_fills_repo_and_record_validates(self):
        with tempfile.TemporaryDirectory() as d:
            written = t.apply(d, 'acme-tools', 'Acme Tools', 'motorsport', ['consumer', 'internal'], 'anonymized-learnings')
            self.assertIn('CLAUDE.md', written)
            for folder in ['01-audit', '03-roadmap', '06-measure', 'deliverables']:
                self.assertTrue((Path(d)/folder).is_dir())
            record = json.loads((Path(d)/'workspace/record.json').read_text())
            self.assertEqual((record['client_id'], record['tracks'], record['learning_consent']),
                             ('acme-tools', ['consumer', 'internal'], 'anonymized-learnings'))
            result = subprocess.run([sys.executable, str(ROOT/'shared/scripts/validate_artifacts.py'), str(Path(d)/'workspace/record.json')],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)

    def test_refuses_overwrite_and_bad_input(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'CLAUDE.md').write_text('existing')
            with self.assertRaises(ValueError):
                t.apply(d, 'acme')
            self.assertEqual((Path(d)/'CLAUDE.md').read_text(), 'existing')
            self.assertFalse((Path(d)/'workspace').exists())
        for args in [('Bad Id',), ('ok', None, None, ('consumer',), 'maybe'), ('ok', None, None, ('retail',))]:
            with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
                t.apply(d, *args)

    def test_template_tells_sessions_to_check_versions_and_consent(self):
        text = (ROOT/'templates/client/CLAUDE.md').read_text()
        for phrase in ['version_check.py', 'learning_consent', 'notes/lessons.md', 'Never redo work']:
            self.assertIn(phrase, text)

    def test_every_skill_has_parseable_changelog(self):
        spec = importlib.util.spec_from_file_location('version_check', ROOT/'shared/scripts/version_check.py')
        vc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(vc)
        version = (ROOT/'VERSION').read_text().strip()
        for skill in (ROOT/'source').iterdir():
            entries = vc.parse_changelog((skill/'CHANGELOG.md').read_text())
            self.assertTrue(entries, skill.name)
            self.assertTrue(all(e['affects'] for e in entries), f'{skill.name}: every entry needs an affects line')
            self.assertLessEqual(vc.parse_version(entries[0]['version']), vc.parse_version(version), skill.name)


    def test_stamp_from_installed_skill_layout(self):
        spec = importlib.util.spec_from_file_location('stamp', ROOT/'shared/scripts/stamp.py')
        st = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(st)
        with tempfile.TemporaryDirectory() as d:
            skill = Path(d)/'skills'/'demo'
            skill.mkdir(parents=True)
            (skill/'SKILL.md').write_text('---\nname: demo\ndescription: x\n---\n')
            (Path(d)/'.claude-plugin').mkdir()
            (Path(d)/'.claude-plugin/plugin.json').write_text('{"name":"pm-toolkit","version":"9.8.7"}')
            s = st.make_stamp(skill, '2026-11-14')
            self.assertEqual((s['plugin_version'], s['skill'], len(s['skill_sha256'])), ('pm-toolkit@9.8.7', 'demo', 64))
            (Path(d)/'.claude-plugin/plugin.json').unlink()
            self.assertEqual(st.make_stamp(skill)['plugin_version'], 'pm-toolkit@unknown')
        spec = importlib.util.spec_from_file_location('va', ROOT/'shared/scripts/validate_artifacts.py')
        va = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(va)
        errors = []
        va.check(s, va.load_schema('common')['$defs']['stamp'], va.load_schema('common'), 'stamp', errors)
        self.assertEqual(errors, [])


if __name__ == '__main__':
    unittest.main()
