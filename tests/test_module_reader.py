import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from compositor.reader import EXPECTED_MODULES, load_modules


class ReaderModuleDiagnosticsTests(unittest.TestCase):
    def test_expected_module_count_is_derived_from_the_registry(self):
        self.assertGreater(len(EXPECTED_MODULES), 0)
        self.assertEqual(len(EXPECTED_MODULES), len(set(EXPECTED_MODULES)))

    def test_dynamic_reader_modules_are_visible_to_pyinstaller(self):
        app_source = (Path(__file__).resolve().parents[1] / "compositor" / "app.py").read_text(encoding="utf-8")
        self.assertIn("from compositor import image_instructions as _image_instructions", app_source)

    def test_all_expected_modules_load_and_are_logged_individually(self):
        with tempfile.TemporaryDirectory() as temp:
            log_path = Path(temp) / "module_reader.log"
            report = load_modules(log_path)

            self.assertTrue(report["reader_ok"])
            self.assertTrue(report["modules_ok"])
            self.assertEqual(report["loaded_count"], report["expected_count"])
            self.assertEqual(len(report["records"]), report["expected_count"])
            log = log_path.read_text(encoding="utf-8")
            self.assertIn("RESULTADO: OK", log)
            for module_name in EXPECTED_MODULES:
                self.assertIn(f"OK | {module_name} |", log)

    def test_any_missing_module_marks_the_whole_diagnostic_as_failed(self):
        import importlib
        real_import = importlib.import_module

        def import_with_one_failure(name, *args, **kwargs):
            if name == EXPECTED_MODULES[0]:
                raise ImportError("simulated missing module")
            return real_import(name, *args, **kwargs)

        with tempfile.TemporaryDirectory() as temp:
            log_path = Path(temp) / "module_reader.log"
            with patch("compositor.reader.importlib.import_module", side_effect=import_with_one_failure):
                report = load_modules(log_path)

            self.assertFalse(report["modules_ok"])
            self.assertLess(report["loaded_count"], report["expected_count"])
            self.assertIn("ERROR | "+EXPECTED_MODULES[0], log_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
