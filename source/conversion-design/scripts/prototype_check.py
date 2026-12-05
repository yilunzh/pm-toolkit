#!/usr/bin/env python3
"""Check a clickable HTML prototype against its design spec.

  python3 prototype_check.py --spec spec.md --prototype prototype/index.html --out prototype/shots

The contract (see references/prototype.md):
- spec.md has a "## Screens" section with a table whose first column is a screen id: S1, S2, ...
- the prototype marks each screen with data-screen="S1", shows one screen at a time, and
  moves between screens through elements with data-goto="S2".

It reports, per screen and width, what someone reviewing the prototype would otherwise check by hand:
screens in the spec but not the prototype (and the reverse), screens no click path reaches,
data-goto targets that don't exist, sideways scrolling, page errors, inputs without a label and
tap targets under 24 px. `pass` is false when any of the first five occur. It loads a local
file only and needs Playwright with Chromium (Python, or Node's require('playwright')).
Without either it prints {"available": false, ...} and exits 0.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

VIEWPORTS = {'phone': (390, 844), 'desktop': (1366, 800)}
SCREEN_ID = re.compile(r'^S\d+$')
STATE_ID = re.compile(r'^ST-?\d+$')


def spec_screens(text):
    """Screen ids from the first column of the table under '## Screens', in order."""
    ids, inside = [], False
    for line in text.splitlines():
        if re.match(r'^#{1,6}\s', line):
            inside = bool(re.match(r'^#{1,6}\s+screens\b', line.strip(), re.I))
            continue
        if inside and line.strip().startswith('|'):
            cell = line.strip().strip('|').split('|')[0].strip().strip('*`')
            if SCREEN_ID.match(cell) and cell not in ids:
                ids.append(cell)
    return ids


def spec_states(text):
    """Rows of the table under '## States': (id, whole row text). A row containing 'not prototyped' is exempt."""
    rows, inside = [], False
    for line in text.splitlines():
        if re.match(r'^#{1,6}\s', line):
            inside = bool(re.match(r'^#{1,6}\s+states\b', line.strip(), re.I))
            continue
        if inside and line.strip().startswith('|'):
            cell = line.strip().strip('|').split('|')[0].strip().strip('*`')
            if STATE_ID.match(cell):
                rows.append((cell, line))
    return rows


def missing_states(spec_text, html):
    """States the spec lists that the prototype doesn't mark with data-state, unless marked 'not prototyped'."""
    marked = set(re.findall(r'data-state\s*=\s*["\']([^"\']+)["\']', html))
    return [sid for sid, row in spec_states(spec_text)
            if 'not prototyped' not in row.lower() and sid not in marked]


# Runs in the page. Returns the state the checker needs without depending on the prototype's own code.
STATE_JS = r"""
() => {
  const vis = el => { const s = getComputedStyle(el), r = el.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
  const screens = [...document.querySelectorAll('[data-screen]')];
  const shown = screens.filter(vis).map(e => e.dataset.screen);
  const cur = screens.find(vis);
  const gotos = cur ? [...cur.querySelectorAll('[data-goto]')].filter(vis).map(e => e.dataset.goto) : [];
  const unlabeled = cur ? [...cur.querySelectorAll('input:not([type=hidden]):not([type=submit]):not([type=button]), select, textarea')]
    .filter(vis).filter(el => !(el.labels && el.labels.length) && !el.getAttribute('aria-label') && !el.getAttribute('aria-labelledby'))
    .map(el => el.name || el.id || el.type) : [];
  const small = cur ? [...cur.querySelectorAll('a, button, [role=button], input[type=checkbox], input[type=radio], [data-goto]')]
    .filter(vis).filter(el => { const r = el.getBoundingClientRect(); return r.width < 24 || r.height < 24; })
    .map(el => (el.innerText || el.getAttribute('aria-label') || el.tagName).trim().slice(0, 40)) : [];
  const d = document.documentElement;
  const dead = cur ? [...cur.querySelectorAll('a[href], button, [onclick]')].filter(vis).filter(el => {
      const h = el.getAttribute('href'), oc = el.getAttribute('onclick') || '';
      return (h !== null && (h === '#' || h === '' || h.startsWith('javascript:'))) && !el.dataset.goto
          || /\b(alert|confirm|prompt)\s*\(/.test(oc); })
    .map(el => (el.innerText || el.getAttribute('aria-label') || el.tagName).trim().slice(0, 40)) : [];
  const action = cur ? [...cur.querySelectorAll('[data-goto], button, a[href], input[type=submit]')].filter(vis)
    .some(el => { const r = el.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; }) : false;
  const words = (root, firstOnly) => { let n = 0; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let t;
    while ((t = w.nextNode())) { const s = t.textContent.trim(); const p = t.parentElement;
      if (!s || !p || !vis(p) || p.closest('.proto-only, .ph, script, style')) continue;
      if (firstOnly && p.getBoundingClientRect().top >= innerHeight) continue;
      n += s.split(/\s+/).length; } return n; };
  const budgets = cur ? [...cur.querySelectorAll('[data-budget]')].filter(vis).map(el => ({
      label: el.dataset.budgetLabel || (el.innerText || '').trim().split('\n')[0].slice(0, 40),
      max: +el.dataset.budget, words: words(el, false)})) : [];
  if (cur && cur.dataset.budgetFirst) budgets.push({label: 'first screen', max: +cur.dataset.budgetFirst, words: words(cur, true)});
  return {all: screens.map(e => e.dataset.screen), shown, gotos, unlabeled, small, dead, action,
          commit: cur ? cur.hasAttribute('data-commit') : false, entry: cur ? cur.hasAttribute('data-entry') : false,
          words: cur ? words(cur, false) : 0, first_words: cur ? words(cur, true) : 0, budgets,
          text: cur ? cur.innerText.replace(/\n{3,}/g, '\n\n').trim() : '',
          overflow: Math.max(d.scrollWidth, document.body.scrollWidth) > d.clientWidth + 1};
}
"""

