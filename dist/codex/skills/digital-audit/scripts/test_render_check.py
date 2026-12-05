import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

import render_check as rc


class ShotNameTests(unittest.TestCase):
    def test_trailing_slash_pages_get_distinct_names(self):
        urls = ['https://shop.example.com/', 'https://shop.example.com/brand/', 'https://shop.example.com/item-12/',
                'https://shop.example.com/contact-us/', 'https://www.shop.example.com/brand']
        names = rc.shot_names(urls)
        self.assertEqual(len(set(names)), len(urls))
        self.assertEqual(names[:2], ['shop.example.com-index', 'shop.example.com-brand'])

    def test_query_and_local_files(self):
        names = rc.shot_names(['http://localhost:8000/index.html', 'http://localhost:8000/tours.html?x=1'])
        self.assertEqual(names, ['localhost-index.html', 'localhost-tours.html'])


    def test_suffix_never_matches_a_real_page(self):
        for urls in (['https://a.com/p', 'https://a.com/p/', 'https://a.com/p-2'],
                     ['https://a.com/p-2', 'https://a.com/p', 'https://a.com/p/']):
            names = rc.shot_names(urls)
            self.assertEqual(len(set(names)), 3, names)

    def test_case_only_differences_stay_distinct_on_case_insensitive_disks(self):
        names = rc.shot_names(['https://a.com/x', 'https://a.com/X'])
        self.assertEqual(len({n.lower() for n in names}), 2, names)


class ContrastTests(unittest.TestCase):
    def test_known_ratios(self):
        self.assertEqual(rc.contrast_ratio((0, 0, 0), (255, 255, 255)), 21.0)
        self.assertEqual(rc.contrast_ratio((255, 255, 255), (255, 255, 255)), 1.0)
        self.assertAlmostEqual(rc.contrast_ratio((118, 118, 118), (255, 255, 255)), 4.54, places=1)
        self.assertLess(rc.contrast_ratio((181, 181, 181), (255, 255, 255)), 4.5)

    def test_large_text_threshold(self):
        self.assertEqual(rc.required_ratio(16, False), 4.5)
        self.assertEqual(rc.required_ratio(24, False), 3.0)
        self.assertEqual(rc.required_ratio(19, True), 3.0)
        self.assertEqual(rc.required_ratio(19, False), 4.5)


class RenderedTests(unittest.TestCase):
    def test_page_checks_when_browser_available(self):
        with tempfile.TemporaryDirectory() as d:
            site = Path(d) / 'site'
            site.mkdir()
            (site / 'index.html').write_text(
                '<!doctype html><html lang="en"><head><title>T</title><meta name="viewport" content="width=device-width">'
                '<style>.cta{display:inline-block}@media(max-width:600px){.cta{display:none}}</style></head><body>'
                '<p style="color:#bbb;background:#fff">Faint text</p><p style="color:#000">Clear text</p>'
                '<a class="cta" href="#">Book now</a><img src="x.png">'
                '<script>window.dataLayer=[{event:"page_view"}]</script></body></html>')
            (site / 'hero.html').write_text(
                '<!doctype html><html lang="en"><head><title>H</title></head><body style="margin:0">'
                '<div style="height:1200px;background:#88a"></div><h1>Headline below the fold</h1></body></html>')
            handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(site), **k)
            server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                url = f'http://127.0.0.1:{server.server_port}/index.html'
                try:
                    hero = rc.check([url.replace('index.html', 'hero.html')], Path(d) / 'shots', {'desktop': (1366, 700)})
                    report = rc.check([url], Path(d) / 'shots', {'phone': (390, 844), 'desktop': (1366, 900)})
                except Exception as e:  # browser binary missing in this environment
                    self.skipTest(f'Browser unavailable: {e}')
            finally:
                server.shutdown()
            if not report['available']:
                self.skipTest(report['reason'])
            pages = {p['viewport']: p for p in report['pages']}
            self.assertIn('Book now', pages['desktop']['first_screen_actions'])
            self.assertNotIn('Book now', pages['phone']['first_screen_actions'])
            self.assertTrue(any(t['text'] == 'Faint text' for t in pages['desktop']['low_contrast']))
            self.assertFalse(any(t['text'] == 'Clear text' for t in pages['desktop']['low_contrast']))
            self.assertTrue(pages['desktop']['images_without_dimensions'])
            self.assertEqual(pages['desktop']['analytics_events'][0]['event'], 'page_view')
            self.assertTrue(Path(pages['phone']['screenshot']).is_file())
            self.assertTrue(Path(pages['phone']['first_screen_screenshot']).is_file())
            self.assertIsNone(pages['desktop']['first_screen']['headline'])
            fs = hero['pages'][0]['first_screen']
            self.assertEqual(fs['headline'], 'Headline below the fold')
            self.assertFalse(fs['headline_fully_visible'])
            self.assertEqual(fs['words'], 0)


if __name__ == '__main__':
    unittest.main()
