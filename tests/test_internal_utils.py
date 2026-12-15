import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from compositor._internal.generation.package_lifecycle import cleanup_generation_package
from compositor._internal.utils.filesystem import safe_design_suffix


class InternalUtilityTests(unittest.TestCase):
    def test_design_suffix_replaces_windows_forbidden_characters(self):
        self.assertEqual(safe_design_suffix('Foto: prueba / 1?'), 'Foto_ prueba _ 1_')
        self.assertEqual(safe_design_suffix(' . '), '')
        self.assertEqual(safe_design_suffix(''), '')

    def test_generation_cleanup_only_removes_package_inside_design_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            designs = root / 'diseños'
            package = designs / 'temporal'
            package.mkdir(parents=True)
            (package / 'parte.txt').write_text('test', encoding='utf-8')
            app = SimpleNamespace(
                compositions_dir=designs,
                _last_generation_package=str(package),
                _last_generation_phases=[('fase', 'prompt', [])],
                _generation_phase_count=1,
            )
            cleanup_generation_package(app)
            self.assertFalse(package.exists())
            self.assertIsNone(app._last_generation_package)
            self.assertEqual(app._last_generation_phases, [])
            self.assertEqual(app._generation_phase_count, 0)

    def test_generation_cleanup_refuses_to_delete_outside_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            designs = root / 'diseños'
            designs.mkdir()
            external = root / 'no_borrar'
            external.mkdir()
            (external / 'keep.txt').write_text('keep', encoding='utf-8')
            app = SimpleNamespace(
                compositions_dir=designs,
                _last_generation_package=str(external),
                _last_generation_phases=[],
                _generation_phase_count=0,
            )
            cleanup_generation_package(app)
            self.assertTrue((external / 'keep.txt').is_file())


if __name__ == "__main__":
    unittest.main()
