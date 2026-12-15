import ast
import unittest
from pathlib import Path


APP_PATH = Path(__file__).resolve().parents[1] / "compositor" / "app.py"


class TestGenerationPackageLifecycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = APP_PATH.read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def _function(self, name):
        return next(node for node in ast.walk(self.tree)
                    if isinstance(node, ast.FunctionDef) and node.name == name)

    @staticmethod
    def _calls(node, name):
        return [call for call in ast.walk(node)
                if isinstance(call, ast.Call)
                and isinstance(call.func, ast.Attribute)
                and call.func.attr == name]

    def test_copying_a_phase_never_cleans_the_generation_package(self):
        self.assertEqual(self._calls(self._function("_copy_phase_to_clipboard"),
                                     "_cleanup_generation_package"), [])

    def test_dismissing_wait_window_does_not_clean_the_package(self):
        node = self._function("_start_final_photo_wait")
        close_wait = next(item for item in ast.walk(node)
                          if isinstance(item, ast.FunctionDef) and item.name == "close_wait")
        self.assertEqual(self._calls(close_wait, "_cleanup_generation_package"), [])

    def test_explicit_no_and_successful_save_clean_the_package(self):
        node = self._function("_start_final_photo_wait")
        decline = next(item for item in ast.walk(node)
                       if isinstance(item, ast.FunctionDef) and item.name == "decline")
        self.assertEqual(len(self._calls(decline, "_cleanup_generation_package")), 1)
        personal = self._function("_personalize_generated_design")
        save = next(item for item in ast.walk(personal)
                    if isinstance(item, ast.FunctionDef) and item.name == "save")
        later = next(item for item in ast.walk(personal)
                     if isinstance(item, ast.FunctionDef) and item.name == "later")
        self.assertEqual(len(self._calls(save, "_cleanup_generation_package")), 1)
        self.assertEqual(len(self._calls(later, "_cleanup_generation_package")), 1)

    def test_release_version_is_111e_functional(self):
        self.assertIn('APP_VERSION = "1.11e-funcional"', self.source)


if __name__ == "__main__":
    unittest.main()
