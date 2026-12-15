"""Ventana de carga animada propia de Compositor."""
from __future__ import annotations
import tkinter as tk
import sys
from pathlib import Path
from PIL import Image, ImageSequence, ImageTk

class AnimatedLoadingWindow:
    """Ventana centrada con reproducción real de los fotogramas del GIF propio."""
    def __init__(self, parent, message, startup=False):
        self.parent = parent
        self.win = tk.Toplevel(parent)
        self.win.overrideredirect(True)
        self.win.configure(bg="#071530")
        self.win.attributes("-topmost", True)
        width, height = (410, 300) if startup else (310, 235)
        self.win.geometry(f"{width}x{height}+{(self.win.winfo_screenwidth()-width)//2}+{(self.win.winfo_screenheight()-height)//2}")
        self.frames = []
        self._after_id = None
        # El GIF original se genera en compositor/precarga.gif y PyInstaller
        # lo conserva en Internal/compositor/precarga.gif.
        package_dir = Path(__file__).resolve().parents[2]
        gif_path = package_dir / "precarga.gif"
        if not gif_path.is_file():
            # Compatibilidad con instalaciones anteriores que lo tuvieran en raíz.
            app_root = (Path(sys.executable).resolve().parent if getattr(sys, "frozen", False)
                        else Path(__file__).resolve().parents[3])
            gif_path = app_root / "precarga.gif"
        if not gif_path.is_file():
            gif_path = package_dir.parent / "icono.ico"
        if not gif_path.is_file():
            gif_path = package_dir / "icono.ico"
        try:
            with Image.open(gif_path) as source:
                for frame in ImageSequence.Iterator(source):
                    frame = frame.convert("RGBA")
                    frame.thumbnail((132, 132), Image.Resampling.LANCZOS)
                    self.frames.append(ImageTk.PhotoImage(frame.copy()))
        except Exception:
            self.frames = []
        self.image_label = tk.Label(self.win, bg="#071530")
        self.image_label.pack(pady=(24, 10))
        tk.Label(self.win, text=message, bg="#071530", fg="#eaf8ff",
                 font=("Segoe UI", 10 if startup else 9, "bold"),
                 wraplength=width-36, justify="center").pack(padx=16, pady=(0, 20))
        self.win.update_idletasks()
        self._animate(0)

    def _animate(self, index):
        if not self.frames or not self.win.winfo_exists():
            return
        self.image_label.configure(image=self.frames[index])
        self._after_id = self.win.after(75, self._animate, (index + 1) % len(self.frames))

    def close(self):
        try:
            if self._after_id is not None:
                self.win.after_cancel(self._after_id)
            self.win.destroy()
        except tk.TclError:
            pass
