import unittest
from pathlib import Path
from types import SimpleNamespace

from compositor._internal.projects.zone_markings import _zone_markings_payload, _read_zone_markings


ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
SELECTOR = (ROOT / "compositor" / "_internal" / "dialogs" / "zone_selection.py").read_text(encoding="utf-8")


class Compositor091DesignAndSelectorTests(unittest.TestCase):
    def test_zone_markings_round_trip_preserves_all_three_categories(self):
        source = SimpleNamespace(
            contains_mirrors=True,
            mirror_zones=[{"x": 0.1, "y": 0.2, "w": 0.3, "h": 0.4}],
            hand_foot_zones=[{"x": 0.2, "y": 0.3, "w": 0.25, "h": 0.35}],
            interactions_enabled=True,
            interaction_zones=[{"x": 0.4, "y": 0.1, "w": 0.2, "h": 0.5}],
        )
        saved = _zone_markings_payload(source)
        restored = _read_zone_markings({"zone_markings": saved})
        self.assertEqual(restored, saved)
        self.assertEqual(restored["mirror_zones"], source.mirror_zones)
        self.assertEqual(restored["hand_foot_zones"], source.hand_foot_zones)
        self.assertEqual(restored["interaction_zones"], source.interaction_zones)

    def test_zone_markings_reader_supports_legacy_top_level_fields(self):
        payload = {
            "contains_mirrors": True,
            "mirror_zones": [{"x": 0.05, "y": 0.1, "w": 0.2, "h": 0.25}],
            "hand_foot_zones": [{"x": 0.3, "y": 0.4, "w": 0.15, "h": 0.2}],
            "interactions_enabled": True,
            "interaction_zones": [{"x": 0.6, "y": 0.2, "w": 0.1, "h": 0.3}],
        }
        restored = _read_zone_markings(payload)
        for key, value in payload.items():
            self.assertEqual(restored[key], value)

    def test_each_person_has_an_isolated_reset_button(self):
        self.assertIn('command=lambda n=i:self.clear_person(n)', APP)
        self.assertIn('def clear_person(self,index):', APP)
        self.assertIn('self.people[index]={', APP)
        self.assertIn('"identity":None', APP)
        self.assertIn('"identity_alt":None', APP)
        self.assertIn('"use_identity_clothing":False', APP)
        self.assertIn('"instruction":""', APP)
        self.assertIn('self._persist_state()', APP)

    def test_saved_design_keeps_identity_clothing_source_settings(self):
        self.assertIn('"use_identity_clothing":bool(p.get("use_identity_clothing",False))', APP)
        self.assertIn('"clothing_photo":int(p.get("clothing_photo",1))', APP)

    def test_all_marked_zone_categories_are_part_of_design_payload(self):
        self.assertIn('zone_markings=_zone_markings_payload(self)', APP)
        self.assertIn('"zone_markings":zone_markings', APP)
        self.assertIn('restored_markings=_read_zone_markings(payload)', APP)

    def test_saved_archive_preserves_clothing_source_settings(self):
        self.assertIn('"use_identity_clothing":bool(p.get("use_identity_clothing",False))', APP)
        self.assertIn('"clothing_photo":int(p.get("clothing_photo",1))', APP)

    def test_selector_defaults_to_pan_and_requires_explicit_mark_button(self):
        self.assertIn('if not self._mark_mode:', SELECTOR)
        self.assertIn('return self._pan_begin(event)', SELECTOR)
        self.assertIn('command=self.toggle_mark_mode', SELECTOR)
        self.assertIn('self._mark_mode=False', SELECTOR)
        self.assertIn('self.mark_button.configure(text=self.mark_action)', SELECTOR)

    def test_future_interconnectivity_is_passive_and_no_cambiador_link_remains(self):
        self.assertIn('Futura interconexión VickIA', APP)
        for forbidden in ('configure_cambiador', 'cambiador_exe', 'cambiador_button',
                          '_valid_cambiador_installation'):
            self.assertNotIn(forbidden, APP)

    def test_reader_status_is_checked_before_main_ui_is_built(self):
        self.assertIn('verify_reader_status(self._get_app_dir(), get_instruction)', APP)
        self.assertIn('self.reader_status_label', APP)
        self.assertIn('self.reader_status_text', APP)


if __name__ == "__main__":
    unittest.main()
