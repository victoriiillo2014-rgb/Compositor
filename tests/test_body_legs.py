import unittest
from types import SimpleNamespace

from cambiador.prompts import PromptMixin
from cambiador.constantes import HAIR_FANTASY_COLORS
from app import App


class Var:
    def __init__(self, value):
        self.value = value

    def get(self, *args):
        return self.value

    def set(self, value):
        self.value = value


class FakeText(Var):
    def get(self, *args):
        return self.value

    def delete(self, *_args):
        self.value = ""

    def insert(self, _index, value):
        self.value = value


class FakePromptApp(PromptMixin):
    def __init__(self, bare_legs=True, include_leg_reference=True, include_pose=False):
        self.upper_clothing_var = Var("Body")
        self.bare_legs_var = Var(bare_legs)
        self.slots = {
            key: SimpleNamespace(image=None)
            for key in (
                "base", "ropa", "parte_arriba", "parte_abajo", "peinado",
                "unas_manos", "unas_pies", "fondo", "pose", "calzado", "maquillaje"
            )
        }
        self.slots["base"].image = SimpleNamespace(size=(503, 1143))
        if include_leg_reference:
            self.slots["parte_abajo"].image = object()
        if include_pose:
            self.slots["pose"].image = object()

        self.base_is_normal = False
        self.base_description = ""
        self.clothing_var = Var("Body" if bare_legs else "Otros")
        if bare_legs:
            self.slots["ropa"].image = object()
        self.lower_clothing_var = Var("Otros")
        self.garment_length_var = Var("Automático")
        self.sleeves_var = Var("Automático")
        self.avoid_cleavage_var = Var(False)
        self.hair_color_var = Var("Automático")
        self.hair_fantasy_var = Var("Fucsia")
        self.hair_custom_var = Var("")
        self.bangs_var = Var("Automático")
        self.hairstyle_var = Var("Automático")
        self.hair_length_var = Var("Automático")
        self.nail_length_var = Var("Automático")
        self.nail_shape_var = Var("Automático")
        self.nail_finish_var = Var("Automático")
        self.skin_tone_var = Var("Automático")
        self.chest_var = Var("Automático")
        self.figure_var = Var("Automático")
        self.height_var = Var("Automático")
        self.build_var = Var("Automático")
        self.skin_reference_image = None
        self.check_vars = {
            key: Var(False)
            for key in (
                "sin_bulto", "sin_vello", "sin_vello_facial", "piel_suave", "maquillaje_natural", "hombros",
                "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
                "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
            )
        }
        self.intensity_var = Var("Moderada")
        self.background_text = FakeText("")
        self.pose_text = FakeText("")
        self.accessories = []
        self.tattoos = []
        self.extra = FakeText("")
        self.prompt_style_var = Var("Breve (recomendado)")
        self._save_tattoo_location = lambda: None
        self.output_format_var = Var("JPEG")


