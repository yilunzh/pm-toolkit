import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('select_tasks', Path(__file__).parents[1] / 'evals/select_tasks.py')
st = importlib.util.module_from_spec(spec)
spec.loader.exec_module(st)

MANIFEST = {'skills': [
    {'name': 'audit', 'includes': ['shared/schemas', 'shared/evidence-rules.md'],
     'include_files': {'shared/schemas/findings.schema.json': 'x', 'shared/evidence-rules.md': 'x'}},
    {'name': 'design', 'includes': ['shared/design-principles.md'], 'include_files': {'shared/design-principles.md': 'x'}},
    {'name': 'writer', 'includes': [], 'include_files': {}},
]}
TASKS = [
    {'id': 'a1', 'skill': 'audit', '_file': 'evals/tasks/audit.json'},
    {'id': 'a2', 'skill': 'audit', '_file': 'evals/tasks/audit.json', 'smoke': True},
    {'id': 'a3', 'skill': 'audit', '_file': 'evals/tasks/audit.json', 'smoke': True},
    {'id': 'd1', 'skill': 'design', '_file': 'evals/tasks/design.json', '_fixture': 'evals/fixtures/design/bakery'},
    {'id': 'd2', 'skill': 'design', '_file': 'evals/tasks/design.json', '_scorer': 'evals/scorers/design.py'},
    {'id': 'd3', 'skill': 'design', '_file': 'evals/tasks/design.json'},
    {'id': 'n1', 'skill': None, 'near': ['writer'], '_file': 'evals/tasks/negative.json'},
]


class SelectTests(unittest.TestCase):
    def test_source_edit_picks_smoke_tasks_first(self):
        p = st.plan(['source/audit/SKILL.md'], MANIFEST, TASKS)
        self.assertEqual(list(p['skills']), ['audit'])
        self.assertEqual(p['tasks'], ['a2', 'a3'])
        self.assertEqual(p['topped_up'], {})

    def test_too_few_smoke_tasks_are_topped_up_in_file_order(self):
        p = st.plan(['source/design/references/x.md'], MANIFEST, TASKS)
        self.assertEqual(p['tasks'], ['d1', 'd2'])
        self.assertEqual(p['topped_up'], {'design': ['d1', 'd2']})

    def test_shared_file_reaches_only_skills_that_include_it(self):
        p = st.plan(['shared/schemas/new.schema.json'], MANIFEST, TASKS)
        self.assertEqual(list(p['skills']), ['audit'])  # a new file under an included folder counts

    def test_adapters_reach_every_skill(self):
        self.assertEqual(sorted(st.plan(['adapters/code.md'], MANIFEST, TASKS)['skills']), ['audit', 'design', 'writer'])

    def test_fixture_and_scorer_pick_their_tasks(self):
        p = st.plan(['evals/fixtures/design/bakery/index.html', 'evals/scorers/design.py'], MANIFEST, TASKS)
        self.assertEqual(list(p['skills']), ['design'])
        self.assertEqual(p['tasks'], ['d1', 'd2'])

    def test_edited_task_is_added_and_reaches_near_skills(self):
        p = st.plan(['evals/tasks/negative.json'], MANIFEST, TASKS, task_edits={'evals/tasks/negative.json': ['n1']})
        self.assertEqual(list(p['skills']), ['writer'])
        self.assertIn('n1', p['tasks'])

    def test_description_change_asks_for_routing(self):
        p = st.plan(['source/writer/SKILL.md'], MANIFEST, TASKS, desc_changed=['writer'])
        self.assertEqual(p['routing'], {'run': True, 'skills': ['writer']})
        self.assertFalse(st.plan(['source/writer/SKILL.md'], MANIFEST, TASKS)['routing']['run'])

    def test_non_skill_files_are_counted_by_kind(self):
        p = st.plan(['vendor/seo/SKILL.md', 'README.md', 'dist/pm-toolkit/x', 'VERSION', 'evals/run.py', 'tests/t.py',
                     'shared/tests/fixture.json', 'check.py', 'evals/scorers/new.py', 'mystery/file.txt'], MANIFEST, TASKS)
        self.assertEqual((p['skills'], p['tasks']), ({}, []))
        self.assertEqual(p['no_skill'], {'vendor': 1, 'docs': 1, 'generated': 1, 'bookkeeping': 1, 'eval harness': 1,
                                         'tests': 2, 'tooling': 1})
        self.assertEqual(p['unmapped'], ['mystery/file.txt'])  # a scorer no task uses is a fixture/scorer hit, not unmapped

    def test_description_parsing_reads_frontmatter_only(self):
        self.assertEqual(st.description('---\nname: x\ndescription: Audit sites.\n---\n# Body\ndescription: not this'), 'Audit sites.')
        self.assertIsNone(st.description(None))


if __name__ == '__main__':
    unittest.main()
