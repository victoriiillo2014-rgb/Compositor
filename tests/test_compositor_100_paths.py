import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from compositor import app as app_module
from compositor.app import App


class CompositorPortablePathsTests(unittest.TestCase):
    """Checks the portable directory layout in both source and frozen modes."""
    def test_frozen_app_root_is_the_executable_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Compositor"
            executable = root / "Compositor.exe"
            with patch.object(app_module.sys, "frozen", True, create=True), \
                 patch.object(app_module.sys, "executable", str(executable)):
                self.assertEqual(App._get_app_dir().resolve(), root.resolve())

    def test_user_data_directories_are_siblings_of_the_executable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Compositor"
            with patch.object(App, "_get_app_dir", return_value=root):
                config = App._get_state_file()
                designs = App._get_designs_dir()
                generation = App._get_models_prompts_dir()

            self.assertEqual(config, root / "Configuracion" / "proyecto.json")
            self.assertEqual(designs, root / "Diseños")
            self.assertEqual(generation, root / "Modelos_Prompts")

    def test_generation_packages_use_the_bridge_folder_not_designs(self):
        import inspect

        source = inspect.getsource(App.generate)
        self.assertIn("output=self.generation_dir", source)
        self.assertNotIn("output=self.compositions_dir", source)

    def test_file_picker_uses_only_supported_images_and_includes_jfif(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "compositor" / "app.py").read_text(encoding="utf-8")
        image_filter = source[source.index("IMAGE_TYPES ="):source.index("PERSON_TRAIT_LABELS")]
        self.assertIn("Imágenes compatibles", image_filter)
        self.assertIn("*.jfif", image_filter)
        self.assertNotIn("Todos los archivos", image_filter)

    def test_default_design_save_and_preload_locations_remain_designs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Compositor"
            with patch.object(App, "_get_app_dir", return_value=root):
                settings = App._default_folder_settings()

            self.assertEqual(Path(settings["save"]), root / "Diseños")
            self.assertEqual(Path(settings["preload"]), root / "Diseños")


if __name__ == "__main__":
    unittest.main()
