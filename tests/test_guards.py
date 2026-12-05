import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guards  # noqa: E402


class GuardMapTests(unittest.TestCase):
    def test_units_are_sections_and_bold_rules(self):
        text = ('---\nname: x\n---\n# X\n\n- **Top rule.** Before sections.\n\n## Pass 1. Map\nA table.\n'
                '- **Every group.** One row each.\n- plain bullet with **bold** inside\n\n## Rules\n**Never invent.** Facts only.\n')
        keys = [k for k, _ in guards.units(text)]
        self.assertEqual(keys, ['## Pass 1. Map', '**Every group.**', '## Rules', '**Never invent.**', '**Top rule.**'])

    def test_guess_finds_scripts_and_defaults_to_none(self):
        self.assertEqual(guards.guess_guard('no-such-skill', 'Run `python3 scripts/render_check.py <url>` first.'),
                         {'kind': 'check', 'ref': 'render_check.py'})
        self.assertEqual(guards.guess_guard('no-such-skill', 'Be kind.')['kind'], 'none')

    def test_leak_pattern(self):
        self.assertTrue(guards.LEAK.search('captured from https://example.org/x'))
        self.assertTrue(guards.LEAK.search('the clientsite.com redesign'))
        self.assertFalse(guards.LEAK.search('0.7.3: competitive benchmarking in the audit'))


if __name__ == '__main__':
    unittest.main()
