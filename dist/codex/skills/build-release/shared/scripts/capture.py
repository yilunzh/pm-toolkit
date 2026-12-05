#!/usr/bin/env python3
"""Capture what a page actually looks like, at phone and desktop width, as dated evidence.

  python3 <skill>/shared/scripts/capture.py URL [URL ...] --out DIR [--via auto|browser|urlbox] [--widths phone,desktop]

How it captures, in order (--via auto):
1. A local headless browser (Playwright from Python or Node), as an ordinary visitor.
2. If the site blocks that (a bot check, 401/403/429/503, or an empty page), the Urlbox render API, when
   this environment has a Urlbox key. In a Claude Code cloud session the key is a network secret the
   proxy adds to requests to api.urlbox.com; elsewhere set URLBOX_SECRET. Each render uses Urlbox credits.
3. Otherwise the page is recorded as not captured, with the reason, so the skill can ask for screenshots.

It never disguises itself: no fake user agents beyond the phone/desktop presets, no stealth plugins,
no proxies. Public pages only; it doesn't log in, click or submit anything.

With --reuse DIR (repeatable), a page already captured at the same width within --reuse-days (default 28) in any
captures.json under DIR is copied instead of fetched again, and recorded with method "reused", its original date and
where it came from. Audits save competitor captures, so later skills in the same engagement reuse them.

Writes <out>/<page>-<width>.png full-page screenshots and <out>/captures.json (url, width, file, method,
captured_at, status, title, and why a capture was blocked or skipped). Prints the same JSON.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

VIEWPORTS = {'phone': (390, 844), 'desktop': (1366, 800)}
URLBOX_ENDPOINT = 'https://api.urlbox.com/v1/render/sync'
BLOCK_TEXT = re.compile(r'just a moment|security verification|attention required|access denied|verify you are (a )?human|'
                        r'are you a robot|captcha|request unsuccessful|pardon our interruption|enable javascript and cookies', re.I)


def page_names(urls):
    """One distinct, filesystem-safe stem per URL (host and path), unique ignoring case."""
    names, used = [], set()
    for url in urls:
        parts = urlsplit(url)
        stem = '-'.join(x for x in [parts.netloc.split(':')[0].removeprefix('www.')] + parts.path.split('/') if x)
        stem = re.sub(r'[^A-Za-z0-9._-]+', '-', stem).strip('-.')[:80] or 'page'
        if parts.path.strip('/') == '':
            stem += '-index'
        name, n = stem, 1
        while name.lower() in used:
            n += 1
            name = f'{stem}-{n}'
        used.add(name.lower())
        names.append(name)
    return names


def blocked_reason(status, title, text):
    """Why a browser capture doesn't show the real page, or None if it looks real."""
    if status in (401, 403, 429, 503):
        return f'HTTP {status}'
    match = BLOCK_TEXT.search(f'{title}\n{text[:3000]}')
    if match:
        return f'bot check ("{match.group(0)}")'
    if len(text.strip()) < 200:
        return 'page rendered almost no text'
    return None


NODE_RUNNER = r"""
const {chromium, devices} = require('playwright');
const [jobs] = JSON.parse(process.argv[1]);
(async () => {
  const browser = await chromium.launch();
  const out = [];
  for (const j of jobs) {
    const ctx = await browser.newContext(j.phone ? {...devices['iPhone 13'], viewport: {width: j.w, height: j.h}}
                                                 : {viewport: {width: j.w, height: j.h}});
    const page = await ctx.newPage();
    let status = null, title = '', text = '', error = null;
    try {
      const r = await page.goto(j.url, {waitUntil: 'domcontentloaded', timeout: 45000});
      status = r ? r.status() : null;
      await page.waitForLoadState('networkidle', {timeout: 15000}).catch(() => {});
      await page.waitForTimeout(1500);
      title = await page.title();
      text = await page.evaluate(() => document.body ? document.body.innerText : '');
      await page.screenshot({path: j.file, fullPage: true});
    } catch (e) { error = String(e.message || e).slice(0, 300); }
    out.push({key: j.key, status, title, text: text.slice(0, 3000), error});
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(out));
})().catch(e => { console.error(e.message); process.exit(1); });
"""


