import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import capture as cap


class PageNames(unittest.TestCase):
    def test_recent_capture_is_reused_without_fetching(self):
        import datetime, io, json, tempfile, contextlib
        from pathlib import Path
        today = datetime.date.today()
        with tempfile.TemporaryDirectory() as d:
            old = Path(d) / 'audit' / 'competitors'
            old.mkdir(parents=True)
            (old / 'rival.com-index-phone.png').write_bytes(b'png')
            (old / 'captures.json').write_text(json.dumps({'captures': [
                {'url': 'https://rival.com/', 'viewport': 'phone', 'file': str(old / 'rival.com-index-phone.png'),
                 'method': 'browser', 'captured_at': (today - datetime.timedelta(days=10)).isoformat()},
                {'url': 'https://stale.com/', 'viewport': 'phone', 'file': str(old / 'rival.com-index-phone.png'),
                 'method': 'browser', 'captured_at': (today - datetime.timedelta(days=40)).isoformat()}]}))
            found = cap.find_reusable([d], 28, today)
            self.assertIn(('https://rival.com/', 'phone'), found)
            self.assertNotIn(('https://stale.com/', 'phone'), found)
            out = Path(d) / 'design' / 'current'
            with contextlib.redirect_stdout(io.StringIO()):
                cap.main(['https://rival.com/', '--out', str(out), '--widths', 'phone', '--via', 'browser', '--reuse', d])
            rec = json.loads((out / 'captures.json').read_text())['captures'][0]
            self.assertEqual(rec['method'], 'reused')
            self.assertEqual(rec['captured_at'], (today - datetime.timedelta(days=10)).isoformat())
            self.assertTrue(Path(rec['file']).is_file())
            # A re-run for another page keeps this entry.
            (old / 'other.com-index-phone.png').write_bytes(b'png')
            cj = json.loads((old / 'captures.json').read_text())
            cj['captures'].append({'url': 'https://other.com/', 'viewport': 'phone', 'file': str(old / 'other.com-index-phone.png'),
                                   'method': 'browser', 'captured_at': today.isoformat()})
            (old / 'captures.json').write_text(json.dumps(cj))
            with contextlib.redirect_stdout(io.StringIO()):
                cap.main(['https://other.com/', '--out', str(out), '--widths', 'phone', '--via', 'browser', '--reuse', d])
            urls = {r['url'] for r in json.loads((out / 'captures.json').read_text())['captures']}
            self.assertEqual(urls, {'https://rival.com/', 'https://other.com/'})

    def test_distinct_names(self):
        names = cap.page_names(['https://www.shop.example/', 'https://shop.example/cars/x/', 'https://shop.example/cars/X'])
        self.assertEqual(names[0], 'shop.example-index')
        self.assertEqual(len({n.lower() for n in names}), 3)


class BlockDetection(unittest.TestCase):
    def test_status_codes(self):
        self.assertEqual(cap.blocked_reason(403, 'x', 'y' * 500), 'HTTP 403')

    def test_bot_check_text(self):
        self.assertIn('bot check', cap.blocked_reason(200, 'Just a moment...', 'Performing security verification ' * 20))

    def test_empty_page(self):
        self.assertEqual(cap.blocked_reason(200, 'Shop', 'Loading'), 'page rendered almost no text')

    def test_real_page(self):
        self.assertIsNone(cap.blocked_reason(200, 'Shop cars', 'Used cars for sale near you. ' * 30))


class NoKeyNoNetwork(unittest.TestCase):
    def test_urlbox_failure_is_reported_not_raised(self):
        orig = cap.URLBOX_ENDPOINT
        cap.URLBOX_ENDPOINT = 'http://127.0.0.1:9/render'
        try:
            ok, detail = cap.urlbox_capture('https://example.com', 390, 844, True, '/tmp/never.png')
        finally:
            cap.URLBOX_ENDPOINT = orig
        self.assertFalse(ok)
        self.assertIn('Urlbox', detail['error'])


if __name__ == '__main__':
    unittest.main()
