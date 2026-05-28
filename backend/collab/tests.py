from django.test import TestCase

from .conflicts import EditPatch, apply_patch, detect_conflict, explain_conflict


class ConflictEngineTests(TestCase):
    def test_patch_replaces_selected_range(self):
        patch = EditPatch(author="Asha", base_version=1, start=6, end=11, text="team")

        self.assertEqual(apply_patch("hello world", patch), "hello team")

    def test_matching_version_is_not_a_conflict(self):
        patch = EditPatch(author="Asha", base_version=2, start=0, end=5, text="Hi")

        result = detect_conflict(2, "hello world", patch)

        self.assertFalse(result["has_conflict"])

    def test_stale_version_explains_conflict(self):
        patch = EditPatch(author="Asha", base_version=1, start=0, end=5, text="Hi")

        result = detect_conflict(2, "hello world", patch)
        explanation = explain_conflict("Asha", 1, 2, result["location"])

        self.assertTrue(result["has_conflict"])
        self.assertIn("Asha edited characters 0-5", explanation)
