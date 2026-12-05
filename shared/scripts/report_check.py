#!/usr/bin/env python3
"""Check a client report before it goes out: word budgets, repetition, AI-writing patterns, and its review record.

  python3 report_check.py <report.html|report.md> [--review review.md]

Budgets are declared in the report itself, so the author sets them from the format and the checker enforces them:
- HTML: `data-budget="40"` on any element (a section, a finding row, a caption); `data-budget-label` names it. Text
  that scripts render counts, so put the attribute on rows a script builds too. Review-only text (`.proto-only`) is ignored.
- Markdown: a line `<!-- budget: 100 -->` directly under a heading sets that section's budget.

It fails when no budgets are declared, when any element or section is over its budget, when chatbot leftovers appear
("I hope this helps") or other house writing tells, and when the review record is missing or incomplete. The review record (default: review.md next
to the report) needs "## Content inventory" and "## Skim review"; the copy review is the house review by copy-reviewer,
recorded in the ledger with writing_check.py. The house writing tells (writing_check.py) fail the report; its warnings
(stock words, repeated sentences) are reported. Python standard library, plus Playwright (Python or Node) for HTML; it doesn't install anything.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import writing_check  # noqa: E402  the house tells, review ledger and pass bar


RENDER_JS = r"""() => {
  const vis = el => { const s = getComputedStyle(el), r = el.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && (r.width > 0 || r.height > 0); };
  const words = root => { let n = 0; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let t;
    while ((t = w.nextNode())) { const s = t.textContent.trim(); const p = t.parentElement;
      if (!s || !p || !vis(p) || p.closest('.proto-only, script, style, noscript')) continue; n += s.split(/\s+/).length; }
    return n; };
  const budgets = [...document.querySelectorAll('[data-budget]')].filter(vis).map(el => ({
    label: el.dataset.budgetLabel || (el.id ? '#' + el.id : (el.innerText || '').trim().split('\n')[0].slice(0, 50)),
    max: +el.dataset.budget, words: words(el)}));
  return {text: document.body.innerText, words: words(document.body), budgets};
}"""

NODE_RUNNER = r"""
const {chromium} = require('playwright');
const [url, JS] = JSON.parse(process.argv[1]);
(async () => { const b = await chromium.launch(); const p = await b.newPage({viewport: {width: 1366, height: 900}});
  await p.goto(url); await p.waitForTimeout(1200); console.log(JSON.stringify(await p.evaluate(`(${JS})()`)));
  await b.close(); })().catch(e => { console.error(e.message); process.exit(1); });
"""


def node_env():
    import os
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


def serve(folder):
    """Serve the report's folder over HTTP, so pages that fetch their own data files render as they would online."""
    import functools
    import http.server
    import threading
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    handler = functools.partial(Quiet, directory=str(folder))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def render_html(path):
    path = Path(path).resolve()
    srv = serve(path.parent)
    try:
        return _render(f'http://127.0.0.1:{srv.server_address[1]}/{path.name}')
    finally:
        srv.shutdown()


def _render(url):
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={'width': 1366, 'height': 900})
            page.goto(url)
            page.wait_for_timeout(1200)
            r = page.evaluate(RENDER_JS)
            b.close()
            return r
    except ImportError:
        pass
    proc = subprocess.run(['node', '-e', NODE_RUNNER, json.dumps([url, RENDER_JS])], capture_output=True, text=True,
                          timeout=120, env=node_env())
    if proc.returncode != 0:
        raise RuntimeError('No Playwright available to render the report: ' + proc.stderr[-300:])
    return json.loads(proc.stdout)


def read_markdown(path):
    text = Path(path).read_text(encoding='utf-8')
    budgets, cur, label, limit = [], [], None, None

    def close():
        if label is not None and limit is not None:
            budgets.append({'label': label, 'max': limit, 'words': len(' '.join(cur).split())})
    for line in text.splitlines():
        h = re.match(r'#{1,6}\s+(.*)', line)
        if h:
            close()
            label, limit, cur = h.group(1).strip(), None, []
            continue
        b = re.match(r'\s*<!--\s*budget:\s*(\d+)\s*-->', line)
        if b and label is not None and not cur:
            limit = int(b.group(1))
            continue
        cur.append(re.sub(r'<!--.*?-->', '', line))
    close()
    plain = re.sub(r'<!--.*?-->', '', text)
    return {'text': plain, 'words': len(plain.split()), 'budgets': budgets}


def repeated_sentences(text, min_words=8):
    seen, repeats = {}, []
    for s in re.split(r'(?<=[.!?])\s+|\n+', text):
        norm = re.sub(r'[^a-z0-9$% ]', '', s.lower()).strip()
        if len(norm.split()) < min_words:
            continue
        seen[norm] = seen.get(norm, 0) + 1
        if seen[norm] == 2:
            repeats.append(s.strip()[:120])
    return repeats


def check_review(path, report):
    """review.md holds the report-specific passes; the copy review itself is the house review, in the ledger."""
    problems = []
    if not path.exists():
        problems.append(f'review record missing: {path.name} (content inventory and skim review)')
    else:
        text = path.read_text(encoding='utf-8')
        sections = {h.strip().lower(): body for h, body in re.findall(r'^##[ \t]+([^\n]+)\n(.*?)(?=^##[ \t]|\Z)', text, re.M | re.S)}
        for need in ['content inventory', 'skim review']:
            if not any(k.startswith(need) and v.strip() for k, v in sections.items()):
                problems.append(f'review record has no "## {need.capitalize()}" section')
    if not writing_check.accepted_review(report):
        problems.append('no passing copy review recorded: run copy-reviewer\'s review and record it with '
                        'writing_check.py record <report> --reviewer copy-reviewer ...')
    return problems


def check(report, review=None):
    report = Path(report)
    data = render_html(report) if report.suffix.lower() in ('.html', '.htm') else read_markdown(report)
    problems, warnings = [], []
    if not data['budgets']:
        problems.append('no word budgets declared (data-budget in HTML, <!-- budget: N --> under a Markdown heading)')
    over = [b for b in data['budgets'] if b['words'] > b['max']]
    for b in over:
        problems.append(f"over budget: {b['label']} {b['words']}/{b['max']} words")
    problems += [f"{p['rule']}: {p['text']}" for p in writing_check.tells(data['text'])]
    problems += check_review(Path(review) if review else report.with_name('review.md'), report)
    warnings += writing_check.warnings_for(data['text'])
    return {'report': str(report), 'words': data['words'], 'budgets': data['budgets'], 'over_budget': over,
            'problems': problems, 'warnings': warnings, 'pass': not problems}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('report')
    ap.add_argument('--review', help='review record (default: review.md next to the report)')
    args = ap.parse_args(argv)
    result = check(args.report, args.review)
    print(json.dumps(result, indent=2))
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
