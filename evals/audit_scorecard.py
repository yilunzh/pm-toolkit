"""Scorecard for audit runs: outcomes, process and writing, per run and per condition.

  python3 evals/audit_scorecard.py EXPERIMENT [EXPERIMENT ...] [--json OUT]

Reads EXPERIMENT/runs/*.json from evals/run.py and, when present, EXPERIMENT/expert/*.json from evals/expert_grade.py.
No model calls; every number comes from the run records.

Outcomes (what the client gets)
  expert       weighted share of the owner's expert items clearly recommended (expert_grade.py)
  recall       share of planted defects found (testbench scorer), when the task has one
  unsupported  money amounts in the owner summary that appear in no page the run fetched or wrote (possible invention)
Process (did the run do what the skill asks)
  skill        the skill was loaded: forced, or a Skill call to pm-toolkit:digital-audit
  playbook     the run opened packs/playbooks/conversion-audit.md
  render       scripts/render_check.py ran
  first_screen first-screen screenshots the run actually opened
  competitors  distinct non-client sites fetched successfully: a shell or WebFetch call returned no error, more than
               500 characters and no fetch-failure message, or the run saved a non-blocked capture screenshot of the site
  competitors_tried  distinct non-client sites the run tried to fetch, whether or not it worked
  benchmark    the final worksheet passes digital-audit's worksheet_check.py: "pass" (3+ comparables cited), "blocked"
               (fetches recorded as failed) or "fail" (skipped). A run whose benchmark fails doesn't meet the audit bar.
  minutes      wall time
Writing
  words        length of the owner summary
  ai_words     stock AI or marketing words in the owner summary (see AI_WORDS)
"""
import argparse
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source/digital-audit/scripts'))
import worksheet_check  # noqa: E402

PLAYBOOK = 'conversion-audit.md'
AI_WORDS = ['seamless', 'elevate', 'unlock', 'leverage', 'delve', 'robust', 'game-changer', 'world-class', 'unleash', 'cutting-edge',
            'in today', 'landscape', 'tapestry', 'holistic', 'synergy', 'empower', 'adrenaline', 'unforgettable', 'thrill', 'elite']
SEARCH_HOSTS = ('duckduckgo.', 'bing.', 'google.', 'googleapis.', 'gstatic.', 'trackrabbit.', 'squarespace', 'localhost', '127.0.0.1')


FETCH_FAILED = re.compile(r'could not resolve host|connection refused|connection reset|timed out|curl: \(\d+\)|'
                          r'\b(?:403|404|429|503) (?:forbidden|not found|too many|service unavailable)|access denied|'
                          r'request blocked|err_[a-z_]+', re.I)
MIN_FETCH_CHARS = 500


def tool_inputs(run, name):
    return [c.get('input', {}) for c in run.get('calls', []) if c.get('name') == name]


def tool_results(run):
    """tool_use_id -> (text, is_error) from the run's stream-json output."""
    out = {}
    for line in (run.get('stdout') or '').splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get('type') != 'user':
            continue
        for part in (event.get('message') or {}).get('content') or []:
            if isinstance(part, dict) and part.get('type') == 'tool_result':
                body = part.get('content')
                if isinstance(body, list):
                    body = ' '.join(str(b.get('text', '')) for b in body if isinstance(b, dict))
                out[part.get('tool_use_id')] = (str(body or ''), bool(part.get('is_error')))
    return out


def fetched_hosts(run):
    """(hosts tried, hosts fetched successfully) across Bash commands and WebFetch calls."""
    results = tool_results(run)
    tried, fetched = set(), set()
    for call in run.get('calls', []):
        name, given = call.get('name'), call.get('input', {})
        text = given.get('command', '') if name == 'Bash' else given.get('url', '') if name == 'WebFetch' else ''
        hosts = {h.lower().removeprefix('www.') for h in re.findall(r'https?://([A-Za-z0-9.-]+\.[a-z]{2,})', str(text))}
        if not hosts:
            continue
        tried |= hosts
        body, is_error = results.get(call.get('id'), ('', True))
        if not is_error and len(body) > MIN_FETCH_CHARS and not FETCH_FAILED.search(body):
            fetched |= hosts
    # capture.py prints short JSON, so its successes show as saved screenshots: <host>-<page>-<width>.png,
    # with "-blocked" in the name when the site refused.
    for key in (run.get('workspace') or {}):
        name = key.rsplit('/', 1)[-1].lower()
        if name.endswith('.png') and 'blocked' not in name:
            host = name.split('-', 1)[0].removeprefix('www.')
            if host in tried:
                fetched.add(host)
    return tried, fetched


