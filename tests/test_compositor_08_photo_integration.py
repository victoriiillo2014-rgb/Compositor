import unittest
from PIL import Image, ImageChops, ImageDraw

from compositor.photo_integration import integrate_photo_finish


class PhotoIntegrationTests(unittest.TestCase):
    def test_only_changed_regions_receive_photographic_finish(self):
        background = Image.effect_noise((128, 128), 16).convert("RGB")
        final = background.copy()
        ImageDraw.Draw(final).rectangle((38, 38, 90, 90), fill=(120, 80, 60))

        result = integrate_photo_finish(final, background)

        self.assertEqual(result.size, final.size)
        # A clearly unchanged corner remains byte-for-byte unchanged.
        self.assertEqual(
            ImageChops.difference(result.crop((0, 0, 20, 20)),
                                  final.crop((0, 0, 20, 20))).getbbox(),
            None,
        )
        # The inserted area receives a subtle treatment.
        self.assertIsNotNone(
            ImageChops.difference(result.crop((48, 48, 80, 80)),
                                  final.crop((48, 48, 80, 80))).getbbox()
        )

    def test_aspect_ratio_mismatch_leaves_image_untouched(self):
        final = Image.new("RGB", (100, 100), (100, 100, 100))
        background = Image.new("RGB", (200, 100), (120, 120, 120))
        result = integrate_photo_finish(final, background)
        self.assertIsNone(ImageChops.difference(result, final).getbbox())

    def test_identical_images_are_not_processed(self):
        image = Image.effect_noise((64, 64), 12).convert("RGB")
        result = integrate_photo_finish(image, image)
        self.assertIsNone(ImageChops.difference(result, image).getbbox())


if __name__ == "__main__":
    unittest.main()
