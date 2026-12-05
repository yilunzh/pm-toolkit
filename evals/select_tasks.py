"""Pick the skills a branch changes and the smoke tasks to run for them, from the repository's own records.

  python3 evals/select_tasks.py                              # working tree against origin/main, as text
  python3 evals/select_tasks.py --base REF --head REF --json # a range of commits, as a plan file for run.py --plan
  python3 evals/select_tasks.py --files source/x/SKILL.md    # named files instead of a git diff

A change reaches a skill when it edits source/<skill>/, a shared/ or packs/ file the skill includes in
source-manifest.json, its task file, or a fixture or scorer one of its tasks uses. adapters/ and build.py reach
every skill. Generated packages, release bookkeeping, the eval harness, repository tooling, docs and vendor/ reach
none and are counted by kind; anything else is listed as unmapped, so a missing rule shows. Each reached skill gets
its smoke tasks ("smoke": true), topped up to --per-skill with its other trigger tasks in file order, plus any of
its tasks that the change added or edited. A changed description or routing.json asks for the routing cases.
No model or network calls.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVERY_SKILL = ('adapters/', 'build.py')
DESCRIPTION = re.compile(r'^description:\s*(.*)$', re.M)
NO_SKILL = [  # (kind, test) for files that change no skill's instructions; first match wins
    ('vendor', lambda f: f.startswith('vendor/')),
    ('generated', lambda f: f.startswith('dist/')),
    ('bookkeeping', lambda f: f in ('VERSION', 'source-manifest.json', 'sizes.json', 'validation.json') or f.startswith('guards/')),
    ('eval harness', lambda f: f.startswith('evals/') and f.endswith('.py') and not f.startswith('evals/scorers/')),
    ('tests', lambda f: f.startswith(('tests/', 'shared/tests/'))),
    ('tooling', lambda f: '/' not in f and f.endswith('.py') and f != 'build.py' or f.startswith(('.github/', '.claude', 'templates/'))),
    ('docs', lambda f: f.endswith('.md') and not f.startswith(('source/', 'shared/', 'packs/', 'adapters/'))),
]


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def changed_files(base, head=None):
    if head:
        return sorted(set(git('diff', '--name-only', f'{base}...{head}').split()))
    names = set(git('diff', '--name-only', base).split())
    names |= set(git('ls-files', '--others', '--exclude-standard').split())
    return sorted(names)


def file_at(ref, path):
    """Text of a file at a ref, or of the working tree when ref is None; None if it doesn't exist there."""
    if ref is None:
        p = ROOT / path
        return p.read_text() if p.is_file() else None
    try:
        return git('show', f'{ref}:{path}')
    except subprocess.CalledProcessError:
        return None


def description(text):
    if not text:
        return None
    m = DESCRIPTION.search(text.split('\n---', 1)[0])
    return m.group(1).strip() if m else None


def tasks_by_id(text):
    try:
        return {t['id']: t for t in json.loads(text or '[]') if isinstance(t, dict) and 'id' in t}
    except json.JSONDecodeError:
        return {}


def load_tasks(task_dir):
    """Tasks in file order, each tagged with its file and its fixture and scorer paths relative to the repository."""
    out = []
    for f in sorted(Path(task_dir).glob('*.json')):
        for t in json.loads(f.read_text()):
            t = dict(t, _file=str(f.relative_to(ROOT)))
            for key in ('fixture', 'scorer'):
                if t.get(key):
                    t['_' + key] = str((f.parent / t[key]).resolve().relative_to(ROOT))
            out.append(t)
    return out


