"""Contratos de interfaz introducidos en Compositor 1.12."""
from pathlib import Path
import unittest


class Compositor112UiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("compositor/app.py").read_text(encoding="utf-8")

    def test_only_compatible_images_are_offered_and_jfif_is_supported(self):
        self.assertIn('IMAGE_TYPES = (("Imágenes compatibles",', self.source)
        self.assertIn("*.jfif", self.source)
        self.assertNotIn('("Todos los archivos", "*.*")', self.source)

    def test_creative_freedom_control_keeps_existing_setting(self):
        self.assertIn('text="Impedir libertades creativas de la IA"', self.source)
        self.assertIn("variable=self.respect_original_frame_var", self.source)
        self.assertIn('self._respect_original_frame=bool(frame_var.get())', self.source)

    def test_grid_updates_without_apply_button(self):
        self.assertIn("self.grid_resolution_var.trace_add", self.source)
        self.assertIn("self.grid_divisor_var.trace_add", self.source)
        self.assertIn("def _on_grid_setting_changed(self):", self.source)
        self.assertNotIn('text="Aplicar cuadrícula"', self.source)


if __name__ == "__main__":
    unittest.main()
