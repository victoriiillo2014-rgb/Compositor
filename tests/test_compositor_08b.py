import unittest
from pathlib import Path


class Compositor08bTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (Path(__file__).resolve().parents[1] / "compositor" / "app.py").read_text(encoding="utf-8")

    def test_designs_folder_and_separate_default_directories(self):
        self.assertIn('def _get_designs_dir(cls):', self.source)
        self.assertIn('return cls._get_app_dir()/"Diseños"', self.source)
        self.assertIn('"preload":designs,"save":designs,"models":str(cls._get_app_dir())', self.source)
        self.assertIn('initialdir=self.folder_settings.get("preload"', self.source)
        self.assertIn('initialdir=self.folder_settings.get("save"', self.source)

    def test_models_folder_is_used_only_without_cambiador(self):
        self.assertIn('default_models=Path(self.folder_settings.get("models"', self.source)
        self.assertIn('elif not self._valid_cambiador_installation(self.cambiador_exe)', self.source)
        self.assertIn('models_dir=Path(self.cambiador_exe).resolve().parent/"Modelos"', self.source)

    def test_generation_assets_and_final_photo_use_webp(self):
        self.assertIn('format="WEBP",lossless=True,method=6', self.source)
        self.assertIn('format="WEBP",quality=95,method=6', self.source)
        self.assertIn('z.writestr("final_photo.webp"', self.source)
        self.assertIn('suffix.lower() in (".webp",".png")', self.source)

    def test_original_frame_modifier_is_persisted_and_in_prompt(self):
        self.assertIn('text="Respetar escena y encuadre original"', self.source)
        self.assertIn('"respect_original_frame":self._respect_original_frame', self.source)
        self.assertIn('MODIFICADOR ACTIVO — RESPETAR ESCENA Y ENCUADRE ORIGINAL', self.source)
        self.assertIn('Está PROHIBIDO ampliar el lienzo', self.source)

    def test_generation_window_closes_after_successful_save(self):
        self.assertIn('messagebox.showinfo("Diseño guardado correctamente"', self.source)
        self.assertIn('generation_window.destroy()', self.source)


if __name__ == "__main__":
    unittest.main()
