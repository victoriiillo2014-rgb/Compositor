import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
CROP = (ROOT / "compositor" / "_internal" / "dialogs" / "hair_crop.py").read_text(encoding="utf-8")
ZONES = (ROOT / "compositor" / "_internal" / "dialogs" / "zone_selection.py").read_text(encoding="utf-8")
PROTOCOL = (ROOT / "compositor" / "generation_protocol.py").read_text(encoding="utf-8")
REALITY = (ROOT / "compositor" / "reality_rules.py").read_text(encoding="utf-8")
VERIFICATION = (ROOT / "compositor" / "verification_rules.py").read_text(encoding="utf-8")


class Compositor112InteractionTests(unittest.TestCase):
    def test_crop_dialog_returns_to_picker_when_closed_with_titlebar_x(self):
        self.assertIn("self.closed_by_window=False", CROP)
        self.assertIn("def _close_from_titlebar(self):", CROP)
        self.assertIn("self.closed_by_window=True", CROP)
        self.assertIn('if getattr(crop,"closed_by_window",False):', APP)
        start = APP.index("def choose_person")
        end = APP.index("\n    def ", start + 5)
        self.assertIn("continue", APP[start:end])

    def test_crop_dialog_supports_wheel_zoom_and_drag_pan(self):
        for binding in (
            'self.canvas.bind("<MouseWheel>",self._wheel_zoom)',
            'self.canvas.bind("<ButtonPress-2>",self._pan_begin)',
            'self.canvas.bind("<B2-Motion>",self._pan_drag)',
            'self.canvas.bind("<ButtonPress-3>",self._pan_begin)',
            'self.canvas.bind("<B3-Motion>",self._pan_drag)',
        ):
            self.assertIn(binding, CROP)
        self.assertIn("def zoom_at(self,factor,event):", CROP)
        self.assertIn("def _pan_drag(self,event):", CROP)

    def test_zone_selector_keeps_wheel_zoom_and_right_or_middle_pan(self):
        self.assertIn('self.canvas.bind("<MouseWheel>",self._wheel_zoom)', ZONES)
        self.assertIn('self.canvas.bind("<ButtonPress-2>",self._pan_begin)', ZONES)
        self.assertIn('self.canvas.bind("<ButtonPress-3>",self._pan_begin)', ZONES)
        self.assertIn("Modo inicial: arrastra con el botón izquierdo para mover la fotografía.", ZONES)

    def test_component_panel_fills_free_space_below_person_cards(self):
        self.assertIn("refs.rowconfigure(1,weight=1)", APP)
        self.assertIn('comp.grid(row=1,column=1,columnspan=4,sticky="nsew"', APP)
        self.assertIn('self.instructions.pack(fill="both",expand=True)', APP)

    def test_grid_changes_are_applied_automatically_and_invalidate_old_layout(self):
        self.assertIn('resolution_combo.bind("<<ComboboxSelected>>",self._on_grid_settings_changed)', APP)
        self.assertIn('divisor_combo.bind("<<ComboboxSelected>>",self._on_grid_settings_changed)', APP)
        method = APP[APP.index("def apply_grid_resolution"):APP.index("def " , APP.index("def apply_grid_resolution")+5)]
        self.assertIn("self.saved_layout=None", method)
        self.assertIn("self._persist_state()", method)

    def test_clothing_photo_selector_only_offers_uploaded_identity_photos(self):
        self.assertIn("self.person_clothing_photo_combos.append(clothing_combo)", APP)
        self.assertIn("available_photos=[", APP)
        self.assertIn('combo.configure(values=tuple(available_photos) or ("1",))', APP)
        self.assertIn("if available_photos and current_photo not in available_photos:", APP)

    def test_permanent_fidelity_rule_is_part_of_all_three_generation_documents(self):
        marker = "NORMA GENERAL PERMANENTE"
        self.assertIn(marker, PROTOCOL)
        self.assertIn(marker, REALITY)
        self.assertIn(marker, VERIFICATION)
        self.assertIn("Esta norma no crea controles nuevos", PROTOCOL)
        self.assertIn("Esta norma no crea controles nuevos", REALITY)
        self.assertIn("Esta norma no crea controles nuevos", VERIFICATION)

    def test_reader_status_is_single_and_failure_message_is_exact(self):
        self.assertIn('text="REVISAR LOG"', APP)
        self.assertIn('text=f"Reader OK · {loaded}/{expected}"', APP)
        self.assertIn('self.module_status_label.grid(row=0,column=1,sticky="e")', APP)


if __name__ == "__main__":
    unittest.main()