FILL_JS = r"""
() => {
  const cur = [...document.querySelectorAll('[data-screen]')].find(el => getComputedStyle(el).display !== 'none');
  if (!cur) return;
  for (const el of cur.querySelectorAll('input, select, textarea')) {
    if (el.disabled || el.type === 'hidden') continue;
    if (el.type === 'checkbox' || el.type === 'radio') { if (el.required && !el.checked) el.click(); continue; }
    if (el.tagName === 'SELECT') { if (!el.value) { const o = [...el.options].find(o => o.value); if (o) el.value = o.value; } }
    else if (!el.value) el.value = ({email: 'test@example.com', tel: '5550100', number: el.min || '1',
      date: '2030-06-15', url: 'https://example.com'})[el.type] || 'Test';
    el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true}));
  }
}
"""


def explore(page_factory, url, out, vp_name):
    """Breadth-first walk of data-goto links. Each screen is reached by replaying its click path."""
    def open_at(path):
        page, errors = page_factory()
        page.goto(url)
        page.wait_for_timeout(150)
        for target in path:
            page.evaluate(FILL_JS)
            page.locator(f'[data-goto="{target}"]:visible').first.click()
            page.wait_for_timeout(150)
        return page, errors

    page, errors = open_at([])
    state = page.evaluate(STATE_JS)
    start = state['shown'][0] if state['shown'] else None
    screens, broken, multiple = {}, set(), []
    if start is None:
        page.close()
        return {'start': None, 'screens': {}, 'broken_gotos': [], 'errors': errors, 'all': state['all'], 'multiple': []}
    queue, paths = [start], {start: []}
    page.close()
    while queue:
        sid = queue.pop(0)
        page, errors_here = open_at(paths[sid])
        st = page.evaluate(STATE_JS)
        if len(st['shown']) > 1:
            multiple.append(st['shown'])
        shot = Path(out) / f'{sid}-{vp_name}.png'
        page.screenshot(path=str(shot), full_page=True)
        screens[sid] = {'path': paths[sid], 'screenshot': str(shot), 'overflow': st['overflow'],
                        'unlabeled_inputs': st['unlabeled'], 'small_targets': st['small'][:10],
                        'dead_ends': st['dead'], 'first_screen_action': st['action'], 'text': st['text'],
                        'words': st['words'], 'first_words': st['first_words'], 'budgets': st['budgets'],
                        'commit': st.get('commit', False), 'entry': st.get('entry', False)}
        errors += errors_here
        page.close()
        for target in dict.fromkeys(st['gotos']):
            if target not in st['all']:
                broken.add((sid, target))
            elif target not in paths:
                paths[target] = paths[sid] + [target]
                queue.append(target)
    return {'start': start, 'screens': screens, 'broken_gotos': sorted(broken), 'errors': sorted(set(errors)),
            'all': state['all'], 'multiple': multiple}


