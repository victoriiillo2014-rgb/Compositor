"""Asistente de primer arranque y acceso directo a las instrucciones."""
import tkinter as tk
import ctypes
from ctypes import wintypes
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .configuracion import app_folder, save_config
from .constantes import CHECK_OPTIONS
from .condiciones import accept_current_terms, TERMS_TEXT


WELCOME_MARKER = ".cambiador_primer_arranque_completado"

CHECK_HELP = {
    "sin_bulto": "Suaviza la silueta de esa zona cuando se solicita, evitando volumen visible.",
    "maquillaje_natural": "Aplica un acabado de maquillaje natural cuando encaja con la transformación solicitada.",
    "sin_vello": "Elimina el vello visible de brazos y piernas.",
    "hombros": "Permite estrechar visualmente los hombros cuando se solicita.",
    "sin_vello_facial": "Elimina barba, bigote, perilla y sombra de vello facial.",
    "piel_suave": "Unifica el aspecto de la piel y suaviza pequeñas irregularidades sin borrar sus rasgos naturales.",
    "importar_sonrisa": "Toma la sonrisa de la referencia de pose, respetando la expresión visible.",
    "importar_mirada": "Toma la dirección de la mirada de la referencia de pose.",
    "importar_inclinacion_actitud": "Toma la inclinación de cabeza y la actitud corporal de la referencia de pose.",
    "importar_cejas": "Toma la expresión de las cejas de la referencia de pose.",
    "importar_apertura_ojos": "Toma la apertura de los ojos de la referencia de pose y conserva las gafas que ya aparezcan en la foto base.",
    "importar_mejillas": "Toma la expresión de las mejillas de la referencia de pose.",
}


def _marker_path():
    return app_folder() / WELCOME_MARKER


def _monitor_bounds(window):
    """Límites del monitor donde está la ventana; usa la API de Windows si existe."""
    try:
        class RECT(ctypes.Structure):
            _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG),
                        ("right", wintypes.LONG), ("bottom", wintypes.LONG)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT),
                        ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]

        hwnd = wintypes.HWND(int(window.winfo_id()))
        user32 = ctypes.windll.user32
        user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        user32.MonitorFromWindow.restype = ctypes.c_void_p
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
        user32.GetMonitorInfoW.restype = wintypes.BOOL
        monitor = user32.MonitorFromWindow(hwnd, 2)
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if monitor and user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            r = info.rcWork
            return r.left, r.top, r.right - r.left, r.bottom - r.top
    except Exception:
        pass
    return (window.winfo_vrootx(), window.winfo_vrooty(),
            window.winfo_vrootwidth(), window.winfo_vrootheight())


def show_first_run(app):
    """Muestra el asistente solo cuando todavía no se ha completado."""
    if _marker_path().exists():
        app.deiconify()
        return
    _show_wizard(app, first_run=True, start_page=0)


def show_relearn_instructions(app):
    """Abre directamente el tutorial, sin repetir la configuración inicial."""
    _show_wizard(app, first_run=False, start_page=4)


