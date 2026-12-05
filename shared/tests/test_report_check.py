import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import report_check as rc
import writing_check as wc
import os

REVIEW = """# Review record

## Content inventory
Summary: keep, 60/100 words. Findings: shortened to 40 words each.

## Skim review
Would book the session first. Moved the questions into the summary.
"""

GOOD_MD = """# Report

## Summary
<!-- budget: 30 -->
The checkout asks for an account before payment, and the delivery fee appears only at the last step.

## Findings
<!-- budget: 40 -->
F-001: forced account at checkout. Fix: offer guest checkout.
"""

BAD_MD = """# Report

## Summary
<!-- budget: 5 -->
The checkout asks for an account before payment, and the delivery fee appears only at the last step.
The checkout asks for an account before payment, and the delivery fee appears only at the last step.
This is a pivotal moment — I hope this helps.
"""


def have_browser():
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return subprocess.run(['node', '-e', "require('playwright')"], capture_output=True, env=rc.node_env()).returncode == 0


class Markdown(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        os.environ['PM_TOOLKIT_WRITING_STATE'] = str(self.d / 'state')

    def tearDown(self):
        os.environ.pop('PM_TOOLKIT_WRITING_STATE', None)

    def test_good_report_passes(self):
        (self.d / 'report.md').write_text(GOOD_MD)
        (self.d / 'review.md').write_text(REVIEW)
        self.assertFalse(rc.check(self.d / 'report.md')['pass'])
        wc.record_review(self.d / 'report.md', [8, 8, 7, 8], 8, reviewer='copy-reviewer')
        r = rc.check(self.d / 'report.md')
        self.assertTrue(r['pass'], r['problems'])
        self.assertEqual([b['label'] for b in r['budgets']], ['Summary', 'Findings'])

    def test_bad_report_fails(self):
        (self.d / 'report.md').write_text(BAD_MD)
        (self.d / 'review.md').write_text('# Review\n\n## Skim review\nFine.\n')
        r = rc.check(self.d / 'report.md')
        self.assertFalse(r['pass'])
        text = ' '.join(r['problems'])
        self.assertIn('over budget: Summary', text)
        self.assertIn('stock phrase', text)
        self.assertIn('dash', text)
        self.assertIn('Content inventory', text)
        self.assertIn('copy review', text)
        self.assertTrue(any('repeated' in w for w in r['warnings']))
        self.assertTrue(any('pivotal' in w for w in r['warnings']))

    def test_missing_budgets_and_review(self):
        (self.d / 'report.md').write_text('# Report\n\n## Summary\nShort.\n')
        r = rc.check(self.d / 'report.md')
        self.assertFalse(r['pass'])
        self.assertTrue(any('no word budgets' in p for p in r['problems']))
        self.assertTrue(any('review record missing' in p for p in r['problems']))


@unittest.skipUnless(have_browser(), 'Playwright not available')
class Html(unittest.TestCase):
    def test_script_rendered_rows_count(self):
        d = Path(tempfile.mkdtemp())
        os.environ['PM_TOOLKIT_WRITING_STATE'] = str(d / 'state')
        (d / 'review.md').write_text(REVIEW)
        (d / 'index.html').write_text("""<!doctype html><html><body>
<section data-budget="20" data-budget-label="summary"><p>One short summary line.</p></section>
<div id="rows"></div><p class="proto-only">review note with many many many many many words that should not count</p>
<script>document.getElementById('rows').innerHTML =
  '<div data-budget="5" data-budget-label="F-001">this finding row has far too many words in it</div>';</script>
</body></html>""")
        r = rc.check(d / 'index.html')
        self.assertFalse(r['pass'])
        self.assertEqual([b['label'] for b in r['over_budget']], ['F-001'])


if __name__ == '__main__':
    unittest.main()