NODE_RUNNER = r"""
const {chromium} = require('playwright');
const [url, out, viewports, STATE, FILL] = JSON.parse(process.argv[1]);
(async () => {
  const browser = await chromium.launch();
  const results = {};
  for (const [vp, [w, h]] of Object.entries(viewports)) {
    const openAt = async path => {
      const page = await browser.newPage({viewport: {width: w, height: h}}), errors = [];
      page.on('pageerror', e => errors.push(String(e).slice(0, 200)));
      page.on('console', m => { if (m.type() === 'error') errors.push(m.text().slice(0, 200)); });
      await page.goto(url); await page.waitForTimeout(150);
      for (const t of path) { await page.evaluate(`(${FILL})()`);
        await page.locator(`[data-goto="${t}"]:visible`).first().click(); await page.waitForTimeout(150); }
      return [page, errors];
    };
    let [page, errors] = await openAt([]);
    const first = await page.evaluate(`(${STATE})()`); await page.close();
    const r = {start: first.shown[0] || null, screens: {}, broken_gotos: [], errors, all: first.all, multiple: []};
    if (r.start) {
      const paths = {[r.start]: []}, queue = [r.start], broken = new Set();
      while (queue.length) {
        const sid = queue.shift(); const [pg, errs] = await openAt(paths[sid]);
        const st = await pg.evaluate(`(${STATE})()`);
        if (st.shown.length > 1) r.multiple.push(st.shown);
        const shot = `${out}/${sid}-${vp}.png`; await pg.screenshot({path: shot, fullPage: true});
        r.screens[sid] = {path: paths[sid], screenshot: shot, overflow: st.overflow,
                          unlabeled_inputs: st.unlabeled, small_targets: st.small.slice(0, 10),
                          dead_ends: st.dead, first_screen_action: st.action, text: st.text,
                          words: st.words, first_words: st.first_words, budgets: st.budgets, commit: st.commit, entry: st.entry};
        r.errors.push(...errs); await pg.close();
        for (const t of [...new Set(st.gotos)]) {
          if (!st.all.includes(t)) broken.add(JSON.stringify([sid, t]));
          else if (!(t in paths)) { paths[t] = [...paths[sid], t]; queue.push(t); }
        }
      }
      r.broken_gotos = [...broken].map(x => JSON.parse(x)).sort();
    }
    r.errors = [...new Set(r.errors)].sort();
    results[vp] = r;
  }
  await browser.close();
  console.log(JSON.stringify(results));
})().catch(e => { console.error(e.message); process.exit(1); });
"""


def node_env():
    """Let `require('playwright')` find a globally installed copy without the caller setting NODE_PATH."""
    import os
    import subprocess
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


def collect_node(prototype, out):
    import shutil
    import subprocess
    if not shutil.which('node'):
        raise ImportError('node not found')
    url = Path(prototype).resolve().as_uri()
    args = json.dumps([url, str(out), {k: list(v) for k, v in VIEWPORTS.items()}, STATE_JS.strip(), FILL_JS.strip()])
    p = subprocess.run(['node', '-e', NODE_RUNNER, args], capture_output=True, text=True, timeout=600, env=node_env())
    if p.returncode != 0:
        if 'Cannot find module' in p.stderr:
            raise ImportError('Node playwright not installed')
        raise RuntimeError(p.stderr[-500:])
    return json.loads(p.stdout)


def collect(prototype, out):
    try:
        return collect_python(prototype, out)
    except ImportError:
        return collect_node(prototype, out)


def collect_python(prototype, out):
    from playwright.sync_api import sync_playwright
    url = Path(prototype).resolve().as_uri()
    results = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, (w, h) in VIEWPORTS.items():
            def factory(w=w, h=h):
                page = browser.new_page(viewport={'width': w, 'height': h})
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)[:200]))
                page.on('console', lambda m: errors.append(m.text[:200]) if m.type == 'error' else None)
                return page, errors
            results[name] = explore(factory, url, out, name)
        browser.close()
    return results


ENTRY_CAP = 45  # words on the entry page's first phone screen; Carvana's car page carries about 35


