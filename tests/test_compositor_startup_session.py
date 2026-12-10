import unittest
from pathlib import Path


SOURCE = (Path(__file__).resolve().parents[1] / "compositor" / "app.py").read_text(encoding="utf-8")


class CompositorStartupSessionTests(unittest.TestCase):
    def test_startup_resets_saved_project_after_loading_preferences(self):
        load = SOURCE.index("        self._load_state()")
        reset = SOURCE.index("        self._reset_session_state()", load)
        build = SOURCE.index("        self._build()", reset)
        self.assertLess(load, reset)
        self.assertLess(reset, build)

    def test_reset_starts_with_empty_workspace_and_default_project_type(self):
        start = SOURCE.index("    def _reset_session_state(self):")
        end = SOURCE.index("    def _on_close(self):", start)
        reset = SOURCE[start:end]
        for expected in (
            'self.people=[{"identity":None,"pose":None,"instruction":""} for _ in range(4)]',
            "self.background=None",
            "self.components=[]",
            "self.saved_layout=None",
            'self._saved_style="Fotorealista"',
            'self._saved_clothing_priority="Personas de la escena original"',
            'self._saved_nails_priority="Personas insertadas"',
            'self._last_composition_capture=None',
        ):
            self.assertIn(expected, reset)

    def test_startup_reset_does_not_clear_user_preferences(self):
        start = SOURCE.index("    def _reset_session_state(self):")
        end = SOURCE.index("    def _on_close(self):", start)
        reset = SOURCE[start:end]
        self.assertNotIn("self.folder_settings=", reset)
        self.assertNotIn("self.cambiador_exe=", reset)


if __name__ == "__main__":
    unittest.main()
