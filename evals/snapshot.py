#!/usr/bin/env python3
"""Freeze a carbon copy of real pages as an offline eval fixture.

  python3 evals/snapshot.py URL [URL ...] --out FIXTURE/site [--wait 2500]

For each URL it loads the page in a headless browser as an ordinary visitor (no disguise, no login, no
clicks, no form submissions, no spoofed device: phone is a 390 px window), scrolls to load lazy images, and saves:
- <page>.html and <page>-phone.html: the rendered DOM at desktop and phone width (sites lay out each
  width in script, so each is frozen separately), with scripts, iframes, trackers and event handlers
  removed, forms disabled, and stylesheets, images and fonts pointing at local copies. Links between
  captured pages point at the local copy for the same width; other links keep their live address.
- assets/: the stylesheets, images and fonts the page loaded, with url() references inside CSS rewritten.
- <page>-phone.jpg and <page>-desktop.jpg: full-page screenshots of the live page when it was frozen.
- snapshot.json: source URL, local files, status, title and capture time per page. A view that shows a
  bot check or error page is listed under `blocked` and not saved, and the command exits non-zero.

A frozen copy is a test fixture of a third party's public page. Keep it private (pm-toolkit-ops) unless
the site owner has agreed otherwise, and re-freeze rather than hand-edit when the site changes.
"""
import argparse
import datetime
import hashlib
import json
import mimetypes
import os
import posixpath
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'shared' / 'scripts'))
from capture import blocked_reason, node_env, page_names  # noqa: E402

KEEP = {'stylesheet', 'image', 'font'}
EXT = {'text/css': '.css', 'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp', 'image/avif': '.avif',
       'image/gif': '.gif', 'image/svg+xml': '.svg', 'image/x-icon': '.ico', 'image/vnd.microsoft.icon': '.ico',
       'font/woff2': '.woff2', 'font/woff': '.woff', 'font/ttf': '.ttf', 'font/otf': '.otf',
       'application/font-woff2': '.woff2', 'application/font-woff': '.woff', 'application/x-font-woff': '.woff'}

# Runs in node with Playwright. Prints JSON: one record per page with the cleaned DOM and the resources it loaded.
NODE_RUNNER = r"""
const {chromium} = require('playwright');
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const [jobs, assetDir, wait] = JSON.parse(process.argv[1]);
const KEEP = new Set(['stylesheet', 'image', 'font']);
const VIEWS = {desktop: {viewport: {width: 1366, height: 800}},
               phone: {viewport: {width: 390, height: 844}}};
(async () => {
  const browser = await chromium.launch();
  const out = [];
  for (const j of jobs) {
    const rec = {url: j.url, status: {}, title: '', text: {}, html: {}, resources: {}, errors: {}};
    for (const [view, opts] of Object.entries(VIEWS)) {
      const ctx = await browser.newContext(opts);
      const page = await ctx.newPage();
      const pending = [];
      page.on('response', r => pending.push((async () => {
        const t = r.request().resourceType();
        if (!KEEP.has(t) || r.status() >= 400 || rec.resources[r.url()]) return;
        try {
          const body = await r.body();
          if (!body.length && t !== 'stylesheet') return;  // an empty stylesheet is real; an empty image is not
          const file = path.join(assetDir, crypto.createHash('sha1').update(r.url()).digest('hex').slice(0, 16) + '.bin');
          fs.writeFileSync(file, body);
          rec.resources[r.url()] = {file, type: t, mime: (r.headers()['content-type'] || '').split(';')[0].trim()};
        } catch (e) {}
      })()));
      try {
        const resp = await page.goto(j.url, {waitUntil: 'domcontentloaded', timeout: 60000});
        rec.status[view] = resp ? resp.status() : null;
        try { await page.waitForLoadState('networkidle', {timeout: 15000}); } catch (e) {}
        await page.evaluate(async () => {
          for (let y = 0; y < document.body.scrollHeight; y += 600) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); }
          window.scrollTo(0, 0);
        });
        await page.waitForTimeout(wait);
        rec.title = rec.title || await page.title();
        rec.text[view] = (await page.evaluate(() => document.body ? document.body.innerText : '')).slice(0, 3000);
        await page.screenshot({path: j[view], fullPage: true, type: 'jpeg', quality: 70});
        // Freeze the visible state: computed lazy sources, no scripts, no handlers, no live forms.
        rec.html[view] = await page.evaluate(() => {
          // Tracking pixels are not part of the page a buyer sees.
          document.querySelectorAll('img').forEach(i => { if (i.complete && i.naturalWidth <= 1 && i.naturalHeight <= 1 && (i.getAttribute('src') || '').match(/^https?:/)) i.remove(); });
          document.querySelectorAll('img').forEach(i => {
            if (!i.getAttribute('src') && i.dataset.src) i.setAttribute('src', i.dataset.src);
            if (i.currentSrc && !(i.getAttribute('src') || '').startsWith('data:')) i.setAttribute('src', i.currentSrc);
            i.removeAttribute('loading');
          });
          document.querySelectorAll('style').forEach(s => { if (!s.textContent.trim() && s.sheet) { try { s.textContent = [...s.sheet.cssRules].map(r => r.cssText).join('\n'); } catch (e) {} } });
          document.querySelectorAll('script, iframe, noscript, object, embed, link[rel=preload], link[rel=modulepreload], link[rel=prefetch], link[rel=preconnect], link[rel=dns-prefetch], link[rel=manifest]').forEach(e => e.remove());
          document.querySelectorAll('*').forEach(e => { for (const a of [...e.attributes]) if (/^on/i.test(a.name)) e.removeAttribute(a.name); });
          document.querySelectorAll('form').forEach(f => { f.setAttribute('action', '#'); f.setAttribute('method', 'get'); f.setAttribute('data-frozen', ''); });
          document.querySelectorAll('[href^="javascript:"]').forEach(a => a.setAttribute('href', '#'));
          return '<!doctype html>\n' + document.documentElement.outerHTML;
        });
        // Images and stylesheets the page references but whose responses weren't seen (carousel slides off
        // screen, stylesheets injected late by script): fetch them as the same visitor.
        const wanted = await page.evaluate(() => [...document.querySelectorAll('img[src], source[srcset], img[srcset], link[rel=stylesheet][href]')]
          .flatMap(e => [e.getAttribute('src') || e.getAttribute('href'), ...(e.getAttribute('srcset') || '').split(',').map(x => x.trim().split(/\s+/)[0])])
          .filter(u => u && !u.startsWith('data:')).map(u => new URL(u, location.href).href));
        await Promise.allSettled(pending);
        for (const u of [...new Set(wanted)].filter(u => !rec.resources[u]).slice(0, 150)) {
          try {
            const r = await ctx.request.get(u, {timeout: 20000});
            const body = await r.body();
            const css = (r.headers()['content-type'] || '').startsWith('text/css');
            if (!r.ok() || (!body.length && !css)) continue;
            const file = path.join(assetDir, crypto.createHash('sha1').update(u).digest('hex').slice(0, 16) + '.bin');
            fs.writeFileSync(file, body);
            const mime = (r.headers()['content-type'] || '').split(';')[0].trim();
            rec.resources[u] = {file, type: mime === 'text/css' ? 'stylesheet' : 'image', mime};
          } catch (e) {}
        }
      } catch (e) { rec.errors[view] = String(e).slice(0, 300); }
      await Promise.allSettled(pending);  // every response body saved before the page closes
      await ctx.close();
    }
    out.push(rec);
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(String(e)); process.exit(1); });
"""

