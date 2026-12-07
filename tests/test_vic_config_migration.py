import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cambiador.configuracion as configuracion


class VicConfigurationMigrationTests(unittest.TestCase):
    def test_vic_entrypoint_uses_separate_config_and_does_not_clean_preferences(self):
        source = (Path(__file__).resolve().parents[1] / "app_vic.py").read_text(encoding="utf-8")
        self.assertIn(".cambiador_chroma_vic.json", source)
        self.assertIn('CAMBIADOR_VIC_MIGRATION"] = "1"', source)
        self.assertNotIn('CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"', source)

    def test_migrates_known_adjustments_without_modifying_legacy_file(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            legacy = root / ".transformador_chroma.json"
            new_config = root / ".cambiador_chroma_vic.json"
            old_data = {
                "ajustes": {"color_pelo": "Castaño oscuro", "pecho": "Mediano"},
                "ajustes_iniciales": {"hombros": True, "sin_bulto": False},
                "ajustes_cuerpo_neutros_v1": True,
                "directorios": {"prompts": str(root / "PromptsElegidos"), "imagenes": str(root / "FotosElegidas")},
            }
            original_bytes = json.dumps(old_data, ensure_ascii=False).encode("utf-8")
            legacy.write_bytes(original_bytes)
            directories = {"prompts": str(root / "Modelos"), "imagenes": str(root / "Imagenes")}
            with mock.patch.dict(os.environ, {"CAMBIADOR_VIC_MIGRATION": "1"}):
                with mock.patch.object(configuracion, "CONFIG_FILE", new_config):
                    with mock.patch.object(configuracion, "default_directories", return_value=directories):
                        with mock.patch("pathlib.Path.home", return_value=root):
                            result = configuracion.load_config()
            self.assertEqual(result["ajustes"], old_data["ajustes"])
            self.assertEqual(result["directorios"], old_data["directorios"])
            self.assertTrue(result["ajustes_iniciales"]["hombros"])
            self.assertFalse(result["ajustes_iniciales"]["sin_bulto"])
            self.assertEqual(legacy.read_bytes(), original_bytes)
            self.assertTrue(new_config.is_file())
            stored = json.loads(new_config.read_text(encoding="utf-8"))
            self.assertEqual(stored["ajustes"], old_data["ajustes"])
            self.assertTrue(stored["vic_config_migrated_v1"])


if __name__ == "__main__":
    unittest.main()
