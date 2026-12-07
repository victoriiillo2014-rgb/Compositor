"""
Cambiador de estilo
-------------------
Prepara fotografías y un mensaje para editar imágenes manualmente en Gemini o ChatGPT.

Requisitos: Python 3.10+ y Pillow -> pip install Pillow
Ejecutar: python app.py
"""

import json
import os
import traceback
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk, colorchooser

from PIL import Image, ImageGrab, ImageTk, ImageOps

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = None
    TkinterDnD = None

BaseTk = TkinterDnD.Tk if TkinterDnD is not None else tk.Tk

from cambiador.constantes import *
from cambiador.configuracion import app_folder, create_model_package, load_config, save_config
from cambiador.vistas_imagen import ImageView, ZoomImageView, HairCropDialog, ImageSlot
from cambiador.prompts import PromptMixin


class TattooSlot(ImageSlot):
    """Ranura para un único tatuaje con ubicación en dos niveles."""
    def __init__(self, master, title, app):
        super().__init__(master, title, app)
        self.__dict__["_tattoo_app"] = app
        self.buttons[0].configure(text="Ver", command=self.preview)
        self.buttons[1].configure(text="Elegir foto", command=app.add_tattoos)
        self.buttons[2].configure(text="Pegar", command=app.paste_tattoo)
        self.buttons[3].configure(text="Quitar", command=app.remove_tattoo)

        ttk.Label(self, text="Zona del cuerpo:").grid(row=2, column=0, sticky="w", pady=(4, 0))
        self.location_combo = ttk.Combobox(
            self, textvariable=app.tattoo_location_var,
            values=TATTOO_LOCATION_OPTIONS, state="readonly", width=19,
        )
        self.location_combo.grid(row=2, column=1, columnspan=3, sticky="ew", pady=(4, 0))
        self.location_combo.bind("<<ComboboxSelected>>", app.on_tattoo_location_selected)

        ttk.Label(self, text="Lugar concreto:").grid(row=3, column=0, sticky="w", pady=(3, 0))
        self.detail_combo = ttk.Combobox(
            self, textvariable=app.tattoo_detail_var,
            values=(), state="disabled", width=19,
        )
        self.detail_combo.grid(row=3, column=1, columnspan=3, sticky="ew", pady=(3, 0))
        self.detail_combo.bind("<<ComboboxSelected>>", app.on_tattoo_detail_selected)
        self.rowconfigure(0, weight=1, minsize=125)
        self.buttons[0].configure(state="disabled")
        self.buttons[3].configure(state="disabled")

    def set_enabled(self, enabled):
        super().set_enabled(enabled)
        # No hay navegación: el tatuaje es una única referencia.
        self.buttons[0].configure(state="normal" if enabled and self.image is not None else "disabled")
        self.buttons[3].configure(state="normal" if enabled and self.image is not None else "disabled")

    def preview_or_choose(self):
        if not self.enabled:
            return
        if self.image is None:
            self._controller().add_tattoos()
        else:
            self.preview()


TATTOO_LOCATION_OPTIONS = (
    "Seleccionar zona", "Cabeza / cuero cabelludo", "Cara", "Oreja",
    "Cuello", "Hombro", "Brazo (parte superior)", "Codo", "Antebrazo",
    "Muñeca", "Manos", "Dedos de la mano", "Pecho", "Costillas / lateral",
    "Espalda", "Abdomen", "Cintura", "Cadera", "Glúteo", "Muslo",
    "Rodilla", "Pantorrilla", "Tobillo", "Pies", "Dedos de los pies",
    "Otra ubicación",
)

TATTOO_DETAIL_OPTIONS = {
    "Cabeza / cuero cabelludo": ("Lado izquierdo", "Lado derecho", "Centro / coronilla", "Nuca"),
    "Cara": ("Frente / centro", "Sien izquierda", "Sien derecha", "Mejilla izquierda", "Mejilla derecha", "Zona del ojo izquierda", "Zona del ojo derecha", "Mandíbula izquierda", "Mandíbula derecha", "Mentón"),
    "Oreja": ("Oreja izquierda", "Oreja derecha", "Ambas orejas"),
    "Cuello": ("Lado izquierdo", "Lado derecho", "Centro delantero", "Nuca / centro posterior"),
    "Hombro": ("Hombro izquierdo", "Hombro derecho", "Parte delantera izquierda", "Parte delantera derecha", "Parte posterior izquierda", "Parte posterior derecha"),
    "Brazo (parte superior)": ("Brazo izquierdo: interior", "Brazo izquierdo: exterior", "Brazo derecho: interior", "Brazo derecho: exterior"),
    "Codo": ("Codo izquierdo", "Codo derecho", "Parte interior izquierda", "Parte interior derecha"),
    "Antebrazo": ("Antebrazo izquierdo: interior", "Antebrazo izquierdo: exterior", "Antebrazo derecho: interior", "Antebrazo derecho: exterior"),
    "Muñeca": ("Muñeca izquierda: interior", "Muñeca izquierda: exterior", "Muñeca derecha: interior", "Muñeca derecha: exterior"),
    "Manos": ("Dorso de mano izquierda", "Palma de mano izquierda", "Dorso de mano derecha", "Palma de mano derecha"),
    "Dedos de la mano": ("Dedos mano izquierda", "Dedos mano derecha", "Pulgar izquierdo", "Pulgar derecho"),
    "Pecho": ("Pectoral izquierdo", "Pectoral derecho", "Centro del pecho", "Debajo del pecho izquierdo", "Debajo del pecho derecho"),
    "Costillas / lateral": ("Costillas izquierdas", "Costillas derechas", "Lateral izquierdo", "Lateral derecho"),
    "Espalda": ("Homóplato izquierdo", "Homóplato derecho", "Centro arriba", "Centro en medio", "Centro abajo", "Zona lumbar izquierda", "Zona lumbar derecha"),
    "Abdomen": ("Abdomen superior izquierdo", "Abdomen superior centro", "Abdomen superior derecho", "Abdomen inferior izquierdo", "Abdomen inferior centro", "Abdomen inferior derecho", "Ombligo / centro"),
    "Cintura": ("Cintura izquierda", "Cintura derecha", "Centro delantero", "Centro posterior"),
    "Cadera": ("Cadera izquierda", "Cadera derecha"),
    "Glúteo": ("Glúteo izquierdo", "Glúteo derecho", "Centro"),
    "Muslo": ("Muslo izquierdo: frontal", "Muslo izquierdo: lateral", "Muslo izquierdo: posterior", "Muslo derecho: frontal", "Muslo derecho: lateral", "Muslo derecho: posterior"),
    "Rodilla": ("Rodilla izquierda: frontal", "Rodilla izquierda: lateral", "Rodilla derecha: frontal", "Rodilla derecha: lateral"),
    "Pantorrilla": ("Pantorrilla izquierda: frontal", "Pantorrilla izquierda: lateral", "Pantorrilla izquierda: posterior", "Pantorrilla derecha: frontal", "Pantorrilla derecha: lateral", "Pantorrilla derecha: posterior"),
    "Tobillo": ("Tobillo izquierdo: interior", "Tobillo izquierdo: exterior", "Tobillo derecho: interior", "Tobillo derecho: exterior"),
    "Pies": ("Empeine izquierdo", "Planta izquierda", "Empeine derecho", "Planta derecha"),
    "Dedos de los pies": ("Dedos pie izquierdo", "Dedos pie derecho"),
}


APP_VERSION = "1.06a-Vic"



class MakeupSlot(ImageSlot):
    """Ranura de maquillaje con una referencia independiente por categoría."""
    def __init__(self, master, title, app):
        super().__init__(master, title, app)
        self.buttons[1].configure(text="Subir foto", command=app.add_makeup_reference)
        self.buttons[2].configure(text="Pegar", command=app.paste_makeup_reference)
        self.buttons[3].configure(text="Quitar", command=app.remove_makeup_reference)
        self.reference_list = tk.Listbox(self, height=2, exportselection=False)
        self.reference_list.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(5, 0))
        self.reference_scroll = ttk.Scrollbar(self, orient="vertical", command=self.reference_list.yview)
        self.reference_scroll.grid(row=2, column=3, sticky="ns", pady=(5, 0))
        self.reference_list.configure(yscrollcommand=self.reference_scroll.set)
        self.reference_list.bind("<<ListboxSelect>>", lambda _e: self.show_selected())
        self.reference_list.bind("<Double-Button-1>", lambda _e: self.preview())
        self.reference_list.bind("<MouseWheel>", lambda e: self.reference_list.yview_scroll(int(-e.delta / 120), "units"))
        self.rowconfigure(0, weight=1, minsize=90)

    def choose(self):
        self._controller().add_makeup_reference()

    def paste(self):
        self._controller().paste_makeup_reference()

    def show_selected(self):
        app = self._controller()
        selection = self.reference_list.curselection()
        if selection and selection[0] < len(app.makeup_references):
            item = app.makeup_references[selection[0]]
            ImageSlot.set_image(self, item["image"], item.get("path"))
            self.configure(text=f"{self.base_title} · {item['category']}")
        elif not app.makeup_references:
            ImageSlot.set_image(self, None)

    def refresh_references(self):
        app = self._controller()
        self.reference_list.delete(0, "end")
        for index, item in enumerate(app.makeup_references, 1):
            self.reference_list.insert("end", f"{index}. {item['category']}")
        if app.makeup_references:
            selected = min(self.reference_list.size() - 1, max(0, self.reference_list.curselection()[0] if self.reference_list.curselection() else self.reference_list.size() - 1))
            self.reference_list.selection_set(selected)
            self.show_selected()
            self.configure(text=f"{self.base_title} · {len(app.makeup_references)} referencia(s)")
        else:
            ImageSlot.set_image(self, None)
            self.configure(text=self.base_title)

    def preview(self):
        if self.reference_list.curselection():
            self.show_selected()
        ImageSlot.preview(self)

    def _drop_file(self, event):
        try:
            paths = self._controller().tk.splitlist(event.data)
            if paths:
                self._controller().add_makeup_reference(path=paths[0])
        except Exception as exc:
            messagebox.showerror("No se pudo cargar el maquillaje", str(exc), parent=self._controller())
        return "break"


# ----------------------------------------------------------------------
# APLICACIÓN
# ----------------------------------------------------------------------

