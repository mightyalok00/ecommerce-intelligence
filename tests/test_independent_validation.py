import unittest
from scripts.validate_independent import input_checks, require


class IndependentValidationTests(unittest.TestCase):
    def test_invalid_input_cases(self):
        result = input_checks()
        self.assertEqual(result["invalid_inputs_rejected"], result["cases"])

    def test_failed_invariant_raises(self):
        with self.assertRaises(ValueError):
            require(False, "failed invariant")
