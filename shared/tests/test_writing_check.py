import importlib.util
import json
import os
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'shared/scripts'))
import writing_check as wc  # noqa: E402


def load_hook():
    spec = importlib.util.spec_from_file_location('writing_hook', ROOT / 'adapters/hooks/writing_hook.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


APPROVED = """Most of the stress of buying a car comes from not knowing. Is this the right car? Is it in good shape? What will I pay each month?

The website has one job: answer those questions honestly and as early as possible, across every car. Five principles follow from that.
"""


class CheckTest(unittest.TestCase):
    def rules(self, text):
        return {p['rule'] for p in wc.check_text(text)['problems']}

    def test_approved_example_passes(self):
        self.assertTrue(wc.check_text(APPROVED)['pass'])

    def test_tells_fail(self):
        self.assertIn('dash', self.rules('We shipped it — finally.'))
        self.assertIn('not-x-but-y', self.rules("That's a broken system, not a UX issue."))
        self.assertIn('not-x-but-y', self.rules("It's not a pricing problem, it's a trust problem."))
        self.assertIn('stock phrase', self.rules('It is worth noting that sales rose.'))
        self.assertIn('about the document', self.rules('This memo outlines the options.'))
        self.assertIn('hedged opener', self.rules('To me, trust is the problem.'))
        self.assertIn('hedged opener', self.rules('Trust matters. I think we should fix it.'))
        self.assertNotIn('hedged opener', self.rules('I recommend a pilot at two stores.'))
        self.assertIn('caveat section', self.rules('## What I couldn\'t check\nThe app.'))
        self.assertIn('caveat section', self.rules('**Still unknown:**\nVolumes.'))
        self.assertNotIn('caveat section', self.rules('We still don\'t know the volumes, which matters for the pilot size.'))
        self.assertIn('bold-label list', self.rules('- **Owner:** Sam\n- **Due:** Friday\n- **Risk:** low\n'))

    def test_allowed(self):
        self.assertEqual(self.rules('Pilot for 2–4 weeks at well-run stores, whether or not they volunteer.'), set())
        self.assertEqual(self.rules('```\nx — y, not z\n```\nPlain text.'), set())
        self.assertEqual(self.rules('Status: pass, fail, not applicable or not tested.'), set())
        self.assertEqual(self.rules('| Option | Risk |\n|---|---|\n| A — fast | not low, but fine |'), set())

    def test_budgets(self):
        long = ' '.join(['word'] * 450)
        self.assertIn('no budget', self.rules(long))
        self.assertTrue(wc.check_text('<!-- budget: 500 -->\n' + long)['pass'])
        self.assertIn('over budget', self.rules('<!-- budget: 100 -->\n' + long))
        self.assertIn('large budget', self.rules('<!-- budget: 2000 -->\n' + long))
        self.assertTrue(wc.check_text('<!-- budget: 2000 reason: board pack -->\n' + long)['pass'])
        self.assertIn('over budget', self.rules('# Title\n<!-- budget: 100 -->\n' + long))
        section = '# Title\n\n## Summary\n<!-- budget: 5 -->\nOne two three four five six seven.\n'
        self.assertIn('over budget', self.rules(section))

    def test_needs_review_and_ledger(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ['PM_TOOLKIT_WRITING_STATE'] = d
            f = Path(d) / 'memo.md'
            f.write_text('<!-- budget: 600 -->\n' + ' '.join(['word'] * 450))
            self.assertTrue(wc.check_text(f.read_text())['needs_review'])
            self.assertEqual(wc.review_since(f), [])
            self.assertEqual(wc.main(['record', str(f), '--scores', '8,7,8,9', '--voice', '7']), 0)
            self.assertEqual(len(wc.review_since(f)), 1)
            self.assertIsNone(wc.accepted_review(f))
            wc.record_review(f, [8, 7, 7, 6], 7, rnd=1, reviewer='copy-reviewer')
            self.assertIsNone(wc.accepted_review(f))
            wc.record_review(f, [8, 7, 7, 8], 8, rnd=1, reviewer='copy-reviewer')
            self.assertIsNotNone(wc.accepted_review(f))
            self.assertEqual(wc.review_since(f, since=10**12), [])
            os.environ.pop('PM_TOOLKIT_WRITING_STATE')


class HookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        # Hermetic: a developer's own PM_TOOLKIT_* settings (such as replies turned off) must not change the results.
        self.saved_env = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith('PM_TOOLKIT_')}
        os.environ['PM_TOOLKIT_WRITING_STATE'] = str(self.root / 'state')
        self.hook = load_hook()
        self.project = self.root / 'project'
        self.project.mkdir()

    def tearDown(self):
        for k in [k for k in os.environ if k.startswith('PM_TOOLKIT_')]:
            os.environ.pop(k)
        os.environ.update(self.saved_env)
        self.tmp.cleanup()

    def replies_log(self):
        log = self.root / 'state' / 'replies.jsonl'
        return [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []

    def post(self, path):
        return self.hook.post({'session_id': 's1', 'cwd': str(self.project), 'tool_input': {'file_path': str(path)}})

    def test_suggested_record_command_writes_the_ledger_the_hook_reads(self):
        # The hook runs with CLAUDE_PLUGIN_DATA; the shell that runs its suggested command doesn't.
        os.environ.pop('PM_TOOLKIT_WRITING_STATE')
        os.environ['CLAUDE_PLUGIN_DATA'] = str(self.root / 'plugin-data')
        try:
            doc = self.project / 'plan.md'
            doc.write_text(APPROVED * 4)
            line = self.hook.review_instructions(str(doc), False).splitlines()[-1]
            self.assertTrue(line.startswith(f'PM_TOOLKIT_WRITING_STATE="{self.root / "plugin-data"}" python3 '))
            state = line.split('"')[1]
            env = {k: v for k, v in os.environ.items() if k not in ('CLAUDE_PLUGIN_DATA',) and not k.startswith('PM_TOOLKIT_')}
            env['PM_TOOLKIT_WRITING_STATE'] = state
            subprocess.run([sys.executable, str(ROOT / 'shared/scripts/writing_check.py'), 'record', str(doc), '--reviewer',
                            'copy-reviewer', '--scores', '8,8,8,8', '--voice', '8'], env=env, check=True, capture_output=True)
            self.assertIsNotNone(self.hook.wc.accepted_review(str(doc)))
        finally:
            os.environ.pop('CLAUDE_PLUGIN_DATA')

    def test_post_blocks_on_tells_and_skips_code_and_ignored(self):
        doc = self.project / 'update.md'
        doc.write_text('We are on track — mostly.\n')
        out = self.post(doc)
        self.assertEqual(out['decision'], 'block')
        self.assertIn('dash', out['reason'])
        code = self.project / 'app.py'
        code.write_text('x = 1  # a — b\n')
        self.assertIsNone(self.post(code))
        skill = self.project / 'skills' / 'x' / 'SKILL.md'
        skill.parent.mkdir(parents=True)
        skill.write_text('**A:** b\n**C:** d\n**E:** f\n')
        self.assertIsNone(self.post(skill))
        # Design working files are checklists and token sheets, not prose for a reader.
        for name in ('brand.md', 'qa.md'):
            work = self.project / 'design' / name
            work.parent.mkdir(exist_ok=True)
            work.write_text('**Primary:** #0A12A3 — logo\n**Button:** pill — home\n**Radius:** 4px — cards\n')
            self.assertIsNone(self.post(work))
        (self.project / '.writing-check-ignore').write_text('notes/**\n')
        note = self.project / 'notes' / 'n.md'
        note.parent.mkdir()
        note.write_text('Fine — really.\n')
        self.assertIsNone(self.post(note))

    def test_stop_requires_review_for_long_documents_then_passes(self):
        doc = self.project / 'prd.md'
        doc.write_text('<!-- budget: 600 -->\n' + ' '.join(['word'] * 450) + '\n')
        # The review is requested as soon as the file needs it, before the final reply, and only once per file.
        early = self.post(doc)['hookSpecificOutput']
        self.assertEqual(early['hookEventName'], 'PostToolUse')
        self.assertIn('before your final reply', early['additionalContext'])
        self.assertIsNone(self.post(doc))
        event = {'session_id': 's1', 'cwd': str(self.project)}
        out = self.hook.stop(event)
        self.assertEqual(out['decision'], 'block')
        self.assertIn('record', out['reason'])
        self.assertEqual(self.hook.stop({**event, 'stop_hook_active': True})['decision'], 'block')
        self.assertIsNone(self.hook.stop({**event, 'stop_hook_active': True}))
        wc.record_review(doc, [8, 8, 8, 9], 7)
        self.assertIn('copy-reviewer', self.hook.stop(event)['reason'])
        wc.record_review(doc, [8, 8, 8, 7], 6, rnd=2, reviewer='copy-reviewer', open_items='voice in para 3')
        self.assertIsNone(self.hook.stop(event))

    def test_process_narration_in_reply_fails(self):
        rules = [p['rule'] for p in wc.check_reply('Saved to update.md. It passes the house writing check at 98 words.', 500)]
        self.assertIn('process narration', rules)
        self.assertEqual(wc.check_reply('Saved to update.md. Fill in the owners before you send it.', 500), [])

    def test_long_reply_fails(self):
        self.assertEqual([p['rule'] for p in wc.check_reply(' '.join(['word'] * 600), 500)], ['long reply'])
        self.assertEqual(wc.check_reply(' '.join(['word'] * 300), 500), [])

    def test_stop_requires_evidence_of_humanizer_and_copy_review(self):
        doc = self.project / 'memo.md'
        doc.write_text('<!-- budget: 600 -->\n' + ' '.join(['word'] * 450) + '\n')
        self.post(doc)
        wc.record_review(doc, [8, 8, 8, 9], 8, reviewer='copy-reviewer')
        transcript = self.root / 'ev.jsonl'
        rows = [{'type': 'user', 'message': {'content': 'skills available: humanizer, pm-toolkit:copy-reviewer'}},
                {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Saved memo.md.'}]}}]
        transcript.write_text('\n'.join(json.dumps(r) for r in rows))
        event = {'session_id': 's1', 'cwd': str(self.project), 'transcript_path': str(transcript)}
        reason = self.hook.stop(event)['reason']
        self.assertIn('humanizer skill was never invoked', reason)
        self.assertIn('copy-reviewer', reason)
        rows.insert(1, {'type': 'assistant', 'message': {'content': [
            {'type': 'tool_use', 'name': 'Skill', 'input': {'skill': 'humanizer'}},
            {'type': 'tool_use', 'name': 'Agent', 'input': {'prompt': 'Use the pm-toolkit:copy-reviewer skill to review memo.md'}}]}})
        transcript.write_text('\n'.join(json.dumps(r) for r in rows))
        self.assertIsNone(self.hook.stop({**event, 'session_id': 's1'}))

    def test_prompt_adds_reply_rules_unless_replies_are_off(self):
        out = self.hook.prompt({'session_id': 's1', 'prompt': 'hi'})['hookSpecificOutput']
        self.assertEqual(out['hookEventName'], 'UserPromptSubmit')
        self.assertIn('not-X-but-Y', out['additionalContext'])
        self.assertIn(str(wc.REPLY_WORDS), out['additionalContext'])
        os.environ['PM_TOOLKIT_WRITING_REPLIES'] = 'off'
        self.assertIsNone(self.hook.prompt({'session_id': 's1', 'prompt': 'hi'}))

    def test_stop_logs_reply_without_blocking(self):
        # A Stop hook runs after the reply is on screen; blocking would make Claude write it twice.
        transcript = self.root / 't.jsonl'
        rows = [{'type': 'user', 'message': {'role': 'user', 'content': 'hi'}},
                {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': "It's a trust issue, not a price issue."}]}}]
        transcript.write_text('\n'.join(json.dumps(r) for r in rows))
        event = {'session_id': 's2', 'cwd': str(self.project), 'transcript_path': str(transcript)}
        self.assertIsNone(self.hook.stop(event))
        log = self.replies_log()
        self.assertEqual(len(log), 1)
        self.assertFalse(log[0]['pass'])
        self.assertIn('not-x-but-y', [p['rule'] for p in log[0]['problems']])
        rows[1]['message']['content'][0]['text'] = 'Trust is the issue. I recommend fixing it first.'
        transcript.write_text('\n'.join(json.dumps(r) for r in rows))
        self.assertIsNone(self.hook.stop(event))
        self.assertTrue(self.replies_log()[1]['pass'])
        os.environ['PM_TOOLKIT_WRITING_REPLIES'] = 'off'
        self.assertIsNone(self.hook.stop(event))
        self.assertEqual(len(self.replies_log()), 2)

    def test_document_block_asks_for_no_repeat_and_stops_after_two(self):
        doc = self.project / 'memo.md'
        doc.write_text('<!-- budget: 600 -->\n' + ' '.join(['word'] * 450) + '\n')
        self.post(doc)
        transcript = self.root / 'r.jsonl'
        rows = [{'type': 'user', 'message': {'content': 'go'}},
                {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Saved memo.md.'}]}}]
        transcript.write_text('\n'.join(json.dumps(r) for r in rows))
        event = {'session_id': 's1', 'cwd': str(self.project), 'transcript_path': str(transcript)}
        first = self.hook.stop(event)
        self.assertIn("Don't repeat it", first['reason'])
        self.assertIsNotNone(self.hook.stop({**event, 'stop_hook_active': True}))
        self.assertIsNone(self.hook.stop({**event, 'stop_hook_active': True}))
        self.assertEqual(len(self.replies_log()), 1)  # the reply is logged once per turn, not on each retry


if __name__ == '__main__':
    unittest.main()
