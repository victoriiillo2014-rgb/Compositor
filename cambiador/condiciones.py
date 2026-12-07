"""Pantalla de aceptación de condiciones de uso de Cambiador."""
import json
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

TERMS_VERSION = "1.0"
TERMS_FILE = Path.home() / ".cambiador_condiciones.json"

TERMS_TEXT = """FINALIDAD DE USO Y LIMITACIONES DE GENERACIÓN

Finalidad de uso

Esta aplicación es una herramienta diseñada para simular cómo quedarían diferentes prendas de vestir, peinados, maquillajes, accesorios y otros elementos estéticos sobre una fotografía base.

Usos no permitidos

La aplicación no está diseñada ni destinada a crear contenido sexual o pornográfico, ni contenido que involucre directamente a menores de edad.

Uso de fotografías

La aplicación no proporciona fotografías. Todas las imágenes deben ser aportadas por el usuario.

La fotografía base deberá ser propia o contar con el consentimiento de la persona que aparece en ella. Para las fotografías adicionales utilizadas como referencias, el usuario deberá disponer de los permisos necesarios o asegurarse de que su utilización sea legal.

Funcionamiento y responsabilidad

Cambiador es una herramienta que genera prompts e instrucciones a partir de las opciones y preferencias seleccionadas por el usuario, para posteriormente utilizarlos en servicios de inteligencia artificial externos.

La aplicación está diseñada para contextualizar correctamente las fotografías y los elementos seleccionados, indicando su finalidad estética, de vestuario o personalización de imagen. El objetivo es evitar interpretaciones erróneas que puedan provocar que una solicitud legítima sea considerada contenido inapropiado y, como consecuencia, se bloquee o rechace su generación.

No obstante, el diseñador no controla los sistemas de interpretación y moderación de las IA externas ni puede garantizar que sus criterios coincidan con el contexto real de cada solicitud. Por tanto, no se responsabiliza de posibles bloqueos, rechazos, advertencias, clasificaciones de contenido o resultados que dichos servicios puedan producir, incluso cuando la solicitud tenga una finalidad legítima y no pretenda generar contenido inapropiado.

El diseñador tampoco se responsabiliza del uso indebido o malintencionado que los usuarios hagan de la aplicación, ni de las instrucciones que decidan introducir o de los contenidos que soliciten generar. El usuario es responsable del uso que haga de la herramienta y de los resultados que obtenga mediante los servicios externos.

Recordatorio

Utiliza esta aplicación exclusivamente para la finalidad para la que ha sido creada. Haz un uso responsable y evita cualquier utilización ilícita, perjudicial o contraria a estas condiciones.
"""


