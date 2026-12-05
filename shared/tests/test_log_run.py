import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / 'scripts'


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lr = load('log_run')
st = load('stamp')


class LogRunTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / 'client'
        shutil.copytree(HERE / 'fixtures/engagement', self.root)
        self.skill = self.tmp / 'plugin/skills/digital-audit'
        self.skill.mkdir(parents=True)
        (self.skill / 'SKILL.md').write_text('---\nname: digital-audit\ndescription: x\n---\n')
        (self.tmp / 'plugin/.claude-plugin').mkdir()
        (self.tmp / 'plugin/.claude-plugin/plugin.json').write_text('{"name":"pm-toolkit","version":"0.10.0"}')

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def lines(self):
        return [json.loads(x) for x in (self.root / 'notes/runs.jsonl').read_text().splitlines()]

    def test_record_appends_stamped_run(self):
        run = lr.record(self.root, 'booking audit', 'success', self.skill, host='cowork', model='m1',
                        artifacts=['01-audit/findings.json'], when='2026-11-14T10:00:00Z')
        self.assertEqual((run['skill'], run['plugin_version'], run['host'], run['model']),
                         ('digital-audit', 'pm-toolkit@0.10.0', 'cowork', 'm1'))
        self.assertEqual(len(run['skill_sha256']), 64)
        self.assertTrue(run['event_id'].startswith('run-2026-11-14-digital-audit-'))
        lr.record(self.root, 'booking audit', 'partial', self.skill)
        self.assertEqual([e['outcome'] for e in self.lines()], ['success', 'partial'])

    def test_review_needs_known_run_and_content(self):
        run = lr.record(self.root, 'booking audit', 'success', self.skill)
        with self.assertRaises(ValueError):
            lr.review(self.root, 'run-missing', rating='ship')
        with self.assertRaises(ValueError):
            lr.review(self.root, run['event_id'])
        with self.assertRaises(ValueError):
            lr.review(self.root, run['event_id'], rating='great')
        lr.review(self.root, run['event_id'], rating='small-edits', correction='"Cut the third theme"')
        self.assertEqual(self.lines()[-1]['run'], run['event_id'])

    def test_rejects_bad_input_and_missing_engagement(self):
        for outcome, task in [('fine', 'audit'), ('success', ' ')]:
            with self.assertRaises(ValueError):
                lr.record(self.root, task, outcome, self.skill)
        self.assertFalse((self.root / 'notes/runs.jsonl').exists())
        with self.assertRaises(ValueError):
            lr.engagement_root(self.tmp)
        self.assertEqual(lr.main(['record', '--engagement', str(self.tmp), '--task-class', 'x', '--outcome', 'success']), 2)

    def test_summary_groups_and_finds_unlogged_stamps(self):
        a = lr.record(self.root, 'booking audit', 'success', self.skill, host='claude-code', when='2026-11-14T10:00:00Z')
        b = lr.record(self.root, 'booking audit', 'failed', self.skill, host='claude-chat', when='2026-11-15T10:00:00Z')
        lr.review(self.root, a['event_id'], rating='ship')
        lr.review(self.root, b['event_id'], rating='small-edits')
        lr.review(self.root, b['event_id'], rating='redo', correction='Missed the booking flow')
        with (self.root / 'notes/runs.jsonl').open('a') as f:
            f.write('not json\n')
        s = lr.summary(self.root)
        self.assertEqual((s['runs'], s['reviewed']), (2, 2))
        self.assertEqual(s['by_host']['claude-chat'], {'runs': 1, 'outcome_failed': 1, 'reviewed': 1, 'rating_redo': 1, 'corrections': 1})
        self.assertEqual(s['by_skill']['digital-audit']['runs'], 2)
        self.assertEqual(len(s['problems']), 1)
        # The fixture's findings.json is stamped digital-audit 2026-11-14, which has a run; other stamps do not.
        self.assertNotIn('digital-audit 2026-11-14', s['stamped_without_run_record'])
        self.assertTrue(s['stamped_without_run_record'])
        self.assertEqual(s['run_record_coverage'], round(1 - len(s['stamped_without_run_record']) / s['stamped_skill_days'], 3))
        self.assertEqual(s['by_task_class']['booking audit']['runs'], 2)


class StampHostTests(unittest.TestCase):
    def test_detect_host(self):
        self.assertEqual(st.detect_host({'CLAUDE_CODE_REMOTE': 'true', 'CLAUDECODE': '1'}), 'claude-code-cloud')
        self.assertEqual(st.detect_host({'CLAUDECODE': '1'}), 'claude-code')
        self.assertEqual(st.detect_host({'CODEX_HOME': '/x'}), 'codex')
        self.assertEqual(st.detect_host({}), 'unknown')

    def test_explicit_host_wins_and_is_cleaned(self):
        self.assertEqual(st.clean_host(' Cowork '), 'cowork')
        self.assertEqual(st.clean_host('bad host!'), st.detect_host())


if __name__ == '__main__':
    unittest.main()
