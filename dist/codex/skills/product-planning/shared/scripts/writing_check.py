#!/usr/bin/env python3
"""Check prose against the house writing standard (shared/writing-standard.md) and record fresh-eyes reviews.

  python3 writing_check.py check <file.md|->          # deterministic checks; exit 1 on a failure
  python3 writing_check.py record <file> --scores 8,7,8,9 --voice 7 [--round 1]
  python3 writing_check.py status <file>              # is a review recorded for this file?

`check` fails on:
- dashes used as punctuation (an en dash between numbers, as in 2–4, is a range and is allowed);
- not-X-but-Y contrasts ("a broken system, not a UX issue", "it's not X, it's Y");
- chatbot leftovers and stock openers ("I hope this helps", "It's worth noting");
- hedged openers ("To me,", "I think", "I believe", "In my opinion"): state the view as a claim;
- sentences about the document itself ("This memo outlines");
- a section about what wasn't checked or known ("## Limitations", "What I couldn't check:"); mention a limit once, in a line;
- three or more bold-label lines ("**Risk:** ...", "- **Owner:** ...");
- a section or the whole document over its declared budget;
- more than REVIEW_WORDS words with no budget declared.
It warns on stock AI words, repeated sentences and a one-line closing paragraph. Code blocks, inline code and HTML
comments are ignored. Budgets use the same convention as report_check.py: `<!-- budget: 400 -->` before the first
heading, or directly under a document's opening `# Title`, sets the whole document's budget; directly under a heading it sets that section's.

Documents over REVIEW_WORDS words also need a review by copy-reviewer, following its references/review.md, recorded
with `record --reviewer copy-reviewer`. It counts once correctness and voice reach PASS_SCORE, or after a second
round with the remaining issues recorded (`--open`). A declared budget over LARGE_BUDGET words needs a reason. Reviews are kept in a small
ledger outside the project (PM_TOOLKIT_WRITING_STATE, else CLAUDE_PLUGIN_DATA, else ~/.cache/pm-toolkit-writing).
Standard library only.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

REVIEW_WORDS = 150
LARGE_BUDGET = 1500  # a declared budget above this needs a stated reason
PASS_SCORE = 8      # correctness and voice must reach this in a review, or the review must be a second round
REPLY_WORDS = int(os.environ.get('PM_TOOLKIT_REPLY_WORDS', '500'))
PROSE_SUFFIXES = {'.md', '.markdown', '.mdx', '.txt', '.rst', '.adoc'}

RESIDUE = [r"\bI hope this helps\b", r"\bLet me know if\b", r"\bGreat question\b", r"^\s*Certainly[,!]", r"^\s*Absolutely[,!]",
           r"\bAs an AI\b", r"\bIt(?:'s| is) worth noting\b", r"\bIn today's\b", r"\bLet's dive\b", r"\bdive into\b",
           r"\bWithout further ado\b", r"\bAt the end of the day\b", r"\bIn conclusion\b", r"\bgame[- ]changer\b",
           r"\bHere's the thing\b", r"\bIn summary,"]
STOCK = ['delve', 'tapestry', 'testament', 'pivotal', 'seamless', 'showcase', 'underscore', 'leverage', 'robust',
         'crucial', 'vibrant', 'meticulous', 'landscape', 'synergy', 'holistic', 'empower', 'unlock']
NOT_X_BUT_Y = [
    r"\bnot (?:just |only |merely |simply )?[^.;:!?\n]{1,50}?, but\b",
    r"\b(?:it|this|that)(?:'s| is) not [^.;:!?\n]{1,60}?[.;,] (?:it|this|that)(?:'s| is)\b",
    r"\b(?:isn't|aren't|wasn't|weren't) (?:about )?[^.;:!?\n]{1,50}?[,;] (?:it's|they're|it was|they were)\b",
    r"\w[\w'%)]*, not (?!applicable|started|tested|assessed|run\b|yet\b|done\b|available\b)(?:a |an |the |just |only )?\w+",
]
CAVEAT_SECTION = re.compile(r"^\s*(?:#{1,6}\s+|\*\*|__)?\s*(?:what (?:i|we) (?:couldn't|could not|didn't|did not|haven't|have not) (?:check|see|verify|assess|test)\w*|not (?:yet )?(?:checked|assessed|verified|seen)|(?:still )?unknowns?|gaps(?: and limits)?|limitations?|caveats?|assumptions (?:i|we) made|open gaps)\b[^\n]{0,40}?(?::|\*\*|__)?\s*$", re.I)
PROCESS = [r"\b(?:house |the )?writing check\b", r"\bcopy-reviewer\b", r"\b(?:review|revision) rounds?\b", r"\brounds? of (?:independent )?review\b",
           r"\bindependent review(?:er)?\b", r"\bfresh(?:-eyes)? review(?:er)?\b", r"\bpasse[sd] the (?:check|checker|review)\b"]
HEDGES = [r"(?:^|[.!?]\s+|\n)\s*To me,", r"\bI think\b", r"\bI believe\b", r"\bIn my (?:opinion|view)\b", r"\bIt seems to me\b", r"\bI feel (?:that|like)\b"]
SELF_REFERENCE = [
    r"\b(?:this|the following) (?:document|memo|report|doc|section|PRD|update|note|email|brief|summary|page)"
    r" (?:will |aims to |is designed to |is intended to |outlines|covers|describes|explains|sets out|provides|summari[sz]es|walks)",
    r"\bIn this (?:document|memo|report|section|doc|update|email|brief)\b",
    r"^\s*Below (?:I|we|is|are|you'll)\b",
]
BOLD_LABEL = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?\*\*[^*\n]{1,60}?\*\*\s*[:.\-—–]|^\s*(?:(?:[-*+]|\d+[.)])\s+)?\*\*[^*\n]{1,60}?[:.]\*\*")


def prose(text):
    """Text a reader reads: no fenced or inline code, HTML comments or link targets."""
    text = re.sub(r'^(```|~~~).*?^\1[^\n]*$', '', text, flags=re.S | re.M)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.S)
    text = re.sub(r'`[^`\n]*`', '', text)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    return text


def words(text):
    return len(re.findall(r"[A-Za-z0-9$£€%][\w'’$£€%.,/-]*", text))


def budgets(text):
    """Whole-document and per-section budgets declared with <!-- budget: N -->."""
    found, label, limit, cur, doc_budget, seen_heading, h1_first = [], None, None, [], None, False, False
    budget_reason = ['']
    in_code = False

    def close():
        if label is not None and limit is not None:
            found.append({'label': label, 'max': limit, 'words': words(prose('\n'.join(cur)))})
    for line in text.splitlines():
        if re.match(r'\s*(```|~~~)', line):
            in_code = not in_code
        h = None if in_code else re.match(r'#{1,6}\s+(.*)', line)
        if h:
            close()
            h1_first = not seen_heading and line.startswith('# ')
            seen_heading, label, limit, cur = True, h.group(1).strip(), None, []
            continue
        b = re.match(r'\s*<!--\s*budget:\s*(\d+)\s*(?:words)?\s*(?:reason:\s*(.*?))?\s*-->', line)
        title_only = seen_heading and len(found) == 0 and label is not None and h1_first and not ''.join(cur).strip()
        if b and doc_budget is None and (not seen_heading or title_only):
            doc_budget = int(b.group(1))
            budget_reason[0] = (b.group(2) or '').strip()
            continue
        if b and label is not None and not ''.join(cur).strip():
            limit = int(b.group(1))
            continue
        cur.append(line)
    close()
    budgets.reason = budget_reason[0]
    return doc_budget, found


def _hits(patterns, lines, rule, flags=re.I):
    out = []
    for n, line in lines:
        for pat in patterns:
            m = re.search(pat, line, flags | re.M)
            if m:
                out.append({'rule': rule, 'line': n, 'text': m.group(0).strip()[:100]})
                break
    return out


def tells(text):
    """AI-writing tells that fail a document or reply. Line numbers refer to the text as given."""
    lines, in_code = [], False
    for n, raw in enumerate(text.splitlines(), 1):
        if re.match(r'\s*(```|~~~)', raw):
            in_code = not in_code
            continue
        if in_code or raw.lstrip().startswith('|'):
            continue
        lines.append((n, prose(raw)))
    problems = []
    for n, line in lines:
        for m in re.finditer(r'—|(?<!\d)\s*–\s*(?!\d)|(?<=\w) - (?=\w)', line):
            problems.append({'rule': 'dash', 'line': n, 'text': line[max(0, m.start() - 30):m.end() + 30].strip()})
            break
    problems += _hits(NOT_X_BUT_Y, lines, 'not-x-but-y')
    problems += _hits(RESIDUE, lines, 'stock phrase')
    problems += _hits(HEDGES, lines, 'hedged opener')
    problems += _hits(SELF_REFERENCE, lines, 'about the document')
    for n, line in lines:
        if CAVEAT_SECTION.match(line):
            problems.append({'rule': 'caveat section', 'line': n, 'text': line.strip()[:80]})
    labels = [(n, line) for n, line in lines if BOLD_LABEL.search(line)]
    if len(labels) >= 3:
        problems.append({'rule': 'bold-label list', 'line': labels[0][0],
                         'text': f'{len(labels)} bold-label lines, e.g. "{labels[0][1].strip()[:60]}"'})
    return problems


def check_reply(text, limit=None):
    """A chat reply: the same tells as a document, a length limit, and no narration of the writing process (checks
    passed, review rounds): the user wants the result. Long documents belong in a file."""
    limit = REPLY_WORDS if limit is None else limit
    problems = tells(text)
    lines = [(i, prose(l)) for i, l in enumerate(text.splitlines(), 1)]
    problems += _hits(PROCESS, lines, 'process narration')
    n = words(prose(text))
    if limit and n > limit:
        problems.append({'rule': 'long reply', 'line': 0, 'text': f'{n} words (limit {limit}). Cut padding (restated context, caveats, '
                         'process, repeated points), never content the user asked for. If the reply is a document the user asked '
                         'for, write it to a file (it then gets a budget and a review) and reply with a short summary and the path; '
                         'if you can\'t write files, keep every requested part even if that means staying long. Never refer to '
                         'content you haven\'t delivered'})
    return problems


def warnings_for(text):
    plain = prose(text)
    out = []
    stock = sorted({w for w in STOCK if re.search(rf'\b{w}\w*\b', plain, re.I)})
    if stock:
        out.append(f'stock AI words: {", ".join(stock)}')
    seen = {}
    for s in re.split(r'(?<=[.!?])\s+|\n+', plain):
        norm = re.sub(r'[^a-z0-9$% ]', '', s.lower()).strip()
        if len(norm.split()) >= 8:
            seen[norm] = seen.get(norm, 0) + 1
            if seen[norm] == 2:
                out.append(f'sentence repeated word for word: "{s.strip()[:80]}"')
    paras = [p.strip() for p in re.split(r'\n\s*\n', plain) if p.strip() and not p.strip().startswith(('#', '|', '-', '*'))]
    if len(paras) >= 3 and len(re.findall(r'[.!?](?:\s|$)', paras[-1])) <= 1 and words(paras[-1]) < 15:
        out.append(f'one-line closing paragraph: "{paras[-1][:80]}"')
    return out


def check_text(text, review_words=REVIEW_WORDS):
    total = words(prose(text))
    doc_budget, sections = budgets(text)
    problems = tells(text)
    if doc_budget is not None and doc_budget > LARGE_BUDGET and not budgets.reason:
        problems.append({'rule': 'large budget', 'line': 0, 'text': f'budget {doc_budget} words is over {LARGE_BUDGET}; '
                         'cut the scope, or state why in the declaration: <!-- budget: N reason: ... -->'})
    if doc_budget is not None and total > doc_budget:
        problems.append({'rule': 'over budget', 'line': 0, 'text': f'document {total}/{doc_budget} words'})
    for b in sections:
        if b['words'] > b['max']:
            problems.append({'rule': 'over budget', 'line': 0, 'text': f"{b['label']}: {b['words']}/{b['max']} words"})
    if total > review_words and doc_budget is None and not sections:
        problems.append({'rule': 'no budget', 'line': 0,
                         'text': f'{total} words and no budget declared; add <!-- budget: N --> before the first heading'})
    return {'words': total, 'budget': doc_budget, 'sections': sections, 'needs_review': total > review_words,
            'problems': problems, 'warnings': warnings_for(text), 'pass': not problems}


def state_dir():
    root = os.environ.get('PM_TOOLKIT_WRITING_STATE') or os.environ.get('CLAUDE_PLUGIN_DATA')
    path = Path(root) if root else Path.home() / '.cache' / 'pm-toolkit-writing'
    path.mkdir(parents=True, exist_ok=True)
    return path


def _key(path):
    return hashlib.sha256(str(Path(path).resolve()).encode()).hexdigest()[:24]


def ledger_path():
    return state_dir() / 'reviews.json'


def load_ledger():
    try:
        return json.loads(ledger_path().read_text())
    except (OSError, ValueError):
        return {}


def save_ledger(data):
    tmp = ledger_path().with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=1))
    tmp.replace(ledger_path())


def record_review(path, scores, voice, rnd=1, notes='', reviewer='', open_items=''):
    data = load_ledger()
    entry = data.setdefault(_key(path), {'path': str(Path(path).resolve()), 'reviews': []})
    entry['reviews'].append({'at': time.time(), 'round': rnd, 'voice': voice, 'notes': notes[:500],
                             'reviewer': reviewer, 'open': open_items[:500],
                             **dict(zip(['clarity', 'conciseness', 'coherence', 'correctness'], scores))})
    save_ledger(data)
    return entry


def review_since(path, since=0.0):
    entry = load_ledger().get(_key(path))
    return [r for r in (entry or {}).get('reviews', []) if r['at'] >= since]


def review_ok(review):
    """A review counts when copy-reviewer ran it and correctness and voice reach PASS_SCORE, or when it was the
    second round (open items are then recorded instead of looping)."""
    if review.get('reviewer') != 'copy-reviewer':
        return False
    return (review.get('correctness', 0) >= PASS_SCORE and review.get('voice', 0) >= PASS_SCORE) or review.get('round', 1) >= 2


def accepted_review(path, since=0.0):
    return next((r for r in reversed(review_since(path, since)) if review_ok(r)), None)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check')
    c.add_argument('file')
    c.add_argument('--review-words', type=int, default=REVIEW_WORDS)
    r = sub.add_parser('record')
    r.add_argument('file')
    r.add_argument('--scores', required=True, help='clarity,conciseness,coherence,correctness, each 0-10')
    r.add_argument('--voice', type=int, required=True)
    r.add_argument('--round', type=int, default=1)
    r.add_argument('--notes', default='')
    r.add_argument('--reviewer', default='', help='who reviewed: copy-reviewer for the house review')
    r.add_argument('--open', default='', help='issues still open after the last round')
    s = sub.add_parser('status')
    s.add_argument('file')
    args = ap.parse_args(argv)
    if args.cmd == 'check':
        text = sys.stdin.read() if args.file == '-' else Path(args.file).read_text(encoding='utf-8')
        result = check_text(text, args.review_words)
        if args.file != '-' and result['needs_review']:
            result['reviews'] = len(review_since(args.file))
        print(json.dumps(result, indent=2))
        return 0 if result['pass'] else 1
    if args.cmd == 'record':
        scores = [int(x) for x in args.scores.split(',')]
        if len(scores) != 4 or not all(0 <= x <= 10 for x in scores + [args.voice]):
            ap.error('--scores needs four numbers from 0 to 10, and --voice one')
        entry = record_review(args.file, scores, args.voice, args.round, args.notes, args.reviewer, args.open)
        ok = review_ok(entry['reviews'][-1])
        print(json.dumps({'recorded': entry['path'], 'reviews': len(entry['reviews']), 'accepted': ok,
                          'why': '' if ok else 'needs reviewer copy-reviewer and correctness and voice of at least '
                          f'{PASS_SCORE}, or a second round with open items recorded'}))
        return 0
    reviews = review_since(args.file)
    print(json.dumps({'file': str(Path(args.file).resolve()), 'reviews': reviews}, indent=2))
    return 0 if reviews else 1


if __name__ == '__main__':
    sys.exit(main())
