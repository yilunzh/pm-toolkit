"""Rendered checks for a digital audit: screenshots, first-screen actions, contrast, images, analytics, console.

  python3 render_check.py URL [URL ...] --out DIR [--phone 390x844] [--desktop 1366x700]

Uses Playwright with Chromium, from Python if installed, otherwise from Node (`require('playwright')`). Without either, prints
{"available": false, ...} and exits 0, so the audit can record the check under not_assessed.
Read-only towards the site: it only loads pages and never submits forms. It reports measurements,
not severity.
"""
import argparse
import json
import re
import sys
from pathlib import Path


def relative_luminance(rgb):
    def channel(c):
        c = c / 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(v) for v in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg):
    """WCAG contrast ratio between two RGB tuples (0-255)."""
    a, b = relative_luminance(fg), relative_luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return round((hi + 0.05) / (lo + 0.05), 2)


def required_ratio(font_px, bold):
    """4.5:1 for normal text; 3:1 for large text (>= 24px, or >= 18.66px bold)."""
    return 3.0 if font_px >= 24 or (bold and font_px >= 18.66) else 4.5


PAGE_JS = r"""
() => {
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null;
    const p = m[1].split(',').map(x => parseFloat(x)); return {rgb: p.slice(0,3), a: p.length > 3 ? p[3] : 1}; };
  const bgOf = el => { for (let n = el; n; n = n.parentElement) {
      const s = getComputedStyle(n); if (s.backgroundImage && s.backgroundImage !== 'none') return null;
      const c = parse(s.backgroundColor); if (c && c.a > 0.9) return c.rgb; } return [255,255,255]; };
  const visible = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
      return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity) > 0; };
  const text = [];
  for (const el of document.querySelectorAll('body *')) {
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join(' ').trim();
    if (!own || !visible(el)) continue;
    const s = getComputedStyle(el); const fg = parse(s.color); const bg = bgOf(el);
    if (!fg || !bg) continue;
    text.push({text: own.slice(0, 60), fg: fg.rgb, bg, px: parseFloat(s.fontSize), bold: parseInt(s.fontWeight) >= 700});
  }
  const vh = innerHeight;
  const actions = [...document.querySelectorAll('a,button,input[type=submit]')]
    .filter(e => visible(e) && e.getBoundingClientRect().top < vh)
    .map(e => (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().slice(0, 50)).filter(Boolean);
  const imgs = [...document.images].map(i => ({src: i.currentSrc || i.src, w_attr: i.getAttribute('width'), h_attr: i.getAttribute('height'),
      alt: i.getAttribute('alt'), natural: [i.naturalWidth, i.naturalHeight]}));
  const inView = e => { const r = e.getBoundingClientRect(); return visible(e) && r.top < vh && r.bottom > 0; };
  const h1 = [...document.querySelectorAll('h1')].find(visible);
  const h1r = h1 && h1.getBoundingClientRect();
  let imgArea = 0;
  for (const i of document.images) { if (!inView(i)) continue; const r = i.getBoundingClientRect();
    imgArea += Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0)) * Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0)); }
  let words = 0;
  for (const el of document.querySelectorAll('body *')) {
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join(' ').trim();
    if (own && inView(el)) words += own.split(/\s+/).length; }
  const firstScreen = {headline: h1 ? h1.innerText.trim().slice(0, 80) : null,
      headline_fully_visible: !!(h1r && h1r.top >= 0 && h1r.bottom <= vh), words,
      image_share: Math.round(100 * Math.min(1, imgArea / (innerWidth * vh))) / 100};
  return {title: document.title, text, actions, imgs, firstScreen, dataLayer: JSON.parse(JSON.stringify(window.dataLayer || []))};
}
"""


NODE_RUNNER = r"""
const {chromium} = require('playwright');
const [urls, names, out, viewports, pageJs] = JSON.parse(process.argv[1]);
(async () => {
  const browser = await chromium.launch();
  const raw = [];
  for (const [i, url] of urls.entries()) for (const [name, [w, h]] of Object.entries(viewports)) {
    const page = await browser.newPage({viewport: {width: w, height: h}});
    const consoleErrors = [], sizes = {};
    page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text()); });
    page.on('response', r => { sizes[r.url()] = parseInt(r.headers()['content-length'] || '0'); });
    await page.goto(url, {waitUntil: 'networkidle'});
    const shot = `${out}/${names[i]}-${name}.png`;
    await page.screenshot({path: shot, fullPage: true});
    await page.screenshot({path: shot.replace(/\.png$/, '-first-screen.png')});
    const data = await page.evaluate(`(${pageJs})()`);
    raw.push({url, viewport: name, screenshot: shot, data, console: consoleErrors, sizes});
    await page.close();
  }
  await browser.close();
  process.stdout.write(JSON.stringify(raw));
})().catch(e => { process.stderr.write(String(e)); process.exit(1); });
"""


