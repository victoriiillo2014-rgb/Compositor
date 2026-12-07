"""Componentes reutilizables para visualizar y seleccionar imágenes."""
import tkinter as tk
import traceback
import weakref
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageGrab, ImageTk, ImageOps

try:
    from tkinterdnd2 import DND_FILES
except ImportError:
    DND_FILES = None

from .constantes import *

class ImageView(tk.Canvas):
    """Muestra una imagen ajustada al espacio disponible y se reescala sola."""

    def __init__(self, master, placeholder="(sin imagen)", upscale=False, on_click=None):
        super().__init__(master, width=50, height=50, bg="#e4e4e4", highlightthickness=0)
        self.placeholder = placeholder
        self.upscale = upscale
        self.image = None
        self._tk = None
        self._job = None
        self.bind("<Configure>", self._schedule)
        if on_click:
            self.bind("<Button-1>", lambda _e: on_click())
            self.configure(cursor="hand2")

    def set_image(self, img):
        self.image = img
        self._draw()

    def _schedule(self, _event=None):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(40, self._draw)

    def _draw(self):
        self._job = None
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 10 or h < 10:
            return
        if self.image is None:
            self.create_text(w / 2, h / 2, text=self.placeholder, fill="#666",
                             width=max(w - 12, 20), justify="center")
            return
        iw, ih = self.image.size
        scale = min(w / iw, h / ih)
        if not self.upscale:
            scale = min(scale, 1.0)
        size = (max(1, int(iw * scale)), max(1, int(ih * scale)))
        self._tk = ImageTk.PhotoImage(self.image.resize(size, Image.LANCZOS))
        self.create_image(w / 2, h / 2, image=self._tk)