class App(PromptMixin, BaseTk):
    def __init__(self):
        super().__init__()
        self.title("Cambiador 1.06a-Vic")
        # Generar el icono actualizado al ejecutar desde el código fuente.
        import sys
        if not getattr(sys, "frozen", False):
            try:
                from generar_icono import crear_icono
                crear_icono(app_folder() / "icono.ico")
            except Exception:
                pass
        # En el EXE, priorizar el recurso incluido en el paquete.
        _icon_dirs = [Path(getattr(sys, "_MEIPASS", app_folder())), app_folder()]
        for _name in ("icono.ico", "icon.ico"):
            _ico = next((folder / _name for folder in _icon_dirs if (folder / _name).exists()), None)
            if _ico is not None:
                try:
                    self.iconbitmap(str(_ico))
                except tk.TclError:
                    pass
                break
        self.geometry("1450x960")
        self.minsize(1100, 720)
        # Abrir la ventana principal maximizada desde el primer inicio.
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        self.cfg = load_config()
        self.active_slot = None
        self.base_is_normal = False
        self.base_description = ""
        self.last_package_dir = None
        self.last_package_file = app_folder() / ".ultima_carpeta_cambiador.txt"
        try:
            saved_last = self.last_package_file.read_text(encoding="utf-8").strip()
            if saved_last and Path(saved_last).is_dir():
                self.last_package_dir = saved_last
        except Exception:
            pass
        self._undo_snapshot = None

        style = ttk.Style(self)
        style.configure("Big.TButton", font=("Segoe UI", 12, "bold"), padding=(20, 10))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Barra superior: acción manual principal y accesos a las IA.
        top = ttk.Frame(self, padding=10)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        title = ttk.Label(top, text="Cambiador", font=("Segoe UI", 16, "bold"))
        title.grid(row=0, column=0, sticky="w", pady=(0, 8))
        bar = ttk.Frame(top)
        bar.grid(row=1, column=0, sticky="ew")
        self.btn = ttk.Button(
            bar, text="📋 Generar", style="Big.TButton",
            command=self.copy_instructions,
        )
        self.btn.pack(side="left", padx=(0, 10))
        ttk.Button(bar, text="🌐 Abrir Gemini",
                   command=lambda: __import__("webbrowser").open_new_tab("https://gemini.google.com/")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🤖 Abrir ChatGPT",
                   command=lambda: __import__("webbrowser").open_new_tab("https://chatgpt.com/")).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="👁 Vista previa", command=self.preview_prompt).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="🗑 Limpiar todo", command=self.clear_all).pack(side="left")
        ttk.Button(bar, text="⚙ Ajustes iniciales", command=self.open_initial_settings).pack(side="left", padx=(6, 0))
        ttk.Button(bar, text="📂 Carpeta de imágenes", command=self.change_image_directory).pack(side="left", padx=(6, 0))
        ttk.Button(bar, text="📁 Carpeta de prompts", command=self.change_prompt_directory).pack(side="left", padx=(6, 0))

        # Zona de trabajo: cuatro columnas a todo el ancho, con barra de desplazamiento
        # por si la pantalla es pequeña (así nunca se corta nada por abajo).
        body = ttk.Frame(self, padding=(8, 0, 8, 8))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        canvas = tk.Canvas(body, highlightthickness=0, borderwidth=0)
        vsb = ttk.Scrollbar(body, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.main_canvas = canvas
        left = ttk.Frame(canvas)
        self.left_frame = left
        win_id = canvas.create_window((0, 0), window=left, anchor="nw")

        def _sync_canvas(_event=None):
            # El contenido ocupa todo el ancho y, si sobra alto, también todo el alto.
            height = max(canvas.winfo_height(), left.winfo_reqheight())
            canvas.itemconfigure(win_id, width=canvas.winfo_width(), height=height)
            canvas.configure(scrollregion=(0, 0, canvas.winfo_width(), height))

        canvas.bind("<Configure>", _sync_canvas)
        left.bind("<Configure>", _sync_canvas)
        # La rueda del ratón desplaza la página (y no cambia por error los desplegables).
        self.unbind_class("TCombobox", "<MouseWheel>")
        self.bind_all("<MouseWheel>", self._on_mousewheel)

        left.columnconfigure((0, 1, 2, 3), weight=1, uniform="cols")
        left.rowconfigure((0, 1, 2), weight=1, uniform="slotrows", minsize=190)
        self.tattoos = []
        self.makeup_references = []
        self.makeup_counter = 0
        self.tattoo_index = 0
        self.tattoo_counter = 0
        self.tattoo_location_var = tk.StringVar()
        self.tattoo_detail_var = tk.StringVar()
        self.slots = {}
        for i, (key, slot_title) in enumerate(SLOTS):
            slot = (TattooSlot(left, slot_title, self) if key == "tatuajes" else
                    MakeupSlot(left, slot_title, self) if key == "maquillaje" else
                    ImageSlot(left, slot_title, self))
            slot.grid(row=i // 4, column=i % 4, padx=6, pady=6, sticky="nsew")
            self.slots[key] = slot
        self.slot_original_positions = {key: (i // 4, i % 4) for i, (key, _title) in enumerate(SLOTS)}

        saved = self.cfg.get("ajustes", {})
        # En la primera apertura limpia de la Independiente, los selectores
        # específicos deben verse vacíos, no mostrando opciones sugeridas.
        independent_blank_settings = (
            os.environ.get("CAMBIADOR_INDEPENDIENTE_LIMPIO") == "1"
            and self.cfg.get("independiente_memoria_limpia_v1", False)
            and not saved
        )

        def sv(key, default):
            initial_value = saved.get(key, "" if independent_blank_settings else default)
            return tk.StringVar(value=initial_value)

        def combo_row(parent, row, label, var, values, width=17):
            ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 6), pady=2)
            box = ttk.Combobox(parent, textvariable=var, values=values, state="readonly", width=width)
            box.grid(row=row, column=1, sticky="ew", pady=2)
            return box

        # ---- Fila 2 · columna 1: cuerpo
        body_f = ttk.LabelFrame(left, text="Cuerpo", padding=6)
        self.body_frame = body_f
        body_f.grid(row=3, column=0, padx=6, pady=4, sticky="nsew")
        body_f.columnconfigure(1, weight=1)
        self.chest_var = sv("pecho", BODY_ADJUSTMENT_DEFAULTS["pecho"])
        self.figure_var = sv("figura", BODY_ADJUSTMENT_DEFAULTS["figura"])
        self.height_var = sv("altura", BODY_ADJUSTMENT_DEFAULTS["altura"])
        self.build_var = sv("complexion", BODY_ADJUSTMENT_DEFAULTS["complexion"])
        self.intensity_var = sv("intensidad", BODY_ADJUSTMENT_DEFAULTS["intensidad"])
        combo_row(body_f, 0, "Pecho:", self.chest_var, CHEST_OPTIONS)
        combo_row(body_f, 1, "Figura:", self.figure_var, FIGURE_OPTIONS)
        combo_row(body_f, 2, "Altura:", self.height_var, HEIGHT_OPTIONS)
        combo_row(body_f, 3, "Complexión:", self.build_var, BUILD_OPTIONS)
        combo_row(body_f, 4, "Intensidad:", self.intensity_var, INTENSITY_OPTIONS)

        # ---- Fila 2 · columna 2: pelo
        hair_f = ttk.LabelFrame(left, text="Pelo", padding=6)
        self.hair_frame = hair_f
        hair_f.grid(row=3, column=1, padx=6, pady=4, sticky="nsew")
        hair_f.columnconfigure(1, weight=1)
        self.hair_color_var = sv("color_pelo", AUTO)
        self.hair_custom_var = sv("color_pelo_personalizado", "")
        self.hair_fantasy_var = sv("color_pelo_fantasia", "Seleccionar tono")
        self.bangs_var = sv("flequillo", AUTO)
        self.hairstyle_var = sv("peinado_estilo", AUTO)
        self.hair_length_var = sv("longitud_pelo", AUTO)
        combo_row(hair_f, 0, "Color:", self.hair_color_var, HAIR_COLORS)
        self.hair_fantasy_frame = ttk.Frame(hair_f)
        self.hair_fantasy_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=2)
        ttk.Label(self.hair_fantasy_frame, text="Tono fantasía:").pack(side="left", padx=(0, 6))
        ttk.Combobox(
            self.hair_fantasy_frame, textvariable=self.hair_fantasy_var,
            values=HAIR_FANTASY_COLORS, state="readonly", width=19,
        ).pack(side="left", fill="x", expand=True)
        self.hair_picker = self._make_color_picker(
            hair_f, 2, self.hair_custom_var, "Elegir color…", "Color personalizado del pelo")
        combo_row(hair_f, 3, "Flequillo:", self.bangs_var, BANGS_OPTIONS)
        combo_row(hair_f, 4, "Peinado:", self.hairstyle_var, HAIRSTYLE_OPTIONS)
        combo_row(hair_f, 5, "Longitud:", self.hair_length_var, HAIR_LENGTH_OPTIONS)

        # ---- Fila 2 · columna 3: piel (arriba) y uñas (abajo)
        mid = ttk.Frame(left)
        mid.grid(row=3, column=2, padx=6, pady=4, sticky="nsew")
        mid.columnconfigure(0, weight=1)

        skin_f = ttk.LabelFrame(mid, text="Piel", padding=6)
        self.skin_frame = skin_f
        skin_f.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        skin_f.columnconfigure(1, weight=1)
        self.skin_tone_var = sv("tono_piel", SKIN_OPTIONS[0])
        if self.skin_tone_var.get() == "Foto base":
            self.skin_tone_var.set("Automático")
        self.skin_custom_var = sv("tono_piel_personalizado", "")
        self.skin_reference_image = None
        skin_tone_combo = combo_row(skin_f, 0, "Tono:", self.skin_tone_var, SKIN_OPTIONS)
        skin_tone_combo.bind("<<ComboboxSelected>>", self.on_skin_tone_selected)
        skin_ref_frame = ttk.Frame(skin_f)
        skin_ref_frame.grid(row=1, column=0, columnspan=2, sticky="w", pady=2)
        self.skin_ref_frame = skin_ref_frame
        ttk.Button(skin_ref_frame, text="Foto de referencia…", command=self.choose_skin_reference).pack(side="left")
        self.skin_ref_label = ttk.Label(skin_ref_frame, text="Sin foto", width=14)
        self.skin_ref_label.pack(side="left", padx=6)
        ttk.Button(skin_ref_frame, text="Quitar", command=self.clear_skin_reference).pack(side="left")

        nails_f = ttk.LabelFrame(mid, text="Uñas", padding=6)
        self.nails_frame = nails_f
        nails_f.grid(row=1, column=0, sticky="ew")
        nails_f.columnconfigure(1, weight=1)
        self.nail_length_var = sv("unas_longitud", AUTO)
        self.nail_shape_var = sv("unas_forma", AUTO)
        self.nail_finish_var = sv("unas_acabado", AUTO)
        ttk.Label(nails_f, text="Solo aplicable a manos").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 3))
        combo_row(nails_f, 1, "Longitud:", self.nail_length_var, NAIL_LENGTH_OPTIONS)
        combo_row(nails_f, 2, "Forma:", self.nail_shape_var, NAIL_SHAPE_OPTIONS)
        combo_row(nails_f, 3, "Acabado:", self.nail_finish_var, NAIL_FINISH_OPTIONS)

        # ---- Fila 2 · columna 4: accesorios (sustituye el panel de personalización de ropa)
        # Se mantienen las variables internas de ropa para no romper el prompt ni
        # la selección de tipo de prenda al importar las referencias.
        self.clothing_var = sv("tipo_prenda", "Otros")
        self.upper_clothing_var = sv("tipo_prenda_arriba", UPPER_CLOTHING_TYPES[0])
        self.lower_clothing_var = sv("tipo_prenda_abajo", LOWER_CLOTHING_TYPES[0])
        self.bare_legs_var = tk.BooleanVar(value=bool(saved.get("piernas_al_descubierto", False)))
        if self.upper_clothing_var.get() not in UPPER_CLOTHING_TYPES:
            self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
        if self.lower_clothing_var.get() not in LOWER_CLOTHING_TYPES:
            self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
        if self.clothing_var.get() not in CLOTHING_TYPES:
            self.clothing_var.set("Otros")
        self.garment_length_var = sv("largo_prenda", AUTO)
        self.sleeves_var = sv("mangas", AUTO)
        self.avoid_cleavage_var = tk.BooleanVar(value=bool(saved.get("evitar_escote", False)))

        # El espacio del panel «Ropa» queda ocupado por el panel de accesorios.
        # En el propio hueco inferior se elige entre usar una foto o dejar las piernas al descubierto.
        self.bare_legs_choice_frame = ttk.Frame(self.slots["ropa"])
        self.bare_legs_choice_frame.grid(row=2, column=0, columnspan=4, sticky="w", pady=(4, 0))
        ttk.Radiobutton(
            self.bare_legs_choice_frame, text="Foto",
            variable=self.bare_legs_var, value=False, command=self.on_bare_legs_toggle,
        ).pack(side="left")
        ttk.Radiobutton(
            self.bare_legs_choice_frame, text="Piernas al descubierto",
            variable=self.bare_legs_var, value=True, command=self.on_bare_legs_toggle,
        ).pack(side="left", padx=(10, 0))
        self.bare_legs_choice_frame.grid_remove()
        self.upper_clothing_var.trace_add("write", lambda *_: self.update_bare_legs_option())
        self.clothing_var.trace_add("write", lambda *_: self.update_bare_legs_option())
        self.update_bare_legs_option()

        # Los selectores de color solo aparecen cuando se elige «Personalizado» (o «Otra foto» en piel).
        self.hair_color_var.trace_add("write", lambda *_: self.update_color_controls())
        self.skin_tone_var.trace_add("write", lambda *_: self.update_color_controls())
        self.update_color_controls()

        # ---- Fila 3: casillas, repartidas a lo ancho en cuatro columnas
        details = ttk.LabelFrame(left, text="Ajustes específicos", padding=6)
        self.details_frame = details
        details.grid(row=4, column=0, columnspan=4, padx=6, pady=4, sticky="ew")
        details.columnconfigure((0, 1, 2, 3), weight=1, uniform="checks")
        self.check_vars = {}
        for i, (key, label_text) in enumerate(CHECK_OPTIONS):
            initial_checks = self.cfg.get("ajustes_iniciales", {})
            var = tk.BooleanVar(value=bool(initial_checks.get(key, CHECK_DEFAULTS.get(key, False))))
            self.check_vars[key] = var
            ttk.Checkbutton(details, text=label_text, variable=var).grid(
                row=i // 4, column=i % 4, sticky="w", pady=2)

        # ---- Fila 4: instrucciones adicionales a todo el ancho
        # Se conservan las variables internas vacías para compatibilidad con
        # el generador de prompts; fondo y pose se describen aquí si hace falta.
        self.background_text = tk.StringVar(value="")
        self.pose_text = tk.StringVar(value="")


        # Accesorios: seleccionar tipo en cada alta; ubicación para piercing y tatuajes.
        extras = ttk.LabelFrame(left, text="Accesorios", padding=5)
        self.accessories_frame = extras
        extras.grid(row=3, column=3, padx=6, pady=4, sticky="nsew")
        extras.columnconfigure(0, weight=1)
        extras.rowconfigure(0, weight=1)
        self.accessory_list = tk.Listbox(extras, height=4, exportselection=False)
        self.accessory_list.grid(row=0, column=0, sticky="nsew")
        self.accessory_scroll = ttk.Scrollbar(extras, orient="vertical", command=self.accessory_list.yview)
        self.accessory_scroll.grid(row=0, column=1, sticky="ns")
        self.accessory_list.configure(yscrollcommand=self.accessory_scroll.set)
        ttk.Button(extras, text="Añadir accesorio", command=self.add_accessory).grid(row=1, column=0, sticky="ew", pady=(4, 0))
        ttk.Button(extras, text="Quitar", command=self.remove_accessory).grid(row=1, column=1, sticky="ew", padx=(4, 0), pady=(4, 0))
        self.accessories = []
        self.accessory_counter = 0
        self.accessory_list.bind("<Double-Button-1>", lambda _e: self.preview_accessory())

        extra_f = ttk.LabelFrame(left, text="Instrucciones adicionales (opcional)", padding=6)
        self.extra_frame = extra_f
        extra_f.grid(row=5, column=0, columnspan=4, padx=6, pady=4, sticky="nsew")
        extra_f.columnconfigure(0, weight=1)
        extra_f.rowconfigure(1, weight=1)
        ttk.Label(
            extra_f,
            text="(Por ejemplo, matices del fondo o de la pose)",
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))
        self.extra = tk.Text(extra_f, height=8, wrap="word")
        self.extra.grid(row=1, column=0, sticky="nsew")
        fmt_row = ttk.Frame(extra_f)
        fmt_row.grid(row=2, column=0, sticky="w", pady=(6, 0))
        ttk.Label(fmt_row, text="Formato del resultado:").pack(side="left")
        self.output_format_var = sv("formato_salida", OUTPUT_FORMATS[0])
        ttk.Combobox(fmt_row, textvariable=self.output_format_var, values=OUTPUT_FORMATS,
                     state="readonly", width=22).pack(side="left", padx=6)
        ttk.Label(fmt_row, text="Mensaje:").pack(side="left", padx=(12, 0))
        self.prompt_style_var = sv("estilo_mensaje", PROMPT_STYLES[0])
        ttk.Combobox(fmt_row, textvariable=self.prompt_style_var, values=PROMPT_STYLES,
                     state="readonly", width=20).pack(side="left", padx=6)

        # Barra de estado y fecha de la última actualización modular.
        sb = ttk.Frame(self, relief="sunken")
        sb.grid(row=2, column=0, sticky="ew")
        sb.columnconfigure(0, weight=1)
        status_text = "Consejo: pulsa «Ver» o haz clic en una miniatura para ampliarla. Doble clic en un accesorio para verlo. Ctrl+V pega una imagen en el hueco activo."
        if DND_FILES is not None:
            status_text += " También puedes arrastrar imágenes desde una carpeta a cada hueco."
        self.status = ttk.Label(
            sb, text=status_text,
            padding=(10, 3), anchor="w",
        )
        self.status.grid(row=0, column=0, sticky="ew")

        installed_version = APP_VERSION
        last_update_text = f"Versión: {installed_version} · Última actualización: sin registrar"
        try:
            version_data = json.loads((Path(app_folder()) / "version.json").read_text(encoding="utf-8"))
            # La versión instalada procede del ejecutable; version.json solo aporta la fecha.
            updated_at = version_data.get("updated_at")
            if updated_at:
                from datetime import datetime
                date_value = datetime.fromisoformat(updated_at).astimezone()
                last_update_text = (
                    f"Versión: {installed_version} · Última actualización: "
                    + date_value.strftime("%d/%m/%Y %H:%M")
                )
            else:
                last_update_text = f"Versión: {installed_version} · Última actualización: sin registrar"
        except (OSError, ValueError, TypeError):
            pass
        self.last_update_label = ttk.Label(
            sb, text=last_update_text, padding=(10, 3), anchor="e",
        )
        self.last_update_label.grid(row=0, column=1, sticky="e")

        self.bind("<Control-v>", self._on_paste)
        self.bind("<Control-V>", self._on_paste)
        self.update_photo_mode_ui()
        self.update_bare_legs_option()
        # 1.06a es una instalación independiente y arranca directamente:
        # no muestra bienvenida, aceptación de condiciones ni tutorial inicial.

    def _on_paste(self, _event):
        widget = self.focus_get()
        if isinstance(widget, (tk.Text, tk.Entry, ttk.Entry, ttk.Combobox)):
            return
        slot = self.active_slot
        if slot is None or slot is self.slots.get("tatuajes"):
            slot = next((s for k, s in self.slots.items() if k != "tatuajes" and s.image is None), self.slots["base"])
        slot.paste()
        return "break"

    @staticmethod
    def _center_window(win, parent):
        """Centra una ventana modal respecto a su ventana principal."""
        win.update_idletasks()
        parent.update_idletasks()
        width = win.winfo_reqwidth()
        height = win.winfo_reqheight()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = max(parent.winfo_width(), 1)
        ph = max(parent.winfo_height(), 1)
        x = px + (pw - width) // 2
        y = py + (ph - height) // 2
        win.geometry(f"+{max(0, x)}+{max(0, y)}")

    def ask_clothing_reference_type(self):
        """Identifica el tipo de prenda mostrado en la foto que se está cargando en Ropa."""
        win = tk.Toplevel(self)
        win.title("Tipo de prenda de la referencia")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué tipo de prenda o conjunto aparece en esta fotografía?").grid(
            row=0, column=0, padx=16, pady=(14, 6), sticky="w")
        value = tk.StringVar(value=self.clothing_var.get() if self.clothing_var.get() in CLOTHING_TYPES else "Otros")
        combo = ttk.Combobox(win, textvariable=value, values=CLOTHING_TYPES,
                             state="readonly", width=27)
        combo.grid(row=1, column=0, padx=16, pady=4, sticky="ew")
        ttk.Label(win, text="Esto ayuda a interpretar la referencia; los detalles visibles de la foto siguen mandando.",
                  wraplength=330).grid(row=2, column=0, padx=16, pady=(2, 8), sticky="w")
        result = {"value": None}
        def accept():
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=3, column=0, padx=16, pady=(4, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def ask_clothing_part_type(self, part):
        """Pregunta qué prenda concreta aparece en la referencia superior o inferior."""
        if part == "parte_arriba":
            title, label, options, variable = (
                "Tipo de prenda de arriba", "¿Qué prenda aparece en esta fotografía?",
                UPPER_CLOTHING_TYPES, self.upper_clothing_var)
        else:
            title, label, options, variable = (
                "Tipo de prenda de abajo", "¿Qué prenda aparece en esta fotografía?",
                LOWER_CLOTHING_TYPES, self.lower_clothing_var)
        win = tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text=label).grid(row=0, column=0, padx=16, pady=(14, 6), sticky="w")
        value = tk.StringVar(value=variable.get() if variable.get() in options else options[0])
        combo = ttk.Combobox(win, textvariable=value, values=options, state="readonly", width=27)
        combo.grid(row=1, column=0, padx=16, pady=4, sticky="ew")
        ttk.Label(win, text="La categoría orienta a la IA; el diseño y los detalles visibles de la foto tienen prioridad.",
                  wraplength=330).grid(row=2, column=0, padx=16, pady=(2, 8), sticky="w")
        result = {"value": None}
        def accept():
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=3, column=0, padx=16, pady=(4, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def choose_normal_photo_mode(self):
        """Pide el tipo concreto de foto cuando no se utiliza el mono chroma."""
        win = tk.Toplevel(self)
        win.title("Tipo de fotografía")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué tipo de foto vas a utilizar?").grid(
            row=0, column=0, padx=16, pady=(14, 6), sticky="w"
        )
        value = tk.StringVar(value="Con ropa")
        combo = ttk.Combobox(
            win, textvariable=value,
            values=["Con ropa", "Solo peinado", "Solo uñas"],
            state="readonly", width=22,
        )
        combo.grid(row=1, column=0, padx=16, pady=4, sticky="ew")
        result = {"value": None}
        def accept():
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=2, column=0, padx=16, pady=(6, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def _next_tattoo_number(self):
        self.tattoo_counter += 1
        return self.tattoo_counter

    def paste_tattoo(self):
        try:
            image = ImageGrab.grabclipboard()
        except Exception:
            image = None
        if not isinstance(image, Image.Image):
            messagebox.showinfo("Pegar tatuaje", "Copia primero una imagen al portapapeles.", parent=self)
            return
        try:
            image = image.convert("RGB")
            crop = HairCropDialog(self, image, "tatuaje").result
            if crop is None:
                return
            self.tattoos[:] = [{
                "filename": "tatuaje_01.jpg",
                "image": crop,
                "location": "",
                "zone": "",
                "detail": "",
                "source": "Portapapeles",
            }]
            self.tattoo_index = 0
            self._show_tattoo()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo pegar o recortar la imagen:\\n{e}", parent=self)

    def change_image_directory(self):
        """Cambia la carpeta común usada como inicio por todos los botones Subir."""
        current = self.cfg.get("directorios", {}).get("imagenes", str(Path.home()))
        selected = filedialog.askdirectory(
            parent=self,
            title="Carpeta predeterminada de imágenes",
            initialdir=current if Path(current).is_dir() else str(Path.home()),
            mustexist=True,
        )
        if not selected:
            return
        self.cfg.setdefault("directorios", {})["imagenes"] = str(Path(selected).resolve())
        if not save_config(self.cfg):
            messagebox.showerror(
                "No se pudo guardar la carpeta",
                "La carpeta se ha seleccionado, pero no se pudo guardar la preferencia. "
                "Comprueba los permisos de escritura e inténtalo de nuevo.",
                parent=self,
            )
            return
        self.status.configure(text=f"Carpeta de imágenes actualizada: {selected}")

    def change_prompt_directory(self):
        """Cambia la carpeta donde se guardan los paquetes con fotografías y prompts."""
        current = self.cfg.get("directorios", {}).get("prompts", str(app_folder() / "Modelos"))
        selected = filedialog.askdirectory(
            parent=self,
            title="Carpeta para guardar los prompts",
            initialdir=current if Path(current).is_dir() else str(app_folder()),
            mustexist=True,
        )
        if not selected:
            return
        self.cfg.setdefault("directorios", {})["prompts"] = str(Path(selected).resolve())
        if not save_config(self.cfg):
            messagebox.showerror(
                "No se pudo guardar la carpeta",
                "La carpeta se ha seleccionado, pero no se pudo guardar la preferencia. "
                "Comprueba los permisos de escritura e inténtalo de nuevo.",
                parent=self,
            )
            return
        self.status.configure(text=f"Carpeta de prompts actualizada: {selected}")

    def choose_image_path(self, **kwargs):
        """Abre cualquier selector de imágenes desde la carpeta preferida."""
        initialdir = self.cfg.get("directorios", {}).get("imagenes")
        if not initialdir or not Path(initialdir).is_dir():
            initialdir = str(Path.home())
        return filedialog.askopenfilename(initialdir=initialdir, **kwargs)

    def add_tattoos(self):
        path = self.choose_image_path(
            title="Elegir referencia de tatuaje",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            img = img.convert("RGB")
            crop = HairCropDialog(self, img, "tatuaje").result
            if crop is None:
                return
            img = crop
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir o recortar {Path(path).name}:\n{e}", parent=self)
            return
        self.tattoos[:] = [{
            "filename": "tatuaje_01.jpg",
            "image": img,
            "location": "",
            "zone": "",
            "detail": "",
            "source": Path(path).name,
        }]
        self.tattoo_index = 0
        self._show_tattoo()

    def on_tattoo_location_selected(self, _event=None):
        zone = self.tattoo_location_var.get()
        slot = self.slots["tatuajes"]
        options = TATTOO_DETAIL_OPTIONS.get(zone, ())
        self.tattoo_detail_var.set("Seleccionar lugar")
        slot.detail_combo.configure(values=options, state="readonly" if options else "disabled")
        if zone == "Otra ubicación":
            custom = simpledialog.askstring(
                "Ubicación del tatuaje", "Especifica la zona y el lugar:", parent=self
            )
            if custom and custom.strip():
                custom = custom.strip()
                self.tattoo_detail_var.set(custom)
                slot.detail_combo.configure(values=(custom,), state="readonly")
            else:
                self.tattoo_location_var.set("Seleccionar zona")
        self._save_tattoo_location()

    def on_tattoo_detail_selected(self, _event=None):
        self._save_tattoo_location()

    def _save_tattoo_location(self):
        if not self.tattoos:
            return
        zone = self.tattoo_location_var.get().strip()
        detail = self.tattoo_detail_var.get().strip()
        if zone in ("Seleccionar zona", "Otra ubicación"):
            zone = ""
        if detail == "Seleccionar lugar":
            detail = ""
        self.tattoos[0]["zone"] = zone
        self.tattoos[0]["detail"] = detail
        self.tattoos[0]["location"] = f"{zone} — {detail}".strip(" —") if zone and detail else (detail or zone)

    def _show_tattoo(self):
        slot = self.slots["tatuajes"]
        # Mantener una única referencia incluso si se recupera un estado
        # anterior que contenía varios tatuajes.
        if len(self.tattoos) > 1:
            self.tattoos[:] = self.tattoos[:1]
        if not self.tattoos:
            self.tattoo_index = 0
            self.tattoo_location_var.set("Seleccionar zona")
            self.tattoo_detail_var.set("Seleccionar lugar")
            slot.detail_combo.configure(values=(), state="disabled")
            slot.set_image(None)
            slot.buttons[0].configure(state="disabled")
            slot.buttons[3].configure(state="disabled")
            return
        self.tattoo_index = 0
        item = self.tattoos[0]
        slot.set_image(item["image"])
        zone = item.get("zone", "")
        detail = item.get("detail", "")
        # Migración de tatuajes guardados con la antigua ubicación de texto.
        old_location = item.get("location", "")
        if not zone and old_location:
            zone = old_location if old_location in TATTOO_DETAIL_OPTIONS else "Otra ubicación"
            detail = old_location if zone == "Otra ubicación" else ""
            item["zone"], item["detail"] = zone, detail
        self.tattoo_location_var.set(zone or "Seleccionar zona")
        options = TATTOO_DETAIL_OPTIONS.get(zone, ())
        if zone == "Otra ubicación" and detail:
            slot.detail_combo.configure(values=(detail,), state="readonly")
        else:
            slot.detail_combo.configure(values=options, state="readonly" if options else "disabled")
        self.tattoo_detail_var.set(detail or "Seleccionar lugar")
        item["location"] = f"{zone} — {detail}".strip(" —") if zone and detail else (detail or zone)
        slot.buttons[0].configure(state="normal" if slot.enabled else "disabled")
        slot.buttons[3].configure(state="normal" if slot.enabled else "disabled")

    def navigate_tattoo(self, step):
        # Compatibilidad con estados antiguos: ya no hay varias referencias.
        self._show_tattoo()

    def remove_tattoo(self):
        self.tattoos.clear()
        self.tattoo_index = 0
        self._show_tattoo()

    def available_makeup_categories(self):
        selected = {item["category"] for item in self.makeup_references}
        # Facial completo es exclusivo y solo admite una referencia.
        if "Facial completo" in selected:
            return []
        # Si ya hay zonas individuales, no se puede volver a elegir
        # Facial completo ni repetir una categoría ya cubierta.
        return [
            category for category in MAKEUP_CATEGORIES
            if category not in selected
            and (not selected or category != "Facial completo")
        ]

    def _choose_makeup_category(self):
        available = self.available_makeup_categories()
        if not available:
            messagebox.showinfo("Maquillaje completo",
                "Ya hay una referencia de maquillaje facial completo. Quita esa referencia para añadir otras categorías.",
                parent=self)
            return None
        win = tk.Toplevel(self)
        win.title("Categoría de maquillaje")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué tipo de maquillaje aparece en la fotografía?").grid(
            row=0, column=0, padx=16, pady=(14, 6), sticky="w")
        value = tk.StringVar(value=available[0])
        combo = ttk.Combobox(win, textvariable=value, values=available, state="readonly", width=27)
        combo.grid(row=1, column=0, padx=16, pady=4, sticky="ew")
        result = {"value": None}
        def finish():
            result["value"] = value.get()
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=2, column=0, padx=16, pady=(4, 14), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=finish).pack(side="right")
        win.bind("<Return>", lambda _e: finish())
        win.bind("<Escape>", lambda _e: win.destroy())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def _store_makeup_reference(self, category, image, path=None):
        if not category or image is None:
            return
        selected = {item["category"] for item in self.makeup_references}
        if category in selected:
            messagebox.showwarning(
                "Categoría ya utilizada",
                f"Ya has añadido una fotografía para «{category}». Elimina esa referencia si quieres sustituirla.",
                parent=self,
            )
            return
        if category == "Facial completo" and selected:
            messagebox.showwarning(
                "Referencias incompatibles",
                "Quita primero las referencias por zonas para utilizar maquillaje facial completo.",
                parent=self,
            )
            return
        if category != "Facial completo" and "Facial completo" in selected:
            messagebox.showwarning(
                "Referencias incompatibles",
                "Quita primero la referencia de maquillaje facial completo para utilizar zonas individuales.",
                parent=self,
            )
            return
        self.makeup_counter += 1
        self.makeup_references.append({
            "category": category,
            "filename": f"maquillaje_ref_{self.makeup_counter:03d}.jpg",
            "image": image.convert("RGB"),
            "path": str(path) if path else None,
        })
        self.slots["maquillaje"].refresh_references()
        self.status.configure(text=f"Referencia de maquillaje añadida: {category}")

    def add_makeup_reference(self, path=None):
        category = self._choose_makeup_category()
        if not category:
            return
        if path is None:
            path = self.choose_image_path(
                title=f"Elegir referencia de maquillaje: {category}",
                filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
                parent=self)
        if not path:
            return
        try:
            image = ImageOps.exif_transpose(Image.open(path))
            image.load()
            image = image.convert("RGB")
            crop = HairCropDialog(self, image, f"maquillaje · {category}").result
            if crop is not None:
                self._store_makeup_reference(category, crop, path)
        except Exception as exc:
            messagebox.showerror("No se pudo cargar el maquillaje", f"Detalle: {exc}", parent=self)

    def paste_makeup_reference(self):
        category = self._choose_makeup_category()
        if not category:
            return
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            data = None
        try:
            if isinstance(data, Image.Image):
                image, path = data.convert("RGB"), None
            elif isinstance(data, list) and data:
                path = data[0]
                image = ImageOps.exif_transpose(Image.open(path))
                image.load()
                image = image.convert("RGB")
            else:
                messagebox.showinfo("Portapapeles vacío",
                    "Copia primero una imagen o un archivo de imagen y vuelve a pulsar «Pegar».", parent=self)
                return
            crop = HairCropDialog(self, image, f"maquillaje · {category}").result
            if crop is not None:
                self._store_makeup_reference(category, crop, path)
        except Exception as exc:
            messagebox.showerror("No se pudo pegar el maquillaje", f"Detalle: {exc}", parent=self)

    def remove_makeup_reference(self):
        slot = self.slots["maquillaje"]
        selection = slot.reference_list.curselection()
        if not selection:
            return
        del self.makeup_references[selection[0]]
        slot.refresh_references()
        self.status.configure(text="Referencia de maquillaje eliminada.")

    def _choose_accessory_type(self):
        win = tk.Toplevel(self)
        win.title("Añadir accesorio")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿Qué vas a subir?").grid(row=0, column=0, padx=12, pady=(12, 4), sticky="w")
        value = tk.StringVar(value="Pendientes")
        choices = [
            "Complementos de cabeza", "Complementos de pelo", "Gafas", "Pendientes",
            "Piercing", "Collares", "Pulseras", "Reloj", "Anillos",
            "Bolsos y riñoneras", "Guantes", "Calcetines", "Medias", "Tobilleras",
        ]
        existing = {item.get("kind") for item in getattr(self, "accessories", [])}
        if "Reloj" in existing:
            choices.remove("Reloj")
        # Evitar referencias incompatibles o duplicadas: al quitar la referencia,
        # la categoría vuelve a estar disponible automáticamente.
        if existing.intersection({"Complementos de cabeza", "Complementos de pelo"}):
            choices = [x for x in choices if x not in ("Complementos de cabeza", "Complementos de pelo")]
        for exclusive in ("Collares", "Bolsos y riñoneras", "Guantes"):
            if exclusive in existing and exclusive in choices:
                choices.remove(exclusive)
        if existing.intersection({"Calcetines", "Medias", "Tobilleras"}):
            choices = [x for x in choices if x not in ("Calcetines", "Medias", "Tobilleras")]
        combo = ttk.Combobox(win, textvariable=value, values=choices, state="readonly", width=24)
        combo.grid(row=1, column=0, padx=12, pady=4, sticky="ew")
        result = {"value": None}
        def accept():
            result["value"] = value.get()
            win.destroy()
        def cancel():
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=2, column=0, padx=12, pady=(4, 12), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]


    def _choose_accessory_position(self, kind):
        if kind == "Reloj":
            title = "Posición del reloj"
            question = "¿En qué muñeca quieres colocar el reloj?"
            choices = ["Izquierda", "Derecha"]
        elif kind == "Pulseras":
            title = "Posición de la pulsera"
            question = "¿En qué muñeca quieres colocar esta pulsera?"
            choices = ["Izquierda", "Derecha", "Ambas"]
        else:
            title = "Posición de la tobillera"
            question = "¿En qué tobillo quieres colocar esta tobillera?"
            choices = ["Izquierda", "Derecha", "Ambas"]

        win = tk.Toplevel(self)
        win.title(title)
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text=question).grid(row=0, column=0, padx=14, pady=(12, 5), sticky="w")
        value = tk.StringVar(value="")
        combo = ttk.Combobox(win, textvariable=value, values=choices, state="readonly", width=22)
        combo.grid(row=1, column=0, padx=14, pady=4, sticky="ew")
        result = {"value": None}

        def accept():
            if value.get() not in choices:
                messagebox.showwarning("Falta elegir la posición", "Selecciona izquierda, derecha o ambas antes de cargar la fotografía.", parent=win)
                return
            result["value"] = value.get()
            win.destroy()

        def cancel():
            win.destroy()

        buttons = ttk.Frame(win)
        buttons.grid(row=2, column=0, padx=14, pady=(5, 12), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=cancel).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: cancel())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def _choose_piercing_position(self):
        win = tk.Toplevel(self)
        win.title("Ubicación del piercing")
        win.transient(self)
        win.resizable(False, False)
        win.grab_set()
        ttk.Label(win, text="¿En qué zona del cuerpo va el piercing?").grid(
            row=0, column=0, padx=14, pady=(12, 5), sticky="w")
        site = tk.StringVar(value="Nariz")
        side = tk.StringVar(value="Centro")
        ttk.Combobox(
            win, textvariable=site,
            values=["Nariz", "Ceja", "Labio", "Lengua", "Oreja", "Ombligo", "Otra zona"],
            state="readonly", width=22,
        ).grid(row=1, column=0, padx=14, pady=4, sticky="ew")
        ttk.Label(win, text="Lado o posición:").grid(
            row=2, column=0, padx=14, pady=(6, 2), sticky="w")
        ttk.Combobox(
            win, textvariable=side,
            values=["Izquierda", "Derecha", "Centro", "Ambos lados"],
            state="readonly", width=22,
        ).grid(row=3, column=0, padx=14, pady=4, sticky="ew")
        result = {"value": None}
        def accept():
            result["value"] = f"{site.get()} · {side.get().lower()}"
            win.destroy()
        buttons = ttk.Frame(win)
        buttons.grid(row=4, column=0, padx=14, pady=(5, 12), sticky="e")
        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(side="right", padx=(0, 6))
        ttk.Button(buttons, text="Continuar", command=accept).pack(side="right")
        win.bind("<Return>", lambda _e: accept())
        win.bind("<Escape>", lambda _e: win.destroy())
        self._center_window(win, self)
        self.wait_window(win)
        return result["value"]

    def add_accessory(self):
        kind = self._choose_accessory_type()
        if not kind:
            return
        if kind == "Reloj" and any(item.get("kind") == "Reloj" for item in self.accessories):
            messagebox.showinfo("Reloj ya añadido", "Solo se permite un reloj por modelo. Quita el reloj actual si quieres sustituir su referencia.", parent=self)
            return
        label = kind
        location = ""
        if kind in ("Reloj", "Pulseras", "Tobilleras"):
            location = self._choose_accessory_position(kind)
            if not location:
                return
        if kind == "Piercing":
            location = self._choose_piercing_position()
            if not location:
                return
        path = self.choose_image_path(
            title=f"Elegir referencia: {kind}",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            img = img.convert("RGB")
            crop = HairCropDialog(self, img, f"accesorio: {kind}").result
            if crop is None:
                return
            img = crop
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir o recortar la imagen:\n{e}")
            return
        import re, unicodedata
        stem = unicodedata.normalize("NFKD", label).encode("ascii", "ignore").decode("ascii").lower()
        stem = re.sub(r"[^a-z0-9]+", "_", stem).strip("_") or "accesorio"
        self.accessory_counter += 1
        filename = f"accesorio_{self.accessory_counter:02d}_{stem}.jpg"
        item = {"kind": kind, "label": label.strip(), "location": location.strip(), "filename": filename, "image": img}
        self.accessories.append(item)
        suffix = f" · {location.strip()}" if location else ""
        self.accessory_list.insert("end", f"{kind}: {label.strip()}{suffix}")
        self.update_photo_mode_ui()

    def remove_accessory(self):
        selection = self.accessory_list.curselection()
        if selection:
            del self.accessories[selection[0]]
            self.accessory_list.delete(selection[0])
            self.update_photo_mode_ui()

    def preview_accessory(self):
        selection = self.accessory_list.curselection()
        if not selection:
            return
        item = self.accessories[selection[0]]
        win = tk.Toplevel(self)
        win.title(f"Vista ampliada — {item['label']}")
        win.geometry("1050x820")
        win.minsize(520, 420)
        win.transient(self)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)
        viewer = ZoomImageView(win, item["image"])
        viewer.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        xbar = ttk.Scrollbar(win, orient="horizontal", command=viewer.xview)
        ybar = ttk.Scrollbar(win, orient="vertical", command=viewer.yview)
        xbar.grid(row=1, column=0, sticky="ew", padx=10)
        ybar.grid(row=0, column=1, sticky="ns", pady=10)
        viewer.configure(xscrollcommand=xbar.set, yscrollcommand=ybar.set)
        ttk.Label(win, text=f"{item['filename']} · {item['image'].width} × {item['image'].height} píxeles", anchor="center").grid(row=2, column=0, sticky="ew", padx=10, pady=(4, 6))
        ttk.Button(win, text="Cerrar", command=win.destroy).grid(row=3, column=0, pady=(0, 10))
        win.bind("<Escape>", lambda _e: win.destroy())

    def _snapshot_before_clear(self):
        names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "hair_fantasy_var", "bangs_var", "hairstyle_var",
            "hair_length_var", "skin_tone_var", "skin_custom_var", "nail_length_var",
            "nail_shape_var", "nail_finish_var", "clothing_var", "garment_length_var",
            "sleeves_var", "upper_clothing_var", "lower_clothing_var", "bare_legs_var",
            "avoid_cleavage_var", "output_format_var", "prompt_style_var",
        )
        values = {name: getattr(self, name).get() for name in names}
        values["checks"] = {key: var.get() for key, var in self.check_vars.items()}
        values["extra"] = self.extra.get("1.0", "end")
        values["images"] = {key: slot.image for key, slot in self.slots.items() if key not in ("tatuajes", "maquillaje")}
        values["makeup_references"] = [dict(item) for item in self.makeup_references]
        self._save_tattoo_location()
        values["accessories"] = list(self.accessories)
        values["tattoos"] = [dict(item) for item in self.tattoos]
        values["tattoo_index"] = self.tattoo_index
        values["tattoo_counter"] = self.tattoo_counter
        values["skin_reference_image"] = self.skin_reference_image
        values["base_is_normal"] = self.base_is_normal
        values["base_description"] = self.base_description
        return values

    def undo_clear(self):
        if not self._undo_snapshot:
            messagebox.showinfo("Deshacer", "No hay ninguna limpieza reciente que se pueda deshacer.", parent=self)
            return
        state = self._undo_snapshot
        special = {"checks", "extra", "images", "makeup_references", "accessories", "tattoos", "tattoo_index",
                    "tattoo_counter", "skin_reference_image", "base_is_normal", "base_description"}
        for name, value in state.items():
            if name not in special:
                getattr(self, name).set(value)
        for key, value in state["checks"].items():
            self.check_vars[key].set(value)
        self.extra.delete("1.0", "end")
        self.extra.insert("1.0", state["extra"])
        for key, img in state["images"].items():
            self.slots[key].set_image(img)
        self.makeup_references[:] = [dict(item) for item in state.get("makeup_references", [])]
        self.slots["maquillaje"].refresh_references()
        self.accessories[:] = state["accessories"]
        self.accessory_list.delete(0, "end")
        for item in self.accessories:
            suffix = f' · {item["location"]}' if item.get("location") else ""
            self.accessory_list.insert("end", f'{item["kind"]}: {item["label"]}{suffix}')
        self.tattoos[:] = [dict(item) for item in state.get("tattoos", [])]
        self.tattoo_index = state.get("tattoo_index", 0)
        self.tattoo_counter = state.get("tattoo_counter", len(self.tattoos))
        self._show_tattoo()
        self.skin_reference_image = state["skin_reference_image"]
        self.skin_ref_label.configure(text="Referencia cargada" if self.skin_reference_image else "Sin foto")
        self.base_is_normal = state["base_is_normal"]
        self.base_description = state["base_description"]
        self.update_photo_mode_ui()
        self.update_color_controls()
        self.update_bare_legs_option()
        self._undo_snapshot = None
        self.status.configure(text="Se ha recuperado el estado anterior a la última limpieza.")

    def _profile_values(self):
        names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "hair_fantasy_var", "bangs_var", "hairstyle_var",
            "hair_length_var", "skin_tone_var", "skin_custom_var", "nail_length_var",
            "nail_shape_var", "nail_finish_var", "clothing_var", "garment_length_var",
            "sleeves_var", "upper_clothing_var", "lower_clothing_var", "bare_legs_var",
            "avoid_cleavage_var", "output_format_var", "prompt_style_var",
            "background_text", "pose_text",
        )
        return {
            "variables": {name: getattr(self, name).get() for name in names},
            "checks": {key: var.get() for key, var in self.check_vars.items()},
            "extra": self.extra.get("1.0", "end").strip(),
        }
    def manage_profile(self):
        choice = messagebox.askyesnocancel(            "Perfiles de configuración",
            "Sí: guardar la configuración actual como perfil\nNo: cargar un perfil guardado\nCancelar: salir",
            parent=self,
        )
        if choice is None:
            return
        if choice:
            path = filedialog.asksaveasfilename(
                parent=self, title="Guardar perfil", defaultextension=".json",
                filetypes=[("Perfil Cambiador de estilo", "*.json")],
            )
            if not path:
                return
            try:
                Path(path).write_text(json.dumps(self._profile_values(), ensure_ascii=False, indent=2), encoding="utf-8")
                self.status.configure(text=f"Perfil guardado: {Path(path).name}")
                messagebox.showinfo("Perfil guardado", "Se han guardado los ajustes y las casillas. Las fotografías no se incluyen en el perfil.", parent=self)
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo guardar el perfil:\n{e}", parent=self)
        else:
            path = filedialog.askopenfilename(
                parent=self, title="Cargar perfil",
                filetypes=[("Perfil Cambiador de estilo", "*.json"), ("Todos", "*.*")],
            )
            if not path:
                return
            try:
                data = json.loads(Path(path).read_text(encoding="utf-8"))
                for name, value in data.get("variables", {}).items():
                    # Ignorar los campos antiguos de fondo/pose de perfiles
                    # anteriores: ahora se escriben en Instrucciones adicionales.
                    if name in ("background_text", "pose_text"):
                        continue
                    if hasattr(self, name):
                        getattr(self, name).set(value)
                for key, value in data.get("checks", {}).items():
                    if key in self.check_vars:
                        self.check_vars[key].set(bool(value))
                self.extra.delete("1.0", "end")
                self.extra.insert("1.0", data.get("extra", ""))
                self.update_color_controls()
                self.status.configure(text=f"Perfil cargado: {Path(path).name}")
            except Exception as e:
                messagebox.showerror("Perfil no válido", f"No se pudo cargar el perfil:\n{e}", parent=self)

    def preview_prompt(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto base", "Carga primero la fotografía base para preparar la vista previa.", parent=self)
            return
        prompt, order = self.build_prompt()
        refs = [f'{item["filename"]} — {item["label"]}' for item in order]
        missing = []
        clothes_from_parts = (self.slots["parte_arriba"].image is not None and
                               self.slots["parte_abajo"].image is not None)
        if self.slots["ropa"].image is None and not clothes_from_parts:
            missing.append("Ropa: no hay foto específica; se usarán las instrucciones y referencias disponibles.")
        if self.slots["pose"].image is None:
            missing.append("Pose: no hay foto de referencia; puedes indicar matices en Instrucciones adicionales.")
        if self.slots["fondo"].image is None:
            missing.append("Fondo: no hay foto de referencia; puedes indicar matices en Instrucciones adicionales.")
        win = tk.Toplevel(self)
        win.title("Vista previa del mensaje completo")
        win.geometry("1000x760")
        win.minsize(650, 480)
        win.transient(self)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(1, weight=1)
        selected = [label for key, label in CHECK_OPTIONS if self.check_vars[key].get()]
        if self.chest_var.get() != CHEST_OPTIONS[0]: selected.append(f"Pecho: {self.chest_var.get()}")
        if self.figure_var.get() != FIGURE_OPTIONS[0]: selected.append(f"Figura: {self.figure_var.get()}")
        if self.height_var.get() != HEIGHT_OPTIONS[0]: selected.append(f"Altura: {self.height_var.get()}")
        if self.build_var.get() != BUILD_OPTIONS[0]: selected.append(f"Complexión: {self.build_var.get()}")
        summary = f"Mensaje: {len(prompt):,} caracteres · Referencias adicionales: {len(refs)} · Fotos cargadas: {sum(1 for key, slot in self.slots.items() if key not in ('maquillaje', 'tatuajes') and slot.image is not None) + len(self.makeup_references) + len(self.accessories) + len(self.tattoos) + (1 if self.skin_reference_image is not None else 0)}"
        if selected:
            summary += "\nCambios corporales: " + ", ".join(selected)
        if refs:
            summary += "\n" + " | ".join(refs)
        ttk.Label(win, text=summary, wraplength=950, justify="left").grid(row=0, column=0, sticky="ew", padx=10, pady=8)
        text_frame = ttk.Frame(win)
        text_frame.grid(row=1, column=0, sticky="nsew", padx=10)
        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)
        viewer = tk.Text(text_frame, wrap="word", font=("Consolas", 10))
        scroll = ttk.Scrollbar(text_frame, orient="vertical", command=viewer.yview)
        viewer.configure(yscrollcommand=scroll.set)
        viewer.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        viewer.insert("1.0", prompt)
        viewer.configure(state="disabled")
        if missing:
            ttk.Label(win, text="Avisos: " + " ".join(missing), wraplength=950, foreground="#8a5a00").grid(
                row=2, column=0, sticky="ew", padx=10, pady=6)
        buttons = ttk.Frame(win)
        buttons.grid(row=3, column=0, sticky="e", padx=10, pady=10)
        ttk.Button(buttons, text="Copiar mensaje", command=lambda: self._copy_text(prompt)).pack(side="left", padx=5)
        ttk.Button(buttons, text="Cerrar", command=win.destroy).pack(side="left")
        win.bind("<Escape>", lambda _e: win.destroy())

    def _copy_text(self, value):
        self.clipboard_clear()
        self.clipboard_append(value)
        self.update()
        self.status.configure(text="Mensaje copiado al portapapeles.")

    def open_last_package(self):
        if not self.last_package_dir or not Path(self.last_package_dir).is_dir():
            messagebox.showinfo("Última carpeta", "Todavía no se ha preparado ninguna carpeta en esta sesión.", parent=self)
            return
        try:
            if os.name == "nt":
                os.startfile(self.last_package_dir)
            else:
                import subprocess
                subprocess.Popen(["xdg-open", str(self.last_package_dir)])
        except Exception as e:
            messagebox.showerror("No se pudo abrir", str(e), parent=self)

    def open_initial_settings(self):
        """Edita las casillas que se aplican al iniciar y al restablecer el diseño."""
        win = tk.Toplevel(self)
        win.title("Ajustes iniciales")
        win.geometry("600x560")
        win.resizable(False, False)
        win.transient(self)

        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(
            frame,
            text="Marca las opciones que quieres activadas por defecto.",
            wraplength=480,
        ).pack(anchor="w", pady=(0, 10))
        options_frame = ttk.LabelFrame(frame, text="Casillas de detalles", padding=10)
        options_frame.pack(fill="both", expand=True)
        options_frame.columnconfigure(0, weight=1)

        saved_defaults = self.cfg.get("ajustes_iniciales", {})
        variables = {}
        for i, (key, label_text) in enumerate(CHECK_OPTIONS):
            var = tk.BooleanVar(value=bool(saved_defaults.get(key, CHECK_DEFAULTS.get(key, False))))
            variables[key] = var
            ttk.Checkbutton(options_frame, text=label_text, variable=var).grid(
                row=i, column=0, sticky="w", padx=5, pady=3
            )

        ttk.Label(
            frame,
            text="Los cambios aquí son permanentes. Las casillas de la pantalla principal "
                 "solo afectan al trabajo actual.",
            wraplength=440,
        ).pack(anchor="w", pady=(10, 4))
        buttons = ttk.Frame(frame)
        buttons.pack(anchor="e", pady=(8, 0))

        def save_initial_settings():
            self.cfg["ajustes_iniciales"] = {key: bool(var.get()) for key, var in variables.items()}
            save_config(self.cfg)
            win.destroy()
            self.status.configure(text="Ajustes iniciales guardados.")

        ttk.Button(buttons, text="Cancelar", command=win.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Guardar ajustes", command=save_initial_settings).pack(side="left")
        self._center_window(win, self)
        win.grab_set()
        win.bind("<Escape>", lambda _event: win.destroy())

    def clear_all(self):
        """Restablece toda la aplicación a sus valores iniciales guardados."""
        self._undo_snapshot = self._snapshot_before_clear()
        # Vaciar todas las fotografías, incluso si algún hueco estaba desactivado.
        for slot in self.slots.values():
            slot.set_enabled(True)
            slot.set_image(None)

        # Restablecer el tipo de foto base y el tipo de ropa.
        self.base_is_normal = False
        self.base_description = ""
        self.clothing_var.set("Otros")
        self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
        self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
        self.bare_legs_var.set(False)

        # Cuerpo.
        self.chest_var.set(CHEST_OPTIONS[0])
        self.figure_var.set(FIGURE_OPTIONS[0])
        self.height_var.set(HEIGHT_OPTIONS[0])
        self.build_var.set(BUILD_OPTIONS[0])
        self.intensity_var.set(BODY_ADJUSTMENT_DEFAULTS["intensidad"])
        initial_checks = self.cfg.get("ajustes_iniciales", {})
        for key, var in self.check_vars.items():
            var.set(bool(initial_checks.get(key, key != "hombros")))

        # Pelo.
        self.hair_color_var.set(AUTO)
        self.hair_custom_var.set("")
        self.hair_fantasy_var.set("Seleccionar tono")
        self.bangs_var.set(AUTO)
        self.hairstyle_var.set(AUTO)
        self.hair_length_var.set(AUTO)

        # Piel y uñas.
        self.skin_tone_var.set(SKIN_OPTIONS[0])
        self.skin_custom_var.set("")
        self.clear_skin_reference()
        self.nail_length_var.set(AUTO)
        self.nail_shape_var.set(AUTO)
        self.nail_finish_var.set(AUTO)

        # Ropa.
        self.garment_length_var.set(AUTO)
        self.sleeves_var.set(AUTO)
        self.avoid_cleavage_var.set(False)

        # Descripciones e instrucciones adicionales.
        self.background_text.set("")
        self.pose_text.set("")
        self.extra.delete("1.0", "end")

        # Accesorios.
        self.accessories.clear()
        self.accessory_counter = 0
        self.accessory_list.delete(0, "end")
        self.tattoos.clear()
        self.makeup_references.clear()
        self.slots["maquillaje"].refresh_references()
        self.tattoo_index = 0
        self.tattoo_counter = 0
        self._show_tattoo()

        # Formato y estilo del mensaje.
        self.output_format_var.set(OUTPUT_FORMATS[0])
        self.prompt_style_var.set(PROMPT_STYLES[0])

        # Restablecer los ajustes de trabajo guardados, pero conservar Ajustes iniciales.
        self.cfg["ajustes"] = {}
        save_config(self.cfg)

        self.update_photo_mode_ui()
        self.update_color_controls()
        self.active_slot = None
        self.status.configure(text="Todo restablecido a los valores iniciales.")

    def update_bare_legs_option(self):
        """Muestra piernas descubiertas para Body o traje de baño en Ropa general."""
        if not hasattr(self, "bare_legs_choice_frame"):
            return
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        full_mode = mode in ("chroma", "con ropa")
        eligible_general_garment = (self.clothing_var.get() in ("Body", "Traje de baño")
                                    and self.slots["ropa"].image is not None)
        if full_mode and eligible_general_garment:
            self.bare_legs_choice_frame.grid()
        else:
            self.bare_legs_choice_frame.grid_remove()
            if self.bare_legs_var.get():
                self.bare_legs_var.set(False)
                self.save_bare_legs_setting()
        self.update_clothing_slot_states()

    def update_clothing_slot_states(self):
        """Hace excluyentes Ropa general y las referencias separadas de arriba/abajo."""
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        if mode not in ("chroma", "con ropa"):
            for key in ("ropa", "parte_arriba", "parte_abajo"):
                self.slots[key].set_enabled(False)
            return
        general_has = self.slots["ropa"].image is not None
        upper_has = self.slots["parte_arriba"].image is not None
        lower_has = self.slots["parte_abajo"].image is not None
        self.slots["ropa"].set_enabled(not (upper_has or lower_has))
        self.slots["parte_arriba"].set_enabled(not general_has)
        self.slots["parte_abajo"].set_enabled(not general_has)

    def on_bare_legs_toggle(self):
        """Alterna entre usar foto inferior y dejar las piernas al descubierto."""
        self.save_bare_legs_setting()
        self.update_bare_legs_option()

    def save_bare_legs_setting(self):
        """Guarda la preferencia sin borrar el resto de ajustes."""
        self.cfg.setdefault("ajustes", {})["piernas_al_descubierto"] = bool(self.bare_legs_var.get())
        save_config(self.cfg)

    def on_skin_tone_selected(self, _event=None):
        """Al elegir «Personalizado», abre directamente la foto de referencia."""
        if self.skin_tone_var.get() != "Personalizado":
            return
        self.update_color_controls()
        if self.skin_reference_image is None:
            self.after_idle(self.choose_skin_reference)

    def _make_color_picker(self, parent, row, variable, button_text, title):
        """Fila con botón, muestra de color y código hexadecimal (oculta hasta que haga falta)."""
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Button(frame, text=button_text,
                   command=lambda: self.pick_custom_color(variable, title)).pack(side="left")
        swatch = tk.Label(frame, width=4, relief="sunken", bg="#d9d9d9")
        swatch.pack(side="left", padx=6)
        ttk.Label(frame, textvariable=variable, width=9).pack(side="left")

        def refresh(*_):
            color = variable.get().strip()
            try:
                swatch.configure(bg=color if color.startswith("#") else "#d9d9d9")
            except tk.TclError:
                swatch.configure(bg="#d9d9d9")

        variable.trace_add("write", refresh)
        refresh()
        return frame

    def _on_mousewheel(self, event):
        """La rueda desplaza la página, salvo sobre listas y cuadros de texto (que se desplazan solos)."""
        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return
        if widget is None or widget.winfo_toplevel() is not self:
            return
        if isinstance(widget, (tk.Listbox, tk.Text)):
            return
        canvas = self.main_canvas
        box = canvas.bbox("all")
        if box and box[3] > canvas.winfo_height():
            canvas.yview_scroll(int(-event.delta / 120), "units")

    def clear_skin_reference(self):
        self.skin_reference_image = None
        self.skin_ref_label.configure(text="Sin foto")


    def copy_instructions(self):
        """Genera un paquete único o un número ilimitado de partes de hasta 9 fotos."""
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero una fotografía base (con mono chroma o ropa normal).", parent=self)
            return
        try:
            _prompt, references = self.build_prompt()
        except Exception as e:
            messagebox.showerror("No se pudo preparar la generación", f"Detalle: {e}", parent=self)
            return

        reference_count = len(references)
        total_photo_count = reference_count + 1
        hand_mode = self.base_is_normal and self.base_description.lower() == "solo uñas"
        if total_photo_count <= 9 or hand_mode:
            return self._copy_instructions_single()

        part_count = (reference_count + 7) // 8
        accepted = messagebox.askokcancel(
            "Generación en varias partes",
            f"Hay {total_photo_count} fotografías contando la foto BASE. Cambiador lo dividirá en {part_count} partes.\n\n"
            "Cada parte tendrá un máximo de 9 fotografías: la BASE en la primera parte y hasta 8 referencias por parte. "
            "Copia cada parte en orden y continúa siempre en la misma conversación de la IA; cada parte posterior "
            "continuará desde el resultado generado en la parte anterior.\n\n¿Quieres preparar las partes?",
            parent=self,
        )
        if not accepted:
            return
        return self._copy_instructions_split(references)

    def _copy_instructions_split(self, full_order):
        """Prepara todas las partes manteniendo cada referencia con su bloque de instrucciones."""
        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "tipo_prenda_arriba": self.upper_clothing_var.get(),
            "tipo_prenda_abajo": self.lower_clothing_var.get(),
            "piernas_al_descubierto": self.bare_legs_var.get(),
            "altura": self.height_var.get(),
            "complexion": self.build_var.get(),
            "tono_piel": self.skin_tone_var.get(),
            "tono_piel_personalizado": self.skin_custom_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "color_pelo_fantasia": self.hair_fantasy_var.get(),
            "evitar_escote": self.avoid_cleavage_var.get(),
            "intensidad": self.intensity_var.get(),
            "formato_salida": self.output_format_var.get(),
            "estilo_mensaje": self.prompt_style_var.get(),
            "flequillo": self.bangs_var.get(),
            "peinado_estilo": self.hairstyle_var.get(),
            "longitud_pelo": self.hair_length_var.get(),
            "unas_longitud": self.nail_length_var.get(),
            "unas_forma": self.nail_shape_var.get(),
            "unas_acabado": self.nail_finish_var.get(),
            "largo_prenda": self.garment_length_var.get(),
            "mangas": self.sleeves_var.get(),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)

        try:
            parts = self.build_prompts_multi_phase(full_order)
            if len(parts) < 2:
                raise RuntimeError("La generación no necesita dividirse en varias partes.")
            flattened = [item["filename"] for _prompt, order in parts for item in order]
            expected = [item["filename"] for item in full_order]
            if flattened != expected:
                raise RuntimeError(
                    "La distribución no conserva el orden original de las referencias. "
                    f"Esperado: {expected}; obtenido: {flattened}"
                )
            if any(len(order) > 8 for _prompt, order in parts):
                raise RuntimeError("Una parte supera el máximo de 8 referencias más la foto BASE.")

            package_dir = create_model_package(self.cfg)
            phase_dirs = []
            for part_number, (prompt, order) in enumerate(parts, start=1):
                phase_dir = package_dir / f"Parte_{part_number}"
                phase_dir.mkdir(parents=True, exist_ok=False)
                phase_dirs.append(phase_dir)
                if part_number == 1:
                    base_filename = (
                        "original.jpg" if self.base_is_normal and self.base_description.lower() == "solo uñas"
                        else ("original.jpg" if self.base_is_normal else "mono.jpg")
                    )
                    self.slots["base"].image.convert("RGB").save(
                        phase_dir / base_filename, "JPEG", quality=100, subsampling=0, optimize=True
                    )
                for item in order:
                    item["image"].convert("RGB").save(
                        phase_dir / item["filename"], "JPEG", quality=100, subsampling=0, optimize=True
                    )
                (phase_dir / "mensaje.txt").write_text(prompt, encoding="utf-8")
        except Exception as e:
            messagebox.showerror(
                "No se pudo preparar la generación",
                "No se han podido preparar todas las partes de fotografías y prompts.\n\n"
                f"Detalle: {e}",
                parent=self,
            )
            return

        self.last_package_dir = str(package_dir)
        try:
            self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
        except Exception:
            pass
        self.status.configure(text=f"{len(parts)} partes preparadas en: {package_dir}")
        self._show_multi_phase_window(package_dir, phase_dirs, parts)

    def _copy_phase_to_clipboard(self, phase_dir, prompt, references, step_number):
        """Copia el prompt y las fotografías de una parte en el orden exacto del mensaje."""
        try:
            self.clipboard_clear()
            self.clipboard_append(prompt)
            self.update()
            if os.name == "nt":
                import ctypes
                from ctypes import wintypes

                files = []
                if step_number == 1:
                    for base_name in ("original.jpg", "original.jpg", "mono.jpg"):
                        base_path = phase_dir / base_name
                        if base_path.is_file():
                            files.append(str(base_path))
                            break
                for item in references:
                    reference_path = phase_dir / item["filename"]
                    if reference_path.is_file():
                        files.append(str(reference_path))
                message_path = phase_dir / "mensaje.txt"
                if message_path.is_file():
                    files.append(str(message_path))
                if not files:
                    raise OSError("No se encontraron archivos para copiar en esta parte.")

                file_data = ("\0".join(files) + "\0\0").encode("utf-16le")

                class DROPFILES(ctypes.Structure):
                    _fields_ = [
                        ("pFiles", wintypes.DWORD), ("pt_x", wintypes.LONG),
                        ("pt_y", wintypes.LONG), ("fNC", wintypes.BOOL), ("fWide", wintypes.BOOL),
                    ]

                drop = DROPFILES(ctypes.sizeof(DROPFILES), 0, 0, False, True)
                user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
                kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
                kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                user32.SetClipboardData.restype = wintypes.HANDLE
                user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]

                hdrop = kernel32.GlobalAlloc(0x0002, ctypes.sizeof(drop) + len(file_data))
                if not hdrop:
                    raise OSError("No se pudo reservar memoria para copiar las fotografías.")
                ptr = kernel32.GlobalLock(hdrop)
                if not ptr:
                    raise OSError("No se pudo acceder a la memoria de las fotografías.")
                ctypes.memmove(ptr, ctypes.byref(drop), ctypes.sizeof(drop))
                ctypes.memmove(ptr + ctypes.sizeof(drop), file_data, len(file_data))
                kernel32.GlobalUnlock(hdrop)

                text_data = (prompt + "\0").encode("utf-16le")
                htext = kernel32.GlobalAlloc(0x0002, len(text_data))
                if not htext:
                    raise OSError("No se pudo reservar memoria para copiar el prompt.")
                tptr = kernel32.GlobalLock(htext)
                if not tptr:
                    raise OSError("No se pudo acceder a la memoria del prompt.")
                ctypes.memmove(tptr, text_data, len(text_data))
                kernel32.GlobalUnlock(htext)

                if not user32.OpenClipboard(None):
                    raise OSError("Windows no ha permitido abrir el portapapeles.")
                try:
                    user32.EmptyClipboard()
                    if not user32.SetClipboardData(15, hdrop):
                        raise OSError("No se pudieron copiar las fotografías.")
                    if not user32.SetClipboardData(13, htext):
                        raise OSError("No se pudo copiar el texto del prompt.")
                finally:
                    user32.CloseClipboard()

            self.status.configure(text=f"Parte {step_number} copiada al portapapeles: {phase_dir}")
        except Exception as e:
            messagebox.showerror(
                "No se pudo copiar la parte",
                f"Los archivos siguen guardados en esta carpeta:\n{phase_dir}\n\nDetalle: {e}",
                parent=self,
            )

    def _show_multi_phase_window(self, package_dir, phase_dirs, parts):
        """Ventana con un botón de copia por cada parte generada."""
        win = tk.Toplevel(self)
        height = min(680, 230 + len(parts) * 42)
        win.title("Copiar generación — Cambiador")
        win.geometry(f"500x{height}")
        win.minsize(440, min(320, height))
        win.resizable(True, True)
        win.transient(self)

        ttk.Label(
            win, text=f"Generación preparada en {len(parts)} partes",
            font=("Segoe UI", 13, "bold"),
        ).pack(padx=18, pady=(16, 5))

        ttk.Label(
            win,
            text="Pulsa cada parte en orden. Pega y envía la parte 1; después continúa en la misma conversación "
                 "de la IA con la parte 2 y las siguientes. No vuelvas a adjuntar la foto original en las partes "
                 "posteriores: la IA debe continuar desde su último resultado generado.",
            wraplength=455, justify="center",
        ).pack(padx=18, pady=(0, 12))

        list_frame = ttk.Frame(win)
        list_frame.pack(fill="both", expand=True, padx=24, pady=4)
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        list_canvas = tk.Canvas(list_frame, highlightthickness=0, height=min(360, len(parts) * 38))
        list_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=list_canvas.yview)
        list_canvas.configure(yscrollcommand=list_scroll.set)
        list_canvas.grid(row=0, column=0, sticky="nsew")
        list_scroll.grid(row=0, column=1, sticky="ns")
        buttons_frame = ttk.Frame(list_canvas)
        buttons_window = list_canvas.create_window((0, 0), window=buttons_frame, anchor="nw")

        def update_list_region(_event=None):
            list_canvas.configure(scrollregion=list_canvas.bbox("all"))

        def fit_buttons_width(event):
            list_canvas.itemconfigure(buttons_window, width=event.width)

        buttons_frame.bind("<Configure>", update_list_region)
        list_canvas.bind("<Configure>", fit_buttons_width)
        list_canvas.bind("<MouseWheel>", lambda event: list_canvas.yview_scroll(int(-event.delta / 120), "units"))
        for index, (_prompt, _order) in enumerate(parts):
            ttk.Button(
                buttons_frame,
                text=f"Copiar parte {index + 1}",
                command=lambda i=index: self._copy_phase_to_clipboard(
                    phase_dirs[i], parts[i][0], parts[i][1], i + 1
                ),
            ).pack(fill="x", pady=3)

        ttk.Button(win, text="Cerrar", command=win.destroy).pack(padx=24, pady=(10, 14), anchor="center")
        win.bind("<Escape>", lambda _event: win.destroy())
        self._center_window(win, self)
        win.grab_set()
        win.focus_set()

    def _copy_instructions_single(self):
        if not self.slots["base"].image:
            messagebox.showwarning("Falta la foto", "Sube primero una fotografía base (con mono chroma o ropa normal).")
            return

        self.cfg["ajustes"] = {
            "pecho": self.chest_var.get(),
            "figura": self.figure_var.get(),
            "tipo_prenda": self.clothing_var.get(),
            "tipo_prenda_arriba": self.upper_clothing_var.get(),
            "tipo_prenda_abajo": self.lower_clothing_var.get(),
            "piernas_al_descubierto": self.bare_legs_var.get(),
            "altura": self.height_var.get(),
            "complexion": self.build_var.get(),
            "tono_piel": self.skin_tone_var.get(),
            "tono_piel_personalizado": self.skin_custom_var.get(),
            "color_pelo": self.hair_color_var.get(),
            "color_pelo_personalizado": self.hair_custom_var.get(),
            "color_pelo_fantasia": self.hair_fantasy_var.get(),
            "evitar_escote": self.avoid_cleavage_var.get(),
            "intensidad": self.intensity_var.get(),
            "formato_salida": self.output_format_var.get(),
            "estilo_mensaje": self.prompt_style_var.get(),
            "flequillo": self.bangs_var.get(),
            "peinado_estilo": self.hairstyle_var.get(),
            "longitud_pelo": self.hair_length_var.get(),
            "unas_longitud": self.nail_length_var.get(),
            "unas_forma": self.nail_shape_var.get(),
            "unas_acabado": self.nail_finish_var.get(),
            "largo_prenda": self.garment_length_var.get(),
            "mangas": self.sleeves_var.get(),
            **{key: var.get() for key, var in self.check_vars.items()},
        }
        save_config(self.cfg)
        prompt, order = self.build_prompt()
        base_filename = "original.jpg" if self.base_is_normal and self.base_description.lower() == "solo uñas" else ("original.jpg" if self.base_is_normal else "mono.jpg")
        listing = "\n".join([f"  1. {base_filename} — foto BASE original"] + [
            f'  {i}. {item["filename"]} — {item["label"]}' for i, item in enumerate(order, 2)
        ])
        try:
            package_dir = create_model_package(self.cfg)
            self.slots["base"].image.convert("RGB").save(
                package_dir / base_filename, "JPEG", quality=100, subsampling=0, optimize=True
            )
            for item in order:
                item["image"].convert("RGB").save(
                    package_dir / item["filename"], "JPEG", quality=100, subsampling=0, optimize=True
                )
            (package_dir / "mensaje.txt").write_text(prompt, encoding="utf-8")
        except Exception as e:
            messagebox.showerror(
                "No se pudo crear el paquete",
                "No se han podido guardar las fotografías.\n\n"
                f"Detalle: {e}\n\nComprueba que tienes permisos para escribir "
                "en la carpeta donde está el programa.",
            )
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(prompt)
            self.update()
            # En Windows, publica los archivos reales (CF_HDROP) y el prompt (CF_UNICODETEXT)
            # como dos formatos del mismo portapapeles, para que la app destino elija.
            if os.name == "nt":
                import ctypes
                from ctypes import wintypes
                files = [str(x) for x in package_dir.iterdir() if x.is_file()]
                file_data = ("\0".join(files) + "\0\0").encode("utf-16le")
                class DROPFILES(ctypes.Structure):
                    _fields_ = [("pFiles", wintypes.DWORD), ("pt_x", wintypes.LONG), ("pt_y", wintypes.LONG), ("fNC", wintypes.BOOL), ("fWide", wintypes.BOOL)]
                drop = DROPFILES(ctypes.sizeof(DROPFILES), 0, 0, False, True)
                user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
                kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
                kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
                kernel32.GlobalLock.restype = ctypes.c_void_p
                kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
                kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
                user32.SetClipboardData.restype = wintypes.HANDLE
                user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
                hdrop = kernel32.GlobalAlloc(0x0002, ctypes.sizeof(drop) + len(file_data))
                ptr = kernel32.GlobalLock(hdrop)
                ctypes.memmove(ptr, ctypes.byref(drop), ctypes.sizeof(drop))
                ctypes.memmove(ptr + ctypes.sizeof(drop), file_data, len(file_data))
                kernel32.GlobalUnlock(hdrop)
                text_data = (prompt + "\0").encode("utf-16le")
                htext = kernel32.GlobalAlloc(0x0002, len(text_data))
                tptr = kernel32.GlobalLock(htext)
                ctypes.memmove(tptr, text_data, len(text_data))
                kernel32.GlobalUnlock(htext)
                if not user32.OpenClipboard(None):
                    raise OSError("Windows no ha permitido abrir el portapapeles.")
                try:
                    user32.EmptyClipboard()
                    if not user32.SetClipboardData(15, hdrop):
                        raise OSError("No se pudieron copiar las fotografías.")
                    if not user32.SetClipboardData(13, htext):
                        raise OSError("No se pudo copiar el texto del prompt.")
                finally:
                    user32.CloseClipboard()
        except Exception as e:
            messagebox.showerror("Error con el portapapeles", f"Se preparó la carpeta, pero no se pudo copiar su contenido al portapapeles:\n{e}")
        self.last_package_dir = str(package_dir)
        try:
            self.last_package_file.write_text(self.last_package_dir, encoding="utf-8")
        except Exception:
            pass
        self.status.configure(text=f"Paquete preparado en: {package_dir}")
        messagebox.showinfo(
            "Paquete preparado",
            "La carpeta se ha preparado con todas las fotografías y mensaje.txt.\n\n"
            "IMPORTANTE: comprueba que las fotografías aparecen como archivos adjuntos en el chat de la IA. Si no aparecen automáticamente, abre esta carpeta, selecciona las imágenes y arrástralas al chat (o adjúntalas con el botón +). Después pega el texto del prompt. Pegar solo el texto NO envía las fotografías.\n\n"
            f"Carpeta: {package_dir}\n\n"
            f"Contenido: {listing}",
        )
        try:
            os.startfile(package_dir)
        except Exception:
            pass



def _report_startup_error(exc_type, exc_value, exc_tb):
    """Deja constancia visible de cualquier fallo de arranque o callback."""
    details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    log_path = Path.home() / "Cambiador_error_arranque.txt"
    try:
        log_path.write_text(details, encoding="utf-8")
    except Exception:
        log_path = None
    try:
        message = (
            "Cambiador ha encontrado un error y no puede continuar.\n\n"
            + str(exc_value)
        )
        if log_path is not None:
            message += f"\n\nSe ha guardado el detalle completo en:\n{log_path}"
        messagebox.showerror("Error al iniciar Cambiador", message)
    except Exception:
        pass


if __name__ == "__main__":
    try:
        application = App()
        application.report_callback_exception = _report_startup_error
        application.mainloop()
    except Exception:
        _report_startup_error(*__import__("sys").exc_info())
