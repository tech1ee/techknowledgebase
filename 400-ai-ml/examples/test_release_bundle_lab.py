import copy
import tempfile
from pathlib import Path
import unittest
from release_bundle_lab import fixture, fingerprint, release_gate, verify_bundle


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manifest, self.evaluation = fixture(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def test_original_is_only_eligible_for_review(self):
        self.assertEqual(release_gate(self.root, self.manifest, self.evaluation), 'eligible_for_review')

    def test_changed_artifact_rejected(self):
        (self.root/'prompt.txt').write_text('different')
        with self.assertRaises(ValueError):
            release_gate(self.root, self.manifest, self.evaluation)

    def test_changed_model_invalidates_evaluation(self):
        self.manifest['model'] = 'different-model'
        with self.assertRaises(ValueError):
            release_gate(self.root, self.manifest, self.evaluation)

    def test_missing_and_duplicated_artifacts(self):
        duplicate = copy.deepcopy(self.manifest)
        duplicate['artifacts'].append(duplicate['artifacts'][0])
        with self.assertRaises(ValueError):
            verify_bundle(self.root, duplicate)
        (self.root/'prompt.txt').unlink()
        with self.assertRaises(ValueError):
            verify_bundle(self.root, self.manifest)

    def test_outside_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as outside:
            target = Path(outside)/'outside.txt'; target.write_text('outside')
            (self.root/'link').symlink_to(target)
            self.manifest['artifacts'][0]['path'] = 'link'
            with self.assertRaises(ValueError):
                verify_bundle(self.root, self.manifest)

    def test_missing_or_failed_evidence_is_rejected(self):
        for changes in [{'checks_passed': False}, {'mandatory_violations': 1}, {'mandatory_violations': None}]:
            with self.assertRaises(ValueError):
                release_gate(self.root, self.manifest, {**self.evaluation, **changes})

    def test_serialization_key_order_does_not_change_fingerprint(self):
        self.assertEqual(fingerprint({'a': 1, 'b': 2}), fingerprint({'b': 2, 'a': 1}))


if __name__ == '__main__':
    unittest.main()
