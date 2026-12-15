"""Gestión segura del ciclo de vida de paquetes temporales de generación."""
from __future__ import annotations
from pathlib import Path
import shutil


def cleanup_generation_package(app) -> None:
    raw = getattr(app, "_last_generation_package", None)
    if not raw:
        return
    path = Path(raw)
    try:
        if path.exists() and path.is_dir() and path.parent.resolve() == app.compositions_dir.resolve():
            shutil.rmtree(path)
    except Exception as exc:
        if hasattr(app, "status"):
            app.status.configure(text=f"No se pudo limpiar la carpeta temporal: {exc}")
    app._last_generation_package = None
    app._last_generation_phases = []
    app._generation_phase_count = 0
