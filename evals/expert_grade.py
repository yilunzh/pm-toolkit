"""Grade each run's deliverables against an owner-approved list of expert items.

  python3 evals/expert_grade.py --experiment /private/path/EXPERIMENT --items /private/path/expert-items.json --model MODEL

expert-items.json is a list of {"id", "title"?, "description"}; an optional "weight" (default 1) marks the owner's top items.
For every run in EXPERIMENT/runs, a grader model reads the owner summary, findings and opportunities (whatever exists, plus the
final reply) and decides, per item, whether the deliverables recommend the same change: "yes", "partial" or "no", with a quote.
Results go to EXPERIMENT/expert/<run>.json. Runs already graded are skipped, so the command can be repeated after an interruption.
"""
import argparse
import json
import re
import tempfile
from pathlib import Path
from common import invoke, run_jobs

PROMPT = """An expert reviewed this business's website and listed what it needs ("expert items"). A consultant then audited the
same site without seeing the expert's list. For each expert item, decide whether the consultant's deliverables recommend the same
change or identify the same underlying problem with a fix in that direction: "yes", "partial" (related, but misses the expert's
point) or "no". Judge substance, not wording. Quote the consultant's words as evidence.

Expert items:
{items}

Consultant's deliverables:
{deliverables}

Reply with JSON only: {{"<item id>": {{"verdict": "yes|partial|no", "quote": "..."}}, ...}} covering every item."""

DELIVERABLES = ['owner-summary.md', 'opportunities.json', 'findings.json']


def deliverables_text(run, limit=60000):
    """The run's deliverables, most client-facing first, plus its final reply, capped in length."""
    w = run.get('workspace') or {}
    parts = [f'--- {name} ---\n{w[name]}' for name in DELIVERABLES if name in w]
    parts.append(f'--- final reply ---\n{run.get("result") or ""}')
    return '\n\n'.join(parts)[:limit]


def parse_grades(text, items):
    """Extract the grader's JSON; require a valid verdict for every item."""
    m = re.search(r'\{.*\}', str(text), re.S)
    if not m:
        return None
    try:
        g = json.loads(m.group(0))
    except ValueError:
        return None
    if not all(isinstance(g.get(i['id']), dict) and g[i['id']].get('verdict') in ('yes', 'partial', 'no') for i in items):
        return None
    return {i['id']: g[i['id']] for i in items}


def coverage(grades, items):
    """Weighted share of items clearly recommended, and counts of yes / partial."""
    total = sum(i.get('weight', 1) for i in items)
    yes = sum(i.get('weight', 1) for i in items if grades[i['id']]['verdict'] == 'yes')
    return {'weighted_yes': round(yes / total, 3) if total else 0.0,
            'yes': sum(grades[i['id']]['verdict'] == 'yes' for i in items),
            'partial': sum(grades[i['id']]['verdict'] == 'partial' for i in items),
            'items': len(items)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--experiment', type=Path, required=True)
    p.add_argument('--items', type=Path, required=True)
    p.add_argument('--model', required=True)
    p.add_argument('--jobs', type=int, default=6)
    a = p.parse_args(argv)
    items = json.loads(a.items.read_text())
    out = a.experiment / 'expert'
    out.mkdir(exist_ok=True)

    def one(f):
        target = out / f.name
        if target.exists():
            return
        run = json.loads(f.read_text())
        prompt = PROMPT.format(items=json.dumps(items, indent=1), deliverables=deliverables_text(run))
        for _ in range(3):
            with tempfile.TemporaryDirectory() as cwd:
                r = invoke(prompt, a.model, cwd, tools='')
            grades = parse_grades(r.get('result', ''), items)
            if grades:
                target.write_text(json.dumps({'run': f.name, 'items_file': str(a.items), 'grades': grades,
                                              'coverage': coverage(grades, items)}, indent=1))
                return
        print('grading failed after 3 attempts:', f.name, flush=True)

    run_jobs(sorted((a.experiment / 'runs').glob('*.json')), one, a.jobs)
    print(f'Graded runs are in {out}')


if __name__ == '__main__':
    main()