def shot_names(urls):
    """One distinct file stem per URL: host and path, so /a/ and /b/ never overwrite each other."""
    from urllib.parse import urlsplit
    names, used = [], set()
    for url in urls:
        parts = urlsplit(url)
        stem = '-'.join(x for x in [parts.netloc.split(':')[0].removeprefix('www.')] + parts.path.split('/') if x)
        stem = re.sub(r'[^A-Za-z0-9._-]+', '-', stem).strip('-.')[:80] or 'page'
        if parts.path.strip('/') == '':
            stem += '-index'
        name, n = stem, 1
        while name.lower() in used:  # case-insensitive: macOS and Windows file systems ignore case
            n += 1
            name = f'{stem}-{n}'
        used.add(name.lower())
        names.append(name)
    return names


def collect_python(urls, out, viewports):
    from playwright.sync_api import sync_playwright
    raw = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for url, stem in zip(urls, shot_names(urls)):
            for name, (w, h) in viewports.items():
                page = browser.new_page(viewport={'width': w, 'height': h})
                console, sizes = [], {}
                page.on('console', lambda m, c=console: c.append(m.text) if m.type == 'error' else None)
                page.on('response', lambda r, s=sizes: s.__setitem__(r.url, int(r.headers.get('content-length') or 0)))
                page.goto(url, wait_until='networkidle')
                shot = Path(out) / f"{stem}-{name}.png"
                page.screenshot(path=str(shot), full_page=True)
                page.screenshot(path=re.sub(r'\.png$', '-first-screen.png', str(shot)))
                raw.append({'url': url, 'viewport': name, 'screenshot': str(shot), 'data': page.evaluate(PAGE_JS),
                            'console': console, 'sizes': sizes})
                page.close()
        browser.close()
    return raw


def collect_node(urls, out, viewports):
    import shutil
    import subprocess
    if not shutil.which('node'):
        raise ImportError('node not found')
    args = json.dumps([urls, shot_names(urls), str(out), {k: list(v) for k, v in viewports.items()}, PAGE_JS.strip()])
    p = subprocess.run(['node', '-e', NODE_RUNNER, args], capture_output=True, text=True, timeout=600)
    if p.returncode != 0:
        if 'Cannot find module' in p.stderr:
            raise ImportError('Node playwright not installed')
        raise RuntimeError(p.stderr[-500:])
    return json.loads(p.stdout)


def analyze(raw):
    report = {'available': True, 'pages': []}
    for r in raw:
        data, sizes = r['data'], r['sizes']
        low = []
        for t in data['text']:
            ratio = contrast_ratio(t['fg'], t['bg'])
            need = required_ratio(t['px'], t['bold'])
            if ratio < need:
                low.append({'text': t['text'], 'ratio': ratio, 'required': need})
        images = [{'src': i['src'], 'kb': round(sizes.get(i['src'], 0) / 1024), 'has_dimensions': bool(i['w_attr'] and i['h_attr']),
                   'alt': i['alt']} for i in data['imgs']]
        report['pages'].append({
            'url': r['url'], 'viewport': r['viewport'], 'title': data['title'], 'screenshot': r['screenshot'],
            'first_screen_screenshot': re.sub(r'\.png$', '-first-screen.png', r['screenshot']),
            'first_screen': data.get('firstScreen'), 'first_screen_actions': data['actions'], 'low_contrast': low[:40],
            'images_without_dimensions': [i['src'] for i in images if not i['has_dimensions']],
            'heavy_images_over_300kb': [i for i in images if i['kb'] > 300],
            'images_missing_alt': [i['src'] for i in images if i['alt'] is None],
            'analytics_events': data['dataLayer'], 'console_errors': r['console']})
    return report


def check(urls, out, viewports):
    Path(out).mkdir(parents=True, exist_ok=True)
    for collect in (collect_python, collect_node):
        try:
            return analyze(collect(urls, out, viewports))
        except ImportError:
            continue
    return {'available': False, 'reason': 'No browser automation found (Python or Node Playwright); record rendered checks under not_assessed.'}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('urls', nargs='+')
    p.add_argument('--out', required=True)
    p.add_argument('--phone', default='390x844')
    p.add_argument('--desktop', default='1366x700', help='A 1366x768 laptop minus browser chrome')
    a = p.parse_args(argv)
    size = lambda s: tuple(int(x) for x in s.lower().split('x'))
    print(json.dumps(check(a.urls, a.out, {'phone': size(a.phone), 'desktop': size(a.desktop)}), indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
