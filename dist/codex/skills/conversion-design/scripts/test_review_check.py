import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('review_check', Path(__file__).with_name('review_check.py'))
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)

GOOD = '''# Review

The design meets one of its three goals: the price is on the first screen. It breaks the other two.

## Against the goals
1. Price first: met.
2. No account: broken by the password step.

## Facts to confirm
- "Free cancellation up to 24 hours"
- "4.9 from 1,240 reviews"
'''


class ReviewCheck(unittest.TestCase):
    def test_goals_first_with_separate_list_passes(self):
        self.assertTrue(rc.check(GOOD)['pass'])

    def test_missing_list_fails(self):
        self.assertFalse(rc.check(GOOD.split('## Facts to confirm')[0])['pass'])

    def test_opening_without_goals_fails(self):
        text = GOOD.replace('The design meets one of its three goals: the price is on the first screen. It breaks the other two.',
                            'The prototype has several problems.').replace('## Against the goals', '## Findings')
        self.assertFalse(rc.check(text)['pass'])

    def test_unconfirmed_fact_among_findings_fails(self):
        text = GOOD.replace('2. No account: broken by the password step.',
                            '2. No account: broken.\n\n## Must fix\n- "Free cancellation up to 24 hours" is invented.')
        out = rc.check(text)
        self.assertFalse(out['pass'])
        self.assertIn('free cancellation', out['problems'][0])

    def test_none_listed_passes(self):
        self.assertTrue(rc.check(GOOD.split('- "Free')[0] + 'None.\n')['pass'])


if __name__ == '__main__':
    unittest.main()
