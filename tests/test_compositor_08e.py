import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
RULES = (ROOT / "compositor" / "image_instructions.py").read_text(encoding="utf-8")
VERSION = (ROOT / "version.json").read_text(encoding="utf-8")
VERSION_INFO = (ROOT / "version_info.txt").read_text(encoding="utf-8")
GENERATOR = (ROOT / "generar_icono.py").read_text(encoding="utf-8")


class Compositor08eIdentityTests(unittest.TestCase):
    def test_two_identity_photos_are_available_for_each_person(self):
        self.assertIn('self.choose_person(n,"identity")', APP)
        self.assertIn('self.choose_person(n,"identity_alt")', APP)
        self.assertIn('("identity","FOTO 1"),("identity_alt","FOTO 2")', APP)
        self.assertIn('"identity_alt":restore(p.get("identity_alt"))', APP)
        self.assertIn('collect(person.get("identity")); collect(person.get("identity_alt"))', APP)

    def test_no_independent_pose_photo_control_remains(self):
        self.assertNotIn('text="Foto de pose"', APP)
        self.assertNotIn('self.choose_person(n,"pose")', APP)
        self.assertNotIn('if p.get("pose"): refs.append', APP)
        self.assertIn("no existe una foto de pose independiente", APP)

    def test_identity_traits_and_clothing_control_are_hidden_without_identity(self):
        self.assertIn('if not (self.people[index].get("identity") or self.people[index].get("identity_alt")):', APP)
        self.assertIn('trait_box.pack_forget()', APP)
        self.assertIn('self.person_clothing_rows.append(clothing_row)', APP)
        self.assertIn('¿Cogemos la ropa de las fotos de identidad?', APP)
        self.assertIn('Extraer ropa de:', APP)

    def test_clothing_defaults_to_original_and_can_use_selected_identity_photo(self):
        self.assertIn('"use_identity_clothing": False, "clothing_photo": 1', APP)
        self.assertIn('ropa de la figura original sustituida', APP)
        self.assertIn('ropa de su foto de identidad', APP)
        self.assertIn('selected_identity=person.get("identity") if clothing_photo==1 else person.get("identity_alt")', APP)

    def test_complementary_photos_should_cover_as_much_body_as_possible(self):
        self.assertIn('entre ambas se aprecie la mayor parte posible del cuerpo', APP)
        self.assertIn('referencias complementarias de la misma identidad', APP)
        self.assertIn('sin inventar detalles que no estén respaldados por las referencias', APP)

    def test_global_sequence_has_one_unified_order_of_eleven_steps(self):
        ordered = (
            "1. **Analizar los espejos marcados:**",
            "2. **Analizar las interacciones marcadas:**",
            "3. **Analizar la fotografía completa:**",
            "4. **Comprobar los reflejos originales:**",
            "5. **Comprobar las interacciones originales:**",
            "6. **Preparar las sustituciones:**",
            "7. **Analizar todas las referencias y decisiones:**",
            "8. **Actualizar los reflejos:**",
            "9. **Reconstruir las interacciones:**",
            "10. **Incorporar e integrar las personas:**",
            "11. **Comprobación final conjunta:**",
        )
        positions = [RULES.index(item) for item in ordered]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("los 11 pasos de «Secuencia global obligatoria de análisis y generación» del documento 00_INSTRUCCIONES_GENERALES.txt", APP)

    def test_instruction_documents_share_the_same_unified_sequence(self):
        self.assertIn("## Secuencia global obligatoria de análisis y generación", RULES)
        self.assertIn("No crees secuencias paralelas", RULES)
        self.assertIn("## 32. Coordinación de las zonas marcadas con la secuencia global", RULES)
        self.assertIn("## Tratamiento de espejos señalados manualmente", RULES)

    def test_09a_removes_background_traits_and_adds_selection_navigation(self):
        self.assertNotIn('text="Rasgos a respetar"', APP)
        self.assertNotIn("def edit_background_traits(self):", APP)
        self.assertIn('self.canvas.bind("<MouseWheel>",self._wheel_zoom)', APP)
        self.assertIn("def zoom_at(self,factor,event):", APP)
        self.assertIn("def _pan_drag(self,event):", APP)
        self.assertIn('self.canvas.bind("<Shift-B1-Motion>",self._pan_drag)', APP)
        self.assertIn("self.canvas.scan_dragto(event.x,event.y,gain=1)", APP)
        self.assertIn("Elige solo los espejos, no las partes reales que reflejan.", APP)
        self.assertIn('self.instructions.pack(fill="both",expand=True)', APP)
        self.assertIn("Casilla CALZADO desmarcada", APP)
        self.assertIn("Casilla CALZADO marcada", APP)

    def test_09a_has_both_animated_loading_screens_and_own_gif(self):
        self.assertIn("class AnimatedLoadingWindow", APP)
        self.assertIn("VickIA está organizando todo. Ve pensando cuál será tu próximo proyecto", APP)
        self.assertIn("Procesando tus últimos clics", APP)
        self.assertIn('with_name("precarga.gif")', APP)
        self.assertIn("ImageSequence.Iterator(source)", APP)

    def test_09a_style_rules_preserve_nail_colors_and_leg_anatomy(self):
        self.assertIn("Fidelidad de los estilos artísticos y control de defectos", RULES)
        self.assertIn("No inventes colores, no mezcles tonos", RULES)
        self.assertIn("Cada pie debe pertenecer a la pierna correcta", RULES)
        self.assertIn("No alteres un estilo que ya represente correctamente", RULES)

    def test_09a_icon_generator_creates_compositor_gif(self):
        self.assertIn('gif_path = Path("compositor") / "precarga.gif"', GENERATOR)
        self.assertIn('duration=75, loop=0', GENERATOR)

    def test_09a_component_gallery_uses_lower_right_area(self):
        self.assertIn("refs.rowconfigure(1,weight=1)", APP)
        self.assertIn('comp.grid(row=1,column=1,columnspan=4,sticky="nsew"', APP)

    def test_version_is_09a(self):
        self.assertIn('APP_VERSION = "0.9b3"', APP)
        self.assertIn("ESTILO VISUAL GTA ÚNICAMENTE", APP)
        self.assertIn("sombreado pictórico mediante bloques de color tipo cel-shading", APP)
        self.assertIn("identidad diferenciada de cada una", APP)
        self.assertIn("SIN TEXTOS NI LOGOTIPOS", APP)
        self.assertIn('justify="center",font=("Segoe UI",7)).pack(anchor="center",pady=(2,0))', APP)
        self.assertIn('"version": "0.9b3"', VERSION)
        self.assertIn("0.9b", VERSION_INFO)


    def test_person_target_is_resolved_by_each_canvas_card_position(self):
        self.assertIn("MAPA DE CORRESPONDENCIA DE PERSONAS", APP)
        self.assertIn("la ubicación real de cada tarjeta", APP)
        self.assertIn("PERSONA NUEVA {person_index} — OBJETIVO", APP)
        self.assertNotIn("FIGURA ORIGINAL {person_index}", APP)

if __name__ == "__main__":
    unittest.main()
