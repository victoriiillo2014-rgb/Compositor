from pathlib import Path
import unittest


class FirstRunWizardStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (
            Path(__file__).resolve().parents[1] / "cambiador" / "bienvenida.py"
        ).read_text(encoding="utf-8")

    def test_navigation_has_a_dedicated_fixed_grid_row(self):
        self.assertIn("outer.rowconfigure(3, weight=1)", self.source)
        self.assertIn('buttons.grid(row=4, column=0, sticky="ew"', self.source)
        self.assertIn('next_button = ttk.Button(buttons, text="Continuar", width=16)', self.source)
        self.assertNotIn('buttons.pack(side="bottom"', self.source)

    def test_final_wizard_page_uses_accept_label(self):
        self.assertIn('next_button.configure(text="Aceptar")', self.source)

    def test_directories_and_settings_must_save_before_advancing(self):
        self.assertIn("if not save_directories():", self.source)
        self.assertIn("if not save_quick_settings():", self.source)
        self.assertIn("_bind_settings_wheel(settings_inner)", self.source)

    def test_first_run_cannot_be_closed_with_window_close_button(self):
        self.assertIn('(lambda: None) if first_run else win.destroy', self.source)


if __name__ == "__main__":
    unittest.main()
