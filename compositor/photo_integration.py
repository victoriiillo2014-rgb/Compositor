"""Integración fotográfica conservadora para el acabado de imágenes finales."""
from __future__ import annotations

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat


def integrate_photo_finish(final_image: Image.Image, background_image: Image.Image, strength: float = 0.75) -> Image.Image:
    """Ajusta grano y, si procede, suavidad solo en zonas distintas del fondo.

    No modifica los objetos originales que permanecen iguales al fondo. Si las
    proporciones no coinciden o no se detectan zonas nuevas, devuelve una copia
    intacta. No realiza generación IA ni cambia el color global de la fotografía.
    """
    strength = max(0.0, min(1.0, float(strength)))
    final = ImageOps.exif_transpose(final_image).convert("RGB")
    background = ImageOps.exif_transpose(background_image).convert("RGB")
    if strength == 0.0:
        return final.copy()

    final_ratio = final.width / max(1, final.height)
    background_ratio = background.width / max(1, background.height)
    if abs(final_ratio - background_ratio) / max(final_ratio, background_ratio) > 0.01:
        return final.copy()
    if background.size != final.size:
        background = background.resize(final.size, Image.Resampling.LANCZOS)

    difference = ImageChops.difference(final, background).convert("L")
    mask = difference.point(lambda value: 0 if value < 18 else min(255, (value - 18) * 5))
    mask = mask.filter(ImageFilter.GaussianBlur(radius=1.5))
    if mask.getbbox() is None:
        return final.copy()

    background_detail = ImageChops.difference(
        background, background.filter(ImageFilter.GaussianBlur(radius=1.0))
    ).convert("L")
    final_detail = ImageChops.difference(
        final, final.filter(ImageFilter.GaussianBlur(radius=1.0))
    ).convert("L")
    background_level = ImageStat.Stat(background_detail).stddev[0]
    inserted_level = ImageStat.Stat(final_detail, mask=mask).stddev[0]
    result = final.copy()

    # Si lo insertado está mucho más definido que la foto base, suaviza apenas
    # esa zona. El fondo original queda protegido por la máscara.
    if background_level > 0.1 and inserted_level > background_level * 1.25:
        blur_amount = min(0.22, ((inserted_level / background_level) - 1.0) * 0.12) * strength
        softened = Image.blend(result, result.filter(ImageFilter.GaussianBlur(radius=0.45)), blur_amount)
        result = Image.composite(softened, result, mask)

    # Añade únicamente el grano que falta respecto a la textura de la foto base.
    missing_texture = max(0.0, background_level - inserted_level)
    noise_strength = min(4.0, missing_texture * 0.55) * strength
    if noise_strength >= 0.35:
        noise = Image.effect_noise(result.size, noise_strength).point(
            lambda value: (value - 128) % 256
        ).convert("RGB")
        grained = ImageChops.add_modulo(result, noise)
        result = Image.composite(grained, result, mask)

    return result
