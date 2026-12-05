import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# The hooks folder as build.py ships it: the adapter scripts beside the writing checker and its standard.
_SHIPPED = tempfile.TemporaryDirectory()
HOOKS = Path(_SHIPPED.name)
for src in [*(ROOT / 'adapters/hooks').glob('*.py'), ROOT / 'adapters/hooks/hooks.json',
            ROOT / 'shared/scripts/writing_check.py', ROOT / 'shared/writing-standard.md']:
    shutil.copyfile(src, HOOKS / src.name)


def load(name):
    spec = importlib.util.spec_from_file_location(name, HOOKS / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(HOOKS))
    spec.loader.exec_module(module)
    return module


contracts = load('contracts')
core = load('pm_toolkit_hook')


def scenario(script, project, state, env_extra=None):
    """Run one fixed sequence of hook events through a hook script, in a fresh state folder. Returns each output."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(('PM_TOOLKIT_', 'CLAUDE_PLUGIN_DATA'))}
    env['PM_TOOLKIT_WRITING_STATE'] = str(state)
    env.update(env_extra or {})
    dash, long_doc, code = project / 'update.md', project / 'prd.md', project / 'app.py'
    dash.write_text('We are on track — mostly.\n')
    long_doc.write_text('<!-- budget: 600 -->\n' + ' '.join(['word'] * 450) + '\n')
    code.write_text('x = 1  # a — b\n')
    base = {'session_id': 's1', 'cwd': str(project)}
    steps = [
        ('prompt', {**base, 'prompt': 'write the update'}),
        ('post', {**base, 'tool_input': {'file_path': str(dash)}}),
        ('post', {**base, 'tool_input': {'file_path': str(long_doc)}}),
        ('post', {**base, 'tool_input': {'file_path': str(long_doc)}}),
        ('post', {**base, 'tool_input': {'file_path': str(code)}}),
        ('stop', {**base, 'last_assistant_message': 'Done. I think it reads well — mostly.'}),
        ('stop', {**base, 'stop_hook_active': True}),
        ('stop', {**base, 'stop_hook_active': True}),
        ('post', {**base, 'tool_input': {}}),
    ]
    outs = []
    for kind, event in steps:
        r = subprocess.run([sys.executable, str(HOOKS / script), kind], input=json.dumps(event), capture_output=True,
                           text=True, env=env, cwd=project)
        out = r.stdout.replace(str(state.resolve()), '<state>').replace(str(state), '<state>')
        outs.append((r.returncode, out.replace(str(project.resolve()), '<project>').replace(str(project), '<project>')))
    replies = state / 'replies.jsonl'
    logged = [{k: v for k, v in json.loads(l).items() if k != 'time'} for l in replies.read_text().splitlines()] if replies.exists() else []
    return outs, logged


class HookCoreTests(unittest.TestCase):
    def test_build_ships_every_hook_file(self):
        build = (ROOT / 'build.py').read_text()
        for name in ('pm_toolkit_hook.py', 'writing_hook.py', 'contracts.py', 'routing.py', 'contract_stop.py'):
            self.assertIn(f"ADAPTER/'hooks/{name}'", build)
        self.assertIn('pm_toolkit_hook.py', (ROOT / 'adapters/hooks/hooks.json').read_text())

    def run_both(self, env_extra=None):
        results = []
        for script in ('writing_hook.py', 'pm_toolkit_hook.py'):
            with tempfile.TemporaryDirectory() as p, tempfile.TemporaryDirectory() as s:
                results.append(scenario(script, Path(p), Path(s), env_extra))
        return results

    def test_entry_point_matches_writing_hook_byte_for_byte(self):
        old, new = self.run_both()
        self.assertEqual(old, new)
        outs = [o for _, o in new[0]]
        self.assertIn('"decision": "block"', outs[1])  # the dash is caught
        self.assertIn('before your final reply', outs[2])  # the review is requested once
        self.assertEqual(outs[3], '')
        self.assertEqual(outs[4], '')  # code is not prose
        self.assertIn('"decision": "block"', outs[5])
        self.assertEqual(outs[7], '')  # blocks stop after two retries
        self.assertEqual(len(new[1]), 1)  # the reply was logged once, without blocking

    def test_switches_behave_the_same(self):
        for env in ({'PM_TOOLKIT_WRITING_CHECK': 'off'}, {'PM_TOOLKIT_WRITING_REPLIES': 'off'}):
            old, new = self.run_both(env)
            self.assertEqual(old, new, env)
        off = self.run_both({'PM_TOOLKIT_WRITING_CHECK': 'off'})[1]
        self.assertTrue(all(out == '' for _, out in off[0]))

    def test_combine_merges_blocks_and_context(self):
        ctx = lambda t: {'hookSpecificOutput': {'hookEventName': 'Stop', 'additionalContext': t}}
        self.assertIsNone(core.combine([None, None], 'stop'))
        only = {'decision': 'block', 'reason': 'r'}
        self.assertIs(core.combine([None, only], 'stop'), only)  # one answer passes through unchanged
        both = core.combine([{'decision': 'block', 'reason': 'a'}, ctx('c'), {'decision': 'block', 'reason': 'b'}], 'stop')
        self.assertEqual(both, {'decision': 'block', 'reason': 'a\n\nb\n\nc'})
        self.assertEqual(core.combine([ctx('x'), ctx('y')], 'post'),
                         {'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'additionalContext': 'x\n\ny'}})

    def test_a_failing_handler_is_skipped(self):
        boom = lambda e: 1 / 0
        ok = lambda e: {'decision': 'block', 'reason': 'kept'}
        saved = core.HANDLERS['stop']
        try:
            core.HANDLERS['stop'] = [('boom', lambda: True, boom), ('ok', lambda: True, ok), ('off', lambda: False, boom)]
            self.assertEqual(core.run('stop', {}), {'decision': 'block', 'reason': 'kept'})
        finally:
            core.HANDLERS['stop'] = saved


GOOD = {'version': 1, 'triggers': ['audit our booking flow', 'why are people not booking'],
        'items': [{'id': 'worksheet', 'kind': 'check_passed', 'when': 'always', 'script': 'worksheet_check.py', 'fix': 'run it'},
                  {'id': 'findings', 'kind': 'artifact_valid', 'when': 'client_repo', 'path': '01-audit/findings.json'},
                  {'id': 'review', 'kind': 'reviewer_ran', 'when': 'wrote_document', 'match': 'artifact-reviewer|copy-reviewer'},
                  {'id': 'logged', 'kind': 'run_logged', 'when': 'client_repo'},
                  {'id': 'lessons', 'kind': 'lessons_reviewed', 'when': 'wrote_document'}]}


class ContractFormatTests(unittest.TestCase):
    def problems(self, **change):
        return contracts.validate({**GOOD, **change})

    def test_good_contract_passes(self):
        self.assertEqual(contracts.validate(GOOD), [])
        self.assertEqual(contracts.validate({'version': 1}), [])  # triggers and items are optional

    def test_triggers_are_limited(self):
        self.assertTrue(self.problems(triggers=['audit']))  # one content word
        self.assertTrue(self.problems(triggers=['help me with this']))  # stopwords only
        self.assertTrue(self.problems(triggers=['run `rm -rf` checks']))  # shell characters
        self.assertTrue(self.problems(triggers=['audit site ' + 'x' * 200]))
        self.assertTrue(self.problems(triggers=[f'audit site {i}' for i in range(13)]))
        self.assertTrue(self.problems(triggers=['audit the site', 'Audit the site']))

    def test_items_are_checked(self):
        item = lambda **kw: self.problems(items=[{'id': 'x', 'kind': 'check_passed', 'script': 'a.py', **kw}])
        self.assertEqual(item(), [])
        self.assertTrue(item(kind='made_up'))
        self.assertTrue(item(when='sometimes'))
        self.assertTrue(item(script='../evil.sh'))
        self.assertTrue(item(match='x'))  # a field that belongs to another kind
        self.assertTrue(item(id='Bad Id'))
        self.assertTrue(self.problems(items=[{'id': 'r', 'kind': 'reviewer_ran', 'match': '('}]))
        self.assertTrue(self.problems(items=[{'id': 'a', 'kind': 'artifact_valid'}]))
        self.assertTrue(self.problems(items=[{'id': 'd', 'kind': 'run_logged'}] * 2))
        self.assertTrue(contracts.validate({'version': 2}))
        self.assertTrue(contracts.validate({'version': 1, 'extra': True}))

    def test_source_check_finds_missing_scripts(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            skill = root / 'source/audit'
            (skill / 'scripts').mkdir(parents=True)
            (skill / 'scripts/worksheet_check.py').write_text('')
            (root / 'shared/scripts').mkdir(parents=True)
            (skill / 'contract.json').write_text(json.dumps(GOOD))
            self.assertEqual(contracts.check_source(root), [])
            bad = dict(GOOD, items=[{'id': 'w', 'kind': 'check_passed', 'script': 'gone.py'}])
            (skill / 'contract.json').write_text(json.dumps(bad))
            self.assertIn('no script named gone.py', contracts.check_source(root)[0])

    def test_repository_contracts_are_valid(self):
        self.assertEqual(contracts.check_source(ROOT), [])


if __name__ == '__main__':
    unittest.main()
