import copy
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('evidence_check', Path(__file__).resolve().parent.parent / 'scripts/evidence_check.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
check, STAGES, SURFACES = m.check, m.STAGES, m.SURFACES


class EvidenceTests(unittest.TestCase):
    def record(self):
        ids = STAGES['release'] + SURFACES['booking']
        return {"schema_version":2,"release_id":"r2","surfaces":["booking"],"evidence":{
            k:{"status":"verified","artifact":"fixture://"+k,"observed_at":"2026-09-13","reviewer":"fixture","release_id":"r2"} for k in ids}}

    def test_booking_happy_and_missing_webhook(self):
        r=self.record()
        self.assertTrue(check(r,'release')['evidence_complete'])
        del r['evidence']['webhook_dedup']
        self.assertIn('webhook_dedup',check(r,'release')['missing'])

    def test_stale_evidence_does_not_cover_new_version(self):
        r=self.record(); r['release_id']='r3'
        self.assertFalse(check(r,'release')['evidence_complete'])

    def test_self_attested_pass_without_artifact_fails(self):
        r=self.record(); r['evidence']['payment_states'].pop('artifact')
        self.assertFalse(check(r,'release')['evidence_complete'])

    def test_empty_and_unknown_surfaces(self):
        r=self.record(); r['surfaces']=[]
        self.assertFalse(check(r,'release')['evidence_complete'])
        r['surfaces']=['checkout']
        with self.assertRaises(ValueError): check(r,'release')

    def test_read_only_and_no_payment_decision(self):
        r=self.record(); before=copy.deepcopy(r)
        result=check(r,'release')
        self.assertEqual(r,before)
        self.assertNotIn('authorized',result)

    def test_version_one_dossier_still_accepted(self):
        r=self.record(); r['schema_version']=1
        self.assertTrue(check(r,'release')['evidence_complete'])
        r['schema_version']=3
        with self.assertRaises(ValueError): check(r,'release')


if __name__ == '__main__':
    unittest.main()
