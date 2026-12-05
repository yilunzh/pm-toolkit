import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('lessons', ROOT / 'shared/scripts/lessons.py')
lessons = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lessons)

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


class LessonsTests(unittest.TestCase):
    GOOD = {'key': 'price-before-card', 'skill': 'digital-audit', 'kind': 'correction', 'scope': 'general',
            'insight': 'Show the full price before asking for a card.', 'evidence': 'owner: "they hide fees"',
            'source': 'owner-correction', 'confidence': 8}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.env = {**os.environ, 'PM_TOOLKIT_WRITING_STATE': str(self.base / 'state')}
        self.env.pop('PM_TOOLKIT_OPS', None)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, cwd, *args):
        return subprocess.run([sys.executable, str(ROOT / 'shared/scripts/lessons.py'), *args], cwd=cwd,
                              capture_output=True, text=True, env=self.env)

    def test_validation(self):
        self.assertEqual(lessons.validate(self.GOOD), [])
        self.assertTrue(lessons.validate({**self.GOOD, 'key': 'Not Kebab'}))
        self.assertTrue(lessons.validate({**self.GOOD, 'confidence': 11}))
        self.assertTrue(lessons.validate({**self.GOOD, 'scope': 'everyone'}))
        self.assertTrue(lessons.validate({k: v for k, v in self.GOOD.items() if k != 'evidence'}))

    def test_client_repo_lessons_stay_in_the_repo(self):
        repo = client(self.base / 'acme')
        (repo / 'src').mkdir()
        r = self.run_cli(repo / 'src', 'log', json.dumps(self.GOOD))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('price-before-card', (repo / 'notes/lessons.md').read_text())

    def test_inbox_when_ops_is_beside_the_work(self):
        ops = self.base / 'pm-toolkit-ops'
        (ops / 'notes').mkdir(parents=True)
        (ops / 'ROUTINE.md').write_text('x')
        work = self.base / 'work'
        work.mkdir()
        self.assertEqual(self.run_cli(work, 'log', json.dumps(self.GOOD)).returncode, 0)
        self.assertEqual(self.run_cli(work, 'log', json.dumps({**self.GOOD, 'confidence': 9})).returncode, 0)
        latest = lessons.latest(ops / 'notes/lessons-inbox.jsonl')
        self.assertEqual((len(latest), latest[0]['confidence']), (1, 9))  # latest entry per key

    def test_without_ops_it_says_to_attach_it(self):
        work = self.base / 'alone'
        work.mkdir()
        r = self.run_cli(work, 'log', json.dumps(self.GOOD))
        self.assertEqual(r.returncode, 0)
        self.assertIn('Ask the owner to attach pm-toolkit-ops', r.stdout)
        self.assertTrue((self.base / 'state/lessons-pending.jsonl').exists())

    def test_none_and_bad_input(self):
        r = self.run_cli(self.base, 'none', '--skill', 'copy-reviewer', '--reason', 'short rewrite, no corrections',
                         '--project', str(self.base))
        self.assertEqual(r.returncode, 0)
        self.assertNotEqual(self.run_cli(self.base, 'log', '{"key": "x"}').returncode, 0)

    def test_run_from_the_skill_folder_needs_project(self):
        skill = self.base / 'plugin/skills/copy-reviewer'
        (skill / 'shared/scripts').mkdir(parents=True)
        (skill / 'SKILL.md').write_text('x')
        script = skill / 'shared/scripts/lessons.py'
        script.write_text((ROOT / 'shared/scripts/lessons.py').read_text())
        ops = self.base / 'pm-toolkit-ops'
        (ops / 'notes').mkdir(parents=True)
        (ops / 'ROUTINE.md').write_text('x')
        work = self.base / 'work'
        work.mkdir()
        run = lambda *a: subprocess.run([sys.executable, str(script), 'log', json.dumps(self.GOOD), *a], cwd=skill,
                                        capture_output=True, text=True, env=self.env)
        r = run()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('--project', r.stderr)
        self.assertEqual(run('--project', str(work)).returncode, 0)
        self.assertEqual(len(lessons.latest(ops / 'notes/lessons-inbox.jsonl')), 1)


if __name__ == '__main__':
    unittest.main()