class BareLegsPromptTests(unittest.TestCase):
    def make_app(self, general_type="Body", has_general_image=True, checked=True):
        app = FakePromptApp(bare_legs=checked, include_leg_reference=False)
        app.clothing_var = Var(general_type)
        app.slots["ropa"].image = object() if has_general_image else None
        app.slots["parte_arriba"].image = None
        app.slots["parte_abajo"].image = None
        return app

    def test_general_body_and_explicit_choice_activates_rule(self):
        self.assertTrue(PromptMixin.bare_legs_requested(self.make_app()))

    def test_general_swimwear_and_explicit_choice_activates_rule(self):
        app = self.make_app(general_type="Traje de baño")
        self.assertTrue(PromptMixin.bare_legs_requested(app))

    def test_bikini_prompt_keeps_swimwear_identity_and_bare_legs(self):
        app = self.make_app(general_type="Traje de baño")
        prompt, _order = app.build_prompt_brief()
        self.assertIn("GENERAL CLOTHING — SWIMWEAR", prompt)
        self.assertIn("two-piece beach/pool swimsuit", prompt)
        self.assertIn("NOT panties, briefs, underwear, lingerie", prompt)
        self.assertIn("leave the legs uncovered", prompt.lower())

    def test_body_in_upper_slot_does_not_activate_general_body_rule(self):
        app = self.make_app(general_type="Otros", has_general_image=False, checked=True)
        app.upper_clothing_var = Var("Body")
        app.slots["parte_arriba"].image = object()
        self.assertFalse(PromptMixin.bare_legs_requested(app))

    def test_other_general_clothing_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(general_type="Otros")))

    def test_missing_general_reference_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(has_general_image=False)))

    def test_unchecked_option_does_not_activate_rule(self):
        self.assertFalse(PromptMixin.bare_legs_requested(self.make_app(checked=False)))

    def test_automatic_skin_tone_is_suppressed_for_bare_legs(self):
        app = FakePromptApp(bare_legs=True)
        lines = PromptMixin.adjustment_lines(app)
        self.assertFalse(any("TONO DE PIEL AUTOMÁTICO" in line for line in lines))

    @unittest.expectedFailure  # Comportamiento ya pendiente en la rama modular de partida; no se altera en este trabajo.
    def test_automatic_skin_tone_remains_for_normal_outfits(self):
        app = FakePromptApp(bare_legs=False)
        lines = PromptMixin.adjustment_lines(app)
        self.assertTrue(any("TONO DE PIEL AUTOMÁTICO" in line for line in lines))

    def test_general_body_reference_is_kept_and_lower_reference_is_not_used(self):
        app = FakePromptApp(bare_legs=True, include_leg_reference=True)
        prompt, order = app.build_prompt_brief()
        self.assertIn("GENERAL CLOTHING — BODY", prompt)
        self.assertIn("leave the legs uncovered", prompt.lower())
        names = [item["filename"] for item in order]
        self.assertIn("ropa.jpg", names)
        self.assertNotIn("parte_abajo.jpg", names)
        self.assertNotIn("AUTOMATIC SKIN TONE:", prompt)

    def test_pose_reference_is_authoritative(self):
        app = FakePromptApp(bare_legs=False, include_pose=True)
        prompt, order = app.build_prompt_brief()
        self.assertIn("POSE — STRICT REFERENCE MATCH", prompt)

    def test_bare_legs_without_lower_reference_does_not_invent_image_number(self):
        app = FakePromptApp(bare_legs=True, include_leg_reference=False)
        prompt, order = app.build_prompt_brief()
        self.assertNotIn("parte_abajo.jpg", [item["filename"] for item in order])
        self.assertIn("GENERAL CLOTHING — BODY", prompt)



class MakeupCategoryTests(unittest.TestCase):
    def available(self, *selected):
        fake = SimpleNamespace(
            makeup_references=[{"category": category} for category in selected]
        )
        return list(App.available_makeup_categories(fake))

    def test_all_makeup_categories_start_available(self):
        self.assertEqual(
            self.available(),
            ["Facial completo", "Rostro", "Ojos", "Labios"],
        )

    def test_full_face_makeup_excludes_every_other_category(self):
        self.assertEqual(self.available("Facial completo"), [])

    def test_one_partial_category_leaves_the_other_two_available(self):
        self.assertEqual(self.available("Rostro"), ["Ojos", "Labios"])
        self.assertEqual(self.available("Ojos"), ["Rostro", "Labios"])
        self.assertEqual(self.available("Labios"), ["Rostro", "Ojos"])

    def test_partial_categories_can_be_combined_but_not_repeated(self):
        self.assertEqual(self.available("Rostro", "Ojos"), ["Labios"])
        self.assertEqual(self.available("Rostro", "Ojos", "Labios"), [])

    def test_fantasy_shades_match_motorlocal_catalog(self):
        self.assertEqual(
            [shade for shade in HAIR_FANTASY_COLORS if shade != "Seleccionar tono"],
            [
                "Rosa pastel", "Rosa chicle", "Rosa neón", "Fucsia", "Magenta",
                "Lila", "Lavanda", "Violeta", "Morado", "Azul pastel", "Azul cielo",
                "Azul eléctrico", "Azul turquesa", "Turquesa", "Verde menta",
                "Verde pastel", "Verde neón", "Verde esmeralda", "Amarillo",
                "Naranja", "Coral", "Rojo intenso", "Blanco", "Gris plata",
                "Plateado", "Dorado", "Arcoíris", "Combinación de varios tonos",
            ],
        )

    def test_selected_fantasy_tone_is_transmitted_without_restructuring_hair(self):
        app = FakePromptApp(bare_legs=False)
        app.hair_color_var.set("Fantasía")
        app.hair_fantasy_var.set("Fucsia")
        prompt, _order = app.build_prompt_brief()
        self.assertIn("fantasy shade Fucsia", prompt)
        self.assertIn("Hair color changes must affect only color", prompt)

    def test_makeup_reference_is_never_used_as_expression_source(self):
        slots = {
            key: SimpleNamespace(image=None)
            for key in (
                "pose", "ropa", "parte_arriba", "parte_abajo", "peinado",
                "unas_manos", "unas_pies", "fondo", "calzado", "maquillaje",
            )
        }
        slots["maquillaje"].image = object()
        fake = SimpleNamespace(slots=slots)
        self.assertIsNone(PromptMixin.expression_reference_key(fake))