def process(run, client_hosts):
    bash = ' '.join(str(i.get('command', '')) for i in tool_inputs(run, 'Bash'))
    reads = [str(i.get('file_path', '')) for i in tool_inputs(run, 'Read')]
    skills = [i.get('skill') for i in tool_inputs(run, 'Skill')]
    tried, fetched = fetched_hosts(run)
    outside = lambda hosts: {h for h in hosts if not any(c in h for c in client_hosts) and not any(s in h for s in SEARCH_HOSTS)}
    return {
        'skill': run.get('condition') == 'forced' or 'pm-toolkit:digital-audit' in skills,
        'playbook': any(PLAYBOOK in r for r in reads) or PLAYBOOK in bash,
        'render': 'render_check' in bash,
        'first_screen': sum('first-screen' in r and r.endswith('.png') for r in reads),
        'competitors': len(outside(fetched)),
        'competitors_tried': len(outside(tried)),
        'worksheet': sum(1 for k in (run.get('workspace') or {}) if k.endswith('audit-worksheet.md')) > 0,
        'benchmark': benchmark(run, client_hosts),
        'minutes': round((run.get('seconds') or 0) / 60, 1),
        'cost_usd': round(run.get('cost_usd') or 0, 2),
    }


def benchmark(run, client_hosts):
    sheets = [v for k, v in (run.get('workspace') or {}).items() if k.endswith('audit-worksheet.md')]
    return worksheet_check.check(sheets[0], client_hosts)['status'] if sheets else 'fail'


def writing(summary):
    low = summary.lower()
    return {'words': len(summary.split()), 'ai_words': sum(low.count(w) for w in AI_WORDS)}


def unsupported_money(summary, run):
    """Money amounts in the summary that never appear in the run's fetched or written material."""
    seen = (run.get('stdout') or '') + json.dumps(run.get('workspace') or {})
    amounts = set(re.findall(r'\$\s?\d[\d,]*(?:\.\d+)?', summary))
    return sorted(a for a in amounts if a.replace(' ', '').rstrip(',.') not in seen.replace(' ', ''))


def score_run(path, expert_dir, client_hosts):
    run = json.loads(path.read_text())
    summary = (run.get('workspace') or {}).get('owner-summary.md') or str(run.get('result') or '')
    label = path.parent.parent.parent.name if path.parent.parent.parent.name not in ('', '_raw') else path.parent.parent.name
    row = {'run': path.stem, 'experiment': label, 'task': run.get('task'), 'condition': run.get('condition'), 'valid': run.get('valid')}
    g = expert_dir / path.name
    if g.exists():
        data = json.loads(g.read_text())
        cov = data.get('coverage')
        if not cov and isinstance(data.get('grades'), dict):  # older grade files: unweighted
            v = [x.get('verdict') for x in data['grades'].values() if isinstance(x, dict)]
            cov = {'weighted_yes': round(v.count('yes') / len(v), 3) if v else 0.0, 'yes': v.count('yes')}
        row['expert'] = (cov or {}).get('weighted_yes')
        row['expert_yes'] = (cov or {}).get('yes')
    recall = (run.get('score') or {}).get('recall')
    if isinstance(recall, (int, float)):
        row['recall'] = recall
    row['unsupported'] = len(unsupported_money(summary, run))
    row.update(process(run, client_hosts))
    row.update(writing(summary))
    return row


def aggregate(rows):
    keys = ['expert', 'recall', 'unsupported', 'first_screen', 'competitors', 'competitors_tried', 'minutes', 'cost_usd', 'words', 'ai_words']
    flags = ['skill', 'playbook', 'render', 'worksheet']
    out = {}
    for (task, cond), rs in sorted(group(rows).items()):
        a = {'runs': len(rs)}
        for k in keys:
            vals = [r[k] for r in rs if isinstance(r.get(k), (int, float))]
            if vals:
                a[k] = round(statistics.mean(vals), 3)
        for k in flags:
            a[k] = f'{sum(bool(r.get(k)) for r in rs)}/{len(rs)}'
        a['benchmark'] = '/'.join(str(sum(r.get('benchmark') == s for r in rs)) for s in ('pass', 'blocked', 'fail'))
        out[f'{task} | {cond}'] = a
    return out


def group(rows):
    g = defaultdict(list)
    for r in rows:
        g[(f"{r['experiment']} {r['task']}", r['condition'])].append(r)
    return g


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('experiments', nargs='+', type=Path)
    p.add_argument('--client-host', action='append', default=[], help='Client domain(s) to exclude from the competitor count')
    p.add_argument('--json', type=Path)
    a = p.parse_args(argv)
    rows = []
    for exp in a.experiments:
        for f in sorted((exp / 'runs').glob('*.json')):
            rows.append(score_run(f, exp / 'expert', [h.lower().removeprefix('www.') for h in a.client_host]))
    agg = aggregate(rows)
    cols = ['runs', 'expert', 'recall', 'unsupported', 'skill', 'playbook', 'render', 'worksheet', 'benchmark', 'first_screen', 'competitors', 'minutes', 'cost_usd', 'words', 'ai_words']
    print('experiment task | condition'.ljust(48) + ''.join(c[:11].rjust(12) for c in cols))
    for k, v in agg.items():
        print(k.ljust(48) + ''.join(str(v.get(c, '-')).rjust(12) for c in cols))
    if a.json:
        a.json.write_text(json.dumps({'runs': rows, 'by_condition': agg}, indent=1))


if __name__ == '__main__':
    main()
