"""Find text in skills that can probably be cut without changing behavior (class A candidates for upkeep).

  python3 evals/prune_scan.py [--root .] [--skill NAME ...] [--json OUT]

Three kinds of finding, each with the evidence a reviewer needs:
  unlinked     a file under source/<skill>/references/ that no file in the skill links to or names
  restated     a SKILL.md sentence or block whose word sequence already appears in a file the SKILL.md links to,
               measured as the share of its three-word phrases found there (sentences >= 0.85, blocks >= 0.6);
               or a whole ## section whose content words mostly appear there (>= 0.7, labelled paraphrase)
  shared       a paragraph or list item that appears, near enough word for word, in 3 or more skills' SKILL.md

A finding is a candidate, not a verdict. A restated block can still be load-bearing (the 2026-11-23 pass 7 checklist
was), so cuts beyond unlinked files still go through ablate.py.
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

LINK = re.compile(r'\]\(([^)#\s]+)')
SENTENCE_MIN_WORDS, BLOCK_MIN_WORDS, SHARED_MIN_WORDS = 8, 25, 20
SENTENCE_CUTOFF, BLOCK_CUTOFF, SHARED_CUTOFF = 0.85, 0.6, 0.85
SECTION_MIN_WORDS, SECTION_CUTOFF = 40, 0.7
STOP = set('a an and are as at be by can do does each for from has have if in into is it its it\'s of on one or so '
           'that the their them then there these they this to was what when where which who will with without you your '
           'not no only all any more most than also'.split())


def words(text):
    text = re.sub(r'`[^`]*`', ' ', text)
    return [w.rstrip(".'") for w in re.findall(r"[a-z0-9$%][a-z0-9$%'.-]*", text.lower().replace('*', ''))]


def grams(ws, n=3):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def containment(part, whole_grams):
    g = grams(words(part))
    return len(g & whole_grams) / len(g) if g else 0.0


def content(ws):
    """Content words, crudely singular, so 'parents' and 'parent' match."""
    return [w[:-1] if len(w) > 4 and w.endswith('s') and not w.endswith('ss') else w for w in ws if w not in STOP]


def sections(text):
    parts = re.split(r'^## +(.+)$', body(text), flags=re.M)
    return [(parts[i].strip(), parts[i + 1]) for i in range(1, len(parts) - 1, 2)]


def items(text):
    """Paragraphs plus each top-level list item on its own, so a shared bullet inside different lists still matches."""
    out = []
    for b in blocks(text):
        bullets = re.split(r'\n(?=- )', b)
        out += bullets if len(bullets) > 1 else [b]
    return out


def body(text):
    return re.sub(r'^---\n.*?\n---\n', '', text, flags=re.S)


def blocks(text):
    """Paragraphs and whole lists, split on blank lines and headings."""
    out, cur = [], []
    for line in body(text).splitlines():
        if not line.strip() or line.startswith('#'):
            if cur:
                out.append('\n'.join(cur))
            cur = []
            continue
        cur.append(line)
    if cur:
        out.append('\n'.join(cur))
    return out


def sentences(block):
    return [s for s in re.split(r'(?<=[.!?])\s+|\n\s*[-*\d.]+\s+', block) if s.strip()]


def linked_files(skill_dir, root, text):
    found = []
    for target in LINK.findall(text):
        for base in (skill_dir, root):
            p = (base / target).resolve()
            if p.is_file() and p.suffix == '.md':
                found.append(p)
                break
    return list(dict.fromkeys(found))


def scan_skill(skill_dir, root):
    text = (skill_dir / 'SKILL.md').read_text()
    findings = []
    refs = skill_dir / 'references'
    if refs.is_dir():
        for f in sorted(refs.rglob('*')):
            if not f.is_file():
                continue
            others = '\n'.join(p.read_text() for p in skill_dir.rglob('*.md') if p != f)
            if f.name not in others:
                findings.append({'kind': 'unlinked', 'skill': skill_dir.name, 'file': str(f.relative_to(root)),
                                 'words': len(words(f.read_text())) if f.suffix == '.md' else None})
    for target in linked_files(skill_dir, root, text):
        tw = words(target.read_text())
        tg, tc = grams(tw), set(content(tw))
        for title, sec in sections(text):
            cw = content(words(sec))
            share = sum(w in tc for w in cw) / len(cw) if cw else 0.0
            if len(words(sec)) >= SECTION_MIN_WORDS and share >= SECTION_CUTOFF:
                findings.append({'kind': 'restated', 'skill': skill_dir.name, 'unit': 'section (paraphrase)',
                                 'in': str(target.relative_to(root)), 'share': round(share, 2), 'words': len(words(sec)),
                                 'text': '## ' + title})
        for block in blocks(text):
            bw = words(block)
            share = containment(block, tg)
            if len(bw) >= BLOCK_MIN_WORDS and share >= BLOCK_CUTOFF:
                findings.append({'kind': 'restated', 'skill': skill_dir.name, 'unit': 'block', 'in': str(target.relative_to(root)),
                                 'share': round(share, 2), 'words': len(bw), 'text': block[:160]})
                continue
            for s in sentences(block):
                sw = words(s)
                share = containment(s, tg)
                if len(sw) >= SENTENCE_MIN_WORDS and share >= SENTENCE_CUTOFF:
                    findings.append({'kind': 'restated', 'skill': skill_dir.name, 'unit': 'sentence',
                                     'in': str(target.relative_to(root)), 'share': round(share, 2), 'words': len(sw),
                                     'text': s[:160]})
    return findings


def scan_shared(skill_dirs):
    paras = []
    for d in skill_dirs:
        for b in items((d / 'SKILL.md').read_text()):
            if len(words(b)) >= SHARED_MIN_WORDS:
                paras.append((d.name, b, grams(words(b))))
    groups, used = [], set()
    for i, (skill, b, g) in enumerate(paras):
        if i in used:
            continue
        members = [(skill, b)]
        for j in range(i + 1, len(paras)):
            other_skill, ob, og = paras[j]
            if j in used or other_skill == skill or not g or not og:
                continue
            if len(g & og) / min(len(g), len(og)) >= SHARED_CUTOFF:
                members.append((other_skill, ob))
                used.add(j)
        if len({m[0] for m in members}) >= 3:
            groups.append({'kind': 'shared', 'skills': sorted({m[0] for m in members}), 'words': len(words(b)),
                           'text': b[:160]})
    return groups


def scan(root, only=None):
    skill_dirs = sorted(d for d in (root / 'source').iterdir() if (d / 'SKILL.md').is_file())
    if only:
        skill_dirs = [d for d in skill_dirs if d.name in only]
    findings = [f for d in skill_dirs for f in scan_skill(d, root)]
    return findings + scan_shared(skill_dirs)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--skill', action='append')
    p.add_argument('--json', type=Path)
    a = p.parse_args(argv)
    findings = scan(a.root.resolve(), a.skill)
    totals = defaultdict(int)
    for f in findings:
        totals[f['kind']] += 1
        where = f.get('file') or f.get('in') or ', '.join(f.get('skills', []))
        print(f"{f['kind']:9} {f.get('skill', '-'):24} {f.get('words') or '':>5} {f.get('share', ''):>5}  {where}  {f.get('text', '')[:70]!r}")
    print(dict(totals))
    if a.json:
        a.json.write_text(json.dumps(findings, indent=1))


if __name__ == '__main__':
    main()