def analyze(spec_ids, results, entry_cap=ENTRY_CAP):
    in_proto = list(dict.fromkeys(sid for r in results.values() for sid in r['all']))
    report = {
        'spec_screens': spec_ids,
        'prototype_screens': in_proto,
        'missing_in_prototype': [s for s in spec_ids if s not in in_proto],
        'not_in_spec': [s for s in in_proto if s not in spec_ids],
        'viewports': {},
    }
    problems = []
    if not spec_ids:
        problems.append('spec.md has no "## Screens" table with S1, S2, ... ids')
    if report['missing_in_prototype']:
        problems.append(f"in the spec but not the prototype: {', '.join(report['missing_in_prototype'])}")
    for vp, r in results.items():
        reached = list(r['screens'])
        unreachable = [s for s in in_proto if s not in reached]
        overflow = [s for s, v in r['screens'].items() if v['overflow']]
        report['viewports'][vp] = {
            'start': r['start'], 'reached': reached, 'unreachable': unreachable,
            'broken_gotos': [f'{a} -> {b}' for a, b in r['broken_gotos']], 'sideways_scroll': overflow,
            'page_errors': r['errors'], 'more_than_one_screen_shown': r['multiple'],
            'unlabeled_inputs': {s: v['unlabeled_inputs'] for s, v in r['screens'].items() if v['unlabeled_inputs']},
            'small_tap_targets': {s: v['small_targets'] for s, v in r['screens'].items() if v['small_targets']},
            'dead_ends': {s: v['dead_ends'] for s, v in r['screens'].items() if v.get('dead_ends')},
            'no_action_on_first_screen': [s for s, v in r['screens'].items() if not v.get('first_screen_action', True)],
            'screenshots': {s: v['screenshot'] for s, v in r['screens'].items()},
            'words': {s: {'total': v.get('words', 0), 'first_screen': v.get('first_words', 0)} for s, v in r['screens'].items()},
            'over_budget': {s: [b for b in v.get('budgets', []) if b['words'] > b['max']] for s, v in r['screens'].items()
                            if any(b['words'] > b['max'] for b in v.get('budgets', []))},
            # Screen-to-screen taps on the shortest click path from the first screen (taps inside a screen not counted).
            'taps_from_entry': {s: len(v['path']) for s, v in r['screens'].items()},
            'taps_to_commit': {s: len(v['path']) for s, v in r['screens'].items() if v.get('commit')},
            'entry_first_screen_words': {s: v.get('first_words', 0) for s, v in r['screens'].items() if v.get('entry')},
        }
        if vp == 'phone':
            for s, n in report['viewports'][vp]['entry_first_screen_words'].items():
                if n > entry_cap:
                    problems.append(f'phone: {s} is the entry page and its first screen has {n} words, over the cap of {entry_cap}; '
                                    'keep photo, name and key spec, price, one finance line, one delivery line and the action if it fits, '
                                    'and move the rest below the fold or behind a tap')
        if r['start'] is None:
            problems.append(f'{vp}: no screen is visible on load')
        if unreachable:
            problems.append(f"{vp}: no click path reaches {', '.join(unreachable)}")
        if r['broken_gotos']:
            problems.append(f"{vp}: data-goto points to missing screens: {', '.join(report['viewports'][vp]['broken_gotos'])}")
        if overflow:
            problems.append(f"{vp}: sideways scrolling on {', '.join(overflow)}")
        if r['errors']:
            problems.append(f'{vp}: page errors: {r["errors"][0]}')
        if report['viewports'][vp]['dead_ends']:
            problems.append(f"{vp}: links or buttons that go nowhere (#, javascript:, alert): {report['viewports'][vp]['dead_ends']}")
        leaked = [s for s, v in r['screens'].items() if '[confirm' in (v.get('text') or '').lower()]
        report['viewports'][vp]['placeholders_in_client_view'] = leaked
        if leaked:
            problems.append(f"{vp}: [confirm: …] text shows in the client view on {', '.join(leaked)}; give each placeholder client-view fallback wording")
        if r['multiple']:
            problems.append(f'{vp}: more than one screen visible at once: {r["multiple"][0]}')
        # Budgets are counted at phone width (the contract says so); desktop counts are reported, not enforced.
        for s, bs in (report['viewports'][vp]['over_budget'].items() if vp == 'phone' else ()):
            problems.append(f"{vp}: {s} over its word budget: " + '; '.join(f"{b['label']} {b['words']}/{b['max']}" for b in bs))
    # A consumer journey (a screen marked data-entry) must declare word budgets; other prototypes only get the warning below.
    phone = results.get('phone')
    if phone and any(v.get('entry') for v in phone['screens'].values()) and not any(v.get('budgets') for v in phone['screens'].values()):
        problems.append('phone: no word budgets declared (data-budget on cards, data-budget-first on screens); '
                        'count the benchmark\'s matching screens and declare them (pass 7)')
    report['problems'] = problems
    report['pass'] = not problems
    report['warnings'] = [f'{vp}: {len(v["unlabeled_inputs"])} screen(s) with unlabeled inputs' for vp, v in report['viewports'].items() if v['unlabeled_inputs']] + \
                         [f'{vp}: {len(v["small_tap_targets"])} screen(s) with tap targets under 24 px' for vp, v in report['viewports'].items() if v['small_tap_targets']] + \
                         [f'{vp}: no action visible on the first screen of {", ".join(v["no_action_on_first_screen"])}' for vp, v in report['viewports'].items() if v['no_action_on_first_screen']] + \
                         [f'{vp}: no screen is marked data-commit, so taps to commit can\'t be counted' for vp, v in report['viewports'].items()
                          if v['reached'] and not v['taps_to_commit']] + \
                         [f'phone: no screen is marked data-entry, so the entry page\'s first-screen cap can\'t be checked' for _ in [0]
                          if 'phone' in report['viewports'] and report['viewports']['phone']['reached']
                          and not report['viewports']['phone']['entry_first_screen_words']] + \
                         [f'phone: no word budgets declared (data-budget, data-budget-first); set them from the benchmark' for _ in [0]
                          if 'phone' in results and not any(v.get('budgets') for v in results['phone']['screens'].values())]
    return report