def _show_wizard(app, first_run, start_page):
    win = tk.Toplevel(app)
    win.title("Bienvenido a Cambiador" if first_run else "Instrucciones de Cambiador")
    win.geometry("820x700")
    win.minsize(680, 560)
    if not first_run:
        win.transient(app)
    # Durante el primer arranque no se puede cerrar el asistente por la X.
    win.protocol("WM_DELETE_WINDOW", (lambda: None) if first_run else win.destroy)

    outer = ttk.Frame(win, padding=18)
    outer.pack(fill="both", expand=True)
    outer.columnconfigure(0, weight=1)
    outer.rowconfigure(3, weight=1)
    heading = ttk.Label(outer, text="", font=("Segoe UI", 16, "bold"))
    heading.grid(row=0, column=0, sticky="w", pady=(0, 8))
    intro = ttk.Label(outer, text="", wraplength=760, justify="left")
    intro.grid(row=1, column=0, sticky="ew", pady=(0, 8))

    # Panel de directorios
    directories = ttk.LabelFrame(outer, text="Carpetas de trabajo", padding=10)
    directories.columnconfigure(0, weight=1)
    saved_dirs = app.cfg.get("directorios", {})
    default_models = app_folder() / "Modelos"
    default_models.mkdir(parents=True, exist_ok=True)
    default_images = Path.home() / "Pictures"
    if not default_images.is_dir():
        default_images = Path.home()
    prompts_var = tk.StringVar(master=win, value=saved_dirs.get("prompts", str(default_models)))
    images_var = tk.StringVar(master=win, value=saved_dirs.get("imagenes", str(default_images)))

    def directory_row(parent, row, label, variable, choose_title):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=(5, 2))
        line = ttk.Frame(parent)
        line.grid(row=row + 1, column=0, sticky="ew", pady=(0, 5))
        line.columnconfigure(0, weight=1)
        ttk.Entry(line, textvariable=variable).grid(row=0, column=0, sticky="ew")
        def browse():
            selected = filedialog.askdirectory(
                parent=win, title=choose_title,
                initialdir=variable.get() if Path(variable.get()).is_dir() else str(Path.home()),
                mustexist=True,
            )
            if selected:
                variable.set(selected)
        ttk.Button(line, text="Examinar…", command=browse).grid(row=0, column=1, padx=(8, 0))

    directory_row(directories, 0, "Carpeta para guardar los prompts y paquetes generados (Modelos):", prompts_var, "Elegir carpeta para guardar los prompts")
    directory_row(directories, 2, "Carpeta predeterminada para buscar e importar imágenes:", images_var, "Elegir carpeta de imágenes")

    settings_frame = ttk.LabelFrame(outer, text="Ajustes rápidos", padding=10)
    settings_canvas = tk.Canvas(settings_frame, highlightthickness=0, height=285)
    settings_inner = ttk.Frame(settings_canvas)
    settings_window = settings_canvas.create_window((0, 0), window=settings_inner, anchor="nw")
    settings_inner.bind("<Configure>", lambda _e: settings_canvas.configure(scrollregion=settings_canvas.bbox("all")))
    settings_canvas.bind("<Configure>", lambda e: settings_canvas.itemconfigure(settings_window, width=e.width))
    settings_canvas.pack(fill="both", expand=True)

    settings_vars = {}
    for key, label in CHECK_OPTIONS:
        # En el primer arranque todas las opciones parten desmarcadas.
        settings_vars[key] = tk.BooleanVar(master=win, value=False)

    text_frame = ttk.Frame(outer)
    text_frame.rowconfigure(0, weight=1)
    text_frame.columnconfigure(0, weight=1)
    viewer = tk.Text(text_frame, wrap="word", padx=12, pady=10, font=("Segoe UI", 10))
    viewer.grid(row=0, column=0, sticky="nsew")

    def scroll_viewer(event):
        if getattr(event, "num", None) == 4:
            viewer.yview_scroll(-3, "units")
        elif getattr(event, "num", None) == 5:
            viewer.yview_scroll(3, "units")
        elif getattr(event, "delta", 0):
            viewer.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    viewer.bind("<MouseWheel>", scroll_viewer)
    viewer.bind("<Button-4>", scroll_viewer)
    viewer.bind("<Button-5>", scroll_viewer)

    # La navegación ocupa una fila fija de la cuadrícula: nunca compite por
    # espacio con el visor, los directorios o los ajustes.
    text_frame.grid(row=3, column=0, sticky="nsew")
    buttons = ttk.Frame(outer)
    buttons.grid(row=4, column=0, sticky="ew", pady=(14, 0))
    back_button = ttk.Button(buttons, text="Atrás", width=14)
    back_button.pack(side="left")
    terms_button = ttk.Button(buttons, text="Abrir condiciones", width=20)
    terms_button.pack(side="left", padx=(8, 0))
    terms_button.pack_forget()
    next_button = ttk.Button(buttons, text="Continuar", width=16)
    next_button.pack(side="right")

    state = {"page": start_page, "part": 1}
    terms_accepted = {"value": False}

    welcome_text = (
        "¡Bienvenido/a a Cambiador!\n\n"
        "Todo empezó con una idea muy sencilla: hacer la pose típica de Sheldon "
        "presentando «Diversión con banderas». Me llamo Victor Ortiz y nunca imaginé "
        "que aquella ocurrencia acabaría convirtiéndose en esta aplicación.\n\n"
        "Cambiador ha sido desarrollado por Victor Ortiz, con cariño y con la ayuda "
        "de distintas herramientas de inteligencia artificial.\n\n"
        "Cambiador prepara fotografías de referencia y organiza las instrucciones que "
        "después utilizarás en una inteligencia artificial externa para transformar imágenes.\n\n"
        "Para generar imágenes necesitarás conexión a Internet y una cuenta activa de "
        "Google/Gemini o ChatGPT en tu navegador.\n\n"
        "Pulsa «Continuar» para leer las condiciones de uso y configurar la aplicación."
    )
    tutorial_a = (
        "1. ELIGE LA FOTOGRAFÍA DE PARTIDA\n\n"
        "En la primera casilla es obligatorio subir una fotografía de referencia. Es la "
        "imagen que Cambiador utilizará como punto de partida para realizar la transformación.\n\n"
        "Preferiblemente, utiliza una fotografía en la que lleves un mono de un solo color. "
        "Esto facilita la identificación de los rasgos físicos y la conservación de la apariencia "
        "de la persona de la fotografía original.\n\n"
        "2. AÑADE TUS MODELOS DE REFERENCIA\n\n"
        "Una vez seleccionada la fotografía inicial, puedes añadir modelos de referencia "
        "en las distintas casillas disponibles: pelo, ropa, pose, uñas, accesorios y otros "
        "elementos que quieras incorporar o modificar.\n\n"
        "3. SIGUE PERSONALIZANDO\n\n"
        "Si bajas por la pantalla encontrarás más opciones de personalización que te "
        "permitirán ajustar el resultado a tu gusto. Puedes combinar las referencias y "
        "las opciones disponibles para conseguir una transformación más completa."
    )
    tutorial_b = (
        "4. PULSA «GENERAR»\n\n"
        "Cuando hayas terminado de seleccionar la fotografía, las referencias y las "
        "opciones de personalización, pulsa el botón «Generar», situado en la parte superior.\n\n"
        "SI HAS UTILIZADO POCAS FOTOGRAFÍAS\n\n"
        "Aparecerá una ventana para confirmar el proceso. Al aceptarla, se abrirá una "
        "carpeta con el paquete preparado. El contenido se copiará al portapapeles: entra "
        "en la IA que prefieras y pulsa Ctrl + V. Comprueba que las fotografías aparecen "
        "adjuntas junto al mensaje y envía la consulta.\n\n"
        "SI HAS UTILIZADO MUCHAS FOTOGRAFÍAS\n\n"
        "Cambiador dividirá el trabajo en tantas partes como sean necesarias. Cada parte "
        "contendrá un máximo de 9 fotografías, contando la imagen base.\n\n"
        "Pulsa «Copiar parte 1», pega el contenido en la IA y envía la consulta. Después "
        "vuelve a Cambiador, pulsa «Copiar parte 2» y repite el proceso. Continúa con las "
        "siguientes partes si las hay, siempre en orden y dentro de la misma conversación. "
        "En las partes posteriores, la IA debe continuar a partir de la última imagen que "
        "haya generado, conservando lo conseguido en la fase anterior; no vuelvas a empezar "
        "desde la fotografía original.\n\n"
        "Cambiador mantiene cada bloque de instrucciones unido a su fotografía de referencia "
        "y respeta el orden de los bloques, para que no tengas que ordenarlos manualmente.\n\n"
        "¡Y eso es todo! Al pulsar «Aceptar», entrarás en la pantalla principal."
    )

    def _bind_settings_wheel(widget):
        """Activa la rueda del ratón sobre el panel y todos sus controles."""
        def on_mousewheel(event):
            if getattr(event, "num", None) == 4:
                settings_canvas.yview_scroll(-3, "units")
            elif getattr(event, "num", None) == 5:
                settings_canvas.yview_scroll(3, "units")
            elif getattr(event, "delta", 0):
                settings_canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
            return "break"

        widget.bind("<MouseWheel>", on_mousewheel, add="+")
        widget.bind("<Button-4>", on_mousewheel, add="+")
        widget.bind("<Button-5>", on_mousewheel, add="+")
        for child in widget.winfo_children():
            _bind_settings_wheel(child)

    def populate_settings():
        for child in settings_inner.winfo_children():
            child.destroy()
        for row, (key, label) in enumerate(CHECK_OPTIONS):
            item = ttk.Frame(settings_inner)
            item.grid(row=row, column=0, sticky="ew", pady=(2, 6))
            ttk.Checkbutton(item, text=label, variable=settings_vars[key]).pack(anchor="w")
            ttk.Label(
                item, text=CHECK_HELP.get(key, ""), wraplength=700,
                justify="left", foreground="#555555",
            ).pack(anchor="w", padx=(26, 0))
        _bind_settings_wheel(settings_canvas)
        _bind_settings_wheel(settings_inner)

    def save_quick_settings():
        values = {key: bool(var.get()) for key, var in settings_vars.items()}
        app.cfg["ajustes_iniciales"] = values
        if not save_config(app.cfg):
            messagebox.showerror(
                "No se pudieron guardar los ajustes",
                "Cambiador no ha podido guardar las preferencias. Comprueba que tienes permisos de escritura y vuelve a intentarlo.",
                parent=win,
            )
            return False
        for key, var in app.check_vars.items():
            if key in values:
                var.set(values[key])
        return True

    def save_directories():
        prompt_dir = Path(prompts_var.get()).expanduser()
        image_dir = Path(images_var.get()).expanduser()
        if not str(prompts_var.get()).strip() or not str(images_var.get()).strip():
            messagebox.showwarning("Faltan carpetas", "Selecciona las dos carpetas para continuar.", parent=win)
            return False
        try:
            prompt_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            messagebox.showerror("Carpeta no válida", f"No se puede crear o utilizar la carpeta de prompts:\n{exc}", parent=win)
            return False
        if not image_dir.is_dir():
            messagebox.showerror("Carpeta no válida", "La carpeta de imágenes debe existir y ser accesible.", parent=win)
            return False
        app.cfg["directorios"] = {"prompts": str(prompt_dir.resolve()), "imagenes": str(image_dir.resolve())}
        if not save_config(app.cfg):
            messagebox.showerror(
                "No se pudieron guardar las carpetas",
                "Cambiador no ha podido guardar las rutas seleccionadas. Comprueba que tienes permisos de escritura y vuelve a intentarlo.",
                parent=win,
            )
            return False
        return True

    def open_terms_window():
        """Abre las condiciones en una ventana separada y exige llegar al final."""
        reader = tk.Toplevel(win)
        reader.title("Condiciones de uso de Cambiador")
        screen_w, screen_h = reader.winfo_screenwidth(), reader.winfo_screenheight()
        monitor_x, monitor_y, screen_w, screen_h = _monitor_bounds(win)
        reader.geometry(f"{min(720, screen_w - 60)}x{min(620, screen_h - 80)}")
        reader.minsize(min(520, screen_w - 40), min(420, screen_h - 60))
        reader.transient(win)
        reader.columnconfigure(0, weight=1)
        reader.rowconfigure(0, weight=1)

        area = ttk.Frame(reader, padding=12)
        area.grid(row=0, column=0, sticky="nsew")
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        terms_view = tk.Text(area, wrap="word", padx=12, pady=10, font=("Segoe UI", 10))
        terms_scroll = ttk.Scrollbar(area, orient="vertical")
        terms_view.configure(yscrollcommand=terms_scroll.set)
        terms_view.grid(row=0, column=0, sticky="nsew")
        terms_scroll.grid(row=0, column=1, sticky="ns")
        terms_view.insert("1.0", TERMS_TEXT)
        terms_view.configure(state="disabled")

        footer = ttk.Frame(reader, padding=(12, 0, 12, 12))
        footer.grid(row=1, column=0, sticky="ew")
        status_label = ttk.Label(footer, text="Desplázate hasta el final para habilitar «Aceptar».")
        status_label.pack(side="left", fill="x", expand=True)
        accept_button = ttk.Button(footer, text="Aceptar", state="disabled")
        accept_button.pack(side="right")

        def check_end(_event=None):
            try:
                if terms_view.yview()[1] >= 0.999:
                    accept_button.configure(state="normal")
                    status_label.configure(text="Has llegado al final. Ya puedes aceptar las condiciones.")
            except tk.TclError:
                pass

        def update_terms_scroll(first, last):
            terms_scroll.set(first, last)
            if float(last) >= 0.999:
                check_end()

        terms_view.configure(yscrollcommand=update_terms_scroll)

        def scroll_terms(*args):
            terms_view.yview(*args)
            reader.after_idle(check_end)

        terms_scroll.configure(command=scroll_terms)
        terms_view.bind("<MouseWheel>", lambda _event: reader.after_idle(check_end))
        terms_view.bind("<Button-4>", lambda _event: reader.after_idle(check_end))
        terms_view.bind("<Button-5>", lambda _event: reader.after_idle(check_end))
        terms_view.bind("<KeyRelease>", lambda _event: reader.after_idle(check_end))

        def accept_terms():
            if terms_view.yview()[1] < 0.999:
                return
            if not accept_current_terms():
                messagebox.showerror(
                    "No se pudo guardar la aceptación",
                    "No se ha podido guardar la aceptación de las condiciones. La aplicación seguirá bloqueada.",
                    parent=reader,
                )
                return
            terms_accepted["value"] = True
            reader.destroy()
            win.grab_set()
            win.focus_force()
            next_button.configure(state="normal")

        accept_button.configure(command=accept_terms)
        reader.protocol("WM_DELETE_WINDOW", lambda: None)
        reader.bind("<Escape>", lambda _event: accept_terms() if str(accept_button["state"]) == "normal" else None)
        reader.update_idletasks()
        rw, rh = reader.winfo_width(), reader.winfo_height()
        reader.geometry(f"+{monitor_x + max(0, (screen_w-rw)//2)}+{monitor_y + max(0, (screen_h-rh)//2)}")
        reader.grab_set()
        reader.focus_force()
        reader.after(120, check_end)

    def render():
        page = state["page"]
        if directories.winfo_manager() == "grid":
            directories.grid_remove()
        if settings_frame.winfo_manager() == "grid":
            settings_frame.grid_remove()
        viewer.configure(state="normal")
        viewer.delete("1.0", "end")
        intro.configure(text="")
        next_button.configure(state="normal", text="Continuar")
        back_button.configure(text="Atrás")
        terms_button.pack_forget()

        if page == 0:
            heading.configure(text="Bienvenida")
            intro.configure(text="Una idea que fue creciendo hasta convertirse en Cambiador.")
            viewer.insert("1.0", welcome_text)
        elif page == 1:
            heading.configure(text="Condiciones de uso")
            intro.configure(text="Para continuar, debes consultar y aceptar las condiciones de uso. Pulsa «Abrir condiciones» para leer el documento completo en una ventana independiente. El botón «Continuar» solo se habilitará después de llegar al final del texto y pulsar «Aceptar» en esa ventana.")
            viewer.insert("1.0", "La lectura se abrirá en una ventana separada. Desplázate hasta el final del documento; entonces podrás aceptar y regresar aquí para continuar.")
            terms_button.pack(side="left")
            next_button.configure(text="Continuar", state="normal" if terms_accepted["value"] else "disabled")
        elif page == 2:
            heading.configure(text="Selección de directorios")
            intro.configure(text="Elige dónde se guardarán los paquetes generados y desde qué carpeta comenzarán los cuadros de selección de imágenes. La carpeta «Modelos» se crea automáticamente y aparece seleccionada por defecto; puedes conservarla o elegir otra.")
            directories.grid(row=2, column=0, sticky="ew", pady=(0, 8))
            viewer.insert("1.0", "La carpeta de imágenes se guardará como preferencia permanente y será el punto de partida de todos los botones «Subir». También podrás cambiarla más adelante desde el acceso independiente de carpeta; ambos lugares utilizarán siempre la misma preferencia.")
        elif page == 3:
            heading.configure(text="Ajustes rápidos")
            intro.configure(text="Cambiador está diseñado para que, tanto si eres hombre como mujer, puedas dar rienda suelta a tu imaginación y experimentar libremente con tu imagen, tu vestimenta y tu estilo, sin limitaciones.\n\nSelecciona las opciones que quieras tener marcadas por defecto al comenzar cada nuevo trabajo. Podrás cambiarlas más adelante desde «Ajustes iniciales».")
            settings_frame.grid(row=2, column=0, sticky="ew", pady=(0, 8))
            populate_settings()
            viewer.insert("1.0", "Estos ajustes se aplicarán al iniciar un nuevo trabajo y al utilizar «Limpiar todo».")
        elif page == 4:
            heading.configure(text="Cómo funciona Cambiador · 1/2")
            intro.configure(text="Prepara la fotografía base, añade referencias y personaliza el resultado.")
            viewer.insert("1.0", tutorial_a)
            next_button.configure(text="Continuar")
            if not first_run:
                back_button.configure(text="Cerrar")
        elif page == 5:
            heading.configure(text="Cómo funciona Cambiador · 2/2")
            intro.configure(text="Genera el paquete y envíalo a la IA.")
            viewer.insert("1.0", tutorial_b)
            next_button.configure(text="Aceptar")
        viewer.configure(state="disabled")
        viewer.yview_moveto(0)

    def go_back():
        page = state["page"]
        if page == 5:
            state["page"] = 4
        elif page == 4 and not first_run:
            win.destroy()
            return
        elif page > 0:
            state["page"] -= 1
        else:
            if first_run:
                return
            win.destroy()
            return
        render()

    def go_next():
        page = state["page"]
        if page == 0:
            state["page"] = 1
        elif page == 1:
            if not terms_accepted["value"]:
                return
            state["page"] = 2
        elif page == 2:
            if not save_directories():
                return
            state["page"] = 3
        elif page == 3:
            if not save_quick_settings():
                return
            state["page"] = 4
        elif page == 4:
            state["page"] = 5
        elif page == 5:
            if first_run:
                try:
                    _marker_path().write_text("Primer arranque completado", encoding="utf-8")
                except OSError as exc:
                    messagebox.showerror("No se pudo guardar el primer arranque", f"No se ha podido guardar el estado del asistente.\n\nDetalle: {exc}", parent=win)
                    return
            win.destroy()
            if first_run:
                app.deiconify()
                app.lift()
                app.focus_force()
                try:
                    app.state("zoomed")
                except tk.TclError:
                    pass
            return
        render()

    back_button.configure(command=go_back)
    terms_button.configure(command=open_terms_window)
    next_button.configure(command=go_next)
    render()
    win.update_idletasks()

    monitor_x, monitor_y, screen_w, screen_h = _monitor_bounds(app)
    width = min(max(win.winfo_reqwidth(), 820), max(420, screen_w - 60))
    height = min(max(win.winfo_reqheight(), 650), max(360, screen_h - 80))
    win.minsize(min(680, width), min(560, height))
    x = monitor_x + max(0, (screen_w - width) // 2)
    y = monitor_y + max(0, (screen_h - height) // 2)
    win.geometry(f"{width}x{height}+{x}+{y}")
    win.lift()
    win.wait_visibility()
    if first_run:
        app.withdraw()
    win.grab_set()
    win.focus_force()
    win.wait_window()
