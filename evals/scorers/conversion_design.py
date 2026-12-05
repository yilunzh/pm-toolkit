#!/usr/bin/env python3
"""Scorer for conversion-design workspace tasks.

Gate: the spec and prototype exist and the frozen plugin's prototype_check.py passes on them. A run
without a spec (plain Claude, for example) has no prototype_check_pass and is measured on outcomes only.

Outcome, when the task supplies a `scorer_key` (passed here as --key, never visible to the run): the same
measures on the client's frozen real pages ("before") and on the prototype ("after"), at 390 x 844 with
the network blocked. They show whether the design changed what a buyer meets, not whether it followed
the skill's process:
- entry_first_words: words on the entry page's first phone screen;
- entry_price_first: 1 if a price ($ amount) shows on that first screen;
- entry_covered_pct: share of that first screen covered by fixed overlays (cookie bars, pop-ups, chat);
- fields: visible form fields across the journey (pages before, screens after);
- unsupported_numbers: $ amounts, percentages, numbers with units and month-day dates in the prototype
  that the fixture (site copy, facts, findings) never states with the same unit; a count above 0 usually
  means an invented fact;
- key_checks_passed: share of the task's must-show and must-not-show checks the prototype meets.

Key format:
  {"before": ["site/page-phone.html", ...],            # journey pages in the fixture, entry first
   "checks": [{"id": "price-first", "show": "\\$\\d", "where": "entry_first"},
              {"id": "no-far-store", "hide": "miles away", "where": "entry_first"},
              {"id": "consent", "show": "soft credit", "where": "any"}]}
"""
import argparse
import html as htmllib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

VIEW = (390, 844)
NUMERIC = re.compile(r'\$\s?\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)?[\s-]?(?:%|percent\b|miles?\b|mi\b|km\b|kms\b|days?\b|hours?\b|hrs?\b|'
                     r'minutes?\b|mins?\b|years?\b|yrs?\b|months?\b|weeks?\b|kw\b|watts?\b)', re.I)
NUMBER = re.compile(r'\d[\d,]*(?:\.\d+)?')
DATE = re.compile(r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?!\d|,\d{3}|\.\d|\s?%)\b', re.I)

# Measures one view at phone width. For a prototype, each [data-screen] is shown in turn, client view only.
MEASURE_JS = r"""
const {chromium} = require('playwright');
const path = require('path');
const [jobs, w, h] = JSON.parse(process.argv[1]);
const measure = () => {
  const vis = el => { const s = getComputedStyle(el); const r = el.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && +s.opacity !== 0 && r.width > 0 && r.height > 0; };
  const root = [...document.querySelectorAll('[data-screen]')].find(vis) || document.body;
  let first = [], all = [];
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let t;
  while ((t = walk.nextNode())) { const s = t.textContent.trim(); const p = t.parentElement;
    if (!s || !p || !vis(p) || p.closest('.proto-only, .ph, script, style, noscript')) continue;
    all.push(s); const r = p.getBoundingClientRect(); if (r.top < innerHeight && r.bottom > 0) first.push(s); }
  const fields = [...root.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=reset]), select, textarea')]
    .filter(vis).filter(el => !el.closest('.proto-only')).length;
  // Fixed overlays: the largest share of the first screen under one fixed box that isn't a thin bar.
  const vw = innerWidth, vh = innerHeight; let covered = 0;
  for (const el of document.querySelectorAll('body *')) { const s = getComputedStyle(el);
    if (s.position !== 'fixed' || !vis(el) || el.closest('.proto-only')) continue;
    const r = el.getBoundingClientRect(); const a = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
    if (a / (vw * vh) >= 0.12) covered = Math.max(covered, a / (vw * vh)); }
  const words = a => a.join(' ').split(/\s+/).filter(Boolean).length;
  return {first_words: words(first), first_text: first.join(' '), text: all.join(' '), fields, covered: Math.round(covered * 100)};
};
(async () => {
  const browser = await chromium.launch();
  const out = [];
  for (const j of jobs) {
    const ctx = await browser.newContext({viewport: {width: w, height: h}});
    await ctx.route('**/*', r => r.request().url().startsWith('file:') ? r.continue() : r.abort());
    const page = await ctx.newPage();
    const rec = {file: j.file, screens: []};
    try {
      await page.goto('file://' + path.resolve(j.file), {waitUntil: 'load', timeout: 60000});
      await page.waitForTimeout(500);
      const ids = j.prototype ? await page.$$eval('[data-screen]', s => s.map(e => e.dataset.screen)) : [];
      if (!ids.length) rec.screens.push({id: 'page', ...(await page.evaluate(measure))});
      for (const id of ids) {
        await page.evaluate(id => { document.body.classList.remove('review');
          document.querySelectorAll('[data-screen]').forEach(s => s.hidden = s.dataset.screen !== id); window.scrollTo(0, 0); }, id);
        await page.waitForTimeout(150);
        rec.screens.push({id, ...(await page.evaluate(measure))});
      }
    } catch (e) { rec.error = String(e).slice(0, 300); }
    out.push(rec);
    await ctx.close();
  }
  await browser.close();
  process.stdout.write(JSON.stringify(out));
})().catch(e => { console.error(String(e)); process.exit(1); });
"""


