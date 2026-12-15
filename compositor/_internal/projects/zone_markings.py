"""Persistencia y normalización de las zonas seleccionadas en Compositor."""
from __future__ import annotations
import math

def _zone_markings_payload(source):
    """Crea una copia independiente y serializable de las selecciones del fondo."""
    return {
        "contains_mirrors": bool(getattr(source, "contains_mirrors", False)),
        "mirror_zones": _normalize_mirror_zones(getattr(source, "mirror_zones", [])),
        "hand_foot_zones": _normalize_mirror_zones(getattr(source, "hand_foot_zones", [])),
        "interactions_enabled": bool(getattr(source, "interactions_enabled", False)),
        "interaction_zones": _normalize_mirror_zones(getattr(source, "interaction_zones", [])),
    }


def _read_zone_markings(payload):
    """Lee selecciones tanto del bloque actual como de los campos heredados."""
    nested = payload.get("zone_markings")
    nested = nested if isinstance(nested, dict) else {}
    return {
        "contains_mirrors": bool(nested.get("contains_mirrors", payload.get("contains_mirrors", False))),
        "mirror_zones": _normalize_mirror_zones(nested.get("mirror_zones", payload.get("mirror_zones", []))),
        "hand_foot_zones": _normalize_mirror_zones(nested.get("hand_foot_zones", payload.get("hand_foot_zones", []))),
        "interactions_enabled": bool(nested.get("interactions_enabled", payload.get("interactions_enabled", False))),
        "interaction_zones": _normalize_mirror_zones(nested.get("interaction_zones", payload.get("interaction_zones", []))),
    }


def _normalize_mirror_zones(raw_zones):
    """Valida y limita las zonas guardadas al área real de la fotografía."""
    if not isinstance(raw_zones, list):
        return []
    zones = []
    for zone in raw_zones:
        if not isinstance(zone, dict):
            continue
        try:
            x, y, w, h = (float(zone[key]) for key in ("x", "y", "w", "h"))
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not all(math.isfinite(value) for value in (x, y, w, h)) or w <= 0 or h <= 0:
            continue
        # Si la zona ya está dentro de la foto, conservar los valores originales
        # evita introducir ruido de coma flotante al hacer (x + w) - x.
        if x >= 0.0 and y >= 0.0 and x + w <= 1.0 and y + h <= 1.0:
            zones.append({"x": x, "y": y, "w": w, "h": h})
            continue
        left = min(1.0, max(0.0, x))
        top = min(1.0, max(0.0, y))
        right = min(1.0, max(0.0, x + w))
        bottom = min(1.0, max(0.0, y + h))
        if right <= left or bottom <= top:
            continue
        zones.append({"x": left, "y": top, "w": right - left, "h": bottom - top})
    return zones
