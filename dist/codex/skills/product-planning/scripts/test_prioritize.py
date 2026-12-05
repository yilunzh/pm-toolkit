import contextlib
import io
import json
import os
import tempfile
import unittest

import prioritize


class ScoreTest(unittest.TestCase):
    def test_rice_ranks_by_score(self):
        rows = [
            {'name': 'trade-in', 'reach': '4000', 'impact': '2', 'confidence': '0.8', 'effort': '4'},
            {'name': 'price-lock', 'reach': '6000', 'impact': '1', 'confidence': '0.5', 'effort': '2'},
        ]
        scored, rejected = prioritize.score(rows, 'rice')
        self.assertEqual(rejected, [])
        self.assertEqual([r['name'] for r in scored], ['trade-in', 'price-lock'])
        self.assertEqual(scored[0]['score'], 1600.0)
        self.assertEqual(scored[1]['score'], 1500.0)
        self.assertEqual(scored[0]['rank'], 1)

    def test_cd3(self):
        scored, _ = prioritize.score([{'name': 'a', 'cost_of_delay': '9000', 'duration': '3'}], 'cd3')
        self.assertEqual(scored[0]['score'], 3000.0)

    def test_ice(self):
        scored, _ = prioritize.score([{'name': 'a', 'impact': '5', 'confidence': '4', 'ease': '3'}], 'ice')
        self.assertEqual(scored[0]['score'], 60.0)

    def test_rejects_bad_rows(self):
        rows = [{'name': 'zero', 'reach': '1', 'impact': '1', 'confidence': '1', 'effort': '0'},
                {'name': 'blank', 'reach': '', 'impact': '1', 'confidence': '1', 'effort': '1'}]
        scored, rejected = prioritize.score(rows, 'rice')
        self.assertEqual(scored, [])
        self.assertEqual({r['name'] for r in rejected}, {'zero', 'blank'})

    def test_cli_json(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'items.csv')
            with open(path, 'w') as f:
                f.write('name,impact,confidence,ease\nx,2,2,2\n')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = prioritize.main([path, '--method', 'ice', '--json'])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out.getvalue())['ranked'][0]['score'], 8.0)


if __name__ == '__main__':
    unittest.main()
