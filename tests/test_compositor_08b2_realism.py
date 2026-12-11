import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
RULES = (ROOT / "compositor" / "image_instructions.py").read_text(encoding="utf-8")
VERSION = (ROOT / "version.json").read_text(encoding="utf-8")
VERSION_INFO = (ROOT / "version_info.txt").read_text(encoding="utf-8")


class Compositor08b2RealismTests(unittest.TestCase):
    def test_phone_reference_preserves_exact_visible_model_and_camera_layout(self):
        self.assertIn("aparezca en cualquiera de las fotografías de referencia", RULES)
        self.assertIn("especialmente la disposición del módulo de cámaras", RULES)
        self.assertIn("No inventes componentes que no puedan distinguirse", RULES)

    def test_composition_coherence_respects_original_people_and_scene(self):
        self.assertIn("## 19. Coherencia de la composición tras editar a las personas", RULES)
        self.assertIn("sin reinventar el Fondo ni cambiar la distribución", RULES)
        self.assertIn("sombras, la iluminación, los contactos y las oclusiones", RULES)

    def test_photographic_realism_is_integrated_across_all_visible_elements(self):
        self.assertIn("## 20. Integración final del realismo fotográfico", RULES)
        self.assertIn("no como una mejora aislada de la cara o de las manos", RULES)
        self.assertIn("no los añadas por iniciativa propia", RULES)
        self.assertIn("no inventes detalles", RULES)
        self.assertIn("pequeñas irregularidades legítimas", RULES)

    def test_version_is_08d_independiente_everywhere(self):
        self.assertIn('APP_VERSION = "0.8d - Independiente"', APP)
        self.assertIn('"version": "0.8d - Independiente"', VERSION)
        self.assertIn("0.8d - Independiente", VERSION_INFO)


if __name__ == "__main__":
    unittest.main()
