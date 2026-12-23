import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
RULES = (ROOT / "compositor" / "image_instructions.py").read_text(encoding="utf-8")
VERSION = (ROOT / "version.json").read_text(encoding="utf-8")
VERSION_INFO = (ROOT / "version_info.txt").read_text(encoding="utf-8")


class Compositor08cTests(unittest.TestCase):
    def test_four_person_traits_and_separate_clothing_source_control_exist(self):
        for label in ("Maquillaje", "Calzado", "Uñas", "Accesorios"):
            self.assertIn(label, APP)
        self.assertNotIn('("clothing", "Ropa")', APP)
        self.assertIn("¿Cogemos la ropa de las fotos de identidad?", APP)
        self.assertIn("Extraer ropa de:", APP)
        self.assertIn("PERSON_TRAIT_LABELS", APP)
        self.assertIn('self.people[i]["traits"]={key:bool(var.get()) for key,var in trait_vars.items()}', APP)

    def test_checked_and_unchecked_traits_have_opposite_sources(self):
        self.assertIn("Casilla marcada = ese rasgo lo aporta la persona nueva", APP)
        self.assertIn("Casilla desmarcada = analiza y memoriza ese rasgo", APP)
        self.assertIn("Casilla marcada = ese rasgo lo aporta la persona nueva", APP)

    def test_original_scene_is_memorized_before_insertion(self):
        self.assertIn("Secuencia global obligatoria de análisis y generación", RULES)
        self.assertIn("SECUENCIA GLOBAL OBLIGATORIA", APP)
        self.assertIn("00_INSTRUCCIONES_GENERALES.txt", APP)
        self.assertIn("1. **Analizar los espejos marcados:**", RULES)
        self.assertIn("2. **Analizar las interacciones marcadas:**", RULES)
        self.assertIn("11. **Comprobación final conjunta:**", RULES)
        self.assertIn("Nunca mezcles rasgos entre personas", APP)

    def test_global_priority_controls_and_logic_are_removed(self):
        self.assertNotIn("self.clothing_priority", APP)
        self.assertNotIn("self.nails_priority", APP)
        self.assertNotIn("_saved_clothing_priority", APP)
        self.assertNotIn("_saved_nails_priority", APP)

    def test_final_photo_paste_is_embedded(self):
        self.assertIn("ImageGrab.grabclipboard()", APP)
        self.assertIn("Pegar desde portapapeles", APP)
        self.assertIn('photo_label=ttk.Label(frame,text="No has seleccionado la fotografía final.")', APP)
        self.assertIn('z.writestr("final_photo.webp",buf.getvalue())', APP)
        self.assertIn("isinstance(final_photo,Image.Image)", APP)

    def test_webp_remains_supported_in_image_dialogs(self):
        self.assertIn('*.jpg *.jpeg *.png *.webp *.bmp', APP)

    def test_compositor_specific_scene_coherence(self):
        self.assertIn("## 19. Coherencia de la composición tras editar a las personas", RULES)
        self.assertNotIn("## 19. Coherencia de la pose final con toda la escena", RULES)
        self.assertIn("sin reinventar el Fondo ni cambiar la distribución", RULES)

    def test_general_realism_rules_include_all_observed_failure_categories(self):
        for heading in (
            "## 21. Interacciones entre varias personas y propiedad anatómica",
            "## 22. Límites, oclusiones y separación entre elementos",
            "## 23. Continuidad y recorrido de piezas pequeñas",
            "## 24. Geometría, patrones y líneas del entorno",
            "## 25. Animales, vegetación y elementos secundarios",
            "## 26. Revisión física y visual de toda la fotografía",
            "## 27. Fidelidad del cabello y coherencia natural de las uñas",
            "## 29. Naturalidad de la pose, fidelidad de las piernas, prendas y variedad anatómica de las manos",
        ):
            self.assertIn(heading, RULES)

    def test_visual_integrity_rules_check_real_failure_modes(self):
        required_phrases = (
            "qué brazo, mano, pierna o dedo pertenece a cada persona",
            "Mantén límites visuales claros",
            "origen, recorrido, unión y terminación",
            "perspectiva y continuidad espacial",
            "anatomía reconocible y completa",
            "realiza una revisión global por zonas",
            "línea de nacimiento",
            "longitud, forma, acabado y estilo deben ser consistentes",
            "sin uñas deformes, artificiales o excesivamente perfectas",
            "No repitas mecánicamente una misma pose de mano",
            "Conserva la postura de las piernas que corresponde a la fotografía",
            "La ropa debe adaptarse de forma creíble a la pose",
            "evita que compartan poses clonadas",
        )
        for phrase in required_phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, RULES)

    def test_global_review_preserves_legitimate_photographic_characteristics(self):
        review = RULES.split("## 26. Revisión física y visual de toda la fotografía", 1)[1]
        review = review.split("## 27.", 1)[0]
        self.assertIn("Corrige solo anomalías claras", review)
        self.assertIn("características fotográficas legítimas", review)
        self.assertIn("reflejos", review)
        self.assertIn("geometría", review)

    def test_version_is_09b(self):
        self.assertIn('APP_VERSION = "0.9b3"', APP)
        self.assertIn('"version": "0.9b3"', VERSION)
        self.assertIn("0.9b", VERSION_INFO)

    def test_08e2_requires_deliberate_item_by_item_fault_hunting_in_every_check(self):
        self.assertIn("## Método obligatorio de autocomprobación", RULES)
        self.assertIn("En todos y cada uno de los puntos de comprobación", RULES)
        self.assertIn("## 28. Búsqueda activa y minuciosa de fallos en cada comprobación", RULES)
        self.assertIn("de forma individual, minuciosa y uno por uno", RULES)
        reflection = RULES.split("## 11. Espejos, reflejos y superficies reflectantes", 1)[1].split("## 12.", 1)[0]
        self.assertIn("guantes", reflection)
        self.assertIn("accesorio", reflection)
        self.assertIn("ni reserves esta comprobación para el final", reflection)
        review = RULES.split("## 26. Revisión física y visual de toda la fotografía", 1)[1].split("## 27.", 1)[0]
        self.assertIn("busca deliberadamente fallos", review)
        self.assertIn("elemento por elemento", review)

    def test_accessories_prompt_is_individual_and_includes_tattoos(self):
        for item in ("joyas", "pendientes", "collares", "pulseras", "relojes", "anillos", "piercings", "tatuajes"):
            self.assertIn(item, APP)
        self.assertIn("no los transfieras, mezcles, dupliques ni intercambies entre personas", APP)
        self.assertIn("cada accesorio y tatuaje pertenece únicamente a la persona que lo lleva", RULES)



    def test_background_can_be_cropped_and_background_trait_ui_is_removed(self):
        self.assertIn('allow_full_image=True', APP)
        self.assertIn('self.resources_dir/f"fondo_', APP)
        self.assertIn('format="WEBP",lossless=True,method=6', APP)
        self.assertNotIn('text="Rasgos a respetar"', APP)
        self.assertNotIn("def edit_background_traits(self):", APP)
        self.assertNotIn("RASGOS DEL FONDO QUE DEBES RESPETAR", APP)

    def test_save_as_does_not_inherit_unchanged_project_instructions(self):
        self.assertIn('baseline_instructions=self._loaded_project_instructions.strip()', APP)
        self.assertIn('payload["instructions"]=current_instructions if current_instructions!=baseline_instructions else ""', APP)
        self.assertIn('self._loaded_project_instructions=self._saved_instructions', APP)
        self.assertIn('Path(destination).resolve()==Path(self._loaded_project_path).resolve()', APP)
        self.assertIn('El archivo original no se puede sobrescribir', APP)

    def test_saved_project_keeps_person_trait_choices(self):
        self.assertIn('"traits":{key:bool(p.get("traits",{}).get(key,True)) for key,_label in PERSON_TRAIT_LABELS}', APP)

    def test_design_summary_does_not_display_prompt_instructions(self):
        self.assertNotIn('"INSTRUCCIONES ADICIONALES\\n" + instructions', APP)
        self.assertNotIn('"style":self._saved_style,"instructions":self._saved_instructions,', APP)
        self.assertIn('"instructions":self._saved_instructions,"additional_comments":self._saved_additional_comments', APP)
        self.assertIn('payload["instructions"]=current_instructions if current_instructions!=baseline_instructions else ""', APP)


    def test_design_preview_only_shows_images_that_exist(self):
        self.assertIn('if key not in images: continue', APP)
        self.assertNotIn('Fotografía no adjuntada', APP)

    def test_09a_background_trait_editor_is_not_present(self):
        self.assertNotIn("Rasgos a respetar", APP)
        self.assertNotIn("def edit_background_traits(self):", APP)


    def test_08e2_instruction_documents_are_really_packaged_for_the_ai(self):
        self.assertIn("from compositor.image_instructions import GENERAL_IMAGE_INSTRUCTIONS, TEXT1_VISUAL_INTEGRITY", APP)
        self.assertIn('(phase_folder/header_name).write_text(GENERAL_IMAGE_INSTRUCTIONS,encoding="utf-8")', APP)
        self.assertIn('(phase_folder/text1_name).write_text(TEXT1_VISUAL_INTEGRITY,encoding="utf-8")', APP)
        self.assertIn('header_name="00_INSTRUCCIONES_GENERALES.txt"', APP)
        self.assertIn('text1_name="01_TEXTO_1_INTEGRIDAD_VISUAL.txt"', APP)
        self.assertIn("comprueba el resultado completo frente a TODOS los criterios del Texto 1 adjunto", APP)
        self.assertIn("REVISIÓN INICIAL OBLIGATORIA DE LA IMAGEN ANTERIOR", APP)
        self.assertIn("Esta imagen revisada sigue ", APP)
        self.assertIn("siendo la base para los cambios de esta parte", APP)
        self.assertIn("ópticamente coherente con la escena editada", APP)
        self.assertIn("## Método obligatorio de autocomprobación", RULES)
        self.assertIn("## 28. Búsqueda activa y minuciosa de fallos en cada comprobación", RULES)

if __name__ == "__main__":
    unittest.main()
