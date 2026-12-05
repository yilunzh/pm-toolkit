"""Guard map: what each SKILL.md section and bold-labelled rule came from, and what protects it.

  python3 guards.py backfill [--skill NAME]   # add entries for units without one (origin from git history)
  python3 guards.py check                     # fails if a unit has no entry, or an entry leaks a URL or hostname
  python3 guards.py report                    # units by guard kind; unguarded units are pruning candidates

guards/<skill>.json maps each unit ("## Heading" or "**Bold label**") to:
  origin  {"commit": short hash, "reason": the commit subject, cleaned}
  guard   {"kind": "check" | "eval" | "eval-likely" | "ablation" | "none", "ref": script, task id or note}
"eval-likely" means an eval task's rubric uses the same words; treat it as a lead, not proof. A unit whose guard is
"none" is a pruning candidate, and a cut still goes through evals/ablate.py unless it is a class A cut.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GUARDS = ROOT / 'guards'
BOLD = re.compile(r'\*\*([^*\n]{3,90}?)\*\*')
SCRIPT = re.compile(r'(?:shared/)?scripts/([a-z_]+\.py)')
LEAK = re.compile(r'https?://|\b[a-z0-9-]+\.(?:com|net|org|co|io|us)\b', re.I)
STOP = set('a an and are as at be by for from has if in into is it its of on or so that the their then this to was '
           'when with without you your not no all any each one'.split())


def units(text):
    """(key, body) for each ## section and each bold-labelled rule, in order."""
    out = []
    parts = re.split(r'^(## .+)$', re.sub(r'^---\n.*?\n---\n', '', text, flags=re.S), flags=re.M)
    for i in range(1, len(parts) - 1, 2):
        heading, body = parts[i].strip(), parts[i + 1]
        out.append((heading, body))
        for para in re.split(r'\n(?=\s*[-\d])|\n\n', body):
            m = BOLD.search(para)
            if m and para.strip().lstrip('-0123456789. ').startswith('**'):
                out.append((f'**{m.group(1).strip()}**', para))
    for para in re.split(r'\n(?=\s*[-\d])|\n\n', parts[0] if parts else ''):
        m = BOLD.search(para)
        if m and para.strip().lstrip('-0123456789. ').startswith('**'):
            out.append((f'**{m.group(1).strip()}**', para))
    seen, unique = set(), []
    for k, b in out:
        if k not in seen:
            seen.add(k)
            unique.append((k, b))
    return unique


def content(text):
    return {w for w in re.findall(r'[a-z][a-z-]{2,}', text.lower()) if w not in STOP}


def origin(skill, key):
    needle = key.strip('#* ').split('.')[-1].strip()[:60] or key
    try:
        log = subprocess.run(['git', 'log', '--reverse', '--format=%h\t%s', '-S', needle, '--',
                              f'source/{skill}/SKILL.md'], cwd=ROOT, capture_output=True, text=True, timeout=60).stdout
    except subprocess.TimeoutExpired:
        log = ''
    first = log.splitlines()[0].split('\t', 1) if log.strip() else ['unknown', 'not found in history']
    return {'commit': first[0], 'reason': clean(first[1] if len(first) > 1 else '')}


def clean(subject):
    return LEAK.sub('[site]', subject)[:160]


def guess_guard(skill, body):
    scripts = sorted(set(SCRIPT.findall(body)))
    if scripts:
        return {'kind': 'check', 'ref': ', '.join(scripts)}
    tasks_file = ROOT / 'evals' / 'tasks' / f'{skill}.json'
    words = content(body)
    best = (0.0, None)
    if tasks_file.exists() and len(words) >= 6:
        for t in json.loads(tasks_file.read_text()):
            for line in t.get('rubric', []) + [t.get('critical', '')]:
                lw = content(line)
                if len(lw) >= 4:
                    share = len(lw & words) / len(lw)
                    if share > best[0]:
                        best = (share, t['id'])
    if best[0] >= 0.5:
        return {'kind': 'eval-likely', 'ref': best[1]}
    return {'kind': 'none', 'ref': ''}


def load(skill):
    p = GUARDS / f'{skill}.json'
    return json.loads(p.read_text()) if p.exists() else {}


def save(skill, data):
    GUARDS.mkdir(exist_ok=True)
    (GUARDS / f'{skill}.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')


def skills():
    return sorted(p.parent.name for p in (ROOT / 'source').glob('*/SKILL.md'))


def check():
    problems = []
    for skill in skills():
        data = load(skill)
        keys = [k for k, _ in units((ROOT / 'source' / skill / 'SKILL.md').read_text())]
        for k in keys:
            if k not in data:
                problems.append(f'{skill}: no guard entry for {k[:60]!r}; run python3 guards.py backfill --skill {skill} '
                                'and set its guard')
        for k, v in data.items():
            if k not in keys:
                problems.append(f'{skill}: guards.json has {k[:60]!r}, which SKILL.md no longer contains; remove it')
            if LEAK.search(json.dumps(v)):
                problems.append(f'{skill}: entry {k[:40]!r} contains a URL or hostname')
            if v.get('guard', {}).get('kind') not in ('check', 'eval', 'eval-likely', 'ablation', 'none'):
                problems.append(f'{skill}: entry {k[:40]!r} has no valid guard kind')
    return problems


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('backfill')
    b.add_argument('--skill', action='append')
    sub.add_parser('check')
    sub.add_parser('report')
    a = p.parse_args(argv)
    if a.cmd == 'backfill':
        for skill in a.skill or skills():
            data = load(skill)
            for key, body in units((ROOT / 'source' / skill / 'SKILL.md').read_text()):
                if key not in data:
                    data[key] = {'origin': origin(skill, key), 'guard': guess_guard(skill, body)}
            save(skill, data)
            print(skill, len(data))
    elif a.cmd == 'check':
        problems = check()
        if problems:
            sys.exit('Guard map:\n' + '\n'.join(problems))
        print(f'Guard map: {len(skills())} skills complete.')
    else:
        total = {}
        for skill in skills():
            kinds = {}
            for v in load(skill).values():
                kinds[v['guard']['kind']] = kinds.get(v['guard']['kind'], 0) + 1
            total[skill] = kinds
            print(f'{skill:28} ' + ' '.join(f'{k}={n}' for k, n in sorted(kinds.items())))


if __name__ == '__main__':
    main()
