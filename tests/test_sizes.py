import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sizes  # noqa: E402


class SizeRatchetTests(unittest.TestCase):
    def test_growth_fails_and_shrinkage_is_recorded(self):
        current = {'a': {'skill_md': 110, 'always_loaded': 200}, 'b': {'skill_md': 90, 'always_loaded': 90},
                   'new': {'skill_md': 10, 'always_loaded': 10}}
        allowed = {'a': {'words': 100, 'loaded': 200}, 'b': {'words': 100, 'loaded': 100}, 'gone': {'words': 5, 'loaded': 5}}
        problems = sizes.check(current, {k: dict(v) for k, v in allowed.items()})
        self.assertEqual(len(problems), 2)
        self.assertTrue(problems[0].startswith('a: SKILL.md has 110 words, 100 allowed'))
        self.assertIn('new: not in sizes.json', problems[1])
        updated, shrank = sizes.update(current, {k: dict(v) for k, v in allowed.items()})
        self.assertEqual(updated['b']['words'], 90)
        self.assertEqual(updated['a']['words'], 100)  # update never raises an allowance
        self.assertNotIn('gone', updated)
        self.assertEqual(shrank, ['b'])

    def test_loaded_words_ratchet(self):
        current = {'a': {'skill_md': 100, 'always_loaded': 260}, 'b': {'skill_md': 50, 'always_loaded': 80}}
        allowed = {'a': {'words': 100, 'loaded': 250}, 'b': {'words': 50}}
        problems = sizes.check(current, {k: dict(v) for k, v in allowed.items()})
        self.assertEqual(len(problems), 2)
        self.assertTrue(problems[0].startswith('a: loads 260 words, 250 allowed'))
        self.assertIn('b: no always-loaded allowance', problems[1])
        updated, shrank = sizes.update(current, {k: dict(v) for k, v in allowed.items()})
        self.assertEqual(updated['a']['loaded'], 250)  # never raised
        self.assertEqual(updated['b']['loaded'], 80)  # recorded once when missing
        self.assertEqual(shrank, [])
        updated, shrank = sizes.update({'a': {'skill_md': 100, 'always_loaded': 200}}, {'a': {'words': 100, 'loaded': 250}})
        self.assertEqual((updated['a']['loaded'], shrank), (200, ['a']))

    def test_count_ignores_frontmatter(self):
        self.assertEqual(sizes.count('---\nname: x\ndescription: many words here\n---\n# Title\nOne two.'), 4)


if __name__ == '__main__':
    unittest.main()
