#!/usr/bin/env python3
"""Check the shape of a design review: goals first, unconfirmed facts in one list of their own.

  python3 scripts/review_check.py --review review.md

It fails when:
- no section is headed "Facts to confirm";
- the opening (the first 200 words after the title, up to that section) never mentions the design's goals;
- a statement quoted in the "Facts to confirm" list is also quoted anywhere outside it. An unconfirmed
  fact belongs in the list only: not in the verdict, not among the findings.

It prints JSON with "pass" and "problems" and exits 1 on a failure. It checks shape, not judgement: it
cannot tell whether the list is complete or the goals were judged well.
"""
import argparse
import json
import re
import sys
from pathlib import Path

OPENING_WORDS = 200
HEADING = re.compile(r'^\s{0,3}(#{1,6})\s+(.*)$')
CONFIRM = re.compile(r'facts?\s+to\s+(confirm|resolve)', re.I)
QUOTED = re.compile(r'["“]([^"“”\n]{4,160})["”]')


def norm(s):
    return re.sub(r'[^a-z0-9$%]+', ' ', s.lower()).strip()


def check(text):
    lines = text.splitlines()
    heads = [(len(m.group(1)), m.group(2).strip(), i) for i, l in enumerate(lines) for m in [HEADING.match(l)] if m]
    span = None
    for n, (level, title, start) in enumerate(heads):
        if CONFIRM.search(title):
            end = next((s for lv, _, s in heads[n + 1:] if lv <= level), len(lines))
            span = (start, end)
            break
    problems = []
    if not span:
        return {'pass': False, 'problems': ['No "## Facts to confirm" section. List what the business has not confirmed there, '
                                            'each statement quoted, or write "None" under the heading.']}
    title_end = heads[0][2] + 1 if heads and heads[0][2] < span[0] and heads[0][0] == 1 else 0
    before = '\n'.join(lines[title_end:span[0]])
    words = list(re.finditer(r'\S+', before))
    opening = before[:words[OPENING_WORDS - 1].end()] if len(words) >= OPENING_WORDS else before
    if not re.search(r'\bgoals?\b', opening, re.I):
        problems.append('The opening does not say how the design meets its goals. Lead with that.')
    listed = {norm(q) for q in QUOTED.findall('\n'.join(lines[span[0] + 1:span[1]]))}
    listed = {q for q in listed if len(q.split()) >= 2 or re.search(r'\d', q)}
    outside = '\n'.join(lines[:span[0]] + lines[span[1]:])
    quoted_outside = {norm(q) for q in QUOTED.findall(outside)}
    for q in sorted(listed):
        if any(q in o or o in q for o in quoted_outside if len(o.split()) >= 2 or re.search(r'\d', o)):
            problems.append(f'"{q}" is in Facts to confirm and is also quoted outside it. Keep unconfirmed facts in the list only.')
    return {'pass': not problems, 'facts_to_confirm': len(listed), 'problems': problems}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--review', required=True, type=Path)
    a = p.parse_args()
    if not a.review.exists():
        print(json.dumps({'pass': False, 'problems': [f'{a.review} not found']}))
        return 1
    out = check(a.review.read_text(errors='replace'))
    print(json.dumps(out, indent=2))
    return 0 if out['pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
