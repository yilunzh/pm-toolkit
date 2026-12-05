import unittest

import worksheet_check as wc

DONE = """# Audit worksheet
## Pass 5. Facts
Prices agree.
## Pass 6. Competitive benchmark
Captured 2026-11-23.
| Stage | Client | Lake Paddle Co | River Tours | Hotel X |
|---|---|---|---|---|
| First screen | photo only | dates first (https://www.lakepaddle.com/) | price first (https://rivertours.co/book) | https://hotelx.com/rooms |
See https://www.kayakclient.com/tours for the client.
## Pass 7. Themes
"""

SKIPPED = """## Pass 6. Benchmark
Not done: no competitor pages captured in this run.
## Pass 7. Themes
"""


class WorksheetCheckTests(unittest.TestCase):
    def test_done_benchmark_passes_and_excludes_client(self):
        r = wc.check(DONE, ['kayakclient.com'])
        self.assertEqual(r['status'], 'pass')
        self.assertEqual(r['competitors'], ['hotelx.com', 'lakepaddle.com', 'rivertours.co'])

    def test_not_done_fails(self):
        r = wc.check(SKIPPED, ['kayakclient.com'])
        self.assertEqual(r['status'], 'fail')
        self.assertIn('need at least 3', r['problems'][0])

    def test_missing_section_fails(self):
        self.assertEqual(wc.check('## Pass 5. Facts\nok\n', [])['status'], 'fail')

    def test_client_subdomains_and_search_hosts_do_not_count(self):
        text = '## Benchmark\n2026-11-23 https://book.kayakclient.com/ https://www.google.com/search?q=x https://a.com https://b.com\n'
        r = wc.check(text, ['kayakclient.com'])
        self.assertEqual(r['competitors'], ['a.com', 'b.com'])
        self.assertEqual(r['status'], 'fail')

    def test_missing_capture_date_warns(self):
        r = wc.check(DONE.replace('Captured 2026-11-23.', ''), ['kayakclient.com'])
        self.assertEqual(r['status'], 'pass')
        self.assertIn('capture date', r['warnings'][0])

    def test_bare_domains_count_and_file_names_do_not(self):
        text = ('## Pass 6. Benchmark\nUrban Kayaks (urbankayaks.com), Kayak Chicago (www.kayakchicago.com), '
                'Great Turtle (mackinawkayak.com). Saved to findings.json and shots/index.html; client kayakclient.com.\n')
        r = wc.check(text, ['kayakclient.com'])
        self.assertEqual(r['competitors'], ['kayakchicago.com', 'mackinawkayak.com', 'urbankayaks.com'])
        self.assertEqual(r['status'], 'pass')

    def test_recorded_fetch_failure_is_blocked_not_fail(self):
        text = SKIPPED.replace('Not done: no competitor pages captured in this run.',
                               'Web access failed: curl https://www.lakepaddle.com/ returned "Could not resolve host"')
        r = wc.check(text, [])
        self.assertEqual(r['status'], 'blocked')
        self.assertTrue(r['pass'])

    def test_failure_line_without_url_or_error_still_fails(self):
        r = wc.check(SKIPPED.replace('Not done', 'Web access failed: none'), [])
        self.assertEqual(r['status'], 'fail')

    def test_stops_at_next_heading(self):
        text = '## Pass 6. Benchmark\nNot done.\n## Pass 7. Themes\nhttps://a.com https://b.com https://c.com 2026-11-23\n'
        self.assertEqual(wc.check(text, [])['status'], 'fail')


if __name__ == '__main__':
    unittest.main()
