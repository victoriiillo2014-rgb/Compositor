import unittest
from pathlib import Path


class TestPhotoFinishIntegrationInstructions(unittest.TestCase):
    def test_base_photo_finish_is_analyzed_during_initial_scene_analysis(self):
        from compositor.generation_protocol import GENERATION_PROTOCOL
        text = GENERATION_PROTOCOL
        self.assertIn("acabado fotográfico real del fondo", text)
        self.assertIn("grano de película o ruido digital", text)
        self.assertIn("profundidad de campo", text)

    def test_inserted_people_must_match_base_photo_finish(self):
        from compositor.generation_protocol import GENERATION_PROTOCOL
        text = GENERATION_PROTOCOL
        self.assertIn("mismo acabado fotográfico observado en el fondo", text)
        self.assertIn("ajusta únicamente el acabado fotográfico de la persona", text)
        self.assertIn("sin cambiar identidad, rasgos, anatomía, pose, ropa, accesorios ni contenido", text)

    def test_specific_verification_is_part_of_final_generation_check(self):
        from compositor.generation_protocol import GENERATION_PROTOCOL
        text = GENERATION_PROTOCOL
        self.assertIn("Verificación específica de integración fotográfica", text)
        self.assertIn("Repetir esta comprobación después de cada corrección", text)


if __name__ == "__main__":
    unittest.main()
