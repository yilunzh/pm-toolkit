import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'adapters/hooks'))
import routing  # noqa: E402

TRIGGERS = {'digital-audit': ['audit our site', 'review our checkout flow'],
            'conversion-design': ['redesign our booking flow', 'design a new checkout flow'],
            'copy-reviewer': ['rewrite this email']}


def names(prompt, triggers=TRIGGERS):
    return [r[0] for r in routing.pick(routing.match(prompt, triggers))]


class MatchTests(unittest.TestCase):
    def test_whole_phrase_and_word_share(self):
        self.assertEqual(names('Can you audit our site this week?'), ['digital-audit'])
        self.assertEqual(names('Please review the checkout on our flow page'), ['digital-audit'])  # 3 of 3 words
        self.assertEqual(names('Our checkout is slow'), [])  # 1 of 3 words
        self.assertEqual(names('Rewrite the email to the client'), ['copy-reviewer'])  # stemming and stopwords

    def test_best_skill_wins_and_ties_name_two(self):
        # "redesign our booking flow" is a whole-phrase match; digital-audit only shares words
        self.assertEqual(names('Redesign our booking flow and review our checkout flow'), ['conversion-design', 'digital-audit'])
        self.assertEqual(names('Redesign our booking flow'), ['conversion-design'])

    def test_code_and_long_middles_are_ignored(self):
        self.assertEqual(names('Run `audit our site` from the shell'), [])
        self.assertEqual(names('Look at this:\n```\naudit our site\n```\nthanks'), [])
        long = 'x ' * 3000 + 'audit our site ' + 'y ' * 3000
        self.assertEqual(names(long), [])
        self.assertEqual(names('audit our site ' + 'y ' * 3000), ['digital-audit'])

    def test_skips(self):
        self.assertEqual(routing.skip_reason('/pm-toolkit:digital-audit audit our site'), 'slash-command')
        self.assertEqual(routing.skip_reason('<task-notification>audit our site'), 'agent-message')
        self.assertIsNone(routing.skip_reason('audit our site'))


class HandleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'plugin'
        for skill, ts in TRIGGERS.items():
            d = self.root / 'skills' / skill
            d.mkdir(parents=True)
            (d / 'contract.json').write_text(json.dumps({'version': 1, 'triggers': ts}))
        bad = self.root / 'skills' / 'broken'
        bad.mkdir()
        (bad / 'contract.json').write_text('{"version": 1, "triggers": ["x"]}')  # invalid: one word
        (self.root / '.claude-plugin').mkdir()
        (self.root / '.claude-plugin/plugin.json').write_text('{"name": "pm-toolkit"}')
        self.state = Path(self.tmp.name) / 'state'
        self.state.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def log(self):
        return [json.loads(l) for l in (self.state / 'routing.jsonl').read_text().splitlines()]

    def test_routes_and_logs(self):
        out = routing.handle({'prompt': 'audit our site please', 'session_id': 's'}, self.root, self.state)
        ctx = out['hookSpecificOutput']['additionalContext']
        self.assertIn('fits pm-toolkit:digital-audit', ctx)
        self.assertIn('tell the user in one short line', ctx)
        self.assertEqual(self.log()[-1]['routed'], ['pm-toolkit:digital-audit'])
        self.assertNotIn('broken', json.dumps(routing.load_triggers(self.root / 'skills')))

    def test_silent_when_nothing_fits_or_already_loaded(self):
        self.assertIsNone(routing.handle({'prompt': 'banana bread recipe'}, self.root, self.state))
        self.assertEqual(self.log()[-1]['reason'], 'no-match')
        transcript = Path(self.tmp.name) / 't.jsonl'
        transcript.write_text(json.dumps({'type': 'assistant', 'message': {'content': [
            {'type': 'tool_use', 'name': 'Skill', 'input': {'skill': 'pm-toolkit:digital-audit'}}]}}) + '\n')
        self.assertIsNone(routing.handle({'prompt': 'audit our site', 'transcript_path': str(transcript)}, self.root, self.state))
        self.assertEqual(self.log()[-1]['reason'], 'already-loaded')

    def test_repository_triggers_never_fire_on_plain_questions(self):
        triggers = {p.parent.name: json.loads(p.read_text()).get('triggers', [])
                    for p in (ROOT / 'source').glob('*/contract.json')}
        for prompt in ['Give me a quick banana bread recipe.', "What's 15% of 240?", 'What does HTTP status code 409 mean?',
                       'Translate see you tomorrow into Spanish.', 'Why does my useEffect re-render forever?']:
            self.assertEqual(names(prompt, triggers), [], prompt)


if __name__ == '__main__':
    unittest.main()
