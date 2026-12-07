"""Rutas locales, paquetes de modelos y preferencias de interfaz."""
import json
import os
from datetime import datetime
from pathlib import Path

from .constantes import CONFIG_FILE, CHECK_DEFAULTS, BODY_ADJUSTMENT_DEFAULTS


def app_folder():
    """Carpeta del EXE o, si se ejecuta desde Python, carpeta de app.py."""
    import sys
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def default_directories():
    models_dir = app_folder() / "Modelos"
    models_dir.mkdir(parents=True, exist_ok=True)
    # Ruta común y neutra para cualquier usuario de Windows.
    documents_dir = Path.home() / "Documents"
    if not documents_dir.is_dir():
        documents_dir = Path.home() / "Documentos"
    images_dir = documents_dir / "Imagenes"
    images_dir.mkdir(parents=True, exist_ok=True)
    return {"prompts": str(models_dir), "imagenes": str(images_dir)}


def _same_path(first, second):
    try:
        return Path(first).expanduser().resolve() == Path(second).expanduser().resolve()
    except (OSError, TypeError, ValueError):
        return False


def create_model_package(cfg=None):
    """Crea un paquete con fotos y prompt en el directorio de salida elegido."""
    directories = (cfg or {}).get("directorios", {})
    output_root = Path(directories.get("prompts") or default_directories()["prompts"]).expanduser()
    output_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    package_dir = output_root / stamp
    counter = 2
    while package_dir.exists():
        package_dir = output_root / f"{stamp}_{counter}"
        counter += 1
    package_dir.mkdir(parents=True, exist_ok=False)
    return package_dir


