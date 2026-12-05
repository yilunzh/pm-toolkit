"""Size ratchet for skills: a SKILL.md can't grow unless the change says why.

  python3 sizes.py report                         # words per skill: SKILL.md and words always loaded
  python3 sizes.py check                          # fails if a skill is larger than sizes.json allows
  python3 sizes.py update                         # record shrinkage (sync.py manifest runs this)
  python3 sizes.py allow SKILL [SKILL ...] --reason "..."   # record a deliberate increase, naming the failure it guards

sizes.json holds, per skill, the allowed SKILL.md word count (`words`), the allowed words always loaded (`loaded`)
and the reason for the last increase. "Always loaded" adds the Markdown files a SKILL.md links to, which a run
usually reads, so an edit to a linked shared file counts against every skill that links it. Both numbers ratchet. A hard cap was rejected on 2026-11-23: a
section that looked redundant proved load-bearing, and a cap would have forced untested cuts.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SIZES = ROOT / 'sizes.json'
LINK = re.compile(r'\]\(([^)#\s]+\.md)\)')


def count(text):
    text = re.sub(r'^---\n.*?\n---\n', '', text, flags=re.S)
    return len(text.split())


def measure(root=ROOT):
    out = {}
    for skill_md in sorted((root / 'source').glob('*/SKILL.md')):
        skill_dir, text = skill_md.parent, skill_md.read_text()
        linked = []
        for target in dict.fromkeys(LINK.findall(text)):
            for base in (skill_dir, root):
                p = base / target
                if p.is_file():
                    linked.append(p)
                    break
        out[skill_dir.name] = {'skill_md': count(text),
                               'always_loaded': count(text) + sum(count(p.read_text()) for p in linked)}
    return out


def load():
    return json.loads(SIZES.read_text()) if SIZES.exists() else {}


def check(current=None, allowed=None):
    current = current or measure()
    allowed = load() if allowed is None else allowed
    problems = []
    for skill, m in current.items():
        if skill not in allowed:
            problems.append(f'{skill}: not in sizes.json; run python3 sizes.py allow {skill} --reason "new skill"')
        else:
            if m['skill_md'] > allowed[skill]['words']:
                problems.append(f"{skill}: SKILL.md has {m['skill_md']} words, {allowed[skill]['words']} allowed. Cut words "
                                f'elsewhere, or run python3 sizes.py allow {skill} --reason "<the failure it guards>".')
            if 'loaded' not in allowed[skill]:
                problems.append(f'{skill}: no always-loaded allowance in sizes.json; run python3 sizes.py update to record it')
            elif m['always_loaded'] > allowed[skill]['loaded']:
                problems.append(f"{skill}: loads {m['always_loaded']} words, {allowed[skill]['loaded']} allowed (SKILL.md plus "
                                f'the files it links). Cut words, or run python3 sizes.py allow {skill} --reason "<the failure it guards>".')
    return problems


def update(current=None, allowed=None):
    """Lower each allowance to the current size; never raise one. A missing always-loaded allowance is recorded at the
    current size, once. Returns the skills that shrank."""
    current = current or measure()
    allowed = load() if allowed is None else allowed
    shrank = []
    for skill, m in current.items():
        if skill not in allowed:
            continue
        entry = allowed[skill]
        if 'loaded' not in entry:
            entry['loaded'] = m['always_loaded']
        smaller = False
        if m['skill_md'] < entry['words']:
            entry['words'] = m['skill_md']
            smaller = True
        if m['always_loaded'] < entry['loaded']:
            entry['loaded'] = m['always_loaded']
            smaller = True
        if smaller:
            shrank.append(skill)
    for skill in [s for s in allowed if s not in current]:
        del allowed[skill]
    return allowed, shrank


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('report')
    sub.add_parser('check')
    sub.add_parser('update')
    a_allow = sub.add_parser('allow')
    a_allow.add_argument('skill', nargs='+')
    a_allow.add_argument('--reason', required=True)
    a = p.parse_args(argv)
    current = measure()
    if a.cmd == 'report':
        print(f"{'skill':28}{'SKILL.md':>10}{'always loaded':>15}")
        for skill, m in sorted(current.items(), key=lambda kv: -kv[1]['always_loaded']):
            print(f"{skill:28}{m['skill_md']:>10}{m['always_loaded']:>15}")
        print(f"{'total':28}{sum(m['skill_md'] for m in current.values()):>10}{sum(m['always_loaded'] for m in current.values()):>15}")
    elif a.cmd == 'check':
        problems = check(current)
        if problems:
            sys.exit('Size ratchet:\n' + '\n'.join(problems))
        print(f'Size ratchet: {len(current)} skills within sizes.json.')
    elif a.cmd == 'update':
        allowed, shrank = update(current)
        SIZES.write_text(json.dumps(allowed, indent=1, sort_keys=True) + '\n')
        print('Recorded shrinkage: ' + (', '.join(shrank) if shrank else 'none'))
    else:
        missing = [s for s in a.skill if s not in current]
        if missing:
            sys.exit('No skill named ' + ', '.join(missing))
        allowed = load()
        for skill in a.skill:
            allowed[skill] = {'words': current[skill]['skill_md'], 'loaded': current[skill]['always_loaded'],
                              'reason': a.reason, 'date': date.today().isoformat()}
            print(f"{skill}: allowed {current[skill]['skill_md']} words in SKILL.md, {current[skill]['always_loaded']} always loaded")
        SIZES.write_text(json.dumps(allowed, indent=1, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()
