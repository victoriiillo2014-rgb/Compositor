import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cambiador import configuracion


class DirectoryConfigurationTests(unittest.TestCase):
    def test_default_models_and_images_folders_are_created_under_documents(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app_root = root / "app"
            (root / "Documents").mkdir()
            with patch.object(configuracion, "app_folder", return_value=app_root), \
                 patch.object(configuracion.Path, "home", return_value=root):
                dirs = configuracion.default_directories()
            self.assertTrue((app_root / "Modelos").is_dir())
            self.assertEqual(Path(dirs["prompts"]), app_root / "Modelos")
            self.assertEqual(Path(dirs["imagenes"]), root / "Documents" / "Imagenes")
            self.assertTrue((root / "Documents" / "Imagenes").is_dir())

    def test_selected_directories_are_saved_and_used_for_packages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app_root = root / "app"
            selected_prompts = root / "Mis prompts"
            selected_images = root / "Mis imágenes"
            selected_images.mkdir()
            config_file = root / "settings.json"
            with patch.object(configuracion, "app_folder", return_value=app_root), \
                 patch.object(configuracion.Path, "home", return_value=root), \
                 patch.object(configuracion, "CONFIG_FILE", config_file):
                cfg = configuracion.load_config()
                cfg["directorios"] = {
                    "prompts": str(selected_prompts),
                    "imagenes": str(selected_images),
                }
                self.assertTrue(configuracion.save_config(cfg))
                loaded = configuracion.load_config()
                package = configuracion.create_model_package(loaded)

            self.assertEqual(Path(loaded["directorios"]["prompts"]), selected_prompts)
            self.assertEqual(Path(loaded["directorios"]["imagenes"]), selected_images)
            self.assertTrue(package.is_dir())
            self.assertEqual(package.parent, selected_prompts)

    def test_legacy_pictures_default_migrates_to_documents_images(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app_root = root / "app"
            legacy_images = root / "Pictures"
            legacy_images.mkdir()
            (root / "Documents").mkdir()
            config_file = root / "settings.json"
            config_file.write_text(json.dumps({
                "ajustes": {},
                "ajustes_iniciales": {},
                "directorios": {
                    "prompts": str(app_root / "Modelos"),
                    "imagenes": str(legacy_images),
                },
                "ajustes_cuerpo_neutros_v1": True,
            }), encoding="utf-8")

            with patch.object(configuracion, "app_folder", return_value=app_root), \
                 patch.object(configuracion.Path, "home", return_value=root), \
                 patch.object(configuracion, "CONFIG_FILE", config_file):
                loaded = configuracion.load_config()

            self.assertEqual(
                Path(loaded["directorios"]["imagenes"]),
                root / "Documents" / "Imagenes",
            )

    def test_custom_image_directory_is_not_overwritten_during_migration(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app_root = root / "app"
            custom_images = root / "Fotos propias"
            custom_images.mkdir()
            config_file = root / "settings.json"
            config_file.write_text(json.dumps({
                "ajustes": {},
                "ajustes_iniciales": {},
                "directorios": {
                    "prompts": str(app_root / "Modelos"),
                    "imagenes": str(custom_images),
                },
                "ajustes_cuerpo_neutros_v1": True,
            }), encoding="utf-8")

            with patch.object(configuracion, "app_folder", return_value=app_root), \
                 patch.object(configuracion.Path, "home", return_value=root), \
                 patch.object(configuracion, "CONFIG_FILE", config_file):
                loaded = configuracion.load_config()

            self.assertEqual(Path(loaded["directorios"]["imagenes"]), custom_images)

    def test_legacy_body_defaults_are_reset_once_and_later_choices_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            app_root = root / "app"
            config_file = root / "settings.json"
            config_file.write_text(json.dumps({
                "ajustes": {
                    "pecho": "Mediano",
                    "figura": "Reloj de arena",
                    "altura": "Más alto/a",
                    "complexion": "Más delgado/a",
                    "intensidad": "Moderada",
                },
                "ajustes_iniciales": {},
                "directorios": {},
            }), encoding="utf-8")

            with patch.object(configuracion, "app_folder", return_value=app_root), \
                 patch.object(configuracion.Path, "home", return_value=root), \
                 patch.object(configuracion, "CONFIG_FILE", config_file):
                loaded = configuracion.load_config()
                for key, expected in configuracion.BODY_ADJUSTMENT_DEFAULTS.items():
                    self.assertEqual(loaded["ajustes"][key], expected)

                loaded["ajustes"]["pecho"] = "Grande"
                loaded["ajustes"]["intensidad"] = "Marcada"
                self.assertTrue(configuracion.save_config(loaded))
                reloaded = configuracion.load_config()

            self.assertEqual(reloaded["ajustes"]["pecho"], "Grande")
            self.assertEqual(reloaded["ajustes"]["intensidad"], "Marcada")
            self.assertTrue(reloaded["ajustes_cuerpo_neutros_v1"])

    def test_save_config_reports_write_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            config_file = Path(temp) / "settings.json"
            with patch.object(configuracion, "CONFIG_FILE", config_file), \
                 patch.object(Path, "replace", side_effect=OSError("disk unavailable")):
                result = configuracion.save_config({
                    "ajustes": {},
                    "ajustes_iniciales": {},
                    "directorios": {},
                })
            self.assertFalse(result)
            self.assertFalse(config_file.exists())

    def test_multiple_packages_never_overwrite_each_other(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "out"
            cfg = {"directorios": {"prompts": str(target)}}
            with patch.object(configuracion, "datetime") as clock:
                clock.now.return_value.strftime.return_value = "20261206_120000"
                first = configuracion.create_model_package(cfg)
                second = configuracion.create_model_package(cfg)
            self.assertNotEqual(first, second)
            self.assertTrue(first.is_dir())
            self.assertTrue(second.is_dir())


if __name__ == "__main__":
    unittest.main()