def load_config():
    """Carga preferencias conocidas; la Independiente puede iniciar con memoria vacía."""
    clean_independent = os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO") == "1"
    defaults = (
        {key: False for key in CHECK_DEFAULTS}
        if clean_independent else dict(CHECK_DEFAULTS)
    )
    dirs = default_directories()
    # La versión Vic migra únicamente las preferencias antiguas conocidas a
    # su archivo propio. El archivo legado se conserva intacto como respaldo.
    if os.environ.get("CAMBIADOR_VIC_MIGRATION") == "1" and not CONFIG_FILE.exists():
        legacy_file = Path.home() / ".transformador_chroma.json"
        try:
            legacy_data = json.loads(legacy_file.read_text(encoding="utf-8"))
            if not isinstance(legacy_data, dict):
                raise ValueError("El archivo de configuración antiguo no contiene un objeto.")
            legacy_adjustments = legacy_data.get("ajustes", {})
            if not isinstance(legacy_adjustments, dict):
                legacy_adjustments = {}
            legacy_adjustments = dict(legacy_adjustments)
            legacy_defaults = legacy_data.get("ajustes_iniciales", {})
            if not isinstance(legacy_defaults, dict):
                legacy_defaults = {}
            defaults.update({key: bool(legacy_defaults.get(key, value)) for key, value in defaults.items()})
            if not legacy_data.get("ajustes_cuerpo_neutros_v1", False):
                legacy_adjustments.update(BODY_ADJUSTMENT_DEFAULTS)
            legacy_dirs = legacy_data.get("directorios", {})
            if not isinstance(legacy_dirs, dict):
                legacy_dirs = {}
            # Mantener las carpetas que el usuario había elegido en 1.05.
            # Solo migrar una ruta predeterminada antigua a la nueva ruta común.
            saved_images = legacy_dirs.get("imagenes")
            legacy_default_images = (Path.home() / "Pictures", Path.home())
            if saved_images and any(_same_path(saved_images, old_path) for old_path in legacy_default_images):
                legacy_dirs = dict(legacy_dirs)
                legacy_dirs["imagenes"] = dirs["imagenes"]
            dirs.update({key: str(legacy_dirs.get(key) or value) for key, value in dirs.items()})
            migrated = {
                "ajustes": legacy_adjustments,
                "ajustes_iniciales": defaults,
                "directorios": dirs,
                "ajustes_cuerpo_neutros_v1": True,
                "vic_config_migrated_v1": True,
            }
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.write_text(json.dumps(migrated, ensure_ascii=False, indent=2), encoding="utf-8")
            return migrated
        except (OSError, ValueError, TypeError):
            # Si no existe o no se puede leer el archivo antiguo, continúa
            # con los valores predeterminados sin modificar el original.
            pass
    try:
        data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        # La primera ejecución de la Independiente limpia solo las preferencias.
        # Conserva las carpetas que ya estaban elegidas en esta instalación.
        if clean_independent and not data.get("independiente_memoria_limpia_v1", False):
            stored_dirs = data.get("directorios", {})
            dirs.update({key: str(stored_dirs.get(key) or value) for key, value in dirs.items()})
            clean = {
                "ajustes": {},
                "ajustes_iniciales": defaults,
                "directorios": dirs,
                "ajustes_cuerpo_neutros_v1": True,
                "independiente_memoria_limpia_v1": True,
            }
            CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
            return clean

        stored_defaults = data.get("ajustes_iniciales", {})
        stored_adjustments = data.get("ajustes", {})
        if not data.get("ajustes_cuerpo_neutros_v1", False):
            stored_adjustments.update(BODY_ADJUSTMENT_DEFAULTS)
        defaults.update({key: bool(stored_defaults.get(key, value)) for key, value in defaults.items()})
        stored_dirs = data.get("directorios", {})

        # Migrar solo la antigua ruta predeterminada de Windows (Pictures o
        # la carpeta personal usada como fallback). Las carpetas elegidas por
        # el usuario se conservan sin cambios.
        legacy_default_images = (
            Path.home() / "Pictures",
            Path.home(),
        )
        saved_images = stored_dirs.get("imagenes")
        if saved_images and any(_same_path(saved_images, old_path) for old_path in legacy_default_images):
            stored_dirs = dict(stored_dirs)
            stored_dirs["imagenes"] = dirs["imagenes"]

        dirs.update({key: str(stored_dirs.get(key) or value) for key, value in dirs.items()})
        clean = {
            "ajustes": stored_adjustments,
            "ajustes_iniciales": defaults,
            "directorios": dirs,
            "ajustes_cuerpo_neutros_v1": True,
        }
        if clean_independent:
            clean["independiente_memoria_limpia_v1"] = True
        CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
        return clean
    except Exception:
        clean = {
            "ajustes": {},
            "ajustes_iniciales": defaults,
            "directorios": dirs,
            "ajustes_cuerpo_neutros_v1": True,
        }
        if clean_independent:
            clean["independiente_memoria_limpia_v1"] = True
        # El primer arranque independiente guarda una marca para no vaciar
        # de nuevo las preferencias que el usuario configure posteriormente.
        if clean_independent:
            try:
                CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
                CONFIG_FILE.write_text(json.dumps(clean, ensure_ascii=False), encoding="utf-8")
            except OSError:
                pass
        return clean


def save_config(cfg):
    """Guarda la configuración de forma atómica y comunica si se pudo completar."""
    # El booleano permite al asistente impedir el avance si el disco rechaza el guardado.
    temporary_file = CONFIG_FILE.with_name(CONFIG_FILE.name + ".tmp")
    try:
        clean = {
            "ajustes": cfg.get("ajustes", {}),
            "ajustes_iniciales": cfg.get("ajustes_iniciales", {}),
            "directorios": cfg.get("directorios", default_directories()),
            "ajustes_cuerpo_neutros_v1": bool(cfg.get("ajustes_cuerpo_neutros_v1", True)),
        }
        if "independiente_memoria_limpia_v1" in cfg:
            clean["independiente_memoria_limpia_v1"] = bool(cfg["independiente_memoria_limpia_v1"])
        temporary_file.write_text(
            json.dumps(clean, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary_file.replace(CONFIG_FILE)
        return True
    except Exception:
        try:
            temporary_file.unlink(missing_ok=True)
        except OSError:
            pass
        return False
