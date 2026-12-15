import unittest
from pathlib import Path
from types import SimpleNamespace

from compositor._internal.projects.zone_markings import _normalize_mirror_zones, _zone_markings_payload, _read_zone_markings

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
SELECTOR = (ROOT / "compositor" / "_internal" / "dialogs" / "zone_selection.py").read_text(encoding="utf-8")
ZONE_HELPERS = (ROOT / "compositor" / "_internal" / "projects" / "zone_markings.py").read_text(encoding="utf-8")
from compositor.reality_rules import REALITY_RULES
from compositor.verification_rules import VERIFICATION_RULES
from compositor.generation_protocol import GENERATION_PROTOCOL
RULES = "\\n\\n".join((REALITY_RULES, VERIFICATION_RULES, GENERATION_PROTOCOL))


class Compositor08c3MirrorTests(unittest.TestCase):
    def test_zone_markings_round_trip_preserves_all_categories_and_flags(self):
        source = SimpleNamespace(
            contains_mirrors=True,
            mirror_zones=[{"x": 0.1, "y": 0.2, "w": 0.3, "h": 0.4}],
            hand_foot_zones=[{"x": 0.2, "y": 0.3, "w": 0.1, "h": 0.15}],
            interactions_enabled=True,
            interaction_zones=[{"x": 0.4, "y": 0.5, "w": 0.2, "h": 0.25}],
        )
        saved = _zone_markings_payload(source)
        restored = _read_zone_markings({"zone_markings": saved})
        self.assertEqual(restored, saved)
        self.assertTrue(restored["contains_mirrors"])
        self.assertTrue(restored["interactions_enabled"])
        self.assertEqual(len(restored["mirror_zones"]), 1)
        self.assertEqual(len(restored["hand_foot_zones"]), 1)
        self.assertEqual(len(restored["interaction_zones"]), 1)

    def test_zone_markings_reader_falls_back_to_legacy_top_level_fields(self):
        legacy = {
            "zone_markings": {},
            "contains_mirrors": True,
            "mirror_zones": [{"x": 0.1, "y": 0.1, "w": 0.2, "h": 0.2}],
            "hand_foot_zones": [{"x": 0.2, "y": 0.2, "w": 0.2, "h": 0.2}],
            "interactions_enabled": True,
            "interaction_zones": [{"x": 0.3, "y": 0.3, "w": 0.2, "h": 0.2}],
        }
        restored = _read_zone_markings(legacy)
        self.assertTrue(restored["contains_mirrors"])
        self.assertTrue(restored["interactions_enabled"])
        self.assertEqual(len(restored["mirror_zones"]), 1)
        self.assertEqual(len(restored["hand_foot_zones"]), 1)
        self.assertEqual(len(restored["interaction_zones"]), 1)


    def test_normalize_mirror_zones_keeps_valid_multiple_zones_and_clamps(self):
        zones = _normalize_mirror_zones([
            {"x": 0.1, "y": 0.2, "w": 0.3, "h": 0.4},
            {"x": 0.8, "y": 0.8, "w": 0.5, "h": 0.5},
            {"x": float("nan"), "y": 0, "w": 0.2, "h": 0.2},
            {"x": 0, "y": 0, "w": -1, "h": 0.2},
        ])
        self.assertEqual(len(zones), 2)
        self.assertAlmostEqual(zones[0]["x"], 0.1)
        self.assertAlmostEqual(zones[1]["w"], 0.2)
        self.assertAlmostEqual(zones[1]["h"], 0.2)

    def test_background_has_manual_mirror_checkbox_and_selector(self):
        self.assertIn('text="¿Contiene espejos?"', APP)
        self.assertIn('text="Marcar zonas de espejo"', APP)
        self.assertIn("class MirrorSelectionDialog", SELECTOR)
        self.assertIn("self.zones.append", SELECTOR)
        self.assertIn("def undo(self):", SELECTOR)
        self.assertIn("def clear(self):", SELECTOR)

    def test_mirror_zones_are_saved_and_restored_in_projects(self):
        self.assertIn('zone_markings=_zone_markings_payload(self)', APP)
        self.assertIn('restored_markings=_read_zone_markings(payload)', APP)
        self.assertIn('self.mirror_zones=restored_markings["mirror_zones"]', APP)

    def test_all_marked_zones_have_explicit_round_trip_storage(self):
        for field in ("mirror_zones", "hand_foot_zones", "interaction_zones"):
            self.assertIn(f'"{field}": _normalize_mirror_zones(getattr(source, "{field}", []))', ZONE_HELPERS)
            self.assertIn(f'"{field}": _normalize_mirror_zones(nested.get("{field}", payload.get("{field}", [])))', ZONE_HELPERS)
        self.assertIn('"zone_markings":zone_markings', APP)
        self.assertIn('nested = payload.get("zone_markings")', ZONE_HELPERS)
        self.assertIn('nested.get("contains_mirrors"', ZONE_HELPERS)
        self.assertIn('nested.get("interactions_enabled"', ZONE_HELPERS)

    def test_markings_remain_project_metadata_not_extra_preload_photos(self):
        # The saved zones are normalized coordinate metadata; no new image asset is introduced.
        self.assertIn('"zone_markings":zone_markings', APP)
        self.assertIn('"hand_foot_zones"', APP)
        self.assertIn('"interaction_zones"', APP)
        self.assertNotIn('precarga_manos', APP)
        self.assertNotIn('precarga_interacciones', APP)

    def test_prompt_requires_marked_zones_and_provides_ordered_workflow(self):
        self.assertIn("if self.contains_mirrors and not self.mirror_zones:", APP)
        ordered = (
            "1. ANALIZAR LOS ESPEJOS MARCADOS",
            "2. ANALIZAR LAS INTERACCIONES MARCADAS",
            "3. ANALIZAR LA FOTOGRAFÍA COMPLETA",
            "4. COMPROBAR LOS REFLEJOS ORIGINALES",
            "5. COMPROBAR LAS INTERACCIONES ORIGINALES",
            "6. PREPARAR LAS SUSTITUCIONES",
            "7. ANALIZAR TODAS LAS REFERENCIAS Y DECISIONES",
            "8. ACTUALIZAR LOS REFLEJOS",
            "9. RECONSTRUIR LAS INTERACCIONES",
            "10. INCORPORAR E INTEGRAR LAS PERSONAS",
            "11. COMPROBACIÓN FINAL CONJUNTA",
        )
        positions = [APP.index(phrase) for phrase in ordered]
        self.assertEqual(positions, sorted(positions))

    def test_unmarked_reflective_surfaces_are_not_authorized_for_editing(self):
        self.assertIn("NO autoriza a modificarlos", APP)
        self.assertIn("Solo puedes crear, eliminar, reconstruir o actualizar reflejos dentro de los", APP)
        self.assertIn("espejos marcados", APP)
        self.assertIn("## Tratamiento de espejos señalados manualmente", RULES)
        self.assertIn("Revisar visualmente una superficie no concede permiso para modificarla", RULES)


if __name__ == "__main__":
    unittest.main()