URL_IN_CSS = re.compile(r'url\(\s*([\'"]?)([^\'")]+)\1\s*\)', re.I)
IMPORT_IN_CSS = re.compile(r'@import\s+([\'"])([^\'"]+)\1', re.I)


def norm(url):
    """Compare URLs as the browser requests them: no fragment, dot segments resolved."""
    s = urlsplit(url)
    path = posixpath.normpath(s.path) if s.path not in ('', '/') else '/'
    if s.path.endswith('/') and path != '/':
        path += '/'
    return urlunsplit((s.scheme, s.netloc.lower(), path, s.query, ''))


def asset_name(url, mime, body):
    ext = EXT.get(mime) or mimetypes.guess_extension(mime or '') or Path(urlsplit(url).path).suffix[:6] or '.bin'
    return hashlib.sha1(body).hexdigest()[:16] + ext


def rewrite_css(css, base, assets, prefix=''):
    """Point url() and @import references in a stylesheet at local copies; leave the rest as written."""
    def sub(m):
        ref = m.group(2).strip()
        if ref.startswith(('data:', '#')):
            return m.group(0)
        local = assets.get(norm(urljoin(base, ref)))
        return f'url("{prefix}{local}")' if local else m.group(0)

    def imp(m):
        local = assets.get(norm(urljoin(base, m.group(2))))
        return f'@import "{prefix}{local}"' if local else m.group(0)
    return IMPORT_IN_CSS.sub(imp, URL_IN_CSS.sub(sub, css))


ATTR = re.compile(r'(\s(?:src|href|poster|data-src)\s*=\s*)(["\'])(.*?)\2', re.I | re.S)
SRCSET = re.compile(r'(\ssrcset\s*=\s*)(["\'])(.*?)\2', re.I | re.S)
STYLE_ATTR = re.compile(r'(\sstyle\s*=\s*)(["\'])(.*?)\2', re.I | re.S)
STYLE_TAG = re.compile(r'(<style[^>]*>)(.*?)(</style>)', re.I | re.S)
BASE_TAG = re.compile(r'<base\b[^>]*>', re.I)


