"""Entrada de la versión habitual Vic, basada íntegramente en 1.06a.

Usa un archivo de preferencias Vic separado y migra los ajustes conocidos
una sola vez desde la configuración anterior, sin borrarla ni resetearla.
"""
import os
from pathlib import Path
import sys

# Forzar el archivo Vic incluso si el proceso heredó otra variable de entorno.
# Así nunca se escribe sobre el archivo de preferencias 1.05 original.
os.environ["CAMBIADOR_CONFIG_FILE"] = str(
    Path.home() / ".cambiador_chroma_vic.json"
)
os.environ["CAMBIADOR_VIC_MIGRATION"] = "1"

import app


if __name__ == "__main__":
    try:
        application = app.App()
        application.report_callback_exception = app._report_startup_error
        application.mainloop()
    except Exception:
        app._report_startup_error(*sys.exc_info())
