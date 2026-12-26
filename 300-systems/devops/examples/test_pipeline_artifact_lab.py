from dataclasses import replace
import unittest
from pipeline_artifact_lab import Evidence, build, digest, gate


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.artifact = build('source-a', 'release')
        self.evidence = Evidence('source-a','builder-a','run-1',digest(self.artifact),frozenset({'unit','contract'}))
        self.expected = dict(source='source-a',builder='builder-a',run='run-1',required=frozenset({'unit','contract'}))

    def test_identical_inputs_make_identical_fixture(self):
        self.assertEqual(build('source-a','release'),self.artifact)

    def test_changed_input_changes_artifact_digest(self):
        self.assertNotEqual(digest(build('source-a','changed')),digest(self.artifact))

    def test_valid_binding_returns_exact_same_bytes(self):
        self.assertIs(gate(self.artifact,self.evidence,**self.expected),self.artifact)

    def test_corrupted_artifact_is_refused(self):
        with self.assertRaises(ValueError):gate(self.artifact+b'corrupt',self.evidence,**self.expected)

    def test_other_build_of_same_source_is_refused(self):
        with self.assertRaises(ValueError):gate(build('source-a','other'),self.evidence,**self.expected)

    def test_wrong_source_identity_is_refused(self):
        with self.assertRaises(ValueError):gate(self.artifact,replace(self.evidence,source='source-b'),**self.expected)

    def test_wrong_builder_is_refused(self):
        with self.assertRaises(ValueError):gate(self.artifact,replace(self.evidence,builder='other'),**self.expected)

    def test_wrong_run_is_refused(self):
        with self.assertRaises(ValueError):gate(self.artifact,replace(self.evidence,run='run-0'),**self.expected)

    def test_missing_check_is_refused(self):
        with self.assertRaises(ValueError):gate(self.artifact,replace(self.evidence,passed=frozenset({'unit'})),**self.expected)

    def test_skipped_label_is_not_a_successful_check(self):
        with self.assertRaises(ValueError):gate(self.artifact,replace(self.evidence,passed=frozenset({'unit','contract:skipped'})),**self.expected)

    def test_extra_checks_do_not_remove_required_successes(self):
        gate(self.artifact,replace(self.evidence,passed=self.evidence.passed|{'lint'}),**self.expected)

    def test_empty_policy_is_refused(self):
        with self.assertRaises(ValueError):gate(self.artifact,self.evidence,**(self.expected|{'required':frozenset()}))

    def test_empty_expected_identity_is_refused(self):
        for key in ['source','builder','run']:
            with self.subTest(key=key),self.assertRaises(ValueError):
                gate(self.artifact,self.evidence,**(self.expected|{key:''}))

    def test_forged_record_and_payload_pass_without_external_authentication(self):
        forged=build('source-a','attacker payload')
        evidence=replace(self.evidence,digest=digest(forged))
        self.assertEqual(gate(forged,evidence,**self.expected),forged)
        # Intended counterexample: the gate cannot authenticate its input record.


if __name__ == '__main__':unittest.main()
