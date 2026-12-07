import unittest
from types import SimpleNamespace

from cambiador.constantes import CLOTHING_TYPES, UPPER_CLOTHING_TYPES, LOWER_CLOTHING_TYPES
from cambiador.prompts import PromptMixin
from app import App


class FakeSlot:
    def __init__(self, image=None):
        self.image = image
        self.enabled = None

    def set_enabled(self, value):
        self.enabled = bool(value)


class FakePanel:
    def __init__(self):
        self.visible = True

    def grid(self, **_kwargs):
        self.visible = True

    def grid_remove(self):
        self.visible = False


class PhotoModeFake:
    def __init__(self, mode):
        self.base_is_normal = mode != "chroma"
        self.base_description = "" if mode == "chroma" else mode
        self.slots = {
            key: FakeSlot()
            for key in (
                "base", "peinado", "unas_manos", "unas_pies", "ropa",
                "parte_arriba", "parte_abajo", "fondo", "pose", "calzado",
                "maquillaje", "tatuajes",
            )
        }
        for name in ("body_frame", "hair_frame", "skin_frame", "details_frame",
                     "accessories_frame", "extra_frame", "nails_frame"):
            setattr(self, name, FakePanel())

    def update_bare_legs_option(self):
        pass


class ClothingStateFake:
    def __init__(self, mode="con ropa", general=False, upper=False, lower=False):
        self.base_is_normal = mode != "chroma"
        self.base_description = "" if mode == "chroma" else mode
        self.slots = {
            "ropa": FakeSlot(object() if general else None),
            "parte_arriba": FakeSlot(object() if upper else None),
            "parte_abajo": FakeSlot(object() if lower else None),
        }


class ClothingCategoryTests(unittest.TestCase):
    def test_general_clothing_categories_are_simplified_and_ordered(self):
        self.assertEqual(
            CLOTHING_TYPES,
            ["Vestido", "Conjunto de dos prendas", "Traje de baño",
             "Conjunto deportivo", "Mono", "Body", "Otros"],
        )

    def test_upper_clothing_categories_are_ordered_from_light_to_warm(self):
        self.assertEqual(
            UPPER_CLOTHING_TYPES,
            ["Camiseta", "Top", "Polo", "Blusa", "Camisa", "Body",
             "Chaleco", "Jersey", "Sudadera", "Chaqueta", "Abrigo", "Otra"],
        )
        self.assertNotIn("Sujetador", UPPER_CLOTHING_TYPES)

    def test_lower_clothing_categories_keep_user_friendly_terms(self):
        self.assertEqual(
            LOWER_CLOTHING_TYPES,
            ["Shorts", "Pantalón corto", "Falda", "Pantalón", "Leggings", "Mallas", "Otra"],
        )
        self.assertNotIn("Vaqueros", LOWER_CLOTHING_TYPES)
        self.assertNotIn("Bermudas", LOWER_CLOTHING_TYPES)


class PhotoModeTests(unittest.TestCase):
    def assert_mode(self, mode, enabled_slots, visible_panel):
        fake = PhotoModeFake(mode)
        PromptMixin.update_photo_mode_ui(fake)
        self.assertEqual(
            {key for key, slot in fake.slots.items() if slot.enabled},
            enabled_slots,
        )
        for name in ("body_frame", "hair_frame", "skin_frame", "details_frame",
                     "accessories_frame", "extra_frame", "nails_frame"):
            self.assertEqual(getattr(fake, name).visible, name in visible_panel, name)

    def test_only_hair_unlocks_base_and_hair_and_shows_hair_controls(self):
        self.assert_mode(
            "solo peinado",
            {"base", "peinado"},
            {"hair_frame"},
        )

    def test_only_nails_unlocks_both_hands_and_feet(self):
        self.assert_mode(
            "solo uñas",
            {"base", "unas_manos", "unas_pies"},
            {"nails_frame"},
        )

    def test_con_ropa_unlocks_all_slots_and_panels(self):
        self.assert_mode(
            "con ropa",
            {"base", "peinado", "unas_manos", "unas_pies", "ropa", "parte_arriba",
             "parte_abajo", "fondo", "pose", "calzado", "maquillaje", "tatuajes"},
            {"body_frame", "hair_frame", "skin_frame", "details_frame",
             "accessories_frame", "extra_frame", "nails_frame"},
        )

    def test_chroma_keeps_all_slots_and_panels_available(self):
        self.assert_mode(
            "chroma",
            {"base", "peinado", "unas_manos", "unas_pies", "ropa", "parte_arriba",
             "parte_abajo", "fondo", "pose", "calzado", "maquillaje", "tatuajes"},
            {"body_frame", "hair_frame", "skin_frame", "details_frame",
             "accessories_frame", "extra_frame", "nails_frame"},
        )


class ClothingSlotExclusivityTests(unittest.TestCase):
    def test_general_reference_locks_upper_and_lower(self):
        fake = ClothingStateFake(general=True)
        App.update_clothing_slot_states(fake)
        self.assertTrue(fake.slots["ropa"].enabled)
        self.assertFalse(fake.slots["parte_arriba"].enabled)
        self.assertFalse(fake.slots["parte_abajo"].enabled)

    def test_upper_or_lower_reference_locks_general(self):
        for upper, lower in ((True, False), (False, True), (True, True)):
            fake = ClothingStateFake(general=False, upper=upper, lower=lower)
            App.update_clothing_slot_states(fake)
            self.assertFalse(fake.slots["ropa"].enabled)
            self.assertTrue(fake.slots["parte_arriba"].enabled)
            self.assertTrue(fake.slots["parte_abajo"].enabled)

    def test_no_clothing_reference_leaves_all_three_available(self):
        fake = ClothingStateFake()
        App.update_clothing_slot_states(fake)
        self.assertTrue(all(slot.enabled for slot in fake.slots.values()))

    def test_restricted_photo_mode_locks_all_clothing_slots(self):
        fake = ClothingStateFake(mode="solo peinado", upper=True)
        App.update_clothing_slot_states(fake)
        self.assertFalse(any(slot.enabled for slot in fake.slots.values()))


if __name__ == "__main__":
    unittest.main()
