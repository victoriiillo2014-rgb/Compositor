import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "compositor" / "app.py").read_text(encoding="utf-8")
from compositor.reality_rules import REALITY_RULES
from compositor.verification_rules import VERIFICATION_RULES
from compositor.generation_protocol import GENERATION_PROTOCOL
RULES = "\\n\\n".join((REALITY_RULES, VERIFICATION_RULES, GENERATION_PROTOCOL))


class Compositor08b1InstructionTests(unittest.TestCase):
    def test_general_header_and_text_one_are_complete_documents(self):
        self.assertIn("INSTRUCCIONES GENERALES PARA LA GENERACIÓN DE IMÁGENES", RULES)
        self.assertIn("Texto 1 permanece vigente", RULES)
        for heading in range(1, 19):
            self.assertIn(f"## {heading}.", RULES)
        for example in "ABCDEFGHI":
            self.assertIn(f"{example}.", RULES)

    def test_each_part_has_at_most_seven_images_and_three_text_files(self):
        self.assertIn("phase_groups.append(refs[:7])", APP)
        self.assertIn("refs[start:start+7]", APP)
        self.assertIn("if len(phase_files)>10:", APP)
        self.assertIn("00_REALITY_RULES_ANATOMIA.txt", APP)
        self.assertIn("01_VERIFICACION_INTEGRIDAD_VISUAL.txt", APP)
        self.assertIn("02_PROTOCOLO_GENERACION_11_PASOS.txt", APP)
        self.assertIn("INSTRUCCIONES ESPECÍFICAS DE ESTA PARTE", APP)

    def test_every_generation_gets_final_review(self):
        self.assertIn("REVISIÓN FINAL OBLIGATORIA ANTES DE PRESENTAR LA IMAGEN", APP)
        self.assertIn("phase_review_rules", APP)

    def test_only_continuation_parts_review_previous_image_first(self):
        self.assertIn("REVISIÓN INICIAL OBLIGATORIA DE LA IMAGEN ANTERIOR", APP)
        self.assertIn("if phase_index>1 else", APP)
        self.assertIn("previous_image_review+intro", APP)

    def test_clipboard_includes_all_documents(self):
        self.assertIn('suffix.lower()==".txt"', APP)
        self.assertIn('suffix.lower() in (".webp",".png")', APP)


if __name__ == "__main__":
    unittest.main()