def node_env():
    env = dict(os.environ)
    paths = [x for x in env.get('NODE_PATH', '').split(os.pathsep) if x]
    try:
        root = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True, timeout=30).stdout.strip()
        if root:
            paths.append(root)
    except (OSError, subprocess.SubprocessError):
        pass
    env['NODE_PATH'] = os.pathsep.join(dict.fromkeys(paths))
    return env


def browser_capture(jobs):
    """Run the jobs in a local browser. Returns {key: result} or raises ImportError if no browser."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sync_playwright = None
    if sync_playwright:
        results = {}
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for j in jobs:
                opts = dict(p.devices['iPhone 13']) if j['phone'] else {}
                opts['viewport'] = {'width': j['w'], 'height': j['h']}
                ctx = browser.new_context(**opts)
                page = ctx.new_page()
                r = {'status': None, 'title': '', 'text': '', 'error': None}
                try:
                    resp = page.goto(j['url'], wait_until='domcontentloaded', timeout=45000)
                    r['status'] = resp.status if resp else None
                    try:
                        page.wait_for_load_state('networkidle', timeout=15000)
                    except Exception:
                        pass
                    page.wait_for_timeout(1500)
                    r['title'] = page.title()
                    r['text'] = page.evaluate('() => document.body ? document.body.innerText : ""')[:3000]
                    page.screenshot(path=j['file'], full_page=True)
                except Exception as e:
                    r['error'] = str(e)[:300]
                results[j['key']] = r
                ctx.close()
            browser.close()
        return results
    if not shutil.which('node'):
        raise ImportError('no Playwright for Python and no node')
    p = subprocess.run(['node', '-e', NODE_RUNNER, json.dumps([jobs])], capture_output=True, text=True,
                       timeout=180 + 90 * len(jobs), env=node_env())
    if p.returncode != 0:
        if 'Cannot find module' in p.stderr:
            raise ImportError('Playwright not installed for node')
        raise RuntimeError(p.stderr[-500:])
    return {r['key']: r for r in json.loads(p.stdout)}


def urlbox_capture(url, width, height, phone, file):
    """Render through Urlbox. Returns (ok, detail)."""
    body = {'url': url, 'width': width, 'height': height, 'full_page': True, 'format': 'png',
            'block_ads': True, 'hide_cookie_banners': True}
    if phone:
        body['user_agent'] = 'mobile'
    headers = {'Content-Type': 'application/json'}
    if os.environ.get('URLBOX_SECRET'):
        headers['Authorization'] = 'Bearer ' + os.environ['URLBOX_SECRET']
    req = urllib.request.Request(URLBOX_ENDPOINT, data=json.dumps(body).encode(), headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=150) as resp:
            meta = json.loads(resp.read())
        with urllib.request.urlopen(meta['renderUrl'], timeout=90) as img:
            Path(file).write_bytes(img.read())
        status = (meta.get('response') or {}).get('statusCode')
        return True, {'status': status, 'render_time_ms': meta.get('renderTime')}
    except urllib.error.HTTPError as e:
        try:
            detail = e.read().decode('utf-8', 'replace')[:200]
        except OSError:
            detail = ''
        why = 'Urlbox key missing or rejected' if e.code in (401, 403) else f'Urlbox HTTP {e.code}: {detail}'.rstrip(': ')
        return False, {'error': why}
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        return False, {'error': f'Urlbox unavailable: {str(e)[:200]}'}


def find_reusable(dirs, days, today):
    """(url, viewport) -> newest record with an existing file captured within `days` of today."""
    found = {}
    for d in dirs:
        for cj in sorted(Path(d).rglob('captures.json')):
            try:
                records = json.loads(cj.read_text()).get('captures', [])
            except (OSError, ValueError):
                continue
            for rec in records:
                if not rec.get('file'):
                    continue
                # Prefer the file beside this captures.json, so a moved or copied repository still works.
                f = next((c for c in (cj.parent / Path(rec['file']).name, Path(rec['file'])) if c.is_file()), None)
                try:
                    age = (today - datetime.date.fromisoformat(rec.get('captured_at', ''))).days
                except ValueError:
                    continue
                if f and 0 <= age <= days:
                    key = (rec.get('url'), rec.get('viewport'))
                    if key not in found or rec['captured_at'] > found[key]['captured_at']:
                        found[key] = {**rec, 'path': str(f)}
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('urls', nargs='+')
    ap.add_argument('--out', required=True)
    ap.add_argument('--via', choices=['auto', 'browser', 'urlbox'], default='auto')
    ap.add_argument('--widths', default='phone,desktop', help='Comma list of phone, desktop')
    ap.add_argument('--reuse', action='append', default=[], help='Folder to search for recent captures to reuse')
    ap.add_argument('--reuse-days', type=int, default=28)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    widths = [w for w in a.widths.split(',') if w in VIEWPORTS]
    today = datetime.date.today().isoformat()
    jobs = []
    for url, stem in zip(a.urls, page_names(a.urls)):
        for wname in widths:
            w, h = VIEWPORTS[wname]
            jobs.append({'key': f'{stem}-{wname}', 'url': url, 'w': w, 'h': h, 'phone': wname == 'phone',
                         'file': str(out / f'{stem}-{wname}.png'), 'viewport': wname})
    records = {j['key']: {'url': j['url'], 'viewport': j['viewport'], 'file': None, 'method': None,
                          'captured_at': today} for j in jobs}

    reusable = find_reusable(a.reuse, a.reuse_days, datetime.date.today()) if a.reuse else {}
    for j in list(jobs):
        old = reusable.get((j['url'], j['viewport']))
        if old:
            if Path(old['path']).resolve() != Path(j['file']).resolve():
                shutil.copy(old['path'], j['file'])
            records[j['key']].update({'file': j['file'], 'method': 'reused', 'captured_at': old['captured_at'],
                                      'reused_from': old['path'], 'status': old.get('status'), 'title': old.get('title')})
            jobs.remove(j)

    browser_results = {}
    if a.via in ('auto', 'browser') and jobs:
        try:
            browser_results = browser_capture(jobs)
        except ImportError as e:
            for rec in records.values():
                rec['browser'] = f'not available ({e})'
        except RuntimeError as e:
            for rec in records.values():
                rec['browser'] = f'failed ({e})'
    for j in jobs:
        rec, r = records[j['key']], browser_results.get(j['key'])
        if r:
            reason = r['error'] or blocked_reason(r['status'], r['title'], r['text'])
            rec.update({'status': r['status'], 'title': r['title']})
            if reason:
                rec['browser'] = f'blocked: {reason}'
                if Path(j['file']).exists():
                    blocked = Path(j['file']).with_name(Path(j['file']).stem + '-blocked.png')
                    Path(j['file']).replace(blocked)
                    rec['blocked_screenshot'] = str(blocked)
            else:
                rec.update({'file': j['file'], 'method': 'browser'})
        if rec['file'] is None and a.via in ('auto', 'urlbox'):
            ok, detail = urlbox_capture(j['url'], j['w'], j['h'], j['phone'], j['file'])
            if ok:
                rec.update({'file': j['file'], 'method': 'urlbox', 'status': detail.get('status')})
            else:
                rec['urlbox'] = detail['error']
        if rec['file'] is None:
            rec['not_captured'] = 'Ask the owner for screenshots of this page, or capture it in their browser.'
    # Keep earlier entries for pages this run didn't capture, so a re-run only refreshes what it was given.
    old_file = out / 'captures.json'
    if old_file.is_file():
        try:
            earlier = json.loads(old_file.read_text()).get('captures', [])
        except ValueError:
            earlier = []
        done = {(r['url'], r['viewport']) for r in records.values()}
        for rec in earlier:
            if (rec.get('url'), rec.get('viewport')) not in done:
                records[f"earlier-{len(records)}"] = rec
    result = {'captured_at': today, 'captures': list(records.values()),
              'captured': sum(1 for r in records.values() if r['file']), 'total': len(records)}
    (out / 'captures.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
