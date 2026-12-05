"""Ablation runner: test whether cutting text from a skill changes its results, against a bar set in advance.

  python3 evals/ablate.py SPEC.json --store /private/path/ablation-store --budget 12 [--dry-run] [--jobs 4]

SPEC.json:
  {"skill": "digital-audit", "model": "claude-sonnet-5-5", "grade_model": "claude-opus-5-5",
   "plugin": "dist/pm-toolkit",                       # optional base plugin, default dist/pm-toolkit
   "baseline": "current",
   "arms": {"current": {"patches": []},
            "no-pass1": {"patches": ["cuts/no-pass1.patch"]},       # applied with patch -p1 inside skills/<skill>
            "old-runs": {"import": ["/private/exp1", "/private/exp2"]}},  # existing run.py experiments
   "tasks": [{"file": "/private/testbench/kayak-store-hard/tasks-real.json", "id": "kayak-real-audit", "reps": 8,
              "items": "/private/testbench/kayak-store-hard/expert-items.json", "client_hosts": ["localhost"]}],
   "bar": {"kayak-real-audit": {"expert": {"min_delta": -0.05}, "recall": {"min_delta": -0.05},
                                "unsupported": {"max": 0}, "benchmark_fail": {"max": 0}}},
   "score_fields": ["key_checks_passed"]}                 # optional: task scorer outputs to average and use in bars

Runs are cached in the store by key: the skill's files, the task and its fixture and scorer, the model, the Claude
CLI version, and evals/run.py and evals/common.py. A matching run is reused and recorded as reused, not run again;
scorers are re-applied to reused runs. New runs go in slices that fit --budget, using the mean cost of earlier runs
of the same task; what doesn't fit is reported as pending, so the next call continues the same arms.

All arms and tasks run at once, sharing --jobs. Each first gets --first runs (default 2). An arm whose result is
already clear then stops: a clear fail is a sum or worst-run value past its limit, or a mean more than two standard
errors on the wrong side of the bar; a clear pass needs every measure two standard errors on the right side. Arms
still unclear, and the baseline with them, go on to the full "reps". Verdicts mark arms that stopped early. Before any new
run of a task that needs the web, the network precheck (netcheck.py) must pass.

Writes STORE/verdicts/<spec name>.json: per-run rows, means per arm and task, the bar result per measure, reuse and
import records, pending runs, and cost. --dry-run never starts a model call: it uses cached and imported runs only.
"""
import argparse
import hashlib
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from common import files_digest, load_tasks, sha  # noqa: E402
import audit_scorecard  # noqa: E402
import netcheck  # noqa: E402

DEFAULT_RUN_COST = 1.0
GRADE_COST = 0.05
MEASURES = ('expert', 'recall', 'unsupported', 'competitors', 'minutes', 'cost_usd', 'words')


def harness_hash():
    return sha(b''.join((HERE / name).read_bytes() for name in ('run.py', 'common.py')))


def task_hash(task):
    parts = [json.dumps({k: v for k, v in task.items() if k not in ('fixture', 'scorer')}, sort_keys=True)]
    for key in ('fixture', 'scorer'):
        if task.get(key):
            p = Path(task[key])
            parts.append(json.dumps(files_digest(p), sort_keys=True) if p.is_dir() else sha(p.read_bytes()))
    return sha('\n'.join(parts).encode())


def cache_key(skill_dir, task, model, cli_version):
    return sha(json.dumps([files_digest(skill_dir), task_hash(task), model, cli_version, harness_hash()]).encode())[:24]


def build_arm(base_plugin, skill, patches, dest):
    """Copy the base plugin and apply each patch inside skills/<skill>. Returns the plugin path."""
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(base_plugin, dest)
    for patch in patches:
        r = subprocess.run(['patch', '-p1', '--batch', '-d', str(dest / 'skills' / skill), '-i', str(Path(patch).resolve())],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'patch {patch} failed:\n{r.stdout}{r.stderr}')
    return dest


def load_index(store):
    path = store / 'index.json'
    return json.loads(path.read_text()) if path.exists() else {}


def save_index(store, index):
    (store / 'index.json').write_text(json.dumps(index, indent=1))


def run_files(experiment, task_id):
    return sorted((Path(experiment) / 'runs').glob(f'{task_id}__forced__*.json'))


