"""Punto de entrada exclusivo de la instalación independiente 1.06a.

Usa el archivo de configuración de la Independiente y vacía las preferencias
antiguas una sola vez, conservando las carpetas seleccionadas. Las preferencias se guardan normalmente
a partir de ese primer inicio.
"""
import os
from pathlib import Path
import sys

os.environ.setdefault(
    "CAMBIADOR_CONFIG_FILE",
    str(Path.home() / ".cambiador_chroma_106a.json"),
)
os.environ["CAMBIADOR_INDEPENDIENTE_LIMPIO"] = "1"

import app


if __name__ == "__main__":
    try:
        application = app.App()
        application.report_callback_exception = app._report_startup_error
        application.mainloop()
    except Exception:
        app._report_startup_error(*sys.exc_info())
