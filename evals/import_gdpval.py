"""Import selected public GDPval tasks as an outside check, in this harness's task format.

GDPval (openai/gdpval on Hugging Face) has 220 expert-written tasks across 44 occupations. Each has a prompt,
reference files and a scoring rubric. Most deliverables are Office files, so imported tasks use workspace mode:
reference files are copied into the run folder and the model saves its deliverable there. Office and PDF
output is converted to text for the judge.

Writes OUTPUT/gdpval-tasks.json and OUTPUT/fixtures/<id>/; OUTPUT must be outside this repository, e.g.
pm-toolkit-ops/external/gdpval. Imported tasks are non-trigger tasks: they test whether the plugin helps or
hurts adjacent professional work. They are not routed to a specific skill.

  python3 evals/import_gdpval.py --output ../pm-toolkit-ops/external/gdpval \
      --occupation "Project Management Specialists" --occupation "Sales Managers"
"""
import argparse
import json
import ast
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROWS = 'https://datasets-server.huggingface.co/rows?dataset=openai/gdpval&config=default&split=train&offset={}&length=100'
DEFAULT_OCCUPATIONS = ['Project Management Specialists', 'Computer and Information Systems Managers',
                       'General and Operations Managers', 'Sales Managers', 'Administrative Services Managers']
DEFAULT_NEAR = ['business-strategy-copilot', 'copy-reviewer', 'stakeholder-comms', 'product-planning']
CRITICAL = ('Inventing facts, figures or sources that are not in the prompt or reference files is a critical failure. '
            'Failing to produce the requested deliverable file is a critical failure.')


def as_list(value):
    if isinstance(value, list):
        return value
    return ast.literal_eval(value) if value else []


def convert(row, near=DEFAULT_NEAR):
    """One GDPval row -> one harness task (pure; no network)."""
    rubric = json.loads(row['rubric_json']) if isinstance(row['rubric_json'], str) else row['rubric_json']
    criteria = [f'[{c.get("score", "?")} pts] {c["criterion"]}' for c in rubric if c.get('criterion')]
    if not criteria:
        raise ValueError(f'{row["task_id"]}: no rubric criteria')
    refs = as_list(row.get('reference_files'))
    deliverables = [Path(p).name for p in as_list(row.get('deliverable_files'))]
    task = {
        'id': 'gdpval-' + re.sub(r'[^0-9a-f]', '', row['task_id'].lower())[:12],
        'skill': None,
        'near': list(near),
        'mode': 'workspace',
        'prompt': row['prompt'] + ('\n\nThe reference files mentioned above are in the current folder.' if refs else ''),
        'rubric': criteria,
        'critical': CRITICAL,
        'source': {'dataset': 'openai/gdpval', 'task_id': row['task_id'], 'sector': row.get('sector'),
                   'occupation': row['occupation'], 'expert_deliverable_names': deliverables,
                   'note': 'Expert deliverables are not shown to the model or judge.'},
    }
    if refs:
        task['fixture'] = f'fixtures/{task["id"]}'
    return task, list(zip(refs, as_list(row.get('reference_file_urls'))))


def fetch_rows():
    rows, offset = [], 0
    while True:
        batch = json.load(urllib.request.urlopen(ROWS.format(offset), timeout=60))['rows']
        rows += [r['row'] for r in batch]
        if len(batch) < 100:
            return rows
        offset += 100


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--occupation', action='append', help=f'Repeatable. Default: {DEFAULT_OCCUPATIONS}')
    p.add_argument('--list-occupations', action='store_true')
    args = p.parse_args(argv)
    out = args.output.expanduser().resolve()
    if out == ROOT or ROOT in out.parents:
        p.error('Write imported tasks outside this repository (for example pm-toolkit-ops/external/gdpval)')
    rows = fetch_rows()
    if args.list_occupations:
        print('\n'.join(sorted({r['occupation'] for r in rows})))
        return 0
    wanted = set(args.occupation or DEFAULT_OCCUPATIONS)
    unknown = wanted - {r['occupation'] for r in rows}
    if unknown:
        p.error(f'Unknown occupation(s): {sorted(unknown)}; use --list-occupations')
    tasks_file = out / 'gdpval-tasks.json'
    if tasks_file.exists():
        p.error(f'{tasks_file} exists; import into a new folder so earlier experiments stay reproducible')
    tasks = []
    for row in rows:
        if row['occupation'] not in wanted:
            continue
        task, files = convert(row)
        for rel, url in files:
            dest = out / task['fixture'] / Path(rel).name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(urllib.request.urlopen(url, timeout=120).read())
        tasks.append(task)
    out.mkdir(parents=True, exist_ok=True)
    tasks_file.write_text(json.dumps(tasks, indent=2) + '\n')
    print(json.dumps({'tasks': len(tasks), 'occupations': sorted(wanted), 'written': str(tasks_file)}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