def find(workspace, name, skip):
    hits = [p for p in Path(workspace).rglob(name) if not any(part in skip for part in p.parts)]
    return sorted(hits, key=lambda p: (len(p.parts), str(p)))


def checker(fixture):
    """The frozen plugin's checker: <experiment>/plugin/skills/conversion-design/scripts/prototype_check.py"""
    here = Path(__file__).resolve()
    for base in [Path(fixture).resolve().parent.parent, here.parents[1], here.parents[2]]:
        for c in [base / 'plugin/skills/conversion-design/scripts/prototype_check.py',
                  base / 'source/conversion-design/scripts/prototype_check.py']:
            if c.exists():
                return c
    return None


def node_env():
    env = dict(os.environ)
    paths = [x for x in env.get('NODE_PATH', '').split(os.pathsep) if x]
    try:
        root = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True, timeout=30).stdout.strip()
        paths += [root] if root else []
    except (OSError, subprocess.SubprocessError):
        pass
    env['NODE_PATH'] = os.pathsep.join(dict.fromkeys(paths))
    return env


def measure(jobs):
    if not shutil.which('node'):
        raise RuntimeError('node with Playwright is needed to measure outcomes')
    p = subprocess.run(['node', '-e', MEASURE_JS, json.dumps([jobs, *VIEW])], capture_output=True, text=True,
                       timeout=120 + 60 * len(jobs), env=node_env())
    if p.returncode:
        raise RuntimeError(p.stderr[-500:])
    return json.loads(p.stdout)


UNITS = {'percent': '%', 'mi': 'mile', 'kms': 'km', 'hr': 'hour', 'hrs': 'hour', 'min': 'minute', 'mins': 'minute',
         'yr': 'year', 'yrs': 'year', 'watt': 'w'}


def claims(text):
    """Numeric claims as (number, unit): '$1,200' -> ('1200', '$'), '30 days' -> ('30', 'day'), 'Sept. 12' -> ('12', 'date:sep')."""
    out = set()
    for m in NUMERIC.finditer(text):
        raw = m.group(0)
        num = NUMBER.search(raw).group(0).replace(',', '').rstrip('.')
        unit = '$' if raw.lstrip().startswith('$') else re.sub(r'[\d,.\s-]', '', raw).lower()
        unit = UNITS.get(unit, UNITS.get(unit.rstrip('s'), unit.rstrip('s') if len(unit) > 3 else unit))
        out.add((num, unit, raw.strip()))
    for m in DATE.finditer(text):
        out.add((str(int(m.group(2))), 'date:' + m.group(1).lower(), m.group(0).strip()))
    return out


