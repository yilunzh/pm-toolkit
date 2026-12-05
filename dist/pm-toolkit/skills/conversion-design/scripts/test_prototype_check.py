import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import prototype_check as pc

SPEC = """# Spec

## Screens
| ID | Screen | Purpose |
|---|---|---|
| S1 | Choose service | pick one |
| **S2** | Pick a time | slots |
| S3 | Confirm | review |

## States
| ID | Screen | State | How to reach it |
|---|---|---|---|
| ST1 | S2 | name missing | submit empty |
| ST2 | S3 | payment declined | not prototyped: needs the payment provider |

## Acceptance criteria
| S9 | not a screen row | ignored outside the Screens section |
"""

STYLE = '<style>[data-screen]{display:none} [data-screen].on{display:block} button{min-height:44px;min-width:44px}</style>'
NAV = """<script>
document.addEventListener('click', e => { const t = e.target.closest('[data-goto]'); if (!t) return;
  document.querySelectorAll('[data-screen]').forEach(s => s.classList.toggle('on', s.dataset.screen === t.dataset.goto)); });
</script>"""

GOOD = f"""<!doctype html><html><head><meta name=viewport content="width=device-width">{STYLE}</head><body>
<section data-screen="S1" data-entry class="on"><h1>Choose</h1><button data-goto="S2">Next</button></section>
<section data-screen="S2"><p data-state="ST1" hidden>Enter your name</p><label>Name <input name="name" required></label><button data-goto="S3">Next</button><button data-goto="S1">Back</button></section>
<section data-screen="S3" data-commit data-budget-first="40"><div data-budget="8" data-budget-label="summary card">Your booking is set.</div><p>Done. Call <span class="confirm"><span class="fb">the store</span><span class="ph" hidden>[confirm: store phone]</span></span></p><button data-goto="S1">Start again</button></section>
{NAV}</body></html>"""

BAD = f"""<!doctype html><html><head><meta name=viewport content="width=device-width">{STYLE}</head><body>
<section data-screen="S1" class="on"><h1>Choose</h1><div data-budget="3" data-budget-label="card">far too many words for this card</div><button data-goto="S4">Next</button>
  <div style="width:1200px">wide</div><input name="email"><a href="#">See similar cars</a><p>Deposit: [confirm: amount]</p></section>
<section data-screen="S2"><p>orphan</p></section>
{NAV}<script>throw new Error('boom')</script></body></html>"""


BRAND = """# Brand

## Positioning
- **Seen as:** premium and expert, not the cheap option.
- **Words to avoid:** afford*, cheap*, "lowest price"
"""


def have_browser():
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return subprocess.run(['node', '-e', "require('playwright')"], capture_output=True, env=pc.node_env()).returncode == 0


class SpecParsing(unittest.TestCase):
    def test_reads_screen_ids_only_from_screens_section(self):
        self.assertEqual(pc.spec_screens(SPEC), ['S1', 'S2', 'S3'])

    def test_no_screens_section(self):
        self.assertEqual(pc.spec_screens('# Spec\n| S1 | x |'), [])