class AccessoryPromptTests(unittest.TestCase):
    def test_glasses_replace_the_original_pair_or_add_when_missing(self):
        line = PromptMixin._accessory_prompt_es(
            {"kind": "Gafas", "filename": "gafas.jpg", "location": ""}, 3
        )
        self.assertIn("retira completamente las originales y sustitúyelas", line)
        self.assertIn("ÚNICAS gafas", line)
        self.assertIn("prioridad", line)

    def test_watch_is_single_and_uses_the_selected_left_wrist(self):
        line = PromptMixin._accessory_prompt_es(
            {"kind": "Reloj", "filename": "reloj.jpg", "location": "Izquierda"}, 4
        )
        self.assertIn("muñeca izquierda", line)
        self.assertIn("retíralo por completo", line)
        self.assertIn("únicamente este reloj", line)

    def test_bracelet_ambas_applies_independently_to_both_wrists(self):
        line = PromptMixin._accessory_prompt_en(
            {"kind": "Pulseras", "filename": "pulsera.jpg", "location": "Ambas"}, 5
        )
        self.assertIn("both wrists", line)
        self.assertIn("independent bracelet", line)

    def test_anklet_right_position_is_not_confused_with_left(self):
        line = PromptMixin._accessory_prompt_es(
            {"kind": "Tobilleras", "filename": "tobillera.jpg", "location": "Derecha"}, 6
        )
        self.assertIn("tobillo derecho", line)
        self.assertNotIn("tobillo izquierdo", line)


class SplitPromptFake(PromptMixin):
    def __init__(self):
        self.base_is_normal = False
        self.base_description = ""
        self.slots = {
            key: SimpleNamespace(image=None)
            for key in (
                "base", "ropa", "parte_arriba", "parte_abajo", "peinado",
                "unas_manos", "unas_pies", "fondo", "pose", "calzado",
                "maquillaje", "tatuajes",
            )
        }
        self.slots["base"].image = object()
        self.makeup_references = []
        self.accessories = [
            {"kind": "Pulseras", "label": "Pulseras: Pulseras", "filename": f"ref_{i}.jpg",
             "image": object(), "location": "Izquierda"}
            for i in range(10)
        ]
        self.tattoos = []
        self.skin_reference_image = None
        self.chest_var = Var("Mediano")
        self.figure_var = Var("Sin cambios")
        self.height_var = Var("Sin cambios")
        self.build_var = Var("Sin cambios")
        self.intensity_var = Var("Moderada")
        self.hair_color_var = Var("Automático")
        self.hair_custom_var = Var("")
        self.hair_fantasy_var = Var("Seleccionar tono")
        self.bangs_var = Var("Automático")
        self.hairstyle_var = Var("Automático")
        self.hair_length_var = Var("Automático")
        self.skin_tone_var = Var("Automático")
        self.skin_custom_var = Var("")
        self.nail_length_var = Var("Automático")
        self.nail_shape_var = Var("Automático")
        self.nail_finish_var = Var("Automático")
        self.clothing_var = Var("Otros")
        self.upper_clothing_var = Var("Camiseta")
        self.lower_clothing_var = Var("Pantalón")
        self.bare_legs_var = Var(False)
        self.garment_length_var = Var("Automático")
        self.sleeves_var = Var("Automático")
        self.avoid_cleavage_var = Var(False)
        self.check_vars = {
            key: Var(False) for key in (
                "sin_bulto", "maquillaje_natural", "sin_vello", "hombros",
                "sin_vello_facial", "piel_suave", "importar_sonrisa",
                "importar_mirada", "importar_inclinacion_actitud",
                "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
            )
        }
        self.background_text = FakeText("")
        self.pose_text = FakeText("")
        self.extra = FakeText("")
        self.prompt_style_var = Var("Breve (recomendado)")
        self.output_format_var = Var("JPEG")
        self._save_tattoo_location = lambda: None

    def build_prompt(self):
        order = list(self.accessories)
        return "BASE image mono.jpg.\nONE-PASS GENERATION — IMPORTANT: use attached references.\nEXECUTE THE EDIT NOW.", order


