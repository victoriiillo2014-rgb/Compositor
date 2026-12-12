import unittest
from pathlib import Path

from compositor.app import _normalize_mirror_zones

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
RULES = (ROOT / "compositor" / "image_instructions.py").read_text(encoding="utf-8")


class Compositor08c3MirrorTests(unittest.TestCase):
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
        self.assertIn("class MirrorSelectionDialog", APP)
        self.assertIn("self.zones.append", APP)
        self.assertIn("def undo(self):", APP)
        self.assertIn("def clear(self):", APP)

    def test_mirror_zones_are_saved_and_restored_in_projects(self):
        self.assertIn('"contains_mirrors":self.contains_mirrors,"mirror_zones":self.mirror_zones', APP)
        self.assertIn('_normalize_mirror_zones(data.get("mirror_zones",[]))', APP)
        self.assertIn('_normalize_mirror_zones(payload.get("mirror_zones",[]))', APP)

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