def source_text(fixture):
    """Everything the run was given: page text, facts, findings. Tags and scripts stripped from HTML."""
    parts = []
    for f in Path(fixture).rglob('*'):
        if f.suffix.lower() in ('.html', '.htm'):
            t = f.read_text(encoding='utf-8', errors='replace')
            t = re.sub(r'<(script|style)\b.*?</\1>', ' ', t, flags=re.S | re.I)
            parts.append(htmllib.unescape(re.sub(r'<[^>]+>', ' ', t)))
        elif f.suffix.lower() in ('.md', '.txt', '.json', '.csv'):
            parts.append(f.read_text(encoding='utf-8', errors='replace'))
    # Tags split figures from their units ("638 </span>miles"); one space between words matches the rendered text.
    return re.sub(r'\s+', ' ', '\n'.join(parts))


TOTAL_RUN = 20  # longest list of source amounts a design may add up


def stated_totals(corpus):
    """Sums of two or more dollar amounts that stand next to each other in the sources, in cents.

    A design that adds up a list the business publishes (13 options and what each is worth, say) states a figure
    the sources support, though they never print the total. Amounts scattered across the sources don't count."""
    cents = [round(float(NUMBER.search(m.group(0)).group(0).replace(',', '').rstrip('.')) * 100)
             for m in NUMERIC.finditer(corpus) if m.group(0).lstrip().startswith('$')]
    totals = set()
    for i in range(len(cents)):
        run = cents[i]
        for j in range(i + 1, min(i + TOTAL_RUN, len(cents))):
            run += cents[j]
            totals.add(run)
    return totals


def unsupported(after_text, corpus):
    """Numeric claims in the prototype that the run's sources never state with the same unit.

    A dollar figure that totals a list of amounts the sources state side by side is supported."""
    corpus = re.sub(r'\s+', ' ', corpus)
    known = {(n, u) for n, u, _ in claims(corpus)}
    totals = stated_totals(corpus)
    return sorted({raw for n, u, raw in claims(re.sub(r'\s+', ' ', after_text))
                   if (n, u) not in known and not (u == '$' and round(float(n) * 100) in totals)})


def outcome(key, fixture, proto):
    before_files = [str(Path(fixture) / f) for f in key.get('before', [])]
    jobs = [{'file': f} for f in before_files] + [{'file': str(proto), 'prototype': True}]
    res = measure(jobs)
    before, after = res[:-1], res[-1]
    out = {}
    if after.get('error') or not after['screens']:
        return {'outcome_error': after.get('error', 'prototype has no screens')}
    entry_after = after['screens'][0]
    if before and before[0]['screens']:
        entry_before = before[0]['screens'][0]
        out.update(before_entry_first_words=entry_before['first_words'],
                   before_entry_price_first=int(bool(re.search(r'\$\s?\d', entry_before['first_text']))),
                   before_entry_covered_pct=entry_before['covered'],
                   before_fields=sum(s['fields'] for b in before for s in b['screens']))
    out.update(entry_first_words=entry_after['first_words'],
               entry_price_first=int(bool(re.search(r'\$\s?\d', entry_after['first_text']))),
               entry_covered_pct=entry_after['covered'],
               fields=sum(s['fields'] for s in after['screens']),
               screens=len(after['screens']))
    all_after = ' '.join(s['text'] for s in after['screens'])
    bad = unsupported(all_after, source_text(fixture))
    out['unsupported_numbers'] = len(bad)
    out['unsupported_examples'] = bad[:15]
    checks, failed = key.get('checks', []), []
    for c in checks:
        text = entry_after['first_text'] if c.get('where') == 'entry_first' else all_after
        ok = True
        if c.get('show'):
            ok = bool(re.search(c['show'], text, re.I))
        if c.get('hide'):
            ok = ok and not re.search(c['hide'], text, re.I)
        if not ok:
            failed.append(c['id'])
    if checks:
        out['key_checks_passed'] = round(1 - len(failed) / len(checks), 2)
        out['key_check_failures'] = failed
    return out