def rewrite_html(html, base, assets, pages):
    """Local copies for assets and captured pages; everything else keeps its absolute live address."""
    import html as h
    html = BASE_TAG.sub('', html)

    def attr(m):
        raw = h.unescape(m.group(3)).strip()
        if not raw or raw.startswith(('data:', '#', 'mailto:', 'tel:')):
            return m.group(0)
        absolute = urljoin(base, raw)
        key = norm(absolute)
        local = assets.get(key) or pages.get(key)
        frag = urlsplit(absolute).fragment
        if local and pages.get(key) and frag:
            local += '#' + frag
        return f'{m.group(1)}{m.group(2)}{h.escape(local or absolute, quote=True)}{m.group(2)}'

    def srcset(m):
        keep = []
        for part in h.unescape(m.group(3)).split(','):
            bits = part.strip().split()
            if not bits:
                continue
            local = assets.get(norm(urljoin(base, bits[0])))
            if local:
                keep.append(' '.join([local] + bits[1:]))
        return f'{m.group(1)}{m.group(2)}{h.escape(", ".join(keep), quote=True)}{m.group(2)}' if keep else ''

    html = SRCSET.sub(srcset, html)
    html = ATTR.sub(attr, html)
    html = STYLE_ATTR.sub(lambda m: f'{m.group(1)}{m.group(2)}{h.escape(rewrite_css(h.unescape(m.group(3)), base, assets), quote=True)}{m.group(2)}', html)
    html = STYLE_TAG.sub(lambda m: m.group(1) + rewrite_css(m.group(2), base, assets) + m.group(3), html)
    return html


def freeze(records, out):
    """Turn browser records into an offline folder. Returns the snapshot manifest."""
    assets_dir = out / 'assets'
    assets_dir.mkdir(parents=True, exist_ok=True)
    names = page_names([r['url'] for r in records])
    pages = {norm(r['url']): f'{n}.html' for r, n in zip(records, names)}
    assets, raw, css = {}, {}, {}
    for r in records:
        for url, res in r.get('resources', {}).items():
            key = norm(url)
            if key in assets or not os.path.exists(res['file']):
                continue
            body = Path(res['file']).read_bytes()
            name = asset_name(url, res['mime'], body)
            assets[key] = f'assets/{name}'
            raw[key] = (url, body)
            if res['type'] == 'stylesheet' or res['mime'] == 'text/css':
                css[key] = name
    for key, (url, body) in raw.items():
        target = out / assets[key]
        if key in css:
            text = body.decode('utf-8', errors='replace')
            local = {k: v.removeprefix('assets/') for k, v in assets.items()}
            target.write_text(rewrite_css(text, url, local), encoding='utf-8')
        else:
            target.write_bytes(body)
    for f in assets_dir.glob('*.bin'):
        f.unlink()
    manifest = {'frozen_at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), 'pages': []}
    written = []
    for r, n in zip(records, names):
        entry = {'url': r['url'], 'status': r.get('status', {}), 'title': r.get('title', ''), 'files': {}, 'screenshots': {}}
        for view in ('desktop', 'phone'):
            html = (r.get('html') or {}).get(view)
            blocked = html and blocked_reason((r.get('status') or {}).get(view), r.get('title', ''), (r.get('text') or {}).get(view, ''))
            if blocked:
                # A bot check or error page is not the site; never freeze it as one.
                entry.setdefault('blocked', {})[view] = blocked
                html = None
            suffix = '' if view == 'desktop' else '-phone'
            if html:
                f = out / f'{n}{suffix}.html'
                linked = pages if view == 'desktop' else {k: v.replace('.html', '-phone.html') for k, v in pages.items()}
                f.write_text(rewrite_html(html, r['url'], assets, linked), encoding='utf-8')
                written.append(f)
                entry['files'][view] = f.name
            entry['screenshots'][view] = f'{n}-{view}.jpg'
        if r.get('errors'):
            entry['errors'] = r['errors']
        manifest['pages'].append(entry)
    # Keep only assets the frozen pages or their stylesheets still reference.
    text = ''.join(f.read_text(encoding='utf-8') for f in written)
    text += ''.join((out / assets[k]).read_text(encoding='utf-8', errors='replace') for k in css if (out / assets[k]).exists())
    for f in assets_dir.iterdir():
        if f.name not in text:
            f.unlink()
    assets = {k: v for k, v in assets.items() if (out / v).exists()}
    manifest['assets'] = len(assets)
    (out / 'snapshot.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('urls', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--wait', type=int, default=2500, help='Milliseconds to wait after load and scroll')
    a = ap.parse_args(argv)
    if not shutil.which('node'):
        sys.exit('snapshot.py needs node with Playwright')
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / 'assets'
    tmp.mkdir(exist_ok=True)
    names = page_names(a.urls)
    jobs = [{'url': u, 'desktop': str(out / f'{n}-desktop.jpg'), 'phone': str(out / f'{n}-phone.jpg')} for u, n in zip(a.urls, names)]
    p = subprocess.run(['node', '-e', NODE_RUNNER, json.dumps([jobs, str(tmp), a.wait])], capture_output=True, text=True,
                       timeout=300 + 180 * len(jobs), env=node_env())
    if p.returncode != 0:
        sys.exit(p.stderr[-800:])
    manifest = freeze(json.loads(p.stdout), out)
    print(json.dumps(manifest, indent=2))
    if any(page.get('blocked') or page.get('errors') for page in manifest['pages']):
        sys.exit('Some pages were blocked or failed; see snapshot.json. Re-run later or ask the owner for files.')


if __name__ == '__main__':
    main()