def plan(files, manifest, tasks, per_skill=2, desc_changed=(), task_edits=None):
    """Pure selection. files: changed paths. desc_changed: skills whose description changed.
    task_edits: {task file path: [ids added or edited]}."""
    task_edits = task_edits or {}
    skills = {s['name']: s for s in manifest['skills']}
    reasons, unmapped, extra_tasks, other = {}, [], [], {}
    routing = False

    def reach(skill, why):
        if skill in skills:
            reasons.setdefault(skill, [])
            if why not in reasons[skill]:
                reasons[skill].append(why)

    for f in files:
        hit = False
        m = re.match(r'source/([^/]+)/', f)
        if m:
            reach(m.group(1), f'edits {f}')
            hit = True
        if f.startswith(('shared/', 'packs/')):
            for name, s in skills.items():
                if f in s.get('include_files', {}) or any(f == i or f.startswith(i.rstrip('/') + '/') for i in s.get('includes', [])):
                    reach(name, f'includes {f}')
                    hit = True
        if f.startswith(EVERY_SKILL):
            for name in skills:
                reach(name, f'{f} reaches every skill')
            hit = True
        if f == 'evals/routing.json':
            routing = True
            hit = True
        if f.startswith('evals/tasks/'):
            for t in tasks:
                if t['_file'] == f and t['id'] in task_edits.get(f, []):
                    extra_tasks.append(t)
                    for name in [t.get('skill')] + list(t.get('near', [])):
                        if name:
                            reach(name, f'task {t["id"]} added or edited')
            hit = True
        if f.startswith(('evals/fixtures/', 'evals/scorers/')):
            for t in tasks:
                if any(t.get('_' + k) and (f == t['_' + k] or f.startswith(t['_' + k].rstrip('/') + '/')) for k in ('fixture', 'scorer')):
                    extra_tasks.append(t)
                    if t.get('skill'):
                        reach(t['skill'], f'task {t["id"]} uses {f}')
            hit = True
        if not hit:
            kind = next((k for k, test in NO_SKILL if test(f)), None)
            if kind:
                other[kind] = other.get(kind, 0) + 1
            else:
                unmapped.append(f)
    for skill in desc_changed:
        reach(skill, 'description changed')
        routing = True

    picked, topped_up = [], {}
    for skill in sorted(reasons):
        own = [t for t in tasks if t.get('skill') == skill]
        chosen = [t for t in own if t.get('smoke')][:per_skill]
        fill = [t for t in own if t not in chosen][:max(0, per_skill - len(chosen))]
        if fill:
            topped_up[skill] = [t['id'] for t in fill]
        picked += chosen + fill
    for t in extra_tasks:
        if t not in picked:
            picked.append(t)
    return {'files': list(files), 'skills': reasons, 'tasks': [t['id'] for t in picked], 'topped_up': topped_up,
            'routing': {'run': routing, 'skills': sorted(set(desc_changed))}, 'no_skill': other, 'unmapped': unmapped,
            'per_skill': per_skill}


def from_git(base, head=None, files=None, per_skill=2):
    files = files if files is not None else changed_files(base, head)
    manifest = json.loads((ROOT / 'source-manifest.json').read_text())
    tasks = load_tasks(ROOT / 'evals/tasks')
    desc_changed, task_edits = [], {}
    for f in files:
        m = re.match(r'source/([^/]+)/SKILL\.md$', f)
        if m and description(file_at(base, f)) != description(file_at(head, f)):
            desc_changed.append(m.group(1))
        if f.startswith('evals/tasks/') and f.endswith('.json'):
            before, after = tasks_by_id(file_at(base, f)), tasks_by_id(file_at(head, f))
            task_edits[f] = [i for i, t in after.items() if before.get(i) != t]
    result = plan(files, manifest, tasks, per_skill, desc_changed, task_edits)
    result.update(base=base, head=head or 'working tree')
    return result


def text(p):
    lines = [f"Changes {p['base']} to {p['head']}: {len(p['files'])} files, {len(p['skills'])} skills reached."]
    for skill, why in sorted(p['skills'].items()):
        lines.append(f'  {skill}: ' + '; '.join(why[:3]) + (f' (+{len(why) - 3} more)' if len(why) > 3 else ''))
    lines.append(f"Tasks ({len(p['tasks'])}): " + (', '.join(p['tasks']) or 'none'))
    for skill, ids in sorted(p['topped_up'].items()):
        lines.append(f'  {skill} has fewer than {p["per_skill"]} smoke tasks; topped up with ' + ', '.join(ids))
    if p['routing']['run']:
        lines.append('Routing: run evals/route.py' + (' (descriptions changed: ' + ', '.join(p['routing']['skills']) + ')' if p['routing']['skills'] else ''))
    if p['no_skill']:
        lines.append('Reach no skill: ' + ', '.join(f'{n} {k}' for k, n in sorted(p['no_skill'].items())))
    if p['unmapped']:
        lines.append('Unmapped, check by hand: ' + ', '.join(p['unmapped']))
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--base', default='origin/main')
    ap.add_argument('--head', help='Compare base...head; default is the working tree, including untracked files')
    ap.add_argument('--files', nargs='+', help='Use these paths instead of a git diff')
    ap.add_argument('--per-skill', type=int, default=2, help='Tasks per reached skill (default 2, the smoke gate)')
    ap.add_argument('--json', action='store_true', help='Print the plan as JSON')
    ap.add_argument('--out', type=Path, help='Also write the JSON plan here, for run.py --plan')
    a = ap.parse_args(argv)
    if a.per_skill < 1:
        ap.error('--per-skill must be positive')
    try:
        p = from_git(a.base, a.head, a.files, a.per_skill)
    except subprocess.CalledProcessError as e:
        sys.exit(f'git failed: {e.stderr.strip()}')
    if a.out:
        a.out.write_text(json.dumps(p, indent=1) + '\n')
    print(json.dumps(p, indent=1) if a.json else text(p))


if __name__ == '__main__':
    main()