def pick_prototype(ws, fixture):
    """The page the run built: an HTML file it created (not one copied from the fixture), preferring one
    named as a prototype, then one with data-screen markers, then one that isn't just a frame around
    another page, then the largest. Briefs and viewers the run also wrote are passed over that way,
    whatever folder the run chose."""
    given = {str(p.relative_to(fixture)) for p in Path(fixture).rglob('*') if p.is_file()} if fixture else set()
    made = [p for p in Path(ws).rglob('*.htm*') if p.is_file() and str(p.relative_to(ws)) not in given
            and not any(part in ('node_modules', 'shots') or part.endswith('-scorer-shots') for part in p.relative_to(ws).parts)
            and (fixture or 'site' not in p.relative_to(ws).parts)]
    if not made:
        return None

    def rank(p):
        text = p.read_text(encoding='utf-8', errors='replace')
        # A viewer page that frames another page the run made is a wrapper, not the design.
        wrapper = any(Path(src).name in {m.name for m in made} for src in re.findall(r'<iframe[^>]+src=["\']([^"\'#?]+)', text, re.I))
        return ('prototype' in str(p.relative_to(ws)).lower(), 'data-screen' in text, not wrapper, len(text))
    return max(made, key=rank)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--workspace', required=True)
    ap.add_argument('--fixture')
    ap.add_argument('--key', help='JSON file with the task\'s scorer_key')
    a = ap.parse_args(argv)
    ws = Path(a.workspace)
    specs = find(ws, 'spec.md', {'site', 'node_modules'})
    proto = pick_prototype(ws, a.fixture)
    # 1/0 rather than true/false: analyze.py averages numbers only.
    out = {'spec_found': int(bool(specs)), 'prototype_found': int(bool(proto))}
    if specs:
        out['spec'] = str(specs[0].relative_to(ws))
        out['open_placeholders'] = len(re.findall(r'\[confirm:', specs[0].read_text(encoding='utf-8', errors='replace'), re.I))
    if not proto:
        print(json.dumps(out))
        return
    out['prototype'] = str(proto.relative_to(ws))
    if a.key and a.fixture:
        try:
            out.update(outcome(json.loads(Path(a.key).read_text()), a.fixture, proto))
        except (RuntimeError, ValueError, subprocess.SubprocessError) as e:
            out['outcome_error'] = str(e)[:500]
    if not specs:
        # The spec-versus-prototype check needs the skill's spec; a run without one is measured on outcomes only.
        print(json.dumps(out))
        return
    out['prototype_check_pass'] = 0
    c = checker(a.fixture or ws)
    if not c:
        out['prototype_check_error'] = 'prototype_check.py not found in the frozen plugin'
    else:
        shots = ws.parent / (ws.name + '-scorer-shots')
        # The check holds the screens to the density review the run recorded. Hand it that record; without it
        # every run fails on "density review not recorded" whatever the run did. A run that recorded none still fails.
        reviews = sorted(find(ws, 'density-review.json', {'site', 'node_modules'}),
                         key=lambda f: (proto.parent not in f.parents, -f.stat().st_mtime))
        out['density_review_found'] = int(bool(reviews))
        if reviews:
            shots.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(reviews[0], shots / 'density-review.json')
        p = subprocess.run([sys.executable, str(c), '--spec', str(specs[0]), '--prototype', str(proto), '--out', str(shots)],
                           capture_output=True, text=True, timeout=600)
        try:
            r = json.loads(p.stdout)
            out['prototype_check_pass'] = int(bool(r.get('pass')))
            out['prototype_problems'] = r.get('problems', [r.get('reason')])
            taps = r.get('viewports', {}).get('phone', {}).get('taps_to_commit') or {}
            if taps:
                out['taps_to_commit'] = min(taps.values())
        except ValueError:
            out['prototype_check_error'] = p.stderr[-500:]
    print(json.dumps(out))


if __name__ == '__main__':
    main()