def avoid_words(brand_text):
    """The 'Words to avoid' list from brand.md's '## Positioning' section, or None when the section or the line is missing.

    Words and quoted phrases, comma-separated; a trailing * matches any ending. 'none' gives an empty list."""
    inside, found = False, None
    for line in brand_text.splitlines():
        if re.match(r'^#{1,6}\s', line):
            inside = bool(re.match(r'^#{1,6}\s+positioning\b', line.strip(), re.I))
            continue
        m = inside and re.match(r'^[\s\-*]*\**words to avoid:?\**:?\s*(.*)$', line.strip(), re.I)
        if m:
            raw = m.group(1).strip()
            if re.match(r'^none\b', raw, re.I):
                return []
            found = [w.strip().strip('"\u201c\u201d\'`').strip() for w in re.split(r'[,;]', raw)]
            found = [w for w in found if w]
    return found


def positioning(report, spec_path, results):
    """Hold a consumer prototype's copy to the positioning in brand.md.

    A prototype with a data-entry screen needs a '## Positioning' section in the brand.md beside the spec, with a
    'Words to avoid' line (pass 4). Any of those words in what a buyer reads is a problem, named by screen.
    Prototypes with no entry screen (internal tools) are left alone."""
    phone = report['viewports'].get('phone')
    if not phone or not phone.get('entry_first_screen_words'):
        return {'status': 'not_required'}
    brand = Path(spec_path).parent / 'brand.md'
    words = avoid_words(brand.read_text(encoding='utf-8')) if brand.exists() else None
    if words is None:
        report['problems'].append('brand.md beside the spec has no "## Positioning" section with a "Words to avoid" line: '
                                  'say how the business wants to be seen and which words would undercut it (pass 4, references/voice.md)')
        return {'status': 'missing'}
    found = {}
    for sid, v in results['phone']['screens'].items():
        text = v.get('text') or ''
        for w in words:
            stem = re.escape(w.rstrip('*')).replace('\\ ', '\\s+')
            pat = r'(?<![\w$])' + stem + (r'\w*' if w.endswith('*') else r'(?![\w])')
            for hit in re.finditer(pat, text, re.I):
                if hit.group(0) not in found.setdefault(sid, []):
                    found[sid].append(hit.group(0))
    found = {s: ws for s, ws in found.items() if ws}
    if found:
        report['problems'].append('copy uses words brand.md\'s positioning rules out: '
                                  + '; '.join(f"{s}: {', '.join(sorted(set(ws)))}" for s, ws in found.items())
                                  + '. Reword them, or change the positioning with the owner')
    return {'status': 'off_positioning' if found else 'ok', 'words_to_avoid': words, 'found': found}


DENSITY_FILE = 'density-review.json'
TOTAL_SLACK = 1.10  # a screen's whole-page words may drift this far past the reviewed count before the review is stale