@unittest.skipUnless(have_browser(), 'Playwright not available')
class PrototypeRuns(unittest.TestCase):
    def run_check(self, html, d=None, *extra, brand=BRAND):
        d = d or Path(tempfile.mkdtemp())
        (d / 'spec.md').write_text(SPEC)
        (d / 'index.html').write_text(html)
        if brand is not None:
            (d / 'brand.md').write_text(brand)
        p = subprocess.run([sys.executable, str(Path(__file__).parent / 'prototype_check.py'), '--spec', str(d / 'spec.md'),
                            '--prototype', str(d / 'index.html'), '--out', str(d / 'shots'), *extra], capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_density_review_must_be_recorded_and_holds_the_word_count(self):
        d = Path(tempfile.mkdtemp())
        # Built and budgeted, but nobody has reviewed how much the screens say: fail, naming the step.
        code, r = self.run_check(GOOD, d)
        self.assertEqual(code, 1)
        self.assertEqual(r['density_review']['status'], 'missing')
        self.assertTrue(any('density review not recorded' in p for p in r['problems']), r['problems'])
        # Recording the review passes, and so does the next plain run.
        code, r = self.run_check(GOOD, d, '--density-reviewed', 'fresh reviewer')
        self.assertEqual((code, r['density_review']['status']), (0, 'recorded'))
        code, r = self.run_check(GOOD, d)
        self.assertEqual((code, r['density_review']['status']), (0, 'current'))
        # A revision that adds words to a first screen fails until the review runs again.
        wordier = GOOD.replace('<h1>Choose</h1>', '<h1>Choose</h1><p>Six more words nobody reviewed yet.</p>')
        code, r = self.run_check(wordier, d)
        self.assertEqual(code, 1)
        self.assertEqual(r['density_review']['status'], 'stale')
        self.assertIn('S1 first screen 2 -> 8 words', r['density_review']['grown'])
        # Cutting words never needs a new review.
        code, r = self.run_check(GOOD.replace('Start again', 'Restart'), d)
        self.assertEqual((code, r['density_review']['status']), (0, 'current'))

    def test_copy_must_fit_the_positioning_in_brand_md(self):
        # No positioning written down: fail, naming the pass.
        code, r = self.run_check(GOOD, None, '--density-reviewed', 'fresh reviewer', brand='# Brand\n\n## Tone\nWarm.\n')
        self.assertEqual((code, r['positioning']['status']), (1, 'missing'))
        self.assertTrue(any('## Positioning' in p for p in r['problems']), r['problems'])
        # A premium business whose page talks about what the buyer can afford: fail, naming the screen and the word.
        off = GOOD.replace('<h1>Choose</h1>', '<h1>Choose</h1><p>See what you can afford. Affordable plans.</p>')
        code, r = self.run_check(off, None, '--density-reviewed', 'fresh reviewer')
        self.assertEqual((code, r['positioning']['status']), (1, 'off_positioning'))
        self.assertEqual(sorted(w.lower() for w in r['positioning']['found']['S1']), ['afford', 'affordable'])
        # A phrase matches as a phrase; a word that only contains a listed word does not.
        code, r = self.run_check(GOOD.replace('<h1>Choose</h1>', '<h1>Choose</h1><p>The lowest  price. Cheapest.</p>'), None, '--density-reviewed', 'x')
        self.assertEqual(sorted(w.lower() for w in r['positioning']['found']['S1']), ['cheapest', 'lowest price'])
        # "none" is a decision: a value retailer may rule nothing out.
        code, r = self.run_check(off, None, '--density-reviewed', 'fresh reviewer', brand='## Positioning\n- **Seen as:** the low-price choice.\n- **Words to avoid:** none; price is the point.\n')
        self.assertEqual((code, r['positioning']['status']), (0, 'ok'))

    def test_consumer_prototype_without_budgets_fails(self):
        bare = GOOD.replace(' data-budget-first="40"', '').replace(' data-budget="8" data-budget-label="summary card"', '')
        code, r = self.run_check(bare, None, '--density-reviewed', 'fresh reviewer')
        self.assertEqual(code, 1)
        self.assertTrue(any('no word budgets declared' in p for p in r['problems']), r['problems'])

    def test_prototype_without_an_entry_screen_is_left_alone(self):
        # Internal tools run this checker too; they mark no data-entry screen and owe no budgets or density review.
        tool = GOOD.replace(' data-entry', '').replace(' data-budget-first="40"', '').replace(' data-budget="8" data-budget-label="summary card"', '')
        self.assertNotIn('data-entry', tool)
        code, r = self.run_check(tool, brand=None)
        self.assertEqual(r['density_review']['status'], 'not_required')
        self.assertEqual(r['positioning']['status'], 'not_required')
        self.assertFalse(any('budget' in p or 'density' in p or 'Positioning' in p for p in r['problems']), r['problems'])

    def test_good_prototype_passes(self):
        code, r = self.run_check(GOOD, None, '--density-reviewed', 'fresh reviewer')
        self.assertTrue(r['pass'], r['problems'])
        self.assertEqual(code, 0)
        self.assertEqual(r['viewports']['phone']['reached'], ['S1', 'S2', 'S3'])
        self.assertEqual(r['spec_states'], ['ST1', 'ST2'])
        self.assertEqual(r['states_missing_in_prototype'], [])
        self.assertTrue(all(Path(p).exists() for p in r['viewports']['phone']['screenshots'].values()))
        text = Path(r['screen_text']).read_text()
        self.assertIn('## S3', text)
        self.assertIn('Start again', text)
        self.assertEqual(r['viewports']['phone']['over_budget'], {})
        self.assertGreater(r['viewports']['phone']['words']['S3']['first_screen'], 0)
        # Taps to commit: screen-to-screen clicks on the shortest path to the screen marked data-commit.
        self.assertEqual(r['viewports']['phone']['taps_to_commit'], {'S3': 2})
        self.assertEqual(r['viewports']['phone']['taps_from_entry'], {'S1': 0, 'S2': 1, 'S3': 2})
        self.assertEqual(r['viewports']['phone']['entry_first_screen_words'], {'S1': 2})

    def test_entry_page_over_first_screen_cap_fails(self):
        wordy = GOOD.replace('<h1>Choose</h1>', '<h1>Choose</h1><p>' + ' '.join(['word'] * 60) + '</p>')
        code, r = self.run_check(wordy)
        self.assertEqual(code, 1)
        self.assertTrue(any('entry page' in p and 'over the cap of 45' for p in r['problems']), r['problems'])

    def test_mismatches_fail(self):
        code, r = self.run_check(BAD)
        self.assertEqual(code, 1)
        self.assertFalse(r['pass'])
        self.assertEqual(r['missing_in_prototype'], ['S3'])
        phone = r['viewports']['phone']
        self.assertIn('S2', phone['unreachable'])
        self.assertEqual(phone['broken_gotos'], ['S1 -> S4'])
        self.assertEqual(phone['sideways_scroll'], ['S1'])
        self.assertTrue(phone['page_errors'])
        self.assertIn('S1', phone['unlabeled_inputs'])
        self.assertEqual(phone['dead_ends'], {'S1': ['See similar cars']})
        self.assertTrue(any('data-commit' in w for w in r['warnings']))
        self.assertTrue(any('data-entry' in w for w in r['warnings']))
        self.assertEqual(r['states_missing_in_prototype'], ['ST1'])
        self.assertEqual(phone['placeholders_in_client_view'], ['S1'])
        self.assertEqual(phone['over_budget']['S1'][0]['label'], 'card')
        self.assertTrue(any('word budget' in p for p in r['problems']))


if __name__ == '__main__':
    unittest.main()