def accept_current_terms():
    """Registra la aceptación de la versión actual de las condiciones."""
    try:
        TERMS_FILE.write_text(
            json.dumps(
                {"accepted": True, "version": TERMS_VERSION},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return True
    except OSError:
        return False


def _accepted_current_version():
    try:
        data = json.loads(TERMS_FILE.read_text(encoding="utf-8"))
        return data.get("accepted") is True and data.get("version") == TERMS_VERSION
    except (OSError, ValueError, TypeError):
        return False


def require_acceptance(root):
    """Bloquea el acceso hasta leer el documento y aceptar expresamente su versión."""
    if _accepted_current_version():
        return

    # Mantener visible la ventana principal detrás del aviso. El grab modal
    # bloquea su uso hasta que el usuario acepte las condiciones.
    first = tk.Toplevel(root)
    first.title("CONDICIONES DE USO DE CAMBIADOR")
    first.resizable(False, False)
    first.transient(root)
    first.protocol("WM_DELETE_WINDOW", root.destroy)
    first.columnconfigure(0, weight=1)

    ttk.Label(
        first,
        text="Antes de utilizar la aplicación, debes leer y aceptar las condiciones de uso.",
        wraplength=480,
        justify="left",
    ).grid(row=0, column=0, padx=20, pady=(20, 14), sticky="w")

    read_button = ttk.Button(first, text="LEER CONDICIONES")
    read_button.grid(row=1, column=0, padx=20, pady=5, sticky="ew")

    accepted = tk.BooleanVar(value=False)
    accept_check = ttk.Checkbutton(
        first, text="He leído y acepto las condiciones de uso",
        variable=accepted, state="disabled",
    )
    accept_check.grid(row=2, column=0, padx=20, pady=(12, 5), sticky="w")

    buttons = ttk.Frame(first)
    buttons.grid(row=3, column=0, padx=20, pady=(12, 20), sticky="e")

    accept_button = ttk.Button(buttons, text="ACEPTAR Y CONTINUAR", state="disabled")
    accept_button.pack(side="right", padx=(8, 0))

    def exit_app():
        first.destroy()
        root.destroy()

    ttk.Button(buttons, text="SALIR", command=exit_app).pack(side="right")

    def read_conditions():
        reader = tk.Toplevel(first)
        reader.title("Condiciones de uso de Cambiador")
        reader.geometry("760x650")
        reader.minsize(560, 420)
        reader.transient(first)
        reader.grab_set()
        reader.columnconfigure(0, weight=1)
        reader.rowconfigure(0, weight=1)

        area = ttk.Frame(reader)
        area.grid(row=0, column=0, padx=12, pady=12, sticky="nsew")
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)

        viewer = tk.Text(area, wrap="word", padx=12, pady=10, font=("Segoe UI", 10))
        scroll = ttk.Scrollbar(area, orient="vertical")
        viewer.configure(yscrollcommand=scroll.set)
        viewer.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        scroll.configure(command=lambda *args: (viewer.yview(*args), reader.after_idle(check_end)))
        viewer.insert("1.0", TERMS_TEXT)
        viewer.configure(state="disabled")

        close_button = ttk.Button(reader, text="VOLVER", state="disabled")
        close_button.grid(row=1, column=0, padx=12, pady=(0, 12), sticky="e")

        def check_end(_event=None):
            try:
                if viewer.yview()[1] >= 0.999:
                    close_button.configure(state="normal")
            except tk.TclError:
                pass

        viewer.bind("<MouseWheel>", lambda _e: reader.after_idle(check_end))
        viewer.bind("<Button-4>", lambda _e: reader.after_idle(check_end))
        viewer.bind("<Button-5>", lambda _e: reader.after_idle(check_end))
        viewer.bind("<KeyRelease>", lambda _e: reader.after_idle(check_end))
        close_button.configure(command=reader.destroy)
        reader.protocol("WM_DELETE_WINDOW", lambda: None)
        reader.bind("<Escape>", lambda _e: close_button.invoke() if str(close_button["state"]) == "normal" else None)
        reader.after(100, check_end)

        def finished():
            reader.destroy()
            accept_check.configure(state="normal")
        close_button.configure(command=finished)

    def toggle_accept(*_):
        accept_button.configure(state="normal" if accepted.get() else "disabled")

    def save_acceptance():
        try:
            TERMS_FILE.write_text(
                json.dumps(
                    {"accepted": True, "version": TERMS_VERSION},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        except OSError as exc:
            messagebox.showerror(
                "No se pudo guardar la aceptación",
                f"No se ha podido guardar la aceptación de las condiciones. La aplicación seguirá bloqueada.\\n\\nDetalle: {exc}",
                parent=first,
            )
            return
        first.destroy()
        root.deiconify()
        root.lift()
        root.focus_force()
        try:
            root.state("zoomed")
        except tk.TclError:
            pass

    read_button.configure(command=read_conditions)
    accepted.trace_add("write", toggle_accept)
    accept_button.configure(command=save_acceptance)
    first.update_idletasks()
    width, height = first.winfo_reqwidth(), first.winfo_reqheight()
    x = max(0, (first.winfo_screenwidth() - width) // 2)
    y = max(0, (first.winfo_screenheight() - height) // 2)
    first.geometry(f"+{x}+{y}")
    first.lift()
    first.focus_force()
    first.grab_set()
