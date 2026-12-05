import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'adapters/hooks'))
import contract_stop as cs  # noqa: E402

CONTRACT = {'version': 1, 'items': [
    {'id': 'proto-check', 'kind': 'check_passed', 'script': 'prototype_check.py', 'when': 'always', 'if_written': 'prototype/index.html'},
    {'id': 'fact-audit', 'kind': 'reviewer_ran', 'match': 'fact audit', 'when': 'wrote_document'},
    {'id': 'logged', 'kind': 'run_logged', 'when': 'client_repo'},
]}


class Transcript:
    def __init__(self):
        self.rows, self.n = [], 0

    def tool(self, name, inp, ok=True):
        self.n += 1
        tid = f't{self.n}'
        self.rows.append({'type': 'assistant', 'message': {'content': [{'type': 'tool_use', 'id': tid, 'name': name, 'input': inp}]}})
        self.rows.append({'type': 'user', 'message': {'content': [{'type': 'tool_result', 'tool_use_id': tid, 'is_error': not ok}]}})
        return self

    def text(self, t):
        self.rows.append({'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': t}]}})
        return self

    def save(self, path):
        Path(path).write_text('\n'.join(json.dumps(r) for r in self.rows) + '\n')
        return str(path)


class ContractStopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.plugin = base / 'plugin'
        skill = self.plugin / 'skills/conversion-design'
        skill.mkdir(parents=True)
        (skill / 'contract.json').write_text(json.dumps(CONTRACT))
        self.state = base / 'state'
        self.state.mkdir()
        self.work = base / 'work'
        (self.work / 'prototype').mkdir(parents=True)
        self.t = base / 't.jsonl'

    def tearDown(self):
        self.tmp.cleanup()

    def stop(self, tr, **extra):
        event = {'session_id': 's', 'cwd': str(self.work), 'transcript_path': tr.save(self.t), **extra}
        return cs.handle(event, self.plugin, self.state)

    def design_run(self):
        return (Transcript().tool('Skill', {'skill': 'pm-toolkit:conversion-design'})
                .tool('Write', {'file_path': str(self.work / 'spec.md')})
                .tool('Write', {'file_path': str(self.work / 'prototype/index.html')}))

    def outcomes(self):
        return [json.loads(l)['outcome'] for l in (self.state / 'contracts.jsonl').read_text().splitlines()]

    def test_blocks_once_then_records_a_miss(self):
        tr = self.design_run()
        out = self.stop(tr)
        self.assertEqual(out['decision'], 'block')
        self.assertIn('proto-check', out['reason'])
        self.assertIn('fact-audit', out['reason'])
        self.assertNotIn('logged', out['reason'])  # not a client repo
        self.assertIsNone(self.stop(tr, stop_hook_active=True))
        self.assertEqual(self.outcomes(), ['blocked', 'miss'])
        self.assertIsNone(self.stop(tr))  # the run has its outcome; later stops are left alone

    def test_met_after_block(self):
        tr = self.design_run()
        self.stop(tr)
        tr.tool('Bash', {'command': 'python3 scripts/prototype_check.py --spec spec.md'}, ok=False)
        tr.tool('Bash', {'command': 'python3 scripts/prototype_check.py --spec spec.md'})
        tr.tool('Agent', {'description': 'Fact audit', 'prompt': 'Do a fact audit of the spec'})
        self.assertIsNone(self.stop(tr))
        self.assertEqual(self.outcomes(), ['blocked', 'met_after_block'])

    def test_a_failed_last_check_is_not_met(self):
        tr = self.design_run().tool('Bash', {'command': 'python3 scripts/prototype_check.py'}).tool(
            'Bash', {'command': 'python3 scripts/prototype_check.py'}, ok=False)
        tr.tool('Agent', {'prompt': 'fact audit please'})
        self.assertIn('proto-check', self.stop(tr)['reason'])

    def test_prose_claims_do_not_count_and_waivers_do(self):
        tr = self.design_run().text('I ran prototype_check.py and a fact audit; all passed.')
        self.assertEqual(self.stop(tr)['decision'], 'block')
        tr2 = self.design_run().tool('Bash', {'command': 'python3 "/p/hooks/pm_toolkit_hook.py" waive proto-check --reason "no prototype"'}) \
            .tool('Bash', {'command': 'python3 /p/hooks/pm_toolkit_hook.py waive fact-audit --reason "user asked for none"'})
        self.t = Path(self.tmp.name) / 't2.jsonl'
        self.assertIsNone(self.stop(tr2, session_id='s2'))
        self.assertEqual(self.outcomes()[-1], 'waived')

    def test_quick_asks_and_questions_are_never_blocked(self):
        quick = Transcript().tool('Skill', {'skill': 'pm-toolkit:conversion-design'}).text('Use one page, not two.')
        self.assertIsNone(self.stop(quick))  # wrote nothing, so nothing applies
        asking = self.design_run().text('Which of the two layouts should I take forward?')
        self.t = Path(self.tmp.name) / 't3.jsonl'
        self.assertIsNone(self.stop(asking, session_id='s3', last_assistant_message='Which layout should I take forward?'))

    def test_client_repo_items_apply_inside_one(self):
        (self.work / 'workspace').mkdir()
        (self.work / 'workspace/record.json').write_text('{}')
        tr = self.design_run().tool('Bash', {'command': 'python3 scripts/prototype_check.py'}) \
            .tool('Agent', {'prompt': 'fact audit'})
        out = self.stop(tr)
        self.assertIn('logged', out['reason'])
        self.assertNotIn('proto-check', out['reason'])

    def test_only_the_latest_skill_and_typed_commands(self):
        tr = Transcript().tool('Skill', {'skill': 'pm-toolkit:conversion-design'})
        tr.rows.append({'type': 'user', 'message': {'content': '<command-name>/pm-toolkit:copy-reviewer</command-name>'}})
        self.assertEqual(cs.last_run(tr.rows, 'pm-toolkit')[0], 'copy-reviewer')
        tr.tool('Write', {'file_path': str(self.work / 'prototype/index.html')})
        # copy-reviewer has no contract in this plugin, like a knowledge-only skill, so the design run is checked
        self.assertIn('conversion-design', self.stop(tr)['reason'])

    def test_quoted_script_paths_count(self):
        tr = self.design_run().tool('Bash', {'command': 'python3 "/p/skills/conversion-design/scripts/prototype_check.py" x'})
        self.assertNotIn('proto-check', self.stop(tr)['reason'])

    def test_no_skill_no_check(self):
        self.assertIsNone(self.stop(Transcript().tool('Write', {'file_path': str(self.work / 'x.md')})))


