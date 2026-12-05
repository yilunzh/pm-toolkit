import copy
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('validate_artifacts', HERE.parent / 'scripts/validate_artifacts.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
FIXTURE = HERE / 'fixtures/engagement'


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / 'engagement'
        shutil.copytree(FIXTURE, self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, rel, fn):
        p = self.root / rel
        data = json.loads(p.read_text())
        fn(data)
        p.write_text(json.dumps(data))

    def errors(self):
        return v.validate_folder(self.root)[1]

    def test_fixture_is_valid_and_complete(self):
        checked, errors = v.validate_folder(self.root)
        self.assertEqual(errors, [])
        self.assertEqual(set(checked), {'record', 'kpi-tree', 'findings', 'benchmark', 'opportunities', 'results'})

    def test_every_schema_parses_and_has_matching_artifact_name(self):
        for name in v.ARTIFACTS.values():
            self.assertEqual(v.load_schema(name)['$id'], name)

    def test_finding_without_evidence_rejected(self):
        self.edit('01-audit/findings.json', lambda d: d['findings'][0].__setitem__('evidence', []))
        self.assertTrue(any('at least 1' in e for e in self.errors()))

    def test_bad_enum_pattern_type_and_missing_field(self):
        def bad(d):
            d['findings'][0]['severity'] = 'urgent'
            d['findings'][1]['id'] = 'F1'
            d['findings'][1]['confidence'] = 3
            del d['findings'][0]['observation']
        self.edit('01-audit/findings.json', bad)
        text = '\n'.join(self.errors())
        for fragment in ['urgent', "'F1'", '3 not in', "missing required 'observation'"]:
            self.assertIn(fragment, text)

    def test_stamp_required_and_well_formed(self):
        self.edit('03-roadmap/opportunities.json', lambda d: d['stamp'].__setitem__('plugin_version', '0.3.1'))
        self.assertTrue(any('plugin_version' in e for e in self.errors()))

    def test_dangling_references_caught(self):
        self.edit('03-roadmap/opportunities.json', lambda d: d['opportunities'][0]['links'].__setitem__('findings', ['F-999']))
        self.edit('06-measure/results.json', lambda d: d['results'][0].__setitem__('opportunity_id', 'O-777'))
        self.edit('02-benchmark/benchmark.json', lambda d: d['patterns'][0].__setitem__('competitor_ids', ['C-404']))
        text = '\n'.join(self.errors())
        for ref in ['F-999', 'O-777', 'C-404']:
            self.assertIn(ref, text)

    def test_opportunity_without_any_evidence_link_rejected(self):
        self.edit('03-roadmap/opportunities.json', lambda d: d['opportunities'][1].__setitem__('links', {}))
        self.assertTrue(any('no linked finding' in e for e in self.errors()))

    def test_unknown_metric_and_duplicate_ids(self):
        def dup(d):
            d['findings'][1]['id'] = 'F-001'
            d['findings'][1]['affected_metric'] = 'K-050'
        self.edit('01-audit/findings.json', dup)
        text = '\n'.join(self.errors())
        self.assertIn('duplicate ids', text)
        self.assertIn('K-050', text)

    def test_null_baseline_allowed_but_partial_baseline_rejected(self):
        self.edit('workspace/kpi-tree.json', lambda d: d['metrics'][0]['baseline'].pop('period_end'))
        self.assertTrue(any('period_end' in e for e in self.errors()))

    def test_references_skipped_when_artifact_absent(self):
        (self.root / '01-audit/findings.json').unlink()
        self.assertEqual(self.errors(), [])

    def test_duplicate_artifact_and_empty_folder(self):
        (self.root / 'extra').mkdir()
        shutil.copy(self.root / '01-audit/findings.json', self.root / 'extra/findings.json')
        self.assertTrue(any('second findings.json' in e for e in self.errors()))
        empty = self.tmp / 'empty'
        empty.mkdir()
        self.assertTrue(v.validate_folder(empty)[1])

    def test_booleans_are_not_numbers_and_read_only(self):
        before = {p: p.read_bytes() for p in self.root.rglob('*.json')}
        self.edit('workspace/kpi-tree.json', lambda d: d['metrics'][0]['baseline'].__setitem__('value', True))
        self.assertTrue(any('expected' in e for e in self.errors()))
        after = {p: p.read_bytes() for p in self.root.rglob('*.json')}
        changed = [p for p in before if before[p] != after[p]]
        self.assertEqual([p.name for p in changed], ['kpi-tree.json'])

    def test_cli_exit_codes(self):
        self.assertEqual(v.main(['--folder', str(self.root)]), 0)
        self.edit('workspace/record.json', lambda d: d.__setitem__('learning_consent', 'maybe'))
        self.assertEqual(v.main(['--folder', str(self.root)]), 1)


if __name__ == '__main__':
    unittest.main()
