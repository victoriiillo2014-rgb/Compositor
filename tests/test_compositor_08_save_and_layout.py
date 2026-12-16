import unittest

from compositor.app import App


class Compositor08SaveAndLayoutTests(unittest.TestCase):
    def test_summary_is_separated_into_readable_sections(self):
        payload = {
            "people": [{"identity": "assets/persona.png", "pose": "assets/pose.png",
                        "instruction": "Mantener la sonrisa"}],
            "components": ["assets/silla.png"],
            "component_ids": ["silla_1"],
            "component_names": {"silla_1": "Silla"},
            "component_instructions": {"assets/silla.png": "Conservar el color"},
            "saved_layout": {"pieces": [
                {"id": "person_1", "x": 2, "y": 3, "w": 4, "h": 5, "rotation": 10}
            ]},
            "grid_resolution": "1920 × 1080",
            "grid_divisor": 3,
            "additional_comments": "Tuve que pedir que corrigiera el reflejo.",
        }
        metadata = {
            "created_at": "2026-12-08_20:00",
            "style": "Fotorealista",
            "clothing_priority": "Personas de la escena original",
            "nails_priority": "Personas insertadas",
            "phase_count": 2,
            "instructions": "No cambiar el fondo.",
            "additional_comments": payload["additional_comments"],
        }

        summary = App._design_summary_text(payload, metadata)

        self.assertIn("\n\n", summary)
        self.assertIn("COMPONENTES", summary)
        self.assertIn("DISTRIBUCIÓN DE LA ESCENA", summary)
        self.assertIn("COMENTARIOS ADICIONALES PARA LA FOTO FINAL", summary)
        self.assertIn("Tuve que pedir que corrigiera el reflejo.", summary)

    def test_summary_handles_empty_project_sections(self):
        summary = App._design_summary_text({}, {})
        self.assertIn("No se añadieron personas.", summary)
        self.assertIn("No se añadieron componentes.", summary)
        self.assertIn("No se añadieron comentarios adicionales.", summary)

    def test_toolbar_uses_montage_actions_and_style_button(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "compositor" / "app.py").read_text(encoding="utf-8")
        self.assertIn('text="Precargar montaje"', source)
        self.assertIn('text="Guardar como"', source)
        self.assertIn('text="Borrar proyecto"', source)
        self.assertIn('text="Elegir estilo"', source)
        self.assertIn('row.pack(anchor="center"', source)

    def test_additional_comments_are_saved_in_both_project_and_generated_design(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "compositor" / "app.py").read_text(encoding="utf-8")
        self.assertIn('"additional_comments":self._saved_additional_comments', source)
        self.assertIn('"additional_comments":additional_comments', source)
        self.assertIn('z.writestr("resumen.txt"', source)
        self.assertIn('archive.writestr("comentarios_adicionales.txt"', source)



    def test_composition_capture_includes_grid_and_reference_thumbnails(self):
        from pathlib import Path
        source = (Path(__file__).resolve().parents[1] / "compositor" / "_internal" / "editor" / "composition_window.py").read_text(encoding="utf-8")
        self.assertIn("Capturar el modo Componer completo", source)
        self.assertIn("x,y=self.winfo_rootx(),self.winfo_rooty()", source)
        self.assertIn("w,h=self.winfo_width(),self.winfo_height()", source)

if __name__ == "__main__":
    unittest.main()
