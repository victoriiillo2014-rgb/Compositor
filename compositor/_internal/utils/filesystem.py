"""Pequeñas utilidades de nombres y rutas locales."""
from __future__ import annotations
import re


def safe_design_suffix(value: str) -> str:
    """Limpia el sufijo opcional del nombre de un diseño sin alterar su contenido."""
    if not value:
        return ""
    return re.sub(r'[<>:"/\\|?*]+', "_", str(value)).strip(" .")