def density_review(report, out, record=None, today=None):
    """Hold a consumer prototype to the words its density review saw.

    With `record`, save each phone screen's word counts as the reviewed state. Otherwise compare the current
    counts with the saved ones: no record, a new screen, a first screen that says more, or a page more than
    10% longer is a problem, so a revision can't add words without the review running again.
    Prototypes with no data-entry screen (internal tools) are left alone."""
    phone = report['viewports'].get('phone')
    if not phone or not phone.get('entry_first_screen_words'):
        return {'status': 'not_required'}
    path = Path(out) / DENSITY_FILE
    counts = {s: {'first_screen': w['first_screen'], 'total': w['total']} for s, w in phone['words'].items()}
    if record:
        saved = {'reviewed_on': today or time.strftime('%Y-%m-%d'), 'reviewer': record, 'screens': counts}
        path.write_text(json.dumps(saved, indent=2) + '\n', encoding='utf-8')
        return {'status': 'recorded', 'reviewed_on': saved['reviewed_on'], 'reviewer': record, 'file': str(path)}
    if not path.exists():
        report['problems'].append('density review not recorded: run the density review, the voice read and the copy polish (pass 13), '
                                  'then re-run this check with --density-reviewed "<who reviewed>"')
        return {'status': 'missing'}
    saved = json.loads(path.read_text(encoding='utf-8'))
    grown = []
    for s, now in counts.items():
        was = saved.get('screens', {}).get(s)
        if was is None:
            grown.append(f'{s} is new since the review')
        elif now['first_screen'] > was['first_screen']:
            grown.append(f"{s} first screen {was['first_screen']} -> {now['first_screen']} words")
        elif now['total'] > was['total'] * TOTAL_SLACK:
            grown.append(f"{s} page {was['total']} -> {now['total']} words")
    if grown:
        report['problems'].append(f"screens say more than at the density review of {saved.get('reviewed_on')}: " + '; '.join(grown)
                                  + '. Cut the words, or re-run the density review, the voice read and the copy polish (pass 13) and record it with --density-reviewed')
    return {'status': 'stale' if grown else 'current', 'reviewed_on': saved.get('reviewed_on'), 'reviewer': saved.get('reviewer'), 'grown': grown}


def write_text(results, out):
    """Rendered text of every screen at phone width, script-built text included, for the fact audit."""
    r = results.get('phone') or next(iter(results.values()))
    lines = ['# Screen text (phone, as rendered)', '',
             'Every sentence here is what a buyer reads. Check each one against the supplied facts.', '']
    for sid, v in r['screens'].items():
        lines += [f'## {sid}', '', v.get('text', ''), '']
    path = Path(out) / 'screens.md'
    path.write_text('\n'.join(lines), encoding='utf-8')
    return str(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--spec', required=True)
    ap.add_argument('--prototype', required=True, help='Local HTML file')
    ap.add_argument('--out', required=True, help='Folder for screenshots')
    ap.add_argument('--entry-cap', type=int, default=ENTRY_CAP, help='Most words on the entry page\'s first phone screen')
    ap.add_argument('--density-reviewed', metavar='REVIEWER',
                    help='Record that the density review, the voice read and the copy polish (pass 13) were done on the screens as they are now')
    a = ap.parse_args(argv)
    spec_ids = spec_screens(Path(a.spec).read_text(encoding='utf-8'))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    try:
        results = collect(a.prototype, a.out)
    except ImportError as e:
        print(json.dumps({'available': False, 'reason': f'Playwright not available from Python or Node ({e})',
                          'spec_screens': spec_ids}, indent=2))
        return 0
    report = analyze(spec_ids, results, a.entry_cap)
    spec_text = Path(a.spec).read_text(encoding='utf-8')
    report['spec_states'] = [sid for sid, _ in spec_states(spec_text)]
    report['states_missing_in_prototype'] = missing_states(spec_text, Path(a.prototype).read_text(encoding='utf-8'))
    if report['states_missing_in_prototype']:
        report['problems'].append('states in the spec with no data-state in the prototype (build them, or mark the row "not prototyped"): '
                                  + ', '.join(report['states_missing_in_prototype']))
        report['pass'] = False
    report['positioning'] = positioning(report, a.spec, results)
    report['density_review'] = density_review(report, a.out, a.density_reviewed)
    report['pass'] = not report['problems']
    report['screen_text'] = write_text(results, a.out)
    print(json.dumps(report, indent=2))
    return 0 if report['pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
