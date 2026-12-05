"""Run deterministic packaging, drift, coverage and helper checks; no model or network calls."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from sync import inventory, verify_release

ROOT = Path(__file__).resolve().parent
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

def run(*args, cwd=ROOT):
    subprocess.run([sys.executable, *args], cwd=cwd, env=os.environ, check=True)

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

def eval_coverage():
    """Every skill needs trigger tasks, a non-trigger task and a routing case, unless explicitly exempted."""
    common = load('common', ROOT/'evals/common.py')
    route = load('eval_route', ROOT/'evals/route.py')
    policy = json.loads((ROOT/'evals/coverage.json').read_text())
    tasks = common.load_tasks([ROOT/'evals/tasks'])
    cases = route.load_cases(ROOT/'evals/routing.json')
    skills = {p.name for p in (ROOT/'source').iterdir() if p.is_dir()}
    stale = set(policy['exempt']) - skills
    assert not stale, f'Coverage exemptions for skills that no longer exist: {sorted(stale)}'
    report, failures = {}, []
    for skill in sorted(skills):
        counts = {'trigger_tasks': sum(t.get('skill') == skill for t in tasks),
                  'non_trigger_tasks': sum(t.get('skill') is None and skill in t.get('near', []) for t in tasks),
                  'routing_cases': sum(c.get('expected') == f'pm-toolkit:{skill}' for c in cases)}
        report[skill] = counts
        if skill in policy['exempt']:
            continue
        for key, minimum in [('trigger_tasks', 'minimum_trigger_tasks'), ('non_trigger_tasks', 'minimum_non_trigger_tasks'),
                             ('routing_cases', 'minimum_routing_cases')]:
            if counts[key] < policy[minimum]:
                failures.append(f'{skill}: {counts[key]} {key}, needs {policy[minimum]}')
    assert not failures, 'Evaluation coverage too low:\n' + '\n'.join(failures)
    return report

def routing_report():
    """How the routing hook's triggers fare on the routing cases, with no model call. Reported, not gated: the
    triggers come from each skill's description, and tuning them to these cases would flatter the live routing test."""
    routing = load('routing', ROOT/'adapters/hooks/routing.py')
    triggers = {p.parent.name: json.loads(p.read_text()).get('triggers', []) for p in (ROOT/'source').glob('*/contract.json')}
    counts = {'routed right': 0, 'silent': 0, 'other skill': 0, 'silent on none': 0, 'fired on none': 0}
    for f in ['routing.json', 'routing-compound.json']:
        for case in json.loads((ROOT/'evals'/f).read_text()):
            expected = (case.get('expected') or '').split(':')[-1] or None
            if expected and expected not in triggers:
                continue
            got = [r[0] for r in routing.pick(routing.match(case['prompt'], triggers))]
            ok = {expected, *[a.split(':')[-1] for a in case.get('acceptable', [])]}
            key = (('fired on none' if got else 'silent on none') if expected is None else
                   'silent' if not got else 'routed right' if got[0] in ok else 'other skill')
            counts[key] += 1
    return counts

verify_release()
before = inventory(ROOT/'dist')
run('build.py')
assert inventory(ROOT/'dist') == before, 'Build is not reproducible'
run('validate.py')
for name in ['conversion-design', 'digital-audit', 'measurement', 'product-planning']:
    run('-m', 'unittest', 'discover', '-p', 'test_*.py', cwd=ROOT/'dist/codex/skills'/name/'scripts')
run('-m', 'unittest', 'discover', '-s', 'tests')
run('-m', 'unittest', 'discover', '-s', 'shared/tests')
run('shared/scripts/validate_artifacts.py', '--folder', 'shared/tests/fixtures/engagement')
contract_problems = load('contracts', ROOT/'adapters/hooks/contracts.py').check_source(ROOT)
assert not contract_problems, 'Skill contracts:\n' + '\n'.join(contract_problems)
run('sizes.py', 'check')
run('guards.py', 'check')
print('Routing triggers on the routing cases (reported, not gated): ' + ', '.join(f'{v} {k}' for k, v in routing_report().items()) + '.')
coverage = eval_coverage()
exempt = sorted(json.loads((ROOT/'evals/coverage.json').read_text())['exempt'])
print(f'Evaluation coverage checked for {len(coverage)} skills ({len(exempt)} exempt: {", ".join(exempt)}).')
print('Package checks passed. Native activation and behavioral quality require separate evidence.')