class ZoomImageView(tk.Canvas):
    """Visor ampliable: rueda para zoom y arrastre para desplazarse."""
    def __init__(self, master, image):
        super().__init__(master, background="#202020", highlightthickness=0)
        self.original = image.copy()
        self.scale = 1.0
        self.photo = None
        self.item = None
        self.bind("<Configure>", self._fit_once)
        self.bind("<MouseWheel>", self._zoom)
        self.bind("<ButtonPress-1>", self._pan_start)
        self.bind("<B1-Motion>", self._pan_move)
        self._fitted = False
        self._draw()

    def _fit_once(self, _event=None):
        if self._fitted or self.winfo_width() < 20 or self.winfo_height() < 20:
            return
        self._fitted = True
        self.scale = min(self.winfo_width() / self.original.width,
                         self.winfo_height() / self.original.height, 1.0)
        self._draw()

    def _draw(self):
        self.delete("all")
        w = max(1, int(self.original.width * self.scale))
        h = max(1, int(self.original.height * self.scale))
        resized = self.original.resize((w, h), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(resized)
        self.item = self.create_image(0, 0, anchor="nw", image=self.photo)
        self.configure(scrollregion=(0, 0, w, h))

    def _zoom(self, event):
        factor = 1.15 if event.delta > 0 else 1 / 1.15
        new_scale = max(0.1, min(6.0, self.scale * factor))
        if new_scale != self.scale:
            self.scale = new_scale
            self._draw()

    def _pan_start(self, event):
        self.scan_mark(event.x, event.y)

    def _pan_move(self, event):
        self.scan_dragto(event.x, event.y, gain=1)


class HairCropDialog:
    """Permite seleccionar y ampliar la zona de cabello antes de usar la referencia."""
    def __init__(self, parent, image, slot_label="referencia"):
        self.image = image.copy()
        self.result = None
        self.scale = min(850 / image.width, 570 / image.height, 1.0)
        self.start = None
        self.rect = None
        self.photo = None
        self.win = tk.Toplevel(parent)
        self.win.title(f"Seleccionar zona de {slot_label}")
        self.win.geometry("1000x760")
        self.win.minsize(600, 450)
        self.win.transient(parent)
        self.win.grab_set()
        ttk.Label(self.win, text="Amplía con +/− y arrastra para marcar la zona exacta que quieres que la IA observe.").pack(pady=(10, 5))
        tools = ttk.Frame(self.win)
        tools.pack(fill="x", padx=10)
        ttk.Button(tools, text="−", width=4, command=lambda: self.zoom(0.8)).pack(side="left")
        ttk.Button(tools, text="+", width=4, command=lambda: self.zoom(1.25)).pack(side="left", padx=4)
        ttk.Button(tools, text="Ajustar", command=self.fit).pack(side="left", padx=4)
        # Acción principal también arriba, siempre a la vista incluso en pantallas bajas.
        ttk.Button(tools, text="ACEPTAR SELECCIÓN", command=self.accept).pack(side="right", padx=6)
        # Los botones se fijan abajo antes de crear el área expansible,
        # para que nunca queden fuera de la ventana.
        buttons = ttk.Frame(self.win)
        buttons.pack(side="bottom", fill="x", pady=(4, 12))
        ttk.Button(buttons, text="Cancelar", command=self.win.destroy).pack(side="left", padx=5)
        ttk.Button(buttons, text="Usar selección", command=self.accept).pack(side="left", padx=5)
        area = ttk.Frame(self.win)
        area.pack(fill="both", expand=True, padx=10, pady=8)
        self.canvas = tk.Canvas(area, bg="#202020", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        xs = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        ys = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        xs.grid(row=1, column=0, sticky="ew")
        ys.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        area.rowconfigure(0, weight=1); area.columnconfigure(0, weight=1)
        self.canvas.bind("<ButtonPress-1>", self.begin)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.finish)
        self.draw()
        self.win.bind("<Escape>", lambda _e: self.win.destroy())
        parent.wait_window(self.win)

    def draw(self):
        w = max(1, int(self.image.width * self.scale))
        h = max(1, int(self.image.height * self.scale))
        self.photo = ImageTk.PhotoImage(self.image.resize((w, h), Image.LANCZOS))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo, tags="photo")
        self.canvas.configure(scrollregion=(0, 0, w, h))
        self.rect = None

    def fit(self):
        self.scale = min(850 / self.image.width, 570 / self.image.height, 1.0)
        self.draw()

    def zoom(self, factor):
        self.scale = max(0.1, min(5.0, self.scale * factor))
        self.draw()

    def begin(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        self.start = (x, y)
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(x, y, x, y, outline="#00ff66", width=3)

    def drag(self, event):
        if self.start and self.rect:
            x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            self.canvas.coords(self.rect, self.start[0], self.start[1], x, y)

    def finish(self, _event):
        pass

    def accept(self):
        if not self.rect:
            messagebox.showinfo("Selecciona el cabello", "Arrastra sobre la imagen para marcar la zona que quieres recortar.", parent=self.win)
            return
        x1, y1, x2, y2 = self.canvas.coords(self.rect)
        left, right = sorted((int(x1 / self.scale), int(x2 / self.scale)))
        top, bottom = sorted((int(y1 / self.scale), int(y2 / self.scale)))
        left, top = max(0, left), max(0, top)
        right, bottom = min(self.image.width, right), min(self.image.height, bottom)
        if right - left < 10 or bottom - top < 10:
            messagebox.showinfo("Recorte demasiado pequeño", "Selecciona una zona un poco más grande.", parent=self.win)
            return
        self.result = self.image.crop((left, top, right, bottom))
        self.win.destroy()


class ImageSlot(ttk.LabelFrame):
    def __init__(self, master, title, app):
        super().__init__(master, text=title, padding=6)
        # Guardar la instancia Python de App directamente en __dict__.
        # No usar atributos normales de Tkinter ni winfo_toplevel(): en este
        # proyecto pueden resolver al intérprete Tcl (_tkinter.tkapp).
        self.__dict__["_app_instance"] = app
        self.image = None
        self.base_title = title
        self.source_path = None
        self.view = ImageView(
            self,
            placeholder="Haz clic para elegir una foto\n(o pasa el ratón y Ctrl+V)",
            upscale=True, on_click=self.preview_or_choose,
        )
        self.view.grid(row=0, column=0, columnspan=4, sticky="nsew")
        self.enabled = True
        self.buttons = [
            ttk.Button(self, text="Ver", command=self.preview),
            ttk.Button(self, text="Elegir", command=self.choose),
            ttk.Button(self, text="Pegar", command=self.paste),
            ttk.Button(self, text="Quitar", command=self.clear),
        ]
        for col, button in enumerate(self.buttons):
            button.grid(row=1, column=col, pady=(5, 0), sticky="ew")
        self.rowconfigure(0, weight=1, minsize=125)
        self.columnconfigure((0, 1, 2, 3), weight=1, uniform="slotbuttons")
        for widget in (self, self.view):
            widget.bind("<Enter>", lambda _e: setattr(self._controller(), "active_slot", self))
        if DND_FILES is not None:
            self.view.drop_target_register(DND_FILES)
            self.view.dnd_bind("<<Drop>>", self._drop_file)

    def _controller(self):
        # Recuperar exactamente el objeto App que se pasó al crear el slot.
        # La lectura directa de __dict__ evita el __getattr__ especial de Tkinter.
        controller = self.__dict__.get("_app_instance")
        if controller is None:
            raise RuntimeError("No se ha podido recuperar la instancia principal de Cambiador.")
        return controller

    def set_image(self, img, source_path=None):
        self.image = img
        self.source_path = str(source_path) if source_path else None
        self.view.set_image(img)
        if img is None:
            self.configure(text=self.base_title)
        else:
            source = Path(self.source_path).name if self.source_path else "imagen pegada"
            self.configure(text=f"{self.base_title} · {img.width}×{img.height} · {source[:22]}")
        app = self._controller()
        if self in (app.slots.get("ropa"), app.slots.get("parte_arriba"), app.slots.get("parte_abajo")):
            app.update_clothing_slot_states()
            app.update_bare_legs_option()

    def set_enabled(self, enabled):
        # «enabled» conserva el permiso general del modo de trabajo.
        # Si se eligen piernas descubiertas, la ranura inferior sigue disponible
        # como referencia anatómica opcional (forma, proporciones y posición).
        self.enabled = bool(enabled)
        bare_legs_reference = (
            self is self._controller().slots.get("parte_abajo")
            and bool(getattr(self._controller(), "bare_legs_var", None))
            and self._controller().bare_legs_var.get()
        )
        available = self.enabled
        state = "normal" if available else "disabled"
        for button in self.buttons:
            button.configure(state=state)
        self.view.configure(
            bg="#e4e4e4" if available else "#d5d5d5",
            cursor="hand2" if available else "arrow"
        )
        if bare_legs_reference:
            self.view.placeholder = "Referencia de piernas\n(solo anatomía y forma)"
        else:
            self.view.placeholder = (
                "Haz clic para elegir una foto\n(o pasa el ratón y Ctrl+V)"
                if self.enabled else "No disponible en este modo"
            )
        self.view._draw()

    def _drop_file(self, event):
        try:
            paths = self._controller().tk.splitlist(event.data)
            if paths:
                if self is self._controller().slots.get("base") and not self._ask_base_type():
                    return "break"
                self._load_path(paths[0])
        except Exception as e:
            messagebox.showerror("No se pudo cargar el archivo", str(e), parent=self._controller())
        return "break"

    def preview_or_choose(self):
        if not self.enabled:
            return
        if self.image is None:
            self.choose()
        else:
            self.preview()

    def preview(self):
        if not self.enabled:
            return
        if self.image is None:
            self.choose()
            return
        win = tk.Toplevel(self)
        win.title(f"Vista ampliada — {self.cget('text')}")
        win.geometry("1050x820")
        win.minsize(520, 420)
        win.transient(self.winfo_toplevel())
        win.columnconfigure(0, weight=1)
        win.rowconfigure(0, weight=1)
        viewer = ZoomImageView(win, self.image)
        viewer.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        xbar = ttk.Scrollbar(win, orient="horizontal", command=viewer.xview)
        ybar = ttk.Scrollbar(win, orient="vertical", command=viewer.yview)
        xbar.grid(row=1, column=0, sticky="ew", padx=10)
        ybar.grid(row=0, column=1, sticky="ns", pady=10)
        viewer.configure(xscrollcommand=xbar.set, yscrollcommand=ybar.set)
        ttk.Label(win, text=f"{self.image.width} × {self.image.height} píxeles",
                  anchor="center").grid(row=2, column=0, sticky="ew", padx=10, pady=(4, 6))
        ttk.Button(win, text="Cerrar", command=win.destroy).grid(row=3, column=0, pady=(0, 10))
        win.bind("<Escape>", lambda _e: win.destroy())

    def _ask_base_type(self):
        if self is not self._controller().slots.get("base"):
            return True
        answer = messagebox.askyesnocancel(
            "Tipo de fotografía",
            "¿La foto base muestra a una persona con mono chroma?\n\nSí = mono chroma\nNo = elegir tipo de foto",
            parent=self._controller(),
        )
        if answer is None:
            return False
        if answer:
            self._controller().base_is_normal = False
            self._controller().base_description = ""
            self._controller().update_photo_mode_ui()
            return True

        mode = self._controller().choose_normal_photo_mode()
        if mode is None:
            return False
        self._controller().base_is_normal = True
        self._controller().base_description = mode.lower()
        # Aplicar el modo inmediatamente, sin esperar a que se cargue la foto base.
        self._controller().update_photo_mode_ui()
        return True

    def choose(self):
        if not self.enabled:
            return
        try:
            if not self._ask_base_type():
                return
        except Exception as e:
            messagebox.showerror(
                "No se pudo continuar",
                f"Ha fallado la selección del tipo de foto base:\\n{e}",
                parent=self._controller(),
            )
            return

        # En Windows, abrir el diálogo nativo de archivos dentro de la misma
        # llamada que acaba de cerrar otro diálogo modal puede dejarlo sin abrir.
        # Diferirlo al siguiente ciclo de eventos garantiza que el modal anterior
        # haya terminado de liberar el foco y la captura.
        if self is self._controller().slots.get("base"):
            self.after(150, self._open_file_dialog)
        else:
            self._open_file_dialog()

    def _open_file_dialog(self):
        try:
            path = self._controller().choose_image_path(
                title="Elegir imagen",
                filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")],
                parent=self._controller(),
            )
            if path:
                self._load_path(path)
        except Exception as e:
            messagebox.showerror(
                "No se pudo elegir la imagen",
                f"El explorador de archivos no se pudo abrir o cargar la imagen:\\n{e}",
                parent=self._controller(),
            )

    def _load_path(self, path):
        try:
            if self is self._controller().slots.get("ropa"):
                clothing_type = self._controller().ask_clothing_reference_type()
                if clothing_type is None:
                    return
                self._controller().clothing_var.set(clothing_type)
            elif self is self._controller().slots.get("parte_arriba"):
                garment_type = self._controller().ask_clothing_part_type("parte_arriba")
                if garment_type is None:
                    return
                self._controller().upper_clothing_var.set(garment_type)
            elif (
                self is self._controller().slots.get("parte_abajo")
                and not self._controller().bare_legs_var.get()
            ):
                garment_type = self._controller().ask_clothing_part_type("parte_abajo")
                if garment_type is None:
                    return
                self._controller().lower_clothing_var.set(garment_type)
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            img = img.convert("RGB")
            if self is not self._controller().slots.get("base"):
                crop = HairCropDialog(self.winfo_toplevel(), img, self.base_title).result
                if crop is None:
                    return
                img = crop
            self.set_image(img, source_path=path)
            if self is self._controller().slots.get("parte_arriba"):
                self._controller().update_bare_legs_option()
            if self is self._controller().slots.get("base"):
                self._controller().update_photo_mode_ui()
        except Exception as e:
            # Mostrar el traceback completo facilita identificar errores de atributos
            # que antes quedaban ocultos detrás de un mensaje demasiado breve.
            details = traceback.format_exc()
            messagebox.showerror(
                "Error al cargar la imagen",
                f"No se pudo abrir la imagen:\n{e}\n\nDetalles técnicos:\n{details}",
                parent=self.winfo_toplevel(),
            )

    def paste(self):
        if not self.enabled:
            return
        if not self._ask_base_type():
            return
        try:
            data = ImageGrab.grabclipboard()
        except Exception:
            data = None
        if isinstance(data, Image.Image):
            if self is self._controller().slots.get("ropa"):
                clothing_type = self._controller().ask_clothing_reference_type()
                if clothing_type is None:
                    return
                self._controller().clothing_var.set(clothing_type)
            elif self is self._controller().slots.get("parte_arriba"):
                garment_type = self._controller().ask_clothing_part_type("parte_arriba")
                if garment_type is None:
                    return
                self._controller().upper_clothing_var.set(garment_type)
            elif (
                self is self._controller().slots.get("parte_abajo")
                and not self._controller().bare_legs_var.get()
            ):
                garment_type = self._controller().ask_clothing_part_type("parte_abajo")
                if garment_type is None:
                    return
                self._controller().lower_clothing_var.set(garment_type)
            img = data.convert("RGB")
            if self is not self._controller().slots.get("base"):
                crop = HairCropDialog(self.winfo_toplevel(), img, self.base_title).result
                if crop is None:
                    return
                img = crop
            self.set_image(img)
            if self is self._controller().slots.get("parte_arriba"):
                self._controller().update_bare_legs_option()
            if self is self._controller().slots.get("base"):
                self._controller().update_photo_mode_ui()
        elif isinstance(data, list) and data:
            self._load_path(data[0])
        else:
            messagebox.showinfo(
                "Portapapeles vacío",
                "Primero copia una imagen (por ejemplo, clic derecho → «Copiar imagen» "
                "en el navegador o Ctrl+C sobre un archivo) y vuelve a pulsar «Pegar».",
            )

    def clear(self):
        if not self.enabled:
            return
        self.set_image(None)
        if self is self._controller().slots.get("ropa"):
            self._controller().clothing_var.set("Otros")
        app = self._controller()
        if self in (app.slots.get("ropa"), app.slots.get("parte_arriba"), app.slots.get("parte_abajo")):
            app.update_clothing_slot_states()
            app.update_bare_legs_option()
        if self is self._controller().slots.get("base"):
            self._controller().base_is_normal = False
            self._controller().base_description = ""
            self._controller().update_photo_mode_ui()