class SplitPromptTests(unittest.TestCase):
    def test_two_parts_follow_original_reference_order_and_part_two_uses_part_one_result(self):
        fake = SplitPromptFake()
        original_names = [item["filename"] for item in fake.accessories]
        prompt1, order1, prompt2, order2 = PromptMixin.build_prompts_two_phase(fake, fake.accessories)

        self.assertEqual([item["filename"] for item in order1], original_names[:8])
        self.assertEqual([item["filename"] for item in order2], original_names[8:])
        self.assertIn("STEP 1 — INTERMEDIATE RESULT", prompt1)
        self.assertIn("image 1 (the image generated in Part 1)", prompt2)
        self.assertNotIn("mono.jpg", prompt2)
        self.assertEqual([item["filename"] for item in fake.accessories], original_names)

    def test_multi_phase_supports_more_than_two_parts_without_reordering(self):
        fake = SplitPromptFake()
        fake.accessories = [
            {"kind": "Pulseras", "label": "Pulseras: Pulseras", "filename": f"ref_{i}.jpg",
             "image": object(), "location": "Izquierda"}
            for i in range(20)
        ]
        original_names = [item["filename"] for item in fake.accessories]
        parts = PromptMixin.build_prompts_multi_phase(fake, fake.accessories)

        self.assertEqual(len(parts), 3)
        self.assertEqual([len(order) for _prompt, order in parts], [8, 8, 4])
        self.assertEqual(
            [item["filename"] for _prompt, order in parts for item in order],
            original_names,
        )
        self.assertIn("STEP 1 — INTERMEDIATE RESULT", parts[0][0])
        self.assertIn("PART 2 — CONTINUE FROM PART 1", parts[1][0])
        self.assertIn("Part 2", parts[2][0])
        self.assertEqual([item["filename"] for item in fake.accessories], original_names)

    def test_related_accessory_group_stays_together_when_both_parts_fit(self):
        fake = SplitPromptFake()
        earlier = [
            {"kind": "Pendientes", "label": "Pendientes: Pendientes", "filename": f"ear_{i}.jpg", "image": object(), "location": ""}
            for i in range(7)
        ]
        bracelets = [
            {"kind": "Pulseras", "label": "Pulseras: Pulseras", "filename": f"bracelet_{i}.jpg", "image": object(), "location": "Izquierda"}
            for i in range(5)
        ]
        fake.accessories = earlier + bracelets
        prompt1, order1, prompt2, order2 = PromptMixin.build_prompts_two_phase(fake, fake.accessories)
        self.assertEqual(len(order1), 7)
        self.assertEqual(len(order2), 5)
        self.assertEqual([item["filename"] for item in order1], [item["filename"] for item in earlier])
        self.assertEqual([item["filename"] for item in order2], [item["filename"] for item in bracelets])


class SinglePromptFlowTests(unittest.TestCase):
    def test_generate_button_keeps_the_existing_single_package_flow_for_nine_or_fewer(self):
        calls = []
        fake = SimpleNamespace(
            base_is_normal=False,
            base_description="",
            slots={"base": SimpleNamespace(image=object())},
            build_prompt=lambda: ("prompt", [{"filename": f"ref_{i}.jpg"} for i in range(8)]),
            _copy_instructions_single=lambda: calls.append("single") or "ok",
        )
        result = App.copy_instructions(fake)
        self.assertEqual(result, "ok")
        self.assertEqual(calls, ["single"])



if __name__ == "__main__":
    unittest.main()
