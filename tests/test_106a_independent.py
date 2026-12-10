from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest import mock

from cambiador.constantes import CONFIG_FILE
from cambiador.prompts import PromptMixin
import cambiador.configuracion as configuracion
import app


ROOT = Path(__file__).resolve().parents[1]


class Independent106aTests(unittest.TestCase):
    def test_vic_build_uses_complete_106a_app(self):
        self.assertEqual(app.APP_VERSION, "1.06a-Vic")

    def test_configuration_file_is_separate_from_105(self):
        self.assertEqual(CONFIG_FILE.name, ".cambiador_chroma_106a.json")
        self.assertNotEqual(CONFIG_FILE.name, ".transformador_chroma.json")

    def test_independent_entrypoint_uses_clean_first_run_mode(self):
        entry = (ROOT / "app_independiente.py").read_text(encoding="utf-8")
        workflow = (ROOT / ".github" / "workflows" / "build-106a-independiente.yml").read_text(encoding="utf-8")
        self.assertIn(".cambiador_chroma_106a.json", entry)
        self.assertIn('CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"', entry)
        self.assertIn("app_independiente.py", workflow)
        self.assertIn("--collect-all google.genai app_independiente.py", workflow)

    def test_independent_first_configuration_is_blank_then_persists_user_choices(self):
        with tempfile.TemporaryDirectory() as folder:
            config_path = Path(folder) / ".cambiador_chroma_106a.json"
            directories = {"prompts": str(Path(folder) / "Modelos"),
                           "imagenes": str(Path(folder) / "Imagenes")}
            with mock.patch.dict(os.environ, {"CAMBIADOR_INDEPENDIENTE_LIMPIO": "1"}):
                with mock.patch.object(configuracion, "CONFIG_FILE", config_path):
                    with mock.patch.object(configuracion, "default_directories", return_value=directories):
                        config_path.write_text(json.dumps({
                            "ajustes": {"pecho": "Grande", "color_pelo": "Rubio"},
                            "ajustes_iniciales": {key: True for key in configuracion.CHECK_DEFAULTS},
                            "directorios": directories,
                            "ajustes_cuerpo_neutros_v1": True,
                        }), encoding="utf-8")
                        first = configuracion.load_config()
                        self.assertEqual(first["ajustes"], {})
                        self.assertTrue(all(value is False for value in first["ajustes_iniciales"].values()))
                        self.assertEqual(first["directorios"], directories)
                        self.assertTrue(first["independiente_memoria_limpia_v1"])
                        self.assertTrue(config_path.is_file())
                        first["ajustes"] = {"pecho": "Mediano", "color_pelo": "Castaño oscuro"}
                        first["ajustes_iniciales"]["hombros"] = True
                        self.assertTrue(configuracion.save_config(first))

                        second = configuracion.load_config()
                        self.assertEqual(second["ajustes"], first["ajustes"])
                        self.assertTrue(second["ajustes_iniciales"]["hombros"])
                        self.assertFalse(second["ajustes_iniciales"]["sin_bulto"])
                        stored = json.loads(config_path.read_text(encoding="utf-8"))
                        self.assertEqual(stored["ajustes"], first["ajustes"])

    def test_independent_specific_selectors_start_blank_without_changing_other_modes(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('independent_blank_settings = (', source)
        self.assertIn('and self.cfg.get("independiente_memoria_limpia_v1", False)', source)
        self.assertIn('saved.get(key, "" if independent_blank_settings else default)', source)
        self.assertIn('CAMBIADOR_INDEPENDIENTE_LIMPIO', source)

    def test_prompt_output_directory_can_be_changed_from_main_window(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn('text="📂 Carpeta de imágenes", command=self.change_image_directory', source)
        self.assertIn('text="📁 Carpeta de prompts", command=self.change_prompt_directory', source)
        self.assertIn('def change_prompt_directory(self):', source)
        self.assertIn('["prompts"] = str(Path(selected).resolve())', source)
        self.assertIn('Carpeta de prompts actualizada:', source)

    def test_app_starts_without_first_run_or_terms_flow(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("require_acceptance", source)
        self.assertNotIn("show_first_run", source)
        self.assertNotIn("show_relearn_instructions", source)
        self.assertNotIn(".cambiador_primer_arranque_completado", source)


    def test_share_entrypoint_runs_full_first_start_wizard(self):
        source = (ROOT / "app_compartir.py").read_text(encoding="utf-8")
        self.assertIn("from cambiador.bienvenida import show_first_run", source)
        self.assertIn("show_first_run(application)", source)
        self.assertIn(".cambiador_chroma_106a_compartir.json", source)
        self.assertIn("application.mainloop()", source)

    def test_share_package_builds_from_dedicated_entrypoint(self):
        source = (ROOT / ".github" / "workflows" / "build-106a-independiente.yml").read_text(encoding="utf-8")
        self.assertIn("app_compartir.py", source)
        self.assertIn("dist-compartir/Cambiador", source)
        self.assertIn("CambiadorChroma-1.06a-Compartir.zip", source)

    def test_example_photos_are_only_in_share_package(self):
        source = (ROOT / ".github" / "workflows" / "build-106a-independiente.yml").read_text(encoding="utf-8")
        independent_section = source.split("# Paquete limpio para compartir", 1)[0]
        share_section = source.split("# Paquete limpio para compartir", 1)[1]
        self.assertNotIn('Destination "paquete-106a/fotos de ejemplo"', independent_section)
        self.assertIn('Destination "paquete-compartir/fotos de ejemplo"', share_section)
        self.assertIn("No incluye fotografías de ejemplo", independent_section)

    def test_old_choker_category_is_removed_and_new_categories_exist(self):
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn('"Gargantillas"', source)
        for category in (
            "Complementos de cabeza", "Complementos de pelo",
            "Bolsos y riñoneras", "Guantes", "Calcetines", "Medias",
        ):
            self.assertIn(f'"{category}"', source)

    def test_gloves_lock_hand_nail_reference_slot(self):
        class Slot:
            def __init__(self):
                self.enabled = None
            def set_enabled(self, value):
                self.enabled = bool(value)

        class Panel:
            def grid_remove(self):
                pass
            def grid(self):
                pass

        fake = type("Fake", (), {})()
        fake.base_is_normal = False
        fake.base_description = ""
        fake.active_slot = None
        fake.slots = {key: Slot() for key in (
            "base", "peinado", "unas_manos", "unas_pies", "ropa",
            "parte_arriba", "parte_abajo", "fondo", "pose", "calzado",
            "maquillaje", "tatuajes",
        )}
        fake.accessories = [{"kind": "Guantes"}]
        for name in ("body_frame", "hair_frame", "skin_frame", "details_frame",
                     "accessories_frame", "extra_frame", "nails_frame"):
            setattr(fake, name, Panel())
        fake.update_bare_legs_option = lambda: None
        PromptMixin.update_photo_mode_ui(fake)
        self.assertFalse(fake.slots["unas_manos"].enabled)
        self.assertTrue(fake.slots["unas_pies"].enabled)


    def test_solo_nails_accepts_any_base_and_both_independent_references(self):
        source = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn('allowed_slots = {"base", "unas_manos", "unas_pies"}', source)
        self.assertIn('REFERENCIA EXCLUSIVA DE UÑAS DE MANOS', source)
        self.assertIn('REFERENCIA EXCLUSIVA DE UÑAS DE PIES', source)
        self.assertIn('SIN REFERENCIA DE UÑAS DE MANOS', source)
        self.assertIn('SIN REFERENCIA DE UÑAS DE PIES', source)
        self.assertIn('cualquier tipo de fotografía', source)
        self.assertNotIn('"mano.jpg"', source)

    def test_photographic_realism_is_global_in_both_prompt_styles(self):
        source = (ROOT / "cambiador" / "prompts.py").read_text(encoding="utf-8")
        self.assertIn("PHOTOGRAPHIC REALISM — APPLY TO THE ENTIRE COMPOSITION", source)
        self.assertIn("REALISMO FOTOGRÁFICO GENERAL — OBLIGATORIO EN TODA LA COMPOSICIÓN", source)
        self.assertIn("No añadas desenfoque de movimiento", source)

    def test_bag_prompt_preserves_original_pose(self):
        text = PromptMixin._accessory_prompt_es(
            {"kind": "Bolsos y riñoneras", "filename": "bolso.jpg", "location": ""},
            2,
        )
        self.assertIn("pose original", text)
        self.assertIn("nunca cambies la pose", text)

    def test_socks_and_tights_may_be_omitted_when_hidden(self):
        for kind in ("Calcetines", "Medias"):
            text = PromptMixin._accessory_prompt_es(
                {"kind": kind, "filename": "referencia.jpg", "location": ""},
                2,
            )
            self.assertIn("botas altas", text)
            self.assertIn("Omite", text)



    def test_generated_design_supports_file_attachment_and_clipboard_paste(self):
        source = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
        self.assertIn('text="Adjuntar fotografía final…"', source)
        self.assertIn('text="Pegar fotografía final"', source)
        self.assertIn("ImageGrab.grabclipboard()", source)
        self.assertIn('isinstance(data,Image.Image)', source)
        self.assertIn('isinstance(data,list) and data', source)
        self.assertIn('def _write_generated_design(self,extra_name="",final_photo=None,final_image=None):', source)
        self.assertIn('z.writestr("final_photo.png",buf.getvalue())', source)

if __name__ == "__main__":
    unittest.main()