LESSONS = {'version': 1, 'items': [{'id': 'lessons', 'kind': 'lessons_reviewed', 'when': 'wrote_document'}]}


class LessonsTurnTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.plugin = base / 'plugin'
        (self.plugin / 'skills/stakeholder-comms').mkdir(parents=True)
        (self.plugin / 'skills/stakeholder-comms/contract.json').write_text(json.dumps(LESSONS))
        self.state = base / 'state'
        self.state.mkdir()
        self.work = base / 'work'
        self.work.mkdir()
        self.t = base / 't.jsonl'

    def tearDown(self):
        self.tmp.cleanup()

    def stop(self, tr):
        return cs.handle({'session_id': 's', 'cwd': str(self.work), 'transcript_path': tr.save(self.t)}, self.plugin, self.state)

    def prompt(self, tr, text, meta=False):
        tr.rows.append({'type': 'user', 'uuid': f'u{len(tr.rows)}', 'isMeta': meta, 'message': {'content': text}})
        return tr

    def test_each_correction_turn_needs_its_own_review(self):
        tr = self.prompt(Transcript(), 'Write the memo to memo.md')
        tr.tool('Skill', {'skill': 'pm-toolkit:stakeholder-comms'}).tool('Write', {'file_path': str(self.work / 'memo.md')})
        reason = self.stop(tr)['reason']
        self.assertIn('lessons.py', reason)
        self.assertIn(f'<1-10>}}\' --project "{self.work}"', reason)  # the work folder, whatever the shell's folder
        self.prompt(tr, 'Stop hook feedback: ...', meta=True)  # the block's own feedback starts no turn
        tr.tool('Bash', {'command': 'python3 "/p/hooks/lessons.py" none --skill stakeholder-comms --reason "first draft"'})
        self.assertIsNone(self.stop(tr))
        self.prompt(tr, 'No, the VP wants the decision in the first line. Redo it.')
        tr.tool('Edit', {'file_path': str(self.work / 'memo.md')})
        self.assertEqual(self.stop(tr)['decision'], 'block')  # the correction turn needs a review
        tr.tool('Bash', {'command': "python3 /p/hooks/lessons.py log '{...}'"})
        self.assertIsNone(self.stop(tr))

    def test_a_turn_that_writes_nothing_needs_no_review(self):
        tr = self.prompt(Transcript(), 'Write the memo')
        tr.tool('Skill', {'skill': 'pm-toolkit:stakeholder-comms'}).tool('Write', {'file_path': str(self.work / 'memo.md')})
        tr.tool('Bash', {'command': 'python3 lessons.py none --skill stakeholder-comms --reason "x"'})
        self.assertIsNone(self.stop(tr))
        self.prompt(tr, 'Thanks, looks good.')
        self.assertIsNone(self.stop(tr))


if __name__ == '__main__':
    unittest.main()
