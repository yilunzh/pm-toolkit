import copy
import unittest
from sample_size import sample_size


class SampleSizeTests(unittest.TestCase):
    def test_reference_plan(self):
        r = sample_size(.02, .03, 1000)
        self.assertEqual(r["total_visitors"], 7652)
        self.assertEqual(r["estimated_months"], 7.65)
        self.assertEqual(r["relative_lift_percent"], 50)

    def test_smaller_effect_needs_more_traffic(self):
        self.assertGreater(sample_size(.02, .024)["total_visitors"], sample_size(.02, .03)["total_visitors"])

    def test_reject_invalid_plans(self):
        for b,t,v in [(0,.03,100),(.03,.02,100),(.02,1,100),(.02,.03,0),(float('nan'),.03,100),(.02,.03,float('inf'))]:
            with self.assertRaises(ValueError):
                sample_size(b,t,v)



if __name__ == '__main__':
    unittest.main()