def plan_slice(needed, cost_per_run, budget):
    """How many of the needed runs fit the remaining budget, counting grading."""
    each = cost_per_run + GRADE_COST
    return max(0, min(needed, int(budget // each))) if each > 0 else needed


def evaluate_bar(bar, base, cand):
    """Compare candidate means with the baseline arm's. Rules: min_delta (cand - base >= x), max_delta
    (cand - base <= x), max (cand <= x) or min (cand >= x). Score fields also have <field>_min and <field>_max."""
    results, ok = {}, True
    for measure, rule in bar.items():
        value = cand.get(measure)
        if value is None:
            results[measure] = {'pass': False, 'why': 'not measured'}
            ok = False
            continue
        if 'min_delta' in rule or 'max_delta' in rule:
            ref = base.get(measure)
            if 'min_delta' in rule:
                passed = ref is not None and value - ref >= rule['min_delta'] - 1e-9
            else:
                passed = ref is not None and value - ref <= rule['max_delta'] + 1e-9
            results[measure] = {'pass': passed, 'candidate': value, 'baseline': ref, **rule}
        elif 'min' in rule:
            passed = value >= rule['min']
            results[measure] = {'pass': passed, 'candidate': value, 'min': rule['min']}
        elif 'max' in rule:
            passed = value <= rule['max']
            results[measure] = {'pass': passed, 'candidate': value, 'max': rule['max']}
        else:
            raise ValueError(f'bar rule for {measure} needs min_delta, max_delta, max or min')
        ok = ok and passed
    return ok, results


def score(paths, items, client_hosts, scratch, score_fields=()):
    """Grade (if expert items are given) and score runs; returns one row per valid run."""
    exp = Path(tempfile.mkdtemp(dir=scratch))
    (exp / 'runs').mkdir()
    for i, p in enumerate(paths):
        name = f'{i:03d}-{p.name}'  # runs from different experiments share file names
        (exp / 'runs' / name).symlink_to(p.resolve())
        grade = p.parent.parent / 'expert' / p.name
        if grade.exists():
            (exp / 'expert').mkdir(exist_ok=True)
            (exp / 'expert' / name).symlink_to(grade.resolve())
    rows = []
    for p in sorted((exp / 'runs').glob('*.json')):
        row = audit_scorecard.score_run(p, exp / 'expert', [h.lower().removeprefix('www.') for h in client_hosts])
        row['source'] = str(p.resolve())
        row['benchmark_fail'] = int(row.get('benchmark') == 'fail')
        task_score = json.loads(p.read_text()).get('score') or {}
        for field in score_fields:  # task scorer outputs, e.g. conversion-design's key_checks_passed
            if isinstance(task_score.get(field), (int, float)):
                row[field] = task_score[field]
        if row.get('valid'):
            rows.append(row)
    return rows


def means(rows, extra=()):
    out = {'runs': len(rows)}
    for m in MEASURES + ('benchmark_fail',) + tuple(extra):
        vals = [r[m] for r in rows if isinstance(r.get(m), (int, float))]
        if vals:
            out[m] = round(statistics.mean(vals), 3) if m not in ('unsupported', 'benchmark_fail') else sum(vals)
            if m in extra:
                out[m + '_min'], out[m + '_max'] = min(vals), max(vals)
    return out


def grade_new(experiment, items, model):
    subprocess.run([sys.executable, str(HERE / 'expert_grade.py'), '--experiment', str(experiment), '--items', str(items),
                    '--model', model], check=True, capture_output=True)


SUMS = ('unsupported', 'benchmark_fail')  # summed over runs, so they can only grow as runs are added


def _values(rows, measure):
    if measure.endswith('_min') or measure.endswith('_max'):
        measure = measure[:-4]
    return [r[measure] for r in rows if isinstance(r.get(measure), (int, float))]


def _se(a, b=None):
    """Standard error of a mean (or of a difference of means), using the pooled variance; None if too few runs."""
    groups = [g for g in (a, b) if g is not None]
    if any(len(g) < 2 for g in groups):
        return None
    pooled = statistics.mean([statistics.variance(g) for g in groups])
    if pooled == 0 and any(len(g) < 3 for g in groups):
        return None  # two identical runs say little about the spread
    return (pooled * sum(1 / len(g) for g in groups)) ** 0.5


def call(bar, base_rows, cand_rows, base_mean, cand_mean, z=2.0):
    """Early-stop call for one task: 'fail' or 'pass' when the result is already clear, else 'unclear'.
    A sum or a worst-run value that already breaks its limit is a clear fail, since more runs can't undo it; such
    measures never pass early. A mean is clear when it is more than z standard errors from its limit."""
    calls = []
    for measure, rule in bar.items():
        value = cand_mean.get(measure)
        if value is None:
            calls.append('unclear')
            continue
        cand = _values(cand_rows, measure)
        if 'min_delta' in rule or 'max_delta' in rule:
            ref = base_mean.get(measure)
            if ref is None or measure in SUMS:
                calls.append('unclear')
                continue
            se = _se(cand, _values(base_rows, measure))
            margin = (value - ref - rule['min_delta']) if 'min_delta' in rule else (rule['max_delta'] - (value - ref))
        else:
            limit = rule.get('max', rule.get('min'))
            margin = (limit - value) if 'max' in rule else (value - limit)
            monotonic = measure in SUMS or (measure.endswith('_max') and 'max' in rule) or \
                (measure.endswith('_min') and 'min' in rule)
            if monotonic:
                calls.append('fail' if margin < -1e-9 else 'unclear')
                continue
            se = _se(cand)
        if se is None:
            calls.append('unclear')
        elif margin < -z * se:
            calls.append('fail')
        elif margin > z * se:
            calls.append('pass')
        else:
            calls.append('unclear')
    if 'fail' in calls:
        return 'fail'
    return 'pass' if calls and all(c == 'pass' for c in calls) else 'unclear'


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('spec', type=Path)
    p.add_argument('--store', type=Path, required=True, help='Private folder outside this repository for runs and verdicts')
    p.add_argument('--budget', type=float, default=0.0, help='Most to spend on new runs and grading in this call (USD)')
    p.add_argument('--dry-run', action='store_true', help='Use cached and imported runs only; start no model call')
    p.add_argument('--jobs', type=int, default=4, help='Model runs at once, shared across all arms and tasks')
    p.add_argument('--first', type=int, help='Runs per arm and task before the early-stop check (default: spec '
                   '"first_reps", else 2). Arms still unclear then get the full "reps".')
    p.add_argument('--no-early-stop', action='store_true', help='Always run the full "reps"')
    p.add_argument('--skip-netcheck', action='store_true', help='For tasks that need no web access')
    a = p.parse_args(argv)
    store = a.store.expanduser().resolve()
    if store == ROOT or ROOT in store.parents:
        p.error('Keep the store outside the reusable repository')
    spec = json.loads(a.spec.read_text())
    store.mkdir(parents=True, exist_ok=True)
    for sub in ('plugins', 'runs', 'verdicts', 'scratch'):
        (store / sub).mkdir(exist_ok=True)
    index = load_index(store)
    skill, model = spec['skill'], spec['model']
    fields = tuple(spec.get('score_fields', ()))
    base_plugin = (ROOT / spec.get('plugin', 'dist/pm-toolkit')).resolve()
    cli = None if a.dry_run else subprocess.check_output(['claude', '--version'], text=True).strip()
    state = {'spent': 0.0, 'net_ok': None}
    records, cells = {}, []
    for arm, cfg in spec['arms'].items():
        imported = cfg.get('import')
        plugin = None if imported else build_arm(base_plugin, skill, cfg.get('patches', []), store / 'plugins' / arm)
        for tcfg in spec['tasks']:
            task = next(t for t in load_tasks([tcfg['file']]) if t['id'] == tcfg['id'])
            cell = {'arm': arm, 'task': task, 'tcfg': tcfg, 'plugin': plugin}
            if imported:
                cell['paths'] = [f for e in imported for f in run_files(e, task['id'])]
                records[f'{arm}/{task["id"]}'] = {'imported': [str(e) for e in imported], 'runs': len(cell['paths'])}
            else:
                cell['key'] = cache_key(plugin / 'skills' / skill, task, model, cli or 'dry-run')
                cell['paths'] = [Path(x) for x in index.get(cell['key'], []) if Path(x).exists()]
                records[f'{arm}/{task["id"]}'] = {'key': cell['key'], 'reused': len(cell['paths']), 'new': 0}
            cells.append(cell)

    def run_round(targets):
        """Bring each cell up to its target run count, all cells at once within --jobs and the budget."""
        todo = []
        for cell in cells:
            need = targets.get(id(cell), 0) - len(cell['paths'])
            if 'key' not in cell or need <= 0 or a.dry_run:
                continue
            if state['net_ok'] is None and not a.skip_netcheck:
                state['net_ok'] = netcheck.check()['ok']
            if state['net_ok'] is False:
                continue
            tid = cell['task']['id']
            costs = [json.loads(Path(x).read_text()).get('cost_usd') or 0 for v in index.values() for x in v
                     if Path(x).exists() and Path(x).name.startswith(tid + '__')]
            each = statistics.mean(costs) if costs else DEFAULT_RUN_COST
            n = plan_slice(need, each, a.budget - state['spent'] - sum(c for _, _, c in todo))
            if n:
                todo.append((cell, n, n * (each + GRADE_COST)))
        if not todo:
            return
        per = max(1, a.jobs // len(todo))

        def launch(item):
            cell, n, _ = item
            with tempfile.TemporaryDirectory() as tmp:
                tf = Path(tmp) / 'task.json'
                tf.write_text(json.dumps([cell['task']]))
                out = subprocess.run([sys.executable, str(HERE / 'run.py'), '--model', model, '--plugin', str(cell['plugin']),
                                      '--tasks', str(tf), '--conditions', 'forced', '--reps', str(n), '--jobs', str(per),
                                      '--output-root', str(store / 'runs')], capture_output=True, text=True, check=True)
            experiment = Path(out.stdout.splitlines()[0].strip())
            if cell['tcfg'].get('items'):
                grade_new(experiment, cell['tcfg']['items'], spec['grade_model'])
            return run_files(experiment, cell['task']['id'])

        with ThreadPoolExecutor(max_workers=min(len(todo), max(1, a.jobs))) as pool:
            results = list(pool.map(launch, todo))
        for (cell, _, _), fresh in zip(todo, results):
            state['spent'] += sum(json.loads(f.read_text()).get('cost_usd') or 0 for f in fresh) + GRADE_COST * len(fresh)
            index.setdefault(cell['key'], []).extend(str(f) for f in fresh)
            cell['paths'] = cell['paths'] + fresh
            records[f'{cell["arm"]}/{cell["task"]["id"]}']['new'] += len(fresh)
        save_index(store, index)

    def score_all():
        rows = {(c['arm'], c['task']['id']): score(c['paths'], c['tcfg'].get('items'), c['tcfg'].get('client_hosts', []),
                                                   store / 'scratch', fields) for c in cells}
        return rows, {f'{arm}/{tid}': means(r, fields) for (arm, tid), r in rows.items()}

    baseline = spec['baseline']
    first = a.first or spec.get('first_reps', 2)
    early = {}
    if not a.no_early_stop and any(first < c['tcfg']['reps'] for c in cells):
        run_round({id(c): min(first, c['tcfg']['reps']) for c in cells})
        rows_by, summary = score_all()
        for arm in spec['arms']:
            if arm == baseline:
                continue
            per_task = [call(bar, rows_by[(baseline, tid)], rows_by[(arm, tid)], summary[f'{baseline}/{tid}'],
                             summary[f'{arm}/{tid}']) for tid, bar in spec.get('bar', {}).items()]
            if all(len(c['paths']) >= min(first, c['tcfg']['reps']) for c in cells if c['arm'] in (arm, baseline)):
                early[arm] = 'fail' if 'fail' in per_task else 'pass' if per_task and all(x == 'pass' for x in per_task) \
                    else 'unclear'
    settled = {arm for arm, v in early.items() if v != 'unclear'}
    open_arms = [arm for arm in spec['arms'] if arm != baseline and arm not in settled]
    full = {id(c): c['tcfg']['reps'] for c in cells
            if c['arm'] in open_arms or (c['arm'] == baseline and open_arms)}
    run_round(full)
    rows_by, summary = score_all()
    pending = []
    for c in cells:
        target = full.get(id(c), min(first, c['tcfg']['reps']) if early else c['tcfg']['reps'])
        if 'key' in c and len(c['paths']) < target:
            why = 'dry run' if a.dry_run else 'network down' if state['net_ok'] is False else 'budget'
            pending.append({'arm': c['arm'], 'task': c['task']['id'], 'runs_needed': target - len(c['paths']), 'why': why})
    verdicts = {}
    if not pending:
        for arm in spec['arms']:
            if arm == baseline:
                continue
            per_task, all_ok = {}, True
            for tid, bar in spec.get('bar', {}).items():
                ok, detail = evaluate_bar(bar, summary[f'{baseline}/{tid}'], summary[f'{arm}/{tid}'])
                per_task[tid] = {'pass': ok, 'measures': detail}
                all_ok = all_ok and ok
            verdicts[arm] = {'pass': all_ok, 'tasks': per_task}
            if arm in settled:
                verdicts[arm]['stopped_early'] = early[arm]
    out = {'spec': str(a.spec), 'skill': skill, 'model': model, 'cli_version': cli, 'harness': harness_hash(),
           'dry_run': a.dry_run, 'spent_usd': round(state['spent'], 2), 'budget_usd': a.budget, 'pending': pending,
           'early_stop': early, 'records': records, 'summary': summary, 'verdicts': verdicts,
           'rows': [{**r, 'arm': arm, 'task': tid} for (arm, tid), rows in rows_by.items() for r in rows]}
    dest = store / 'verdicts' / (a.spec.stem + '.json')
    dest.write_text(json.dumps(out, indent=1))
    print(json.dumps({'verdicts': verdicts, 'early_stop': early, 'pending': pending, 'spent_usd': out['spent_usd'],
                      'summary': summary}, indent=1))
    print(dest)


if __name__ == '__main__':
    main()
