import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
RULES = (ROOT / "compositor" / "image_instructions.py").read_text(encoding="utf-8")
VERSION = (ROOT / "version.json").read_text(encoding="utf-8")
VERSION_INFO = (ROOT / "version_info.txt").read_text(encoding="utf-8")


class Compositor08cTests(unittest.TestCase):
    def test_five_independent_person_traits_exist(self):
        for label in ("Maquillaje", "Ropa", "Calzado", "Uñas", "Accesorios"):
            self.assertIn(label, APP)
        self.assertIn("PERSON_TRAIT_LABELS", APP)
        self.assertIn('self.people[i]["traits"]={key:bool(var.get()) for key,var in trait_vars.items()}', APP)

    def test_checked_and_unchecked_traits_have_opposite_sources(self):
        self.assertIn("Casilla marcada = ese rasgo lo aporta la persona nueva", APP)
        self.assertIn("Casilla desmarcada = analiza y memoriza ese rasgo", APP)
        self.assertIn("No memorices las categorías marcadas", APP)

    def test_original_scene_is_memorized_before_insertion(self):
        self.assertIn("PASO 1 — REVISAR CASILLAS ANTES DEL FONDO", APP)
        self.assertIn("PASO 2 — ANALIZAR Y MEMORIZAR EL FONDO COMPLETO", APP)
        self.assertIn("PASO 4 — INSERTAR LAS PERSONAS NUEVAS", APP)
        self.assertIn("sin transferir rasgos entre figuras", APP)

    def test_global_priority_controls_and_logic_are_removed(self):
        self.assertNotIn("self.clothing_priority", APP)
        self.assertNotIn("self.nails_priority", APP)
        self.assertNotIn("_saved_clothing_priority", APP)
        self.assertNotIn("_saved_nails_priority", APP)

    def test_final_photo_paste_is_embedded(self):
        self.assertIn("ImageGrab.grabclipboard()", APP)
        self.assertIn("Pegar desde portapapeles", APP)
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

    def test_version_is_08c(self):
        self.assertIn('"version": "0.8c - Vic"', VERSION)
        self.assertIn("0.8c - Vic", VERSION_INFO)


if __name__ == "__main__":
    unittest.main()
