"""Pruebas de la separación de instrucciones de Compositor 1.11e."""
import unittest
from pathlib import Path

from compositor.reality_rules import REALITY_RULES
from compositor.verification_rules import VERIFICATION_RULES
from compositor.generation_protocol import GENERATION_PROTOCOL
from compositor.image_instructions import GENERAL_IMAGE_INSTRUCTIONS, TEXT1_VISUAL_INTEGRITY


class InstructionArchitecture111ETests(unittest.TestCase):
    def test_three_instruction_documents_are_independent(self):
        self.assertIn("REALISMO BIOLÓGICO Y ANATÓMICO GENERAL", REALITY_RULES)
        self.assertIn("34. Protocolo global de 11 pasos", REALITY_RULES)
        self.assertIn("35. GEOMETRÍA GENERAL", VERIFICATION_RULES)
        self.assertIn("104. AUDITORÍA", VERIFICATION_RULES)
        self.assertIn("Secuencia global obligatoria de análisis y generación", GENERATION_PROTOCOL)
        self.assertIn("11 pasos", GENERATION_PROTOCOL)

    def test_legacy_imports_remain_compatible(self):
        self.assertEqual(GENERAL_IMAGE_INSTRUCTIONS, GENERATION_PROTOCOL)
        self.assertIn(REALITY_RULES, TEXT1_VISUAL_INTEGRITY)
        self.assertIn(VERIFICATION_RULES, TEXT1_VISUAL_INTEGRITY)

    def test_generation_package_writes_three_rule_files(self):
        source = Path("compositor/app.py").read_text(encoding="utf-8")
        for name in (
            "00_REALITY_RULES_ANATOMIA.txt",
            "01_VERIFICACION_INTEGRIDAD_VISUAL.txt",
            "02_PROTOCOLO_GENERACION_11_PASOS.txt",
        ):
            self.assertIn(name, source)


if __name__ == "__main__":
    unittest.main()
