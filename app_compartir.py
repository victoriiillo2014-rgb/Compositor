"""Punto de entrada para el paquete destinado a compartir.

A diferencia de la instalación independiente del propietario, esta copia
muestra el asistente completo en el primer arranque de cada carpeta instalada
y mantiene una configuración separada de la instalación independiente.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault(
    "CAMBIADOR_CONFIG_FILE",
    str(Path.home() / ".cambiador_chroma_106a_compartir.json"),
)

import app
from cambiador.bienvenida import show_first_run


if __name__ == "__main__":
    try:
        application = app.App()
        application.report_callback_exception = app._report_startup_error
        show_first_run(application)
        application.mainloop()
    except Exception:
        app._report_startup_error(*sys.exc_info())
