"""Reader de diagnóstico: verifica que todos los módulos internos esperados cargan."""
from __future__ import annotations

import importlib
import sys
import traceback
from datetime import datetime
from pathlib import Path

# Registro de módulos funcionales reales de Compositor. El total se obtiene
# siempre de esta lista: nunca se fija un número como 19/19 en la lógica.
EXPECTED_MODULES = (
    "compositor._internal",
    "compositor._internal.dialogs",
    "compositor._internal.dialogs.hair_crop",
    "compositor._internal.dialogs.zone_selection",
    "compositor._internal.editor",
    "compositor._internal.editor.composition_window",
    "compositor._internal.generation",
    "compositor._internal.generation.package_lifecycle",
    "compositor._internal.projects",
    "compositor._internal.projects.zone_markings",
    "compositor._internal.ui",
    "compositor._internal.ui.loading",
    "compositor._internal.utils",
    "compositor._internal.utils.filesystem",
    "compositor.app",
    "compositor.generation_protocol",
    "compositor.image_instructions",
    "compositor.reality_rules",
    "compositor.verification_rules",
)


def load_modules(log_path: str | Path) -> dict:
    """Importa y verifica cada módulo; registra individualmente el resultado."""
    destination = Path(log_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    expected_count = len(EXPECTED_MODULES)
    loaded_count = 0
    records = []
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")

    for module_name in EXPECTED_MODULES:
        try:
            module = importlib.import_module(module_name)
            module_file = getattr(module, "__file__", None)
            module_spec = getattr(module, "__spec__", None)
            # En PyInstaller los módulos pueden residir dentro de PYZ y no
            # tener un archivo físico accesible; su presencia en sys.modules
            # y su spec son la comprobación válida en modo portable.
            if module_name in sys.modules and (module_file or module_spec):
                loaded_count += 1
                origin = module_file or getattr(module_spec, "origin", None) or "cargado en memoria"
                records.append((module_name, "OK", str(origin)))
            else:
                records.append((module_name, "ERROR", "El módulo no figura cargado en el intérprete."))
        except Exception as exc:
            detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            records.append((module_name, "ERROR", detail))

    reader_module = sys.modules.get(__name__)
    reader_ok = reader_module is not None and getattr(reader_module, "load_modules", None) is load_modules
    all_modules_ok = (
        reader_ok
        and loaded_count == expected_count
        and all(state == "OK" for _, state, _ in records)
    )
    lines = [
        f"[{timestamp}] Reader: {'OK' if reader_ok else 'ERROR'}",
        f"Esperados: {expected_count} | Cargados correctamente: {loaded_count}",
    ]
    lines.extend(
        f"{state} | {module_name} | {detail}"
        for module_name, state, detail in records
    )
    lines.append(f"RESULTADO: {'OK' if all_modules_ok else 'ERROR'} ({loaded_count}/{expected_count})")
    with destination.open("a", encoding="utf-8") as log:
        log.write("\n".join(lines) + "\n\n")

    return {
        "reader_ok": reader_ok,
        "modules_ok": all_modules_ok,
        "loaded_count": loaded_count,
        "expected_count": expected_count,
        "records": records,
        "log_path": str(destination),
    }
