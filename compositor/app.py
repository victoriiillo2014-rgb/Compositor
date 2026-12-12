"""Interfaz inicial de Compositor: referencias, piezas y editor de cuadrícula."""
from __future__ import annotations
import json
import os
import sys
import uuid
import math
import re
import zipfile
import tkinter as tk
from compositor.image_instructions import GENERAL_IMAGE_INSTRUCTIONS, TEXT1_VISUAL_INTEGRITY
from tkinter import ttk, filedialog, messagebox, simpledialog
from pathlib import Path
from PIL import Image, ImageGrab, ImageOps, ImageTk

APP_VERSION = "0.8c4 - Independiente"
IMAGE_TYPES = (("Imágenes compatibles", "*.jpg *.jpeg *.png *.webp *.bmp *.gif *.tif *.tiff"), ("Todos los archivos", "*.*"))
PERSON_TRAIT_LABELS = (("makeup", "Maquillaje"), ("clothing", "Ropa"), ("footwear", "Calzado"), ("nails", "Uñas"), ("accessories", "Accesorios"))
BACKGROUND_TRAIT_LABELS = (
    ("architecture", "Arquitectura"), ("walls", "Paredes"), ("floor", "Suelo"),
    ("ceiling", "Techo"), ("doors_windows", "Puertas y ventanas"),
    ("furniture", "Mobiliario"), ("decoration", "Decoración"), ("objects", "Objetos"),
    ("lighting", "Iluminación"), ("colors", "Colores"), ("materials", "Materiales"),
    ("layout", "Distribución"), ("perspective", "Perspectiva"),
    ("shadows_reflections", "Sombras y reflejos"), ("framing", "Encuadre"),
)

def _default_person_traits():
    return {key: True for key, _label in PERSON_TRAIT_LABELS}


def _normalize_mirror_zones(raw_zones):
    """Valida y limita las zonas guardadas al área real de la fotografía."""
    if not isinstance(raw_zones, list):
        return []
    zones = []
    for zone in raw_zones:
        if not isinstance(zone, dict):
            continue
        try:
            x, y, w, h = (float(zone[key]) for key in ("x", "y", "w", "h"))
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not all(math.isfinite(value) for value in (x, y, w, h)) or w <= 0 or h <= 0:
            continue
        left = min(1.0, max(0.0, x))
        top = min(1.0, max(0.0, y))
        right = min(1.0, max(0.0, x + w))
        bottom = min(1.0, max(0.0, y + h))
        if right <= left or bottom <= top:
            continue
        zones.append({"x": left, "y": top, "w": right - left, "h": bottom - top})
    return zones

class HairCropDialog:
    """Recorte con zoom y selección rectangular, siguiendo el comportamiento de Cambiador."""
    def __init__(self,parent,image,slot_label="referencia",allow_full_image=False):
        self.image=image.copy(); self.result=None; self.scale=min(850/image.width,570/image.height,1.0)
        self.start=None; self.rect=None; self.photo=None
        self.win=tk.Toplevel(parent); self.win.title(f"Seleccionar zona de {slot_label}")
        self.win.geometry("1000x760"); self.win.minsize(600,450); self.win.transient(parent)
        try: self.win.state("zoomed")
        except tk.TclError: pass
        self.win.grab_set()
        ttk.Label(self.win,text="Amplía con +/− y arrastra para marcar la zona exacta que quieres utilizar.").pack(pady=(10,5))
        tools=ttk.Frame(self.win); tools.pack(fill="x",padx=10)
        ttk.Button(tools,text="−",width=4,command=lambda:self.zoom(0.8)).pack(side="left")
        ttk.Button(tools,text="+",width=4,command=lambda:self.zoom(1.25)).pack(side="left",padx=4)
        ttk.Button(tools,text="Ajustar",command=self.fit).pack(side="left",padx=4)
        if allow_full_image:
            ttk.Button(tools,text="Usar imagen completa",command=self.accept_full).pack(side="left",padx=8)
        ttk.Button(tools,text="ACEPTAR SELECCIÓN",command=self.accept).pack(side="right",padx=6)
        buttons=ttk.Frame(self.win); buttons.pack(side="bottom",fill="x",pady=(4,12))
        ttk.Button(buttons,text="Cancelar",command=self.win.destroy).pack(side="left",padx=5)
        ttk.Button(buttons,text="Usar selección",command=self.accept).pack(side="left",padx=5)
        area=ttk.Frame(self.win); area.pack(fill="both",expand=True,padx=10,pady=8)
        self.canvas=tk.Canvas(area,bg="#202020",highlightthickness=0); self.canvas.grid(row=0,column=0,sticky="nsew")
        xs=ttk.Scrollbar(area,orient="horizontal",command=self.canvas.xview); ys=ttk.Scrollbar(area,orient="vertical",command=self.canvas.yview)
        xs.grid(row=1,column=0,sticky="ew"); ys.grid(row=0,column=1,sticky="ns")
        self.canvas.configure(xscrollcommand=xs.set,yscrollcommand=ys.set)
        area.rowconfigure(0,weight=1); area.columnconfigure(0,weight=1)
        self.canvas.bind("<ButtonPress-1>",self.begin); self.canvas.bind("<B1-Motion>",self.drag); self.canvas.bind("<ButtonRelease-1>",self.finish)
        self.draw(); self.win.bind("<Escape>",lambda _e:self.win.destroy()); parent.wait_window(self.win)
    def draw(self):
        w=max(1,int(self.image.width*self.scale)); h=max(1,int(self.image.height*self.scale))
        self.photo=ImageTk.PhotoImage(self.image.resize((w,h),Image.Resampling.LANCZOS))
        self.canvas.delete("all"); self.canvas.create_image(0,0,anchor="nw",image=self.photo,tags="photo")
        self.canvas.configure(scrollregion=(0,0,w,h)); self.rect=None
    def fit(self):
        self.scale=min(850/self.image.width,570/self.image.height,1.0); self.draw()
    def zoom(self,factor):
        self.scale=max(.1,min(5.0,self.scale*factor)); self.draw()
    def begin(self,event):
        x,y=self.canvas.canvasx(event.x),self.canvas.canvasy(event.y); self.start=(x,y)
        if self.rect:self.canvas.delete(self.rect)
        self.rect=self.canvas.create_rectangle(x,y,x,y,outline="#00ff66",width=3)
    def drag(self,event):
        if self.start and self.rect:
            x,y=self.canvas.canvasx(event.x),self.canvas.canvasy(event.y); self.canvas.coords(self.rect,self.start[0],self.start[1],x,y)
    def finish(self,_event): pass
    def accept_full(self):
        self.result=self.image.copy()
        self.win.destroy()

    def accept(self):
        if not self.rect:
            messagebox.showinfo("Selecciona el recorte","Arrastra sobre la imagen para marcar la zona que quieres recortar.",parent=self.win); return
        x1,y1,x2,y2=self.canvas.coords(self.rect)
        left,right=sorted((int(x1/self.scale),int(x2/self.scale))); top,bottom=sorted((int(y1/self.scale),int(y2/self.scale)))
        left,top=max(0,left),max(0,top); right,bottom=min(self.image.width,right),min(self.image.height,bottom)
        if right-left<10 or bottom-top<10:
            messagebox.showinfo("Recorte demasiado pequeño","Selecciona una zona un poco más grande.",parent=self.win); return
        self.result=self.image.crop((left,top,right,bottom)); self.win.destroy()


class MirrorSelectionDialog:
    """Permite marcar varias zonas de espejo sobre la fotografía completa."""
    def __init__(self,parent,image,initial_zones=None,zone_label="Espejo",window_title=None,help_text=None,allow_empty=False):
        self.zone_label=zone_label
        self.allow_empty=allow_empty
        self.image=image.convert("RGB").copy()
        self.zones=[dict(zone) for zone in (initial_zones or [])]
        self.result=None
        self.scale=min(900/self.image.width,570/self.image.height,1.0)
        self.start=None; self.rect=None; self.photo=None
        self.win=tk.Toplevel(parent); self.win.title(window_title or "Marcar zonas de espejo")
        self.win.geometry("1080x790"); self.win.minsize(650,480); self.win.transient(parent)
        try: self.win.state("zoomed")
        except tk.TclError: pass
        ttk.Label(self.win,text=(help_text or "Marca con el ratón cada espejo o superficie de espejo. Puedes señalar varias zonas en la misma fotografía."),
            wraplength=900,justify="center").pack(pady=(10,5))
        tools=ttk.Frame(self.win); tools.pack(fill="x",padx=10)
        ttk.Button(tools,text="−",width=4,command=lambda:self.zoom(0.8)).pack(side="left")
        ttk.Button(tools,text="+",width=4,command=lambda:self.zoom(1.25)).pack(side="left",padx=4)
        ttk.Button(tools,text="Ajustar",command=self.fit).pack(side="left",padx=4)
        ttk.Button(tools,text="Deshacer última",command=self.undo).pack(side="left",padx=(12,3))
        ttk.Button(tools,text="Borrar todas",command=self.clear).pack(side="left",padx=3)
        ttk.Button(tools,text="ACEPTAR ZONAS",command=self.accept).pack(side="right",padx=6)
        self.counter=tk.StringVar(value=self._count_text())
        ttk.Label(tools,textvariable=self.counter).pack(side="right",padx=10)
        buttons=ttk.Frame(self.win); buttons.pack(side="bottom",fill="x",pady=(4,12))
        ttk.Button(buttons,text="Cancelar",command=self.win.destroy).pack(side="left",padx=5)
        ttk.Button(buttons,text="Guardar zonas marcadas",command=self.accept).pack(side="right",padx=5)
        area=ttk.Frame(self.win); area.pack(fill="both",expand=True,padx=10,pady=8)
        self.canvas=tk.Canvas(area,bg="#202020",highlightthickness=0)
        self.canvas.grid(row=0,column=0,sticky="nsew")
        xs=ttk.Scrollbar(area,orient="horizontal",command=self.canvas.xview)
        ys=ttk.Scrollbar(area,orient="vertical",command=self.canvas.yview)
        xs.grid(row=1,column=0,sticky="ew"); ys.grid(row=0,column=1,sticky="ns")
        self.canvas.configure(xscrollcommand=xs.set,yscrollcommand=ys.set)
        area.rowconfigure(0,weight=1); area.columnconfigure(0,weight=1)
        self.canvas.bind("<ButtonPress-1>",self.begin)
        self.canvas.bind("<B1-Motion>",self.drag)
        self.canvas.bind("<ButtonRelease-1>",self.finish)
        self.draw()
        self.win.bind("<Escape>",lambda _e:self.win.destroy())
        parent.wait_window(self.win)
    def _count_text(self):
        return f"{len(self.zones)} zona(s) marcada(s)"
    def draw(self):
        w=max(1,int(self.image.width*self.scale)); h=max(1,int(self.image.height*self.scale))
        self.photo=ImageTk.PhotoImage(self.image.resize((w,h),Image.Resampling.LANCZOS))
        self.canvas.delete("all")
        self.canvas.create_image(0,0,anchor="nw",image=self.photo,tags="photo")
        for index,zone in enumerate(self.zones,1):
            x1=zone["x"]*w; y1=zone["y"]*h
            x2=(zone["x"]+zone["w"])*w; y2=(zone["y"]+zone["h"])*h
            self.canvas.create_rectangle(x1,y1,x2,y2,outline="#00ff66",width=3)
            self.canvas.create_text(x1+5,y1+5,anchor="nw",text=f"{self.zone_label} {index}",fill="#00ff66",
                font=("Segoe UI",10,"bold"))
        self.canvas.configure(scrollregion=(0,0,w,h))
        self.rect=None
        self.counter.set(self._count_text())
    def fit(self):
        self.scale=min(900/self.image.width,570/self.image.height,1.0); self.draw()
    def zoom(self,factor):
        self.scale=max(.1,min(5.0,self.scale*factor)); self.draw()
    def begin(self,event):
        x,y=self.canvas.canvasx(event.x),self.canvas.canvasy(event.y)
        self.start=(x,y)
        if self.rect: self.canvas.delete(self.rect)
        self.rect=self.canvas.create_rectangle(x,y,x,y,outline="#ffff00",width=3,dash=(5,3))
    def drag(self,event):
        if self.start and self.rect:
            x,y=self.canvas.canvasx(event.x),self.canvas.canvasy(event.y)
            self.canvas.coords(self.rect,self.start[0],self.start[1],x,y)
    def finish(self,_event):
        if not self.start or not self.rect:return
        x1,y1,x2,y2=self.canvas.coords(self.rect)
        left,right=sorted((x1,x2)); top,bottom=sorted((y1,y2))
        width=max(1,int(self.image.width*self.scale)); height=max(1,int(self.image.height*self.scale))
        left=max(0,min(width,left)); right=max(0,min(width,right))
        top=max(0,min(height,top)); bottom=max(0,min(height,bottom))
        if right-left>=10 and bottom-top>=10:
            self.zones.append({"x":left/width,"y":top/height,"w":(right-left)/width,"h":(bottom-top)/height})
        self.start=None
        self.draw()
    def undo(self):
        if self.zones:self.zones.pop()
        self.draw()
    def clear(self):
        self.zones=[]; self.draw()
    def accept(self):
        if not self.zones and not self.allow_empty:
            messagebox.showinfo("No hay zonas marcadas",f"Marca al menos una zona de {self.zone_label.lower()} antes de aceptar.",parent=self.win)
            return
        self.result=[dict(zone) for zone in self.zones]
        self.win.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Compositor")
        self._active_screen="main"
        self._last_generation_package=None
        self._last_generation_phases=[]
        self._generation_phase_count=0
        self._final_photo_wait_active=False
        try:
            self.iconbitmap(str(Path(__file__).resolve().parent.parent / "icono.ico"))
        except Exception:
            pass
        self.minsize(1000, 650)
        # Abrir ajustado a la pantalla y maximizado para que no quede cortado.
        try:
            self.update_idletasks()
            sw,sh=self.winfo_screenwidth(),self.winfo_screenheight()
            self.geometry(f"{max(1000,sw-40)}x{max(650,sh-100)}+10+10")
            self.state("zoomed")
        except tk.TclError:
            self.geometry("1200x800")
        self.people = [{"identity": None, "identity_alt": None, "use_identity_clothing": False, "clothing_photo": 1, "instruction": "", "traits": _default_person_traits()} for _ in range(4)]
        self.background = None
        self.background_traits = {key:"" for key,_label in BACKGROUND_TRAIT_LABELS}
        self.contains_mirrors = False
        self.mirror_zones = []
        self.hand_foot_zones = []
        self.interactions_enabled = False
        self.interaction_zones = []
        self._loaded_project_instructions = ""
        self._loaded_project_path = None
        self.components = []
        self.component_ids = []
        self.component_instructions = {}
        self.component_names = {}
        self.selected_component_index = None
        self._component_thumbs = []
        self.person_instruction_vars = []
        self.person_trait_vars = []
        self.person_trait_containers = []
        self.saved_layout = None
        self._state_file = self._get_state_file()
        self.designs_dir = self._get_designs_dir()
        self.compositions_dir = self.designs_dir
        config_root = self._get_app_dir()/"Configuracion"
        self.references_dir = config_root/"Referencias"
        self.resources_dir = config_root/"Recursos"
        self.imported_projects_dir = config_root/"ProyectosImportados"
        for folder in (self.designs_dir, self.references_dir, self.resources_dir, self.imported_projects_dir):
            folder.mkdir(parents=True, exist_ok=True)
        self.folder_settings = self._default_folder_settings()
        self._respect_original_frame = True
        self._legacy_path_map = self._migrate_legacy_directories()
        capture = self.resources_dir/"ultima_composicion_editor.webp"
        self._last_composition_capture = str(capture) if capture.is_file() else None
        self.grid_resolution = "1920 × 1080"
        self.grid_divisor = 3
        self._saved_instructions = ""
        self._saved_additional_comments = ""
        self._saved_style = "Fotorealista"
        self.cambiador_exe = None
        self._load_state()
        self._apply_legacy_path_migrations()
        self._build()
        if self._legacy_path_map: self._persist_state()
        self.protocol("WM_DELETE_WINDOW",self._on_close)
        self.after(120, self._ensure_main_maximized)

    def _ensure_main_maximized(self):
        try:
            if self.winfo_exists(): self.state("zoomed")
        except tk.TclError: pass

    def _build(self):
        self._active_screen="main"
        self.title("Compositor")
        # El editor sustituye temporalmente la pantalla; al volver, reconstruir
        # las listas de controles evita conservar referencias a widgets destruidos.
        self.person_instruction_vars=[]
        self.person_trait_vars=[]
        self.person_trait_containers=[]
        self.person_clothing_vars=[]
        self.person_clothing_photo_vars=[]
        self.person_clothing_photo_boxes=[]
        self._component_thumbs=[]
        # La pantalla se reconstruye al entrar/salir del editor; evitar conservar
        # una referencia al selector de vestuario de la pantalla anterior.
        # Pantalla principal compacta: todo el contenido cabe sin barra vertical.
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        bar=ttk.Frame(self,padding=(8,5)); bar.grid(row=0,column=0,sticky="ew")
        workspace=ttk.Frame(self,padding=(8,0,8,2))
        workspace.grid(row=1,column=0,sticky="nsew")
        workspace.columnconfigure(0,weight=1)
        workspace.rowconfigure(0,weight=1)
        content_frame=ttk.Frame(workspace)
        content_frame.grid(row=0,column=0,sticky="nsew")
        content_frame.columnconfigure(0,weight=1)
        ttk.Button(bar,text="📋 Generar",command=self.generate).pack(side="left",padx=3)
        ttk.Button(bar,text="🌐 Abrir Gemini",command=lambda:self.open_url("https://gemini.google.com/")).pack(side="left",padx=3)
        ttk.Button(bar,text="🔎 Abrir Google IA",command=lambda:self.open_url("https://www.google.com/webhp?hl=es")).pack(side="left",padx=3)
        ttk.Button(bar,text="🤖 Abrir ChatGPT",command=lambda:self.open_url("https://chatgpt.com/")).pack(side="left",padx=3)
        self.cambiador_button=ttk.Button(bar,text="Cambiador",command=self.configure_cambiador)
        self.cambiador_button.pack(side="left",padx=3)
        if self._valid_cambiador_installation(self.cambiador_exe): self.cambiador_button.configure(text="Cambiador OK")
        ttk.Button(bar,text="Ajustes de carpetas",command=self.configure_folders).pack(side="left",padx=3)
        ttk.Button(bar,text="Precargar montaje",command=self.load_project_file).pack(side="left",padx=(10,3))
        ttk.Button(bar,text="Guardar como",command=self.save_project_file).pack(side="left",padx=3)
        ttk.Button(bar,text="Borrar proyecto",command=self.clear_project).pack(side="left",padx=3)
        self.style=tk.StringVar(value=self._saved_style)
        self.style_button=ttk.Button(bar,text="Elegir estilo",command=self.choose_style)
        self.style_button.pack(side="left",padx=3)
        ttk.Label(bar,text="COMPOSITOR",font=("Segoe UI",15,"bold")).pack(side="right",padx=8)
        refs=ttk.LabelFrame(content_frame,text="Referencias de la escena",padding=7); refs.grid(row=0,column=0,sticky="ew",padx=2,pady=3)
        for c in range(5): refs.columnconfigure(c,weight=1)
        bgbox=ttk.LabelFrame(refs,text="Fondo / ambientación",padding=5); bgbox.grid(row=0,column=0,sticky="nsew",padx=4)
        ttk.Button(bgbox,text="Seleccionar fotografía",command=self.choose_background).pack(fill="x",pady=(0,4))
        self.contains_mirrors_var=tk.BooleanVar(value=self.contains_mirrors)
        ttk.Checkbutton(bgbox,text="¿Contiene espejos?",variable=self.contains_mirrors_var,
            command=self.toggle_mirrors).pack(anchor="w",pady=(0,2))
        mirror_controls=ttk.Frame(bgbox); mirror_controls.pack(fill="x",pady=(0,4))
        self.mirror_zones_button=ttk.Button(mirror_controls,text="Marcar zonas de espejo",
            command=self.select_mirror_zones,state="normal" if self.contains_mirrors and self.background else "disabled")
        self.mirror_zones_button.pack(side="left",fill="x",expand=True)
        self.mirror_zones_status_var=tk.StringVar(value=(f"{len(self.mirror_zones)} zona(s) marcada(s)" if self.mirror_zones else "Sin zonas marcadas"))
        ttk.Label(mirror_controls,textvariable=self.mirror_zones_status_var).pack(side="left",padx=(5,0))
        hand_foot_controls=ttk.Frame(bgbox); hand_foot_controls.pack(fill="x",pady=(0,3))
        self.hand_foot_zones_button=ttk.Button(hand_foot_controls,text="Marcar manos y pies descalzos",
            command=self.select_hand_foot_zones,state="normal" if self.background else "disabled")
        self.hand_foot_zones_button.pack(side="left",fill="x",expand=True)
        self.hand_foot_zones_status_var=tk.StringVar(value=(f"{len(self.hand_foot_zones)} zona(s) marcada(s)" if self.hand_foot_zones else "Sin zonas marcadas"))
        ttk.Label(hand_foot_controls,textvariable=self.hand_foot_zones_status_var).pack(side="left",padx=(5,0))
        self.interactions_enabled_var=tk.BooleanVar(value=self.interactions_enabled)
        ttk.Checkbutton(bgbox,text="Interacciones físicas entre personas",variable=self.interactions_enabled_var,
            command=self.toggle_interactions).pack(anchor="w",pady=(1,2))
        interaction_controls=ttk.Frame(bgbox); interaction_controls.pack(fill="x",pady=(0,3))
        self.interaction_zones_button=ttk.Button(interaction_controls,text="Marcar zonas de interacción",
            command=self.select_interaction_zones,state="normal" if self.interactions_enabled and self.background else "disabled")
        self.interaction_zones_button.pack(side="left",fill="x",expand=True)
        self.interaction_zones_status_var=tk.StringVar(value=(f"{len(self.interaction_zones)} zona(s) marcada(s)" if self.interaction_zones else "Sin zonas marcadas"))
        ttk.Label(interaction_controls,textvariable=self.interaction_zones_status_var).pack(side="left",padx=(5,0))
        ttk.Button(bgbox,text="Rasgos a respetar",command=self.edit_background_traits).pack(fill="x",pady=(0,4))
        self.background_thumb=ttk.Label(bgbox,text="Sin fondo seleccionado",anchor="center")
        self.background_thumb.pack(fill="both",expand=True,pady=3)
        ttk.Label(bgbox,text="Resolución de referencia").pack(anchor="w")
        self.grid_resolution_var=tk.StringVar(value=self.grid_resolution)
        ttk.Combobox(bgbox,textvariable=self.grid_resolution_var,state="readonly",values=["640 × 360","1280 × 720","1920 × 1080"],width=15).pack(fill="x",pady=(1,4))
        ttk.Label(bgbox,text="Dividir cada dimensión entre").pack(anchor="w")
        self.grid_divisor_var=tk.StringVar(value=str(self.grid_divisor))
        ttk.Combobox(bgbox,textvariable=self.grid_divisor_var,state="readonly",values=["1","2","3"],width=5).pack(anchor="w",pady=(1,4))
        self.grid_result_label=ttk.Label(bgbox,text=self._grid_description(),foreground="#0b7890",wraplength=180); self.grid_result_label.pack(anchor="w")
        ttk.Button(bgbox,text="Aplicar cuadrícula",command=self.apply_grid_resolution).pack(fill="x",pady=(5,0))
        for i in range(4):
            box=ttk.LabelFrame(refs,text=f"Persona {i+1}",padding=6); box.grid(row=0,column=i+1,sticky="nsew",padx=4)
            photo_buttons=ttk.Frame(box); photo_buttons.pack(fill="x")
            ttk.Button(photo_buttons,text="Foto identidad 1",command=lambda n=i:self.choose_person(n,"identity")).pack(side="left",fill="x",expand=True,padx=(0,2),pady=2)
            ttk.Button(photo_buttons,text="Foto alternativa",command=lambda n=i:self.choose_person(n,"identity_alt")).pack(side="left",fill="x",expand=True,padx=(2,0),pady=2)
            thumbs=ttk.Frame(box); thumbs.pack(fill="x",pady=(4,0))
            for kind,caption in (("identity","FOTO 1"),("identity_alt","FOTO 2")):
                tile=ttk.Frame(thumbs); tile.pack(side="left",expand=True,fill="both",padx=2)
                label=ttk.Label(tile,text="—",width=9,anchor="center"); label.pack(fill="both",expand=True)
                setattr(self,f"person_thumb_{i}_{kind}",label)
                ttk.Label(tile,text=caption,font=("Segoe UI",7,"bold")).pack()
            self._refresh_person_thumbnails(i)
            clothing_var=tk.BooleanVar(value=bool(self.people[i].get("use_identity_clothing",False)))
            clothing_photo_var=tk.StringVar(value=str(self.people[i].get("clothing_photo",1)))
            self.person_clothing_vars.append(clothing_var)
            self.person_clothing_photo_vars.append(clothing_photo_var)
            clothing_row=ttk.Frame(box); clothing_row.pack(fill="x",pady=(3,0))
            ttk.Checkbutton(clothing_row,text="¿Cogemos la ropa de las fotos de identidad?",
                variable=clothing_var,command=lambda n=i:self._refresh_person_clothing(n)).pack(anchor="w")
            clothing_choice=ttk.Frame(box)
            self.person_clothing_photo_boxes.append(clothing_choice)
            ttk.Label(clothing_choice,text="Extraer ropa de:").pack(side="left")
            clothing_combo=ttk.Combobox(clothing_choice,textvariable=clothing_photo_var,state="readonly",
                values=("1","2"),width=4)
            clothing_combo.pack(side="left",padx=4)
            clothing_combo.bind("<<ComboboxSelected>>",lambda _e:self._persist_state())
            self._refresh_person_clothing(i)
            ttk.Label(box,text="Instrucción para esta persona:",font=("Segoe UI",8)).pack(anchor="w",pady=(4,0))
            instruction_var=tk.StringVar(value=self.people[i].get("instruction",""))
            self.person_instruction_vars.append(instruction_var)
            instruction_entry=ttk.Entry(box,textvariable=instruction_var)
            instruction_entry.pack(fill="x",pady=(1,2))
            instruction_entry.bind("<FocusOut>",lambda _e:self._persist_state())
            trait_box=ttk.LabelFrame(box,text="Rasgos que aporta la persona nueva",padding=(3,2))
            self.person_trait_containers.append(trait_box)
            self.person_trait_vars.append({})
            self._refresh_person_traits(i)
        comp=ttk.LabelFrame(content_frame,text="Componentes adicionales (objetos, vehículos, animales, mobiliario…)",padding=5)
        comp.grid(row=1,column=0,sticky="ew",padx=2,pady=2); comp.columnconfigure(0,weight=1)
        self.component_gallery=ttk.Frame(comp); self.component_gallery.grid(row=0,column=0,sticky="ew")
        for col in range(8): self.component_gallery.columnconfigure(col,weight=1)
        actions=ttk.Frame(comp); actions.grid(row=0,column=1,padx=(6,2),sticky="n")
        action_top=ttk.Frame(actions); action_top.pack(fill="x")
        ttk.Button(action_top,text="Añadir",command=self.add_components).pack(side="left",padx=(0,3))
        ttk.Button(action_top,text="Instrucción",command=self.edit_component_instruction).pack(side="left",padx=(3,0))
        ttk.Button(actions,text="Quitar seleccionado",command=self.remove_components).pack(fill="x",pady=(4,0))
        self._refresh_pieces()
        lower=ttk.Frame(self,padding=(8,2)); lower.grid(row=2,column=0,sticky="ew")
        instruction_header=ttk.Frame(lower); instruction_header.pack(fill="x")
        ttk.Label(instruction_header,text="Instrucciones adicionales:").pack(side="left")
        self.respect_original_frame_var=tk.BooleanVar(value=self._respect_original_frame)
        ttk.Checkbutton(instruction_header,text="Respetar escena y encuadre original",
            variable=self.respect_original_frame_var,command=self._persist_state).pack(side="right")
        self.instructions=tk.Text(lower,height=2,wrap="word"); self.instructions.pack(fill="x")
        row=ttk.Frame(lower); row.pack(anchor="center",pady=3)
        self.delete_comp_button=ttk.Button(row,text="Borrar escena",command=self.delete_composition)
        self.compose_button=ttk.Button(row,text="Editar escena" if self.saved_layout else "Crear escena",command=self.open_composition)
        if self.saved_layout: self.delete_comp_button.pack(side="left",padx=(10,4))
        self.compose_button.pack(side="left",padx=4)
        if self.background: self._refresh_background_thumbnail()
        if self._saved_instructions: self.instructions.insert("1.0",self._saved_instructions)
        self.style.set(self._saved_style)
        statusbar=ttk.Frame(self,relief="sunken")
        statusbar.grid(row=3,column=0,sticky="ew")
        statusbar.columnconfigure(0,weight=1)
        self.status=ttk.Label(statusbar,text="Selecciona las referencias y organiza la escena en Composición.",anchor="w",padding=(10,3))
        self.status.grid(row=0,column=0,sticky="ew")
        last_update_text=f"Versión: {APP_VERSION} · Última actualización: sin registrar"
        try:
            version_data=json.loads((Path(__file__).resolve().parent.parent/"version.json").read_text(encoding="utf-8"))
            updated_at=version_data.get("updated_at")
            if updated_at:
                from datetime import datetime
                date_value=datetime.fromisoformat(updated_at).astimezone()
                last_update_text=f"Versión: {APP_VERSION} · Última actualización: "+date_value.strftime("%d/%m/%Y %H:%M")
        except (OSError,ValueError,TypeError):
            pass
        self.last_update_label=ttk.Label(statusbar,text=last_update_text,anchor="e",padding=(10,3))
        self.last_update_label.grid(row=0,column=1,sticky="e")

    @staticmethod
    def _get_app_dir():
        return Path(sys.executable).resolve().parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parent.parent

    @classmethod
    def _get_state_file(cls):
        # Configuración junto al ejecutable: no se conserva una copia oculta en AppData.
        root=cls._get_app_dir()/"Configuracion"
        root.mkdir(parents=True,exist_ok=True)
        return root/"proyecto.json"

    @classmethod
    def _get_designs_dir(cls):
        return cls._get_app_dir()/"Diseños"

    @classmethod
    def _get_compositions_dir(cls):
        return cls._get_designs_dir()

    @classmethod
    def _default_folder_settings(cls):
        designs=str(cls._get_designs_dir())
        return {"preload":designs,"save":designs,"models":str(cls._get_app_dir())}

    def _migrate_legacy_directories(self):
        import shutil
        legacy=self._get_app_dir()/"Composiciones"
        mapping={}
        if not legacy.is_dir(): return mapping

        def move_tree(source,destination):
            if not source.is_dir(): return
            destination.mkdir(parents=True,exist_ok=True)
            for item in sorted((p for p in source.rglob("*") if p.is_file()),key=lambda p:len(p.parts)):
                old_key=str(item.resolve())
                target=destination/item.relative_to(source)
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.exists():
                    target=target.with_name(f"{target.stem}_{uuid.uuid4().hex[:6]}{target.suffix}")
                shutil.move(str(item),str(target))
                mapping[old_key]=str(target.resolve())
            for folder in sorted((p for p in source.rglob("*") if p.is_dir()),key=lambda p:len(p.parts),reverse=True):
                try: folder.rmdir()
                except OSError: pass
            try: source.rmdir()
            except OSError: pass

        move_tree(legacy/"Referencias",self.references_dir)
        move_tree(legacy/"ProyectosImportados",self.imported_projects_dir)
        old_capture=legacy/"ultima_composicion_editor.png"
        if old_capture.is_file():
            target=self.resources_dir/"ultima_composicion_editor.webp"
            try:
                with Image.open(old_capture) as image:
                    image.convert("RGB").save(target,"WEBP",quality=95,method=6)
                mapping[str(old_capture.resolve())]=str(target.resolve())
                old_capture.unlink(missing_ok=True)
            except Exception:
                target=self.resources_dir/"ultima_composicion_editor.png"
                shutil.move(str(old_capture),str(target))
                mapping[str(old_capture.resolve())]=str(target.resolve())

        for item in list(legacy.iterdir()):
            if item.is_file() and item.suffix.lower()==".compositor":
                target=self.designs_dir/item.name
                if target.exists():
                    target=target.with_name(f"{target.stem}_{uuid.uuid4().hex[:6]}{target.suffix}")
                shutil.move(str(item),str(target))
            elif item.is_dir():
                move_tree(item,self._get_app_dir()/"Configuracion"/"RecursosAnteriores"/"Composiciones"/item.name)
            elif item.is_file():
                archive_root=self._get_app_dir()/"Configuracion"/"RecursosAnteriores"/"Composiciones"
                archive_root.mkdir(parents=True,exist_ok=True)
                target=archive_root/item.name
                if target.exists():
                    target=target.with_name(f"{target.stem}_{uuid.uuid4().hex[:6]}{target.suffix}")
                shutil.move(str(item),str(target))
        try: legacy.rmdir()
        except OSError: pass
        return mapping

    def _apply_legacy_path_migrations(self):
        mapping=getattr(self,"_legacy_path_map",{})
        if not mapping: return
        def remap(value):
            if not isinstance(value,str) or not value: return value
            try: return mapping.get(str(Path(value).resolve()),value)
            except OSError: return value
        self.background=remap(self.background)
        for person in self.people:
            person["identity"]=remap(person.get("identity"))
            person["identity_alt"]=remap(person.get("identity_alt"))
        self.components=[remap(path) for path in self.components]
        self.component_instructions={remap(path):note for path,note in self.component_instructions.items()}
        self._last_composition_capture=remap(self._last_composition_capture)

    def _on_close(self):
        self._persist_state()
        self.destroy()

    def _load_state(self):
        try:
            data=json.loads(self._state_file.read_text(encoding="utf-8"))
            if not isinstance(data,dict): return
            people=data.get("people")
            if isinstance(people,list) and len(people)==4:
                self.people=[{"identity":p.get("identity"),"identity_alt":p.get("identity_alt"),
                    "use_identity_clothing":bool(p.get("use_identity_clothing",False)),
                    "clothing_photo":int(p.get("clothing_photo",1)) if int(p.get("clothing_photo",1)) in (1,2) else 1,
                    "instruction":p.get("instruction",""),
                    "traits":{key:bool(p.get("traits",{}).get(key,True)) for key,_label in PERSON_TRAIT_LABELS}} for p in people]
            self.background=data.get("background")
            self.contains_mirrors=bool(data.get("contains_mirrors",False))
            self.mirror_zones=_normalize_mirror_zones(data.get("mirror_zones",[]))
            self.hand_foot_zones=_normalize_mirror_zones(data.get("hand_foot_zones",[]))
            self.interactions_enabled=bool(data.get("interactions_enabled",False))
            self.interaction_zones=_normalize_mirror_zones(data.get("interaction_zones",[]))
            if not self.background:
                self.contains_mirrors=False
                self.mirror_zones=[]
                self.hand_foot_zones=[]
                self.interactions_enabled=False
                self.interaction_zones=[]
            raw_background_traits=data.get("background_traits",{})
            if isinstance(raw_background_traits,dict):
                self.background_traits={key:str(raw_background_traits.get(key,"")) for key,_label in BACKGROUND_TRAIT_LABELS}
            raw_loaded_instructions=data.get("loaded_project_instructions","")
            self._loaded_project_instructions=raw_loaded_instructions if isinstance(raw_loaded_instructions,str) else ""
            raw_loaded_path=data.get("loaded_project_path")
            self._loaded_project_path=raw_loaded_path if isinstance(raw_loaded_path,str) and raw_loaded_path else None
            self.grid_resolution=data.get("grid_resolution","1920 × 1080")
            self.grid_divisor=int(data.get("grid_divisor",3))
            if self.grid_resolution not in ("640 × 360","1280 × 720","1920 × 1080"): self.grid_resolution="1920 × 1080"
            if self.grid_divisor not in (1,2,3): self.grid_divisor=3
            raw_components=data.get("components",[])
            self.components=[p for p in raw_components if isinstance(p,str)] if isinstance(raw_components,list) else []
            raw_ids=data.get("component_ids",[])
            self.component_ids=([x for x in raw_ids if isinstance(x,str)] if isinstance(raw_ids,list) else [])
            if len(self.component_ids)!=len(self.components):
                self.component_ids=[f"component_{i+1}" for i in range(len(self.components))]
            raw_notes=data.get("component_instructions",{})
            self.component_instructions=raw_notes if isinstance(raw_notes,dict) else {}
            raw_names=data.get("component_names",{})
            self.component_names=raw_names if isinstance(raw_names,dict) else {}
            for i,path in enumerate(self.components):
                if i < len(self.component_ids):
                    self.component_names.setdefault(self.component_ids[i],Path(path).stem)
            raw_layout=data.get("saved_layout")
            self.saved_layout=raw_layout if isinstance(raw_layout,dict) else None
            raw_instructions=data.get("instructions","")
            self._saved_instructions=raw_instructions if isinstance(raw_instructions,str) else ""
            raw_comments=data.get("additional_comments","")
            self._saved_additional_comments=raw_comments if isinstance(raw_comments,str) else ""
            raw_style=data.get("style","Fotorealista")
            # Los estilos anteriores que ya no existen se migran a Fotorealista.
            self._saved_style=raw_style if isinstance(raw_style,str) and raw_style in ("Fotorealista","Anime","Pixar","Pixel Art","LEGO","GTA") else "Fotorealista"
            raw_cambiador=data.get("cambiador_exe")
            self.cambiador_exe=raw_cambiador if isinstance(raw_cambiador,str) and raw_cambiador else None
            raw_folders=data.get("folder_settings",{})
            if isinstance(raw_folders,dict):
                for key in ("preload","save","models"):
                    value=raw_folders.get(key)
                    if isinstance(value,str) and value.strip(): self.folder_settings[key]=value
            raw_frame=data.get("respect_original_frame",True)
            self._respect_original_frame=raw_frame if isinstance(raw_frame,bool) else True
            raw_capture=data.get("composition_capture")
            if isinstance(raw_capture,str) and Path(raw_capture).is_file(): self._last_composition_capture=raw_capture
        except (OSError,ValueError,TypeError):
            pass

    def _persist_state(self):
        try:
            if getattr(self,"instructions",None) is not None and self.instructions.winfo_exists():
                self._saved_instructions=self.instructions.get("1.0","end-1c")
            if getattr(self,"style",None) is not None:
                self._saved_style=self.style.get()
            for i,var in enumerate(getattr(self,"person_instruction_vars",[])):
                self.people[i]["instruction"]=var.get().strip()
            for i,trait_vars in enumerate(getattr(self,"person_trait_vars",[])):
                self.people[i]["traits"]={key:bool(var.get()) for key,var in trait_vars.items()}
            for i,var in enumerate(getattr(self,"person_clothing_vars",[])):
                self.people[i]["use_identity_clothing"]=bool(var.get())
            for i,var in enumerate(getattr(self,"person_clothing_photo_vars",[])):
                self.people[i]["clothing_photo"]=int(var.get() or "1")
            frame_var=getattr(self,"respect_original_frame_var",None)
            if frame_var is not None: self._respect_original_frame=bool(frame_var.get())
            data={"people":self.people,"background":self.background,"background_traits":self.background_traits,
                  "contains_mirrors":self.contains_mirrors,"mirror_zones":self.mirror_zones,
                  "hand_foot_zones":self.hand_foot_zones,"interactions_enabled":self.interactions_enabled,
                  "interaction_zones":self.interaction_zones,
                  "loaded_project_instructions":self._loaded_project_instructions,
                  "loaded_project_path":self._loaded_project_path,"components":self.components,
                  "component_ids":self.component_ids,"component_instructions":self.component_instructions,
                  "component_names":self.component_names,"saved_layout":self.saved_layout,"grid_resolution":self.grid_resolution,"grid_divisor":self.grid_divisor,
                  "instructions":self._saved_instructions,"additional_comments":self._saved_additional_comments,
                  "style":self._saved_style,
                  "cambiador_exe":self.cambiador_exe,
                  "folder_settings":self.folder_settings,
                  "respect_original_frame":self._respect_original_frame,
                  "composition_capture":getattr(self,"_last_composition_capture",None)}
            temp=self._state_file.with_suffix(".tmp")
            temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
            temp.replace(self._state_file)
            return True
        except Exception as exc:
            if hasattr(self,"status"): self.status.configure(text=f"No se pudo guardar el proyecto: {exc}")
            return False

    def _project_payload(self):
        self._persist_state()
        payload={"format":"compositor-project","format_version":1,
            "people":self.people,"background":self.background,"background_traits":self.background_traits,
            "contains_mirrors":self.contains_mirrors,"mirror_zones":self.mirror_zones,
            "hand_foot_zones":self.hand_foot_zones,"interactions_enabled":self.interactions_enabled,
            "interaction_zones":self.interaction_zones,
            "components":self.components,
            "component_ids":self.component_ids,"component_instructions":self.component_instructions,
            "component_names":self.component_names,"saved_layout":self.saved_layout,
            "grid_resolution":self.grid_resolution,"grid_divisor":self.grid_divisor,
            "instructions":self._saved_instructions,"additional_comments":self._saved_additional_comments,
            "style":self._saved_style,
            "respect_original_frame":self._respect_original_frame,
            "composition_capture":getattr(self,"_last_composition_capture",None)}
        paths=[]
        def collect(path):
            if path and path not in paths: paths.append(path)
        collect(self.background)
        for person in self.people:
            collect(person.get("identity")); collect(person.get("identity_alt"))
        for path in self.components: collect(path)
        collect(getattr(self,"_last_composition_capture",None))
        return payload,paths


    def choose_style(self):
        win=tk.Toplevel(self); win.title("Elegir estilo")
        win.geometry("360x150"); win.resizable(False,False); win.transient(self)
        frame=ttk.Frame(win,padding=16); frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="Selecciona el estilo artístico del montaje:").pack(anchor="w",pady=(0,8))
        selected=tk.StringVar(value=self.style.get())
        combo=ttk.Combobox(frame,textvariable=selected,state="readonly",
            values=["Fotorealista","Anime","Pixar","Pixel Art","LEGO","GTA"])
        combo.pack(fill="x")
        buttons=ttk.Frame(frame); buttons.pack(fill="x",pady=(14,0))
        def accept():
            self.style.set(selected.get()); self._saved_style=selected.get()
            self.style_button.configure(text="Elegir estilo")
            self._persist_state(); win.destroy()
        ttk.Button(buttons,text="Cancelar",command=win.destroy).pack(side="right",padx=(6,0))
        ttk.Button(buttons,text="Aceptar",command=accept).pack(side="right")
        self._center_window(win,self); win.grab_set(); combo.focus_set()

    def _ask_additional_comments(self):
        win=tk.Toplevel(self); win.title("Comentarios adicionales")
        win.geometry("520x250"); win.minsize(420,210); win.transient(self)
        frame=ttk.Frame(win,padding=14); frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="¿Tuviste que añadir algún comentario adicional para poder componer la foto final?",
                  wraplength=480,justify="left").pack(anchor="w",pady=(0,8))
        ttk.Label(frame,text="Si fue así, escríbelo aquí. Puedes dejarlo vacío si no hizo falta:").pack(anchor="w")
        field=tk.Text(frame,height=5,wrap="word"); field.pack(fill="both",expand=True,pady=(4,10))
        if self._saved_additional_comments: field.insert("1.0",self._saved_additional_comments)
        result={"value":None}
        buttons=ttk.Frame(frame); buttons.pack(fill="x")
        def finish():
            result["value"]=field.get("1.0","end-1c").strip(); win.destroy()
        def cancel():
            result["value"]=None; win.destroy()
        ttk.Button(buttons,text="Cancelar",command=cancel).pack(side="right",padx=(6,0))
        ttk.Button(buttons,text="Continuar",command=finish).pack(side="right")
        win.protocol("WM_DELETE_WINDOW",cancel)
        self._center_window(win,self); win.grab_set(); self.wait_window(win)
        return result["value"]

    def _start_final_photo_wait(self):
        """Replica la espera de 60 segundos de Cambiador 1.10 tras copiar la última parte."""
        if getattr(self,"_final_photo_wait_active",False): return
        self._final_photo_wait_active=True
        win=tk.Toplevel(self); win.title("Guardar diseño generado")
        win.geometry("390x155"); win.resizable(False,False); win.transient(self)
        frame=ttk.Frame(win,padding=18); frame.pack(fill="both",expand=True)
        label=ttk.Label(frame,text="",justify="center",wraplength=340,font=("Segoe UI",10))
        label.pack(fill="both",expand=True)
        state={"seconds":60}
        def question():
            for child in frame.winfo_children(): child.destroy()
            win.geometry("410x175")
            ttk.Label(frame,text="¿Quieres guardar el diseño generado?",font=("Segoe UI",11,"bold"),
                      wraplength=350,justify="center").pack(fill="both",expand=True,pady=(0,12))
            buttons=ttk.Frame(frame); buttons.pack(fill="x")
            def decline():
                win.destroy(); self._final_photo_wait_active=False
                self._cleanup_generation_package()
                self.status.configure(text="Generación terminada. Archivos temporales eliminados.")
            def accept():
                win.destroy(); self._final_photo_wait_active=False
                self._personalize_generated_design()
            ttk.Button(buttons,text="No",command=decline).pack(side="right",padx=(6,0))
            ttk.Button(buttons,text="Sí",command=accept).pack(side="right")
            self._center_window(win,self)
        def tick():
            if not win.winfo_exists(): self._final_photo_wait_active=False; return
            n=state["seconds"]
            label.configure(text=f"Esperando a que termines de generar la imagen…\\n\\n{n} segundos")
            if n<=0: question(); return
            state["seconds"]-=1; win.after(1000,tick)
        self._center_window(win,self); win.grab_set()
        def close_wait():
            self._final_photo_wait_active=False
            win.destroy()
            self._cleanup_generation_package()
        win.protocol("WM_DELETE_WINDOW",close_wait)
        tick()

    def _personalize_generated_design(self):
        win=tk.Toplevel(self); win.title("Guardar diseño")
        win.geometry("540x455"); win.minsize(500,420); win.resizable(True,True); win.transient(self)
        frame=ttk.Frame(win,padding=16); frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="Añade un nombre y, si ya la tienes, adjunta la fotografía final generada.",
                  wraplength=470,justify="center").pack(fill="x",pady=(0,12))
        ttk.Label(frame,text="Texto adicional para el nombre (opcional):").pack(anchor="w")
        name=tk.StringVar(); ttk.Entry(frame,textvariable=name).pack(fill="x",pady=(3,10))
        selected={"path":None,"image":None}
        photo_label=ttk.Label(frame,text="No has seleccionado la fotografía final.")
        photo_label.pack(anchor="w",pady=(0,6))
        def choose():
            path=filedialog.askopenfilename(parent=win,title="Seleccionar fotografía final",
                filetypes=[("Imágenes","*.png *.jpg *.jpeg *.webp *.bmp"),("Todos los archivos","*.*")])
            if path:
                selected["path"]=path; selected["image"]=None
                photo_label.configure(text=Path(path).name)
        def paste_final_photo():
            try:
                data=ImageGrab.grabclipboard()
                if isinstance(data,Image.Image):
                    selected["image"]=ImageOps.exif_transpose(data).convert("RGB").copy()
                    selected["path"]=None
                    photo_label.configure(text="Fotografía pegada desde el portapapeles")
                elif isinstance(data,list) and data:
                    candidate=next((item for item in data if isinstance(item,str) and Path(item).is_file()),None)
                    if not candidate: raise ValueError("El portapapeles no contiene un archivo de imagen válido.")
                    with Image.open(candidate) as source:
                        selected["image"]=ImageOps.exif_transpose(source).convert("RGB").copy()
                    selected["path"]=None
                    photo_label.configure(text=f"Fotografía pegada: {Path(candidate).name}")
                else:
                    messagebox.showinfo("Portapapeles vacío","Copia primero una imagen y pulsa «Pegar desde portapapeles».",parent=win)
            except Exception as exc:
                messagebox.showerror("No se pudo pegar la fotografía",str(exc),parent=win)
        photo_buttons=ttk.Frame(frame); photo_buttons.pack(fill="x",pady=(0,10))
        ttk.Button(photo_buttons,text="Adjuntar fotografía final…",command=choose).pack(side="left")
        ttk.Button(photo_buttons,text="Pegar desde portapapeles",command=paste_final_photo).pack(side="left",padx=(8,0))
        ttk.Label(frame,text="¿Tuviste que añadir algún comentario adicional para poder componer la foto final?").pack(anchor="w")
        additional_comments=tk.Text(frame,height=4,wrap="word")
        additional_comments.pack(fill="both",expand=True,pady=(3,10))
        if self._saved_additional_comments: additional_comments.insert("1.0",self._saved_additional_comments)
        buttons=ttk.Frame(frame); buttons.pack(fill="x")
        def save():
            extra=name.get().strip()
            safe=re.sub(r'[<>:"/\\\\|?*]+',"_",extra).strip(" ._") if extra else ""
            if extra and not safe:
                messagebox.showwarning("Nombre no válido","Escribe un nombre válido.",parent=win); return
            try:
                comments=additional_comments.get("1.0","end-1c").strip()
                self._saved_additional_comments=comments
                final_photo=selected["image"] if selected["image"] is not None else selected["path"]
                path=self._write_generated_design(safe,final_photo,comments)
                win.destroy()
                self.status.configure(text=f"Diseño guardado: {path.name}")
                self._cleanup_generation_package()
                messagebox.showinfo("Diseño guardado correctamente",f"Se ha guardado el archivo completo:\\n{path}",parent=self)
                generation_window=getattr(self,"_generation_window",None)
                if generation_window is not None:
                    try:
                        if generation_window.winfo_exists(): generation_window.destroy()
                    except tk.TclError: pass
                self._generation_window=None
            except Exception as exc:
                messagebox.showerror("No se pudo guardar el diseño",str(exc),parent=win)
        def later():
            win.destroy()
            self._cleanup_generation_package()
            self.status.configure(text="Generación terminada. Archivos temporales eliminados.")
        win.protocol("WM_DELETE_WINDOW",later)
        ttk.Button(buttons,text="Ahora no",command=later).pack(side="right",padx=(6,0))
        ttk.Button(buttons,text="Guardar",command=save).pack(side="right")
        self._center_window(win,self); win.grab_set()

    def _write_generated_design(self,extra_name="",final_photo=None,additional_comments=""):
        from datetime import datetime
        payload,paths=self._project_payload()
        stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
        folder=self.designs_dir
        folder.mkdir(parents=True,exist_ok=True)
        stem="Compositor_"+stamp+(("_"+extra_name) if extra_name else "")
        destination=folder/(stem+".compositor")
        if destination.exists(): destination=folder/(stem+"_"+uuid.uuid4().hex[:5]+".compositor")
        temp=destination.with_name(destination.name+".tmp")
        try:
            asset_map={}
            with zipfile.ZipFile(temp,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
                for i,p in enumerate(paths,1):
                    src=Path(p)
                    if not src.is_file(): raise FileNotFoundError(f"No se encuentra la referencia: {src}")
                    internal=f"assets/recurso_{i:04d}{src.suffix.lower()}"
                    z.write(src,internal); asset_map[p]=internal
                mapped=lambda value:asset_map.get(value) if value else None
                payload["background"]=mapped(payload.get("background"))
                payload["people"]=[{"identity":mapped(p.get("identity")),"identity_alt":mapped(p.get("identity_alt")),
                    "instruction":p.get("instruction",""),
                    "traits":{key:bool(p.get("traits",{}).get(key,True)) for key,_label in PERSON_TRAIT_LABELS}}
                    for p in payload.get("people",[])]
                payload["components"]=[mapped(p) for p in payload.get("components",[])]
                payload["component_instructions"]={mapped(k):v for k,v in payload.get("component_instructions",{}).items() if mapped(k)}
                payload["composition_capture"]=mapped(payload.get("composition_capture"))
                z.writestr("project.json",json.dumps(payload,ensure_ascii=False,indent=2))
                metadata={"format":"compositor-generated-design","version":1,"created_at":stamp,
                    "style":self._saved_style,
                    "additional_comments":additional_comments,
                    "components":[self.component_names.get(pid,pid) for pid in self.component_ids],
                    "phase_count":len(getattr(self,"_last_generation_phases",[]))}
                z.writestr("design_summary.json",json.dumps(metadata,ensure_ascii=False,indent=2))
                z.writestr("resumen.txt",self._design_summary_text(payload,metadata))
                if self.background and Path(self.background).is_file(): z.write(self.background,"background.png")
                capture=getattr(self,"_last_composition_capture",None)
                if capture and Path(capture).is_file(): z.write(capture,"composition.png")
                for i,phase_data in enumerate(getattr(self,"_last_generation_phases",[]),1):
                    z.writestr(f"prompts/parte_{i:02d}.txt",phase_data[1])
                if final_photo:
                    import io
                    if isinstance(final_photo,Image.Image):
                        final_image=ImageOps.exif_transpose(final_photo).convert("RGB")
                    else:
                        with Image.open(final_photo) as source:
                            final_image=ImageOps.exif_transpose(source).convert("RGB").copy()
                    buf=io.BytesIO(); final_image.save(buf,format="WEBP",quality=95,method=6)
                    z.writestr("final_photo.webp",buf.getvalue())
            temp.replace(destination)
            return destination
        except Exception:
            temp.unlink(missing_ok=True); raise

    @staticmethod
    def _design_summary_text(payload,metadata):
        people_lines=[]
        for index,person in enumerate(payload.get("people",[]),1):
            if person.get("identity") or person.get("identity_alt"):
                people_lines.append(
                    f"Persona {index}: foto de identidad 1 {'sí' if person.get('identity') else 'no'}; "
                    f"foto alternativa {'sí' if person.get('identity_alt') else 'no'}"
                )
                traits=person.get("traits",_default_person_traits())
                supplied=[label for key,label in PERSON_TRAIT_LABELS if traits.get(key,True)]
                preserved=[label for key,label in PERSON_TRAIT_LABELS if not traits.get(key,True)]
                people_lines.append("  Aporta persona nueva: "+(", ".join(supplied) if supplied else "ninguno de los cinco rasgos"))
                people_lines.append("  Conservar de persona original: "+(", ".join(preserved) if preserved else "ninguno de los cinco rasgos"))
                if person.get("instruction"):
                    people_lines.append(f"  Instrucción: {person['instruction']}")
        names=payload.get("component_names",{})
        ids=payload.get("component_ids",[])
        notes=payload.get("component_instructions",{})
        component_lines=[]
        for index,path in enumerate(payload.get("components",[]),1):
            pid=ids[index-1] if index-1<len(ids) else f"component_{index}"
            component_lines.append(f"Componente {index}: {names.get(pid,Path(path).stem if path else pid)}")
            if path in notes: component_lines.append(f"  Instrucción: {notes[path]}")
        layout=payload.get("saved_layout") or {}
        pieces=layout.get("pieces",[])
        placement_lines=[f"Piezas colocadas: {len(pieces)}"]
        for item in pieces:
            placement_lines.append(
                f"- {item.get('label',item.get('id','Pieza'))}: x={item.get('x',0)}, y={item.get('y',0)}, "
                f"ancho={item.get('w',1)}, alto={item.get('h',1)}, giro={item.get('rotation',0)}°"
            )
        comments=metadata.get("additional_comments",payload.get("additional_comments","")) or "No se añadieron comentarios adicionales."
        sections=[
            "RESUMEN DEL DISEÑO\n"
            f"Fecha: {metadata.get('created_at','No indicada')}\n"
            f"Estilo visual: {metadata.get('style','Fotorealista')}\n"
            f"Resolución de referencia: {payload.get('grid_resolution','No indicada')}\n"
            f"Divisor de cuadrícula: {payload.get('grid_divisor','No indicado')}\n"
            f"Partes de generación: {metadata.get('phase_count','No indicado')}",
            "PERSONAS\n" + ("\n".join(people_lines) if people_lines else "No se añadieron personas."),
            "COMPONENTES\n" + ("\n".join(component_lines) if component_lines else "No se añadieron componentes."),
            "DISTRIBUCIÓN DE LA ESCENA\n" + "\n".join(placement_lines),
            "COMENTARIOS ADICIONALES PARA LA FOTO FINAL\n" + comments,
        ]
        return "\n\n".join(sections)

    def _show_design_preview(self,source,payload,images,metadata):
        win=tk.Toplevel(self); win.title("Recuperar diseño guardado")
        sw,sh=win.winfo_screenwidth(),win.winfo_screenheight()
        win.geometry(f"{min(1120,sw-80)}x{min(760,sh-100)}")
        win.minsize(min(760,sw-40),min(500,sh-60)); win.transient(self)
        outer=ttk.Frame(win,padding=14); outer.pack(fill="both",expand=True)
        ttk.Label(outer,text="Este es el diseño que tengo guardado. ¿Lo cargo?",
                  font=("Segoe UI",13,"bold")).pack(pady=(0,10))
        images_row=ttk.Frame(outer); images_row.pack(fill="x",pady=(0,12))
        thumbs=[]
        final_photo_key="final_photo.webp" if "final_photo.webp" in images else "final_photo.png"
        preview_items=(("background.png","Fondo original"),("composition.png","Composición enviada"),(final_photo_key,"Resultado final"))
        for key,label in preview_items:
            if key not in images: continue
            tile=ttk.LabelFrame(images_row,text=label,padding=5); tile.pack(side="left",fill="both",expand=True,padx=4)
            with Image.open(__import__("io").BytesIO(images[key])) as im:
                preview=im.convert("RGB"); preview.thumbnail((330,205),Image.Resampling.LANCZOS)
                photo=ImageTk.PhotoImage(preview.copy())
            thumbs.append(photo); ttk.Label(tile,image=photo).pack(fill="both",expand=True)
        # Mantener referencias Python vivas: si no, Tkinter libera las PhotoImage
        # al salir de esta función y las tres vistas previas desaparecen.
        win._preview_images=thumbs
        summary=ttk.LabelFrame(outer,text="Resumen del diseño (el prompt se conserva, pero no se muestra)",padding=10)
        summary.pack(fill="both",expand=True)
        txt=tk.Text(summary,wrap="word",height=10); txt.pack(fill="both",expand=True)
        txt.insert("1.0",self._design_summary_text(payload,metadata)); txt.configure(state="disabled")
        buttons=ttk.Frame(outer); buttons.pack(side="bottom",fill="x",pady=(12,0))
        def load():
            try:
                self._restore_project_payload(source,payload)
                win.destroy()
                for child in self.winfo_children(): child.destroy()
                self._build(); self._persist_state()
                self.status.configure(text=f"Diseño recuperado: {Path(source).name}. Puedes seguir editándolo.")
            except Exception as exc: messagebox.showerror("No se pudo cargar el diseño",str(exc),parent=win)
        ttk.Button(buttons,text="Cancelar",command=win.destroy).pack(side="right",padx=(6,0))
        ttk.Button(buttons,text="Aceptar",command=load).pack(side="right")
        self._center_window(win,self); win.grab_set(); win.focus_set()
        win.lift(); win.focus_force()

    def _restore_project_payload(self,source,payload):
        target=self.imported_projects_dir/uuid.uuid4().hex
        target.mkdir(parents=True,exist_ok=False)
        with zipfile.ZipFile(source,"r") as archive:
            names=set(archive.namelist()); restored={}
            def restore(internal):
                if not internal:return None
                if internal not in names or not internal.startswith("assets/") or ".." in Path(internal).parts:
                    raise ValueError(f"Recurso no válido o ausente: {internal}")
                if internal not in restored:
                    dest=target/(uuid.uuid4().hex+Path(internal).suffix.lower())
                    dest.write_bytes(archive.read(internal)); restored[internal]=str(dest)
                return restored[internal]
            people=payload.get("people",[])
            if not isinstance(people,list) or len(people)!=4: raise ValueError("El proyecto debe contener cuatro fichas de persona.")
            self.background=restore(payload.get("background"))
            self.contains_mirrors=bool(payload.get("contains_mirrors",False))
            self.mirror_zones=_normalize_mirror_zones(payload.get("mirror_zones",[]))
            self.hand_foot_zones=_normalize_mirror_zones(payload.get("hand_foot_zones",[]))
            self.interactions_enabled=bool(payload.get("interactions_enabled",False))
            self.interaction_zones=_normalize_mirror_zones(payload.get("interaction_zones",[]))
            if not self.background:
                self.contains_mirrors=False
                self.mirror_zones=[]
                self.hand_foot_zones=[]
                self.interactions_enabled=False
                self.interaction_zones=[]
            raw_background_traits=payload.get("background_traits",{})
            self.background_traits={key:str(raw_background_traits.get(key,"")) for key,_label in BACKGROUND_TRAIT_LABELS}
            self.people=[{"identity":restore(p.get("identity")),"identity_alt":restore(p.get("identity_alt")),
                "use_identity_clothing":bool(p.get("use_identity_clothing",False)),
                "clothing_photo":int(p.get("clothing_photo",1)) if int(p.get("clothing_photo",1)) in (1,2) else 1,
                "instruction":p.get("instruction",""),
                "traits":{key:bool(p.get("traits",{}).get(key,True)) for key,_label in PERSON_TRAIT_LABELS}} for p in people]
            self.components=[restore(p) for p in payload.get("components",[])]
            self.component_ids=payload.get("component_ids",[])
            if len(self.component_ids)!=len(self.components): self.component_ids=[f"component_{i+1}" for i in range(len(self.components))]
            self.component_names=payload.get("component_names",{})
            self.component_instructions={restore(k):v for k,v in payload.get("component_instructions",{}).items()}
            self.saved_layout=payload.get("saved_layout")
            self.grid_resolution=payload.get("grid_resolution","1920 × 1080")
            self.grid_divisor=int(payload.get("grid_divisor",3))
            self._saved_instructions=payload.get("instructions","")
            self._loaded_project_instructions=self._saved_instructions
            self._loaded_project_path=str(Path(source).resolve())
            raw_background_traits=payload.get("background_traits",{})
            self.background_traits={key:str(raw_background_traits.get(key,"")) for key,_label in BACKGROUND_TRAIT_LABELS}
            self._saved_additional_comments=payload.get("additional_comments","")
            self._saved_style=payload.get("style","Fotorealista")
            self._respect_original_frame=payload.get("respect_original_frame",True)
            self._last_composition_capture=restore(payload.get("composition_capture"))
            self.selected_component_index=None

    def save_project_file(self):
        payload,paths=self._project_payload()
        current_instructions=self._saved_instructions.strip()
        baseline_instructions=self._loaded_project_instructions.strip()
        # Guardar como crea una configuración independiente: el texto heredado
        # sin cambios no se copia automáticamente al nuevo proyecto.
        payload["instructions"]=current_instructions if current_instructions!=baseline_instructions else ""
        if not paths:
            messagebox.showwarning("Guardar como","Añade al menos una fotografía antes de guardar.",parent=self); return
        destination=filedialog.asksaveasfilename(parent=self,title="Guardar como",
            initialdir=self.folder_settings.get("save",str(self.designs_dir)),
            defaultextension=".compositor",filetypes=[("Proyecto Compositor","*.compositor")])
        if not destination:return
        if self._loaded_project_path:
            try:
                if Path(destination).resolve()==Path(self._loaded_project_path).resolve():
                    messagebox.showwarning("Guardar como","El archivo original no se puede sobrescribir desde «Guardar como». Elige otro nombre para mantenerlo intacto.",parent=self)
                    return
            except OSError:
                pass
        additional_comments=self._ask_additional_comments()
        if additional_comments is None: return
        self._saved_additional_comments=additional_comments
        payload["additional_comments"]=additional_comments
        temp_path=Path(destination).with_name(Path(destination).name+".tmp")
        try:
            asset_map={}
            with zipfile.ZipFile(temp_path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
                for index,path in enumerate(paths,1):
                    source=Path(path)
                    if not source.is_file(): raise FileNotFoundError(f"No se encuentra una fotografía: {source}")
                    internal=f"assets/recurso_{index:04d}{source.suffix.lower() or '.img'}"
                    archive.write(source,internal); asset_map[path]=internal
                mapped=lambda value: asset_map.get(value) if value else None
                payload["background"]=mapped(payload.get("background"))
                payload["people"]=[{"identity":mapped(p.get("identity")),"identity_alt":mapped(p.get("identity_alt")),
                    "instruction":p.get("instruction",""),
                    "traits":{key:bool(p.get("traits",{}).get(key,True)) for key,_label in PERSON_TRAIT_LABELS}}
                    for p in payload.get("people",[])]
                payload["components"]=[mapped(p) for p in payload.get("components",[])]
                payload["component_instructions"]={mapped(k):v for k,v in payload.get("component_instructions",{}).items() if mapped(k)}
                payload["composition_capture"]=mapped(payload.get("composition_capture"))
                capture=payload.get("composition_capture")
                if capture and Path(capture).is_file(): archive.write(capture,"composition.png")
                if self.background and Path(self.background).is_file(): archive.write(self.background,"background.png")
                archive.writestr("project.json",json.dumps(payload,ensure_ascii=False,indent=2))
                if payload.get("additional_comments"):
                    archive.writestr("comentarios_adicionales.txt",payload["additional_comments"])
            temp_path.replace(destination)
            self.status.configure(text=f"Fotomontaje guardado: {Path(destination).name}")
            messagebox.showinfo("Fotomontaje guardado","El archivo .compositor contiene todas las fotografías y la composición editable.",parent=self)
        except Exception as exc:
            try: temp_path.unlink(missing_ok=True)
            except Exception: pass
            messagebox.showerror("No se pudo guardar",str(exc),parent=self)

    def load_project_file(self):
        source=filedialog.askopenfilename(parent=self,title="Recuperar fotomontaje",
            initialdir=self.folder_settings.get("preload",str(self.designs_dir)),
            filetypes=[("Proyecto Compositor","*.compositor"),("Todos los archivos","*.*")])
        if not source:return
        try:
            with zipfile.ZipFile(source,"r") as archive:
                if archive.testzip(): raise ValueError("El archivo comprimido está dañado.")
                names=set(archive.namelist())
                if "project.json" not in names: raise ValueError("El archivo no contiene un proyecto Compositor válido.")
                payload=json.loads(archive.read("project.json").decode("utf-8"))
                if payload.get("format")!="compositor-project" or payload.get("format_version")!=1:
                    raise ValueError("Formato de proyecto no compatible.")
                metadata={}; images={}
                if "design_summary.json" in names:
                    metadata=json.loads(archive.read("design_summary.json").decode("utf-8"))
                    for image_name in ("background.png","composition.png"):
                        if image_name in names: images[image_name]=archive.read(image_name)
                    if "final_photo.webp" in names:
                        images["final_photo.png"]=archive.read("final_photo.webp")
                    elif "final_photo.png" in names:
                        images["final_photo.png"]=archive.read("final_photo.png")
                    if "composition.png" not in images and "editor_capture.png" in names:
                        images["composition.png"]=archive.read("editor_capture.png")
                if metadata:
                    self._show_design_preview(source,payload,images,metadata)
                else:
                    if not messagebox.askyesno("Recuperar fotomontaje","Se sustituirá el proyecto abierto. ¿Continuar?",parent=self): return
                    self._restore_project_payload(source,payload)
                    for child in self.winfo_children(): child.destroy()
                    self._build(); self._persist_state()
                    self.status.configure(text=f"Fotomontaje recuperado: {Path(source).name}. Puedes seguir editándolo.")
        except Exception as exc:
            messagebox.showerror("No se pudo recuperar",str(exc),parent=self)

    def clear_project(self):
        if not messagebox.askyesno(
            "Borrar proyecto",
            "¿Quieres borrar el proyecto actual y empezar uno nuevo?\\n\\n"
            "Se quitarán el fondo, las fotos de personas, los componentes, las instrucciones "
            "y la composición guardada. Los paquetes de generación anteriores no se borrarán.",
            parent=self
        ):
            return
        self.people=[{"identity":None,"identity_alt":None,"use_identity_clothing":False,"clothing_photo":1,"instruction":"","traits":_default_person_traits()} for _ in range(4)]
        self.background=None
        self.background_traits={key:"" for key,_label in BACKGROUND_TRAIT_LABELS}
        self.contains_mirrors=False
        self.mirror_zones=[]
        self.hand_foot_zones=[]
        self.interactions_enabled=False
        self.interaction_zones=[]
        if hasattr(self,"contains_mirrors_var"): self.contains_mirrors_var.set(False)
        if hasattr(self,"mirror_zones_button"): self.mirror_zones_button.configure(state="disabled")
        if hasattr(self,"mirror_zones_status_var"): self.mirror_zones_status_var.set("Sin zonas marcadas")
        if hasattr(self,"hand_foot_zones_button"): self.hand_foot_zones_button.configure(state="disabled")
        if hasattr(self,"hand_foot_zones_status_var"): self.hand_foot_zones_status_var.set("Sin zonas marcadas")
        if hasattr(self,"interactions_enabled_var"): self.interactions_enabled_var.set(False)
        if hasattr(self,"interaction_zones_button"): self.interaction_zones_button.configure(state="disabled")
        if hasattr(self,"interaction_zones_status_var"): self.interaction_zones_status_var.set("Sin zonas marcadas")
        self._loaded_project_instructions=""
        self._loaded_project_path=None
        self.components=[]
        self.component_ids=[]
        self.component_instructions={}
        self.component_names={}
        self.selected_component_index=None
        self.saved_layout=None
        self._saved_instructions=""
        self._saved_additional_comments=""
        self._saved_style="Fotorealista"
        self._respect_original_frame=True
        if hasattr(self,"respect_original_frame_var"): self.respect_original_frame_var.set(True)
        self.grid_resolution="1920 × 1080"
        self.grid_divisor=3
        for var in self.person_instruction_vars:
            var.set("")
        for trait_vars in self.person_trait_vars:
            for var in trait_vars.values(): var.set(True)
        self.instructions.delete("1.0","end")
        self.style.set("Fotorealista")
        self.grid_resolution_var.set(self.grid_resolution)
        self.grid_divisor_var.set(str(self.grid_divisor))
        self.grid_result_label.configure(text=self._grid_description())
        self._refresh_background_thumbnail()
        for i in range(4):
            self._refresh_person_thumbnails(i)
            self._refresh_person_traits(i)
        self._refresh_pieces()
        self.compose_button.configure(text="Crear escena",command=self.open_composition)
        self.delete_comp_button.pack_forget()
        self._persist_state()
        self.status.configure(text="Proyecto borrado. Ya puedes empezar una composición nueva.")

    def delete_composition(self):
        if not self.saved_layout: return
        if not messagebox.askyesno("Borrar composición","¿Quieres borrar la distribución guardada? Las fotografías y referencias se conservarán.",parent=self):
            return
        self.saved_layout=None
        self.compose_button.configure(text="Composición",command=self.open_composition)
        self.delete_comp_button.pack_forget()
        self._persist_state()
        self.status.configure(text="Composición borrada. Las referencias siguen cargadas.")

    def _file_button(self,parent,label,row,col,command):
        ttk.Button(parent,text=label,command=command).grid(row=row,column=col,sticky="ew",padx=4,pady=4)

    def _grid_dimensions(self):
        width,height=(int(v.strip()) for v in self.grid_resolution.split("×"))
        d=self.grid_divisor
        return (max(1,(width+d-1)//d),max(1,(height+d-1)//d))
    def _grid_description(self):
        w,h=self._grid_dimensions(); return f"Resultado: {w} × {h} celdas"
    def apply_grid_resolution(self):
        try:
            self.grid_resolution=self.grid_resolution_var.get(); self.grid_divisor=int(self.grid_divisor_var.get())
            if self.grid_divisor not in (1,2,3): raise ValueError("División no válida")
        except Exception as exc:
            messagebox.showwarning("Cuadrícula",str(exc),parent=self); return
        w,h=self._grid_dimensions(); self.grid_result_label.configure(text=self._grid_description())
        self.saved_layout=None; self.compose_button.configure(text="Composición",command=self.open_composition); self.delete_comp_button.pack_forget()
        self._persist_state(); self.status.configure(text=f"Cuadrícula aplicada: {w} × {h} celdas.")
    def _refresh_person_thumbnails(self,index):
        for kind in ("identity","identity_alt"):
            label=getattr(self,f"person_thumb_{index}_{kind}",None)
            if label is None: continue
            path=self.people[index].get(kind)
            if not path: label.configure(image="",text="—"); label.image=None; continue
            try:
                im=self._load_reference(path); im.thumbnail((88,68),Image.Resampling.LANCZOS)
                photo=ImageTk.PhotoImage(im); label.configure(image=photo,text=""); label.image=photo
            except Exception: label.configure(image="",text="No disponible"); label.image=None
    def _refresh_person_clothing(self,index):
        if index>=len(getattr(self,"person_clothing_photo_boxes",[])): return
        box=self.person_clothing_photo_boxes[index]
        if self.person_clothing_vars[index].get() and (self.people[index].get("identity") or self.people[index].get("identity_alt")):
            box.pack(fill="x",pady=(1,2))
        else:
            box.pack_forget()
        self._persist_state()
    def _refresh_person_traits(self,index):
        if index>=len(getattr(self,"person_trait_containers",[])):
            return
        trait_box=self.person_trait_containers[index]
        for child in trait_box.winfo_children():
            child.destroy()
        if not (self.people[index].get("identity") or self.people[index].get("identity_alt")):
            trait_box.pack_forget()
            self.person_trait_vars[index]={}
            return
        trait_box.pack(fill="x",pady=(2,0))
        trait_vars={}
        for trait_index,(trait_key,trait_label) in enumerate(PERSON_TRAIT_LABELS):
            trait_var=tk.BooleanVar(value=bool(self.people[index].get("traits",_default_person_traits()).get(trait_key,True)))
            trait_vars[trait_key]=trait_var
            ttk.Checkbutton(trait_box,text=trait_label,variable=trait_var,
                command=self._persist_state).grid(row=trait_index//3,column=trait_index%3,sticky="w",padx=2)
        ttk.Label(trait_box,text="Marcada: nueva · Desmarcada: original",font=("Segoe UI",7)).grid(
            row=2,column=0,columnspan=3,sticky="w",padx=2)
        self.person_trait_vars[index]=trait_vars

    @staticmethod
    def _valid_cambiador_installation(exe_path):
        if not exe_path: return False
        root=Path(exe_path).expanduser().resolve().parent
        return Path(exe_path).is_file() and (root/"cambiador"/"vistas_imagen.py").is_file()

    def configure_cambiador(self):
        if self._valid_cambiador_installation(self.cambiador_exe):
            if not messagebox.askyesno("Cambiador","Cambiador ya está vinculado. ¿Quieres cambiar la ubicación?",parent=self): return
        elif not messagebox.askyesno("Cambiador","¿Tienes Cambiador instalado y quieres vincularlo?",parent=self):
            self.cambiador_exe=None; self._persist_state()
            self.cambiador_button.configure(text="Cambiador")
            return
        exe=filedialog.askopenfilename(title="Selecciona Cambiador.exe",filetypes=[("Cambiador","Cambiador.exe"),("Ejecutables","*.exe")])
        if not exe: return
        if Path(exe).name.lower()!="cambiador.exe" or not self._valid_cambiador_installation(exe):
            messagebox.showerror("Instalación no válida","Selecciona Cambiador.exe y comprueba que, junto a él, exista la carpeta cambiador con el archivo vistas_imagen.py.",parent=self)
            return
        self.cambiador_exe=str(Path(exe).resolve())
        self._persist_state(); self.cambiador_button.configure(text="Cambiador OK")
        messagebox.showinfo("Cambiador vinculado","La instalación de Cambiador se ha vinculado correctamente. Al añadir fotografías podrás elegir entre sus modelos o imágenes libres.",parent=self)

    def configure_folders(self):
        win=tk.Toplevel(self); win.title("Ajustes de carpetas")
        win.geometry("760x270"); win.minsize(680,250); win.transient(self)
        frame=ttk.Frame(win,padding=16); frame.pack(fill="both",expand=True)
        ttk.Label(frame,text="Configura las carpetas predeterminadas de Compositor.",
                  font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(0,10))
        variables={}
        fields=(("preload","Carpeta para precargar montajes"),
                ("save","Carpeta para guardar montajes"),
                ("models","Carpeta de modelos para insertar"))
        for key,label in fields:
            row=ttk.Frame(frame); row.pack(fill="x",pady=5)
            ttk.Label(row,text=label,width=34).pack(side="left")
            variable=tk.StringVar(value=self.folder_settings.get(key,""))
            variables[key]=variable
            ttk.Entry(row,textvariable=variable).pack(side="left",fill="x",expand=True,padx=6)
            def browse(target=variable):
                current=target.get().strip() or str(self._get_app_dir())
                selected=filedialog.askdirectory(parent=win,title="Seleccionar carpeta",initialdir=current)
                if selected: target.set(selected)
            ttk.Button(row,text="Examinar…",command=browse).pack(side="left")
        ttk.Label(frame,text="Si Cambiador está vinculado, su selección de modelos mantiene la lógica propia de Cambiador.",
                  wraplength=700).pack(anchor="w",pady=(8,4))
        buttons=ttk.Frame(frame); buttons.pack(fill="x",pady=(8,0))
        def accept():
            try:
                updated={}
                for key,_label in fields:
                    raw=variables[key].get().strip()
                    if not raw: raise ValueError("Selecciona una carpeta para cada apartado.")
                    folder=Path(raw).expanduser().resolve()
                    folder.mkdir(parents=True,exist_ok=True)
                    updated[key]=str(folder)
                self.folder_settings=updated
                self._persist_state()
                win.destroy()
                self.status.configure(text="Ajustes de carpetas guardados.")
            except Exception as exc:
                messagebox.showerror("No se pudieron guardar las carpetas",str(exc),parent=win)
        ttk.Button(buttons,text="Cancelar",command=win.destroy).pack(side="right",padx=(6,0))
        ttk.Button(buttons,text="Guardar ajustes",command=accept).pack(side="right")
        self._center_window(win,self); win.grab_set()

    def _choose_image_paths(self,title,multiple=False):
        use_models=False; models_dir=None
        if self._valid_cambiador_installation(self.cambiador_exe):
            use_models=messagebox.askyesno("Origen de la fotografía",
                "¿Quieres elegir una fotografía de los modelos de Cambiador?\n\nSí: abrir la carpeta Modelos de Cambiador.\nNo: seleccionar una imagen libre desde cualquier ubicación.",parent=self)
            if use_models:
                models_dir=Path(self.cambiador_exe).resolve().parent/"Modelos"
                if not models_dir.is_dir():
                    messagebox.showwarning("Modelos no encontrados",f"No se encuentra la carpeta Modelos junto a Cambiador.exe:\n{models_dir}\n\nPodrás seleccionar una imagen libre.",parent=self)
                    use_models=False
        kwargs={"title":title,"filetypes":IMAGE_TYPES}
        if use_models and models_dir:
            kwargs["initialdir"]=str(models_dir)
        elif not self._valid_cambiador_installation(self.cambiador_exe):
            default_models=Path(self.folder_settings.get("models",str(self._get_app_dir()))).expanduser()
            if default_models.is_dir(): kwargs["initialdir"]=str(default_models)
        if multiple: return filedialog.askopenfilenames(**kwargs)
        path=filedialog.askopenfilename(**kwargs)
        return (path,) if path else ()

    def _ask_existing_pose_action(self,index):
        win=tk.Toplevel(self)
        win.title(f"Foto de pose · Persona {index+1}")
        win.transient(self)
        win.resizable(False,False)
        ttk.Label(win,text="Esta persona ya tiene una foto de pose cargada. ¿Qué quieres hacer?",
            wraplength=360,justify="left").pack(padx=18,pady=(18,12))
        result={"value":None}
        buttons=ttk.Frame(win); buttons.pack(fill="x",padx=14,pady=(0,14))
        def choose(value):
            result["value"]=value
            win.destroy()
        ttk.Button(buttons,text="Sustituir",command=lambda:choose("replace")).pack(side="left",expand=True,fill="x",padx=3)
        ttk.Button(buttons,text="Eliminar",command=lambda:choose("delete")).pack(side="left",expand=True,fill="x",padx=3)
        ttk.Button(buttons,text="Cancelar",command=lambda:choose(None)).pack(side="left",expand=True,fill="x",padx=3)
        win.protocol("WM_DELETE_WINDOW",lambda:choose(None))
        self._center_window(win,self)
        win.grab_set()
        self.wait_window(win)
        return result["value"]

    def choose_person(self,index,kind):
        if kind not in ("identity","identity_alt"): return
        selected=self._choose_image_paths("Seleccionar fotografía")
        path=selected[0] if selected else None
        if not path:return
        try:
            image=self._load_reference(path).convert("RGB")
            caption="identidad principal" if kind=="identity" else "foto alternativa"
            crop=HairCropDialog(self,image,f"Persona {index+1} · {caption}")
            if crop.result is None:return
            self.references_dir.mkdir(parents=True,exist_ok=True)
            saved=self.references_dir/f"persona_{index+1}_{kind}_{uuid.uuid4().hex[:8]}.webp"
            crop.result.save(saved,format="WEBP",lossless=True,method=6)
            self.people[index][kind]=str(saved)
            self._refresh_person_thumbnails(index)
            self._refresh_person_traits(index)
            self._refresh_person_clothing(index)
            self._refresh_pieces(); self._persist_state()
        except Exception as exc: messagebox.showerror("No se pudo cargar la fotografía",str(exc),parent=self)

    def toggle_mirrors(self):
        enabled=bool(self.contains_mirrors_var.get())
        if enabled and not self.background:
            messagebox.showinfo("Selecciona primero el fondo","Primero selecciona la fotografía de fondo y después marca las zonas de espejo.",parent=self)
            self.contains_mirrors=False
            self.contains_mirrors_var.set(False)
            self.mirror_zones_button.configure(state="disabled")
            self._persist_state()
            return
        if enabled:
            self.contains_mirrors=True
            self.mirror_zones_button.configure(state="normal")
            if not self.mirror_zones:
                self.select_mirror_zones()
            else:
                self.mirror_zones_status_var.set(f"{len(self.mirror_zones)} zona(s) marcada(s)")
        else:
            self.contains_mirrors=False
            self.mirror_zones_button.configure(state="disabled")
        self._persist_state()

    def select_mirror_zones(self):
        if not self.background:
            messagebox.showinfo("Falta el fondo","Selecciona primero la fotografía de fondo.",parent=self)
            return
        try:
            image=self._load_reference(self.background).convert("RGB")
            dialog=MirrorSelectionDialog(self,image,self.mirror_zones)
            if dialog.result is None:
                if not self.mirror_zones:
                    self.contains_mirrors=False
                    self.contains_mirrors_var.set(False)
                    self.mirror_zones_button.configure(state="disabled")
                return
            self.mirror_zones=dialog.result
            self.contains_mirrors=True
            self.contains_mirrors_var.set(True)
            self.mirror_zones_button.configure(state="normal")
            self.mirror_zones_status_var.set(f"{len(self.mirror_zones)} zona(s) marcada(s)")
            self._persist_state()
        except Exception as exc:
            messagebox.showerror("No se pudieron marcar los espejos",str(exc),parent=self)

    def select_hand_foot_zones(self):
        if not self.background:
            messagebox.showinfo("Falta el fondo","Selecciona primero la fotografía de fondo.",parent=self)
            return
        try:
            image=self._load_reference(self.background).convert("RGB")
            dialog=MirrorSelectionDialog(self,image,self.hand_foot_zones,
                zone_label="Mano/pie descalzo",window_title="Marcar manos y pies descalzos",
                help_text="Dibuja un recuadro alrededor de cada mano y de cada pie descalzo que quieras que Gemini examine. Un recuadro por zona; no hace falta marcar dedos ni uñas por separado.",allow_empty=True)
            if dialog.result is None:return
            self.hand_foot_zones=dialog.result
            self.hand_foot_zones_status_var.set(f"{len(self.hand_foot_zones)} zona(s) marcada(s)" if self.hand_foot_zones else "Sin zonas marcadas")
            self._persist_state()
        except Exception as exc:
            messagebox.showerror("No se pudieron marcar las manos y los pies",str(exc),parent=self)

    def toggle_interactions(self):
        enabled=bool(self.interactions_enabled_var.get())
        if enabled and not self.background:
            messagebox.showinfo("Selecciona primero el fondo","Primero selecciona la fotografía de fondo y después marca las zonas de interacción.",parent=self)
            self.interactions_enabled=False
            self.interactions_enabled_var.set(False)
            self.interaction_zones_button.configure(state="disabled")
            self._persist_state()
            return
        self.interactions_enabled=enabled
        self.interaction_zones_button.configure(state="normal" if enabled else "disabled")
        if enabled and not self.interaction_zones:
            self.select_interaction_zones()
        elif enabled:
            self.interaction_zones_status_var.set(f"{len(self.interaction_zones)} zona(s) marcada(s)")
        self._persist_state()

    def select_interaction_zones(self):
        if not self.background or not self.interactions_enabled:
            return
        try:
            image=self._load_reference(self.background).convert("RGB")
            dialog=MirrorSelectionDialog(self,image,self.interaction_zones,
                zone_label="Interacción",window_title="Marcar interacciones físicas",
                help_text="Dibuja un recuadro alrededor de cada zona donde dos o más personas se tocan, se abrazan, se sujetan o cruzan extremidades. Marca la zona completa de la interacción; no hace falta dibujar cada brazo, pierna o dedo.",allow_empty=True)
            if dialog.result is None:
                if not self.interaction_zones:
                    self.interactions_enabled=False
                    self.interactions_enabled_var.set(False)
                    self.interaction_zones_button.configure(state="disabled")
                self._persist_state()
                return
            self.interaction_zones=dialog.result
            if not self.interaction_zones:
                self.interactions_enabled=False
                self.interactions_enabled_var.set(False)
                self.interaction_zones_button.configure(state="disabled")
                self.interaction_zones_status_var.set("Sin zonas marcadas")
            else:
                self.interaction_zones_status_var.set(f"{len(self.interaction_zones)} zona(s) marcada(s)")
            self._persist_state()
        except Exception as exc:
            messagebox.showerror("No se pudieron marcar las interacciones",str(exc),parent=self)

    def choose_background(self):
        selected=self._choose_image_paths("Seleccionar fondo de referencia")
        path=selected[0] if selected else None
        if not path:return
        try:
            image=self._load_reference(path).convert("RGB")
            crop=HairCropDialog(self,image,"fondo / ambientación",allow_full_image=True)
            if crop.result is None:return
            self.resources_dir.mkdir(parents=True,exist_ok=True)
            saved=self.resources_dir/f"fondo_{uuid.uuid4().hex[:10]}.webp"
            crop.result.save(saved,format="WEBP",lossless=True,method=6)
            self.background=str(saved)
            self.background_traits={key:"" for key,_label in BACKGROUND_TRAIT_LABELS}
            self.contains_mirrors=False
            self.mirror_zones=[]
            self.hand_foot_zones=[]
            self.interactions_enabled=False
            self.interaction_zones=[]
            if hasattr(self,"contains_mirrors_var"): self.contains_mirrors_var.set(False)
            if hasattr(self,"mirror_zones_button"): self.mirror_zones_button.configure(state="disabled")
            if hasattr(self,"mirror_zones_status_var"): self.mirror_zones_status_var.set("Sin zonas marcadas")
            if hasattr(self,"hand_foot_zones_button"): self.hand_foot_zones_button.configure(state="normal")
            if hasattr(self,"hand_foot_zones_status_var"): self.hand_foot_zones_status_var.set("Sin zonas marcadas")
            if hasattr(self,"interactions_enabled_var"): self.interactions_enabled_var.set(False)
            if hasattr(self,"interaction_zones_button"): self.interaction_zones_button.configure(state="disabled")
            if hasattr(self,"interaction_zones_status_var"): self.interaction_zones_status_var.set("Sin zonas marcadas")
            self._refresh_background_thumbnail()
            self.status.configure(text=f"Fondo preparado: {Path(path).name}")
            self._persist_state()
        except Exception as exc:
            messagebox.showerror("No se pudo preparar el fondo",str(exc),parent=self)

    def edit_background_traits(self):
        win=tk.Toplevel(self); win.title("Rasgos a respetar del fondo")
        win.geometry("520x590"); win.minsize(460,480); win.transient(self)
        outer=ttk.Frame(win,padding=14); outer.pack(fill="both",expand=True)
        ttk.Label(outer,text="Describe cada rasgo con una sola palabra. "
            "La IA utilizará estas indicaciones para conservar las características del fondo original.",
            wraplength=480,justify="left").pack(anchor="w",pady=(0,10))
        fields={}
        for key,label in BACKGROUND_TRAIT_LABELS:
            row=ttk.Frame(outer); row.pack(fill="x",pady=2)
            ttk.Label(row,text=label,width=23).pack(side="left")
            value=tk.StringVar(value=self.background_traits.get(key,""))
            ttk.Entry(row,textvariable=value).pack(side="left",fill="x",expand=True)
            fields[key]=value
        buttons=ttk.Frame(outer); buttons.pack(fill="x",pady=(12,0))
        def accept():
            values={}
            for key,label in BACKGROUND_TRAIT_LABELS:
                value=fields[key].get().strip()
                if value and len(value.split())!=1:
                    messagebox.showwarning("Una sola palabra",f"El rasgo «{label}» debe describirse con una sola palabra.",parent=win)
                    return
                values[key]=value
            self.background_traits=values
            self._persist_state()
            win.destroy()
        ttk.Button(buttons,text="Cancelar",command=win.destroy).pack(side="right",padx=(6,0))
        ttk.Button(buttons,text="Aceptar",command=accept).pack(side="right")
        self._center_window(win,self); win.grab_set()

    def _refresh_background_thumbnail(self):
        label=getattr(self,"background_thumb",None)
        if label is None: return
        if not self.background:
            label.configure(image="",text="Sin fondo seleccionado"); label.image=None; return
        try:
            im=self._load_reference(self.background).convert("RGB")
            im.thumbnail((210,125),Image.Resampling.LANCZOS)
            photo=ImageTk.PhotoImage(im); label.configure(image=photo,text="")
            label.image=photo
        except Exception:
            label.configure(image="",text="No se puede mostrar"); label.image=None

    def add_components(self):
        paths=self._choose_image_paths("Añadir componentes",multiple=True)
        for path in paths:
            name=simpledialog.askstring("Nombre del componente",
                f"Escribe un nombre reconocible para este elemento:\n{Path(path).name}",
                initialvalue=Path(path).stem,parent=self)
            if name is None: continue
            name=name.strip()
            if not name:
                messagebox.showwarning("Nombre obligatorio","El componente necesita un nombre.",parent=self)
                continue
            try:
                image=self._load_reference(path).convert("RGB")
                crop=HairCropDialog(self,image,f"Componente · {name}")
                if crop.result is None: continue
                self.references_dir.mkdir(parents=True,exist_ok=True)
                saved=self.references_dir/f"componente_{uuid.uuid4().hex[:10]}.webp"
                crop.result.save(saved,format="WEBP",lossless=True,method=6)
                path=str(saved)
            except Exception as exc:
                messagebox.showerror("No se pudo recortar el componente",str(exc),parent=self)
                continue
            piece_id="component_"+uuid.uuid4().hex[:12]
            self.components.append(path)
            self.component_ids.append(piece_id)
            self.component_names[piece_id]=name
        self._refresh_pieces()

    def remove_components(self):
        index=self.selected_component_index
        if index is None or not (0<=index<len(self.components)):
            messagebox.showinfo("Componentes","Selecciona primero una miniatura.",parent=self)
            return
        removed=self.components.pop(index)
        piece_id=self.component_ids.pop(index) if index<len(self.component_ids) else None
        self.component_instructions.pop(removed,None)
        if piece_id: self.component_names.pop(piece_id,None)
        self.selected_component_index=None
        self._refresh_pieces()

    def _select_component(self,index):
        self.selected_component_index=index
        self._refresh_pieces()

    def _refresh_pieces(self):
        if hasattr(self,"component_gallery"):
            for child in self.component_gallery.winfo_children(): child.destroy()
            self._component_thumbs=[]
            for index,path in enumerate(self.components):
                col=index%8; row=index//8
                piece_id=self.component_ids[index] if index<len(self.component_ids) else ""
                name=self.component_names.get(piece_id,Path(path).stem)
                bg="#d8f3f5" if index==self.selected_component_index else "#f4f6f8"
                card=tk.Frame(self.component_gallery,borderwidth=2,relief="solid",background=bg)
                card.grid(row=row,column=col,sticky="nsew",padx=3,pady=3)
                try:
                    im=self._load_reference(path).convert("RGB")
                    im.thumbnail((82,54),Image.Resampling.LANCZOS)
                    photo=ImageTk.PhotoImage(im); self._component_thumbs.append(photo)
                    pic=tk.Label(card,image=photo,background=bg); pic.pack(padx=3,pady=(3,1))
                except Exception:
                    pic=tk.Label(card,text="Vista no disponible",background=bg); pic.pack(padx=3,pady=(3,1))
                caption=tk.Label(card,text=name,wraplength=92,justify="center",
                    font=("Segoe UI",8,"bold"),background=bg)
                caption.pack(fill="x",padx=2,pady=(0,3))
                for widget in (card,pic,caption):
                    widget.bind("<Button-1>",lambda _e,i=index:self._select_component(i))
        self._persist_state()

    def edit_component_instruction(self):
        index=self.selected_component_index
        if index is None or not (0<=index<len(self.components)):
            messagebox.showinfo("Instrucción","Selecciona primero la miniatura de un componente.",parent=self)
            return
        path=self.components[index]
        piece_id=self.component_ids[index] if index<len(self.component_ids) else ""
        name=self.component_names.get(piece_id,Path(path).stem)
        current=self.component_instructions.get(path,"")
        value=simpledialog.askstring("Instrucción del componente",
            f"Instrucción específica para «{name}»:",
            initialvalue=current,parent=self)
        if value is None: return
        if value.strip(): self.component_instructions[path]=value.strip()
        else: self.component_instructions.pop(path,None)
        self._refresh_pieces()

    def open_composition(self):
        if not self.background:
            messagebox.showinfo("Composición","Primero selecciona una referencia de fondo.")
            return
        # Guardar el texto y los selectores antes de destruir la pantalla principal.
        self._persist_state()
        try: self.state("zoomed")
        except tk.TclError: pass
        for child in self.winfo_children():
            child.destroy()
        self.editor=CompositionWindow(self)
        self.editor.pack(fill="both",expand=True)
        self.after(100,lambda: self.state("zoomed") if self.winfo_exists() else None)

    def generate(self):
        self._persist_state()
        if not self.background:
            messagebox.showwarning("Falta el fondo","Selecciona primero una fotografía de fondo o ambientación.",parent=self)
            return
        if self.contains_mirrors and not self.mirror_zones:
            messagebox.showwarning("Faltan las zonas de espejo","Has indicado que la fotografía contiene espejos, pero todavía no has marcado sus zonas. Marca los espejos antes de generar.",parent=self)
            return
        if self.interactions_enabled and not self.interaction_zones:
            messagebox.showwarning("Faltan las zonas de interacción","Has activado las interacciones físicas, pero todavía no has marcado ninguna zona. Marca las zonas de contacto o cruce antes de generar.",parent=self)
            return
        if not self.saved_layout:
            if not messagebox.askyesno("Composición sin guardar","Todavía no has guardado la distribución del lienzo. ¿Quieres generar igualmente usando las referencias y la cuadrícula completa?",parent=self):
                return
        try:
            refs=[("fondo_escena.webp",self.background,"FONDO / AMBIENTACIÓN","")]
            for i,p in enumerate(self.people,1):
                person_note=p.get("instruction","").strip()
                if p.get("identity"): refs.append((f"persona_{i}_identidad.webp",p["identity"],f"PERSONA {i} · IDENTIDAD",person_note))
                if p.get("identity_alt"): refs.append((f"persona_{i}_foto_alternativa.webp",p["identity_alt"],f"PERSONA {i} · FOTO ALTERNATIVA 2",person_note))
            for i,path in enumerate(self.components,1):
                piece_id=self.component_ids[i-1] if i-1<len(self.component_ids) else ""
                component_name=self.component_names.get(piece_id,f"COMPONENTE {i}")
                refs.append((f"componente_{i}.webp",path,f"COMPONENTE {i} · {component_name}",self.component_instructions.get(path,"")))
            # Tres documentos de texto + hasta siete imágenes = máximo diez archivos por parte.
            phase_groups=[]
            if refs:
                phase_groups.append(refs[:7])
                phase_groups.extend(refs[start:start+7] for start in range(7,len(refs),7))
            phase_count=len(phase_groups)
            if phase_count>1:
                accepted=messagebox.askokcancel("Generación por partes",
                    f"Hay {len(refs)} referencias. Se prepararán {phase_count} partes, con un máximo de 7 imágenes y 3 documentos de texto (10 archivos en total) en cada una. "
                    "Copia cada parte en orden y continúa en la misma conversación de Gemini o ChatGPT. ¿Continuar?",parent=self)
                if not accepted: return
            output=self.compositions_dir
            output.mkdir(parents=True,exist_ok=True)
            from datetime import datetime
            stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
            package=output/stamp
            suffix=2
            while package.exists():
                package=output/f"{stamp}_{suffix}"; suffix+=1
            package.mkdir(parents=True)
            grid_cols,grid_rows=self._grid_dimensions()
            layout=self.saved_layout or {"rows":grid_rows,"cols":grid_cols,"pieces":[]}
            rows=max(1,int(layout.get("rows",18))); cols=max(1,int(layout.get("cols",32)))
            active_labels={f"person_{i+1}":f"PERSONA {i+1}" for i,p in enumerate(self.people) if p.get("identity") or p.get("identity_alt")}
            active_labels.update({piece_id:self.component_names.get(piece_id,f"COMPONENTE {i+1}") for i,piece_id in enumerate(self.component_ids)})
            placements=[]
            for item in layout.get("pieces",[]):
                piece_label=active_labels.get(item.get("id"))
                if not piece_label: continue
                x=int(item.get("x",0)); y=int(item.get("y",0))
                w=max(1,int(item.get("w",1))); h=max(1,int(item.get("h",1)))
                x2=x+w; y2=y+h
                center_x=(x+w/2)/cols*100; center_y=(y+h/2)/rows*100
                placements.append(
                    f"- {piece_label}: columnas {x+1}–{x2}, filas {y+1}–{y2}; "
                    f"caja relativa X {x/cols*100:.2f}–{x2/cols*100:.2f}% y "
                    f"Y {y/rows*100:.2f}–{y2/rows*100:.2f}%; "
                    f"centro ({center_x:.2f}%, {center_y:.2f}%); "
                    f"tamaño {w/cols*100:.2f}% × {h/rows*100:.2f}%; "
                    f"giro {item.get('rotation',0)} grados.")
            grid_text=f"Cuadrícula de referencia: {cols} columnas × {rows} filas, origen en la esquina superior izquierda."
            if placements: grid_text+="\nDistribución exacta:\n"+"\n".join(placements)
            else: grid_text+="\nNo hay piezas colocadas; compón la escena equilibradamente con las referencias."
            instructions=self.instructions.get("1.0","end-1c").strip()
            style=self.style.get()
            # Modificadores de CambiadorChroma 1.09c Independiente,
            # adaptados a una escena completa con varias personas y componentes.
            style_modifiers={
                "Anime": ("ESTILO VISUAL ANIME ÚNICAMENTE: transforma TODA la escena en una ilustración anime coherente. "
                    "Aplica contornos limpios, sombreado tipo cel y acabado ilustrado. Conserva exactamente la identidad "
                    "individual de cada persona, sus rasgos faciales, anatomía, proporciones, pose, lateralidad, ropa, "
                    "peinados, colores, accesorios y expresiones. Mantén todos los objetos, componentes, animales, "
                    "mobiliario, arquitectura, fondo, distribución, encuadre, perspectiva y cámara. No añadas, elimines, "
                    "mezcles, rediseñes ni inventes elementos; cambia únicamente el lenguaje visual de toda la imagen."),
                "Pixar": ("ESTILO VISUAL DE ANIMACIÓN 3D (PIXAR/DREAMWORKS): representa TODA la composición como una "
                    "escena de película de animación 3D cinematográfica de alta calidad. Traduce personas, objetos y "
                    "entorno a modelos 3D estilizados con volúmenes suaves, materiales táctiles, cabello detallado, "
                    "ojos expresivos con reflejos naturales e iluminación cálida y envolvente. Conserva la identidad "
                    "reconocible y diferenciada de cada persona, anatomía, proporciones, pose, vestuario, colores, "
                    "objetos, arquitectura, fondo, encuadre, perspectiva y distribución espacial. No conviertas la "
                    "escena en un retrato individual ni alteres su contenido."),
                "Pixel Art": ("ESTILO VISUAL PIXEL ART: representa la escena completa como arte retro de videojuego "
                    "16/32 bits. Construye personas, objetos y fondo mediante píxeles nítidos y visibles, dithering, "
                    "bordes pixelados definidos y una paleta vibrante y armoniosa. Conserva la composición, el número "
                    "e identidad de las personas, sus poses, vestuario, objetos, distribución y todos los elementos "
                    "del escenario. No uses suavizado moderno ni desenfoque; no elimines ni inventes contenido."),
                "LEGO": ("ESTILO VISUAL LEGO: transforma TODA la escena en un mundo construido con piezas LEGO. "
                    "Las personas deben convertirse en minifiguras reconocibles, con cabeza cilíndrica, torso y "
                    "extremidades de plástico articuladas, manos en forma de pinza y vestuario adaptado a piezas "
                    "y serigrafías LEGO. Convierte también mobiliario, vehículos, animales, objetos, arquitectura "
                    "y decorado en construcciones de bloques LEGO, manteniendo su función y ubicación. Conserva "
                    "el número de personas, la identidad reconocible de cada una, sus poses, gestos, ropa y colores "
                    "adaptados al formato de minifigura, así como la composición, perspectiva, encuadre y distribución "
                    "originales. No aísles a las figuras sobre un fondo genérico ni cambies el encuadre a vertical."),
                "GTA": ("ESTILO VISUAL GTA: representa toda la escena con la estética artística de las ilustraciones "
                    "promocionales de Grand Theft Auto / arte conceptual de Rockstar Games. Aplica acabado ilustrado "
                    "semirrealista, contornos negros limpios y definidos, bloques pictóricos de color tipo cel-shading, "
                    "alto contraste, reflejos marcados y paleta cálida, vibrante y saturada. Conserva exactamente la "
                    "identidad y rasgos de cada persona, anatomía, proporciones, poses, lateralidad, ropa, peinados, "
                    "colores, accesorios, objetos, vehículos, mobiliario, fondo, encuadre, perspectiva y referencias. "
                    "No añadas logotipos, títulos, marcas de agua, textos de interfaz, barras de carga ni palabras "
                    "como LOADING o Grand Theft Auto.")
            }
            style_instruction=style_modifiers.get(style,"")
            # La resolución de salida se ancla a las dimensiones reales del fondo,
            # igual que Cambiador ancla la generación a las dimensiones de su foto BASE.
            base_image=self._load_reference(self.background)
            base_width,base_height=base_image.size
            base_image.close()
            frame_modifier=(
                "\n\nMODIFICADOR ACTIVO — RESPETAR ESCENA Y ENCUADRE ORIGINAL: conserva exactamente "
                "los cuatro límites de la fotografía BASE. Está PROHIBIDO ampliar el lienzo, extender la imagen "
                "hacia arriba, abajo, izquierda o derecha, hacer outpainting, inventar fondo fuera de la fotografía, "
                "añadir márgenes o cambiar el tamaño del lienzo. No reveles zonas que no existen en la imagen original. "
                "Mantén la misma relación de aspecto, posición de cámara y límites visibles. Si una persona o un objeto "
                "queda parcialmente fuera del encuadre, conserva ese corte original; no alejes la cámara ni reconstruyas "
                "el contenido exterior."
                if self._respect_original_frame else ""
            )
            background_trait_lines=[
                f"- {label}: {value}" for key,label in BACKGROUND_TRAIT_LABELS
                if (value:=self.background_traits.get(key,"").strip())
            ]
            background_traits_instruction=(
                "\n\nRASGOS DEL FONDO QUE DEBES RESPETAR (indicaciones de una sola palabra):\n"
                + "\n".join(background_trait_lines)
                + "\nConserva estos rasgos en la fotografía de fondo. No los sustituyas ni los reinterpretes."
                if background_trait_lines else ""
            )
            quality_rules=(
                f"\n\nRESOLUCIÓN Y ENCUADRE: conserva exactamente la orientación, proporción y encuadre "
                f"de la fotografía BASE de fondo ({base_width} × {base_height} píxeles). "
                f"La imagen final debe tener como mínimo {base_width} × {base_height} píxeles o una resolución "
                "superior; nunca reduzcas la resolución ni entregues una miniatura o vista previa. "
                "Utiliza la máxima resolución nativa y la máxima calidad que permita la herramienta. "
                "Si existen opciones de alta resolución o HD, utiliza la más alta disponible. "
                "No reduzcas el detalle al escalar ni sustituyas la imagen final por una previsualización comprimida. "
                "\nFORMATO Y CALIDAD DE ENTREGA: devuelve preferiblemente la composición final como WEBP (.webp) "
                "de alta calidad. Si la herramienta no permite elegir formato o dimensiones, entrega la imagen "
                "generada en su máxima resolución nativa y con la mayor calidad disponible; no afirmes haber "
                "producido unas dimensiones o un formato que la herramienta no haya generado. "
                "\nNITIDEZ Y DETALLE FOTOGRÁFICO: conserva los detalles finos y las texturas naturales "
                "de rostros, ojos, cabello, piel, ropa, uñas, materiales y escenario. Los detalles deben seguir "
                "siendo definidos al ampliar la imagen; evita desenfoque, suavizado excesivo, pixelación, artefactos "
                "de compresión, sobreenfoque artificial y aspecto CGI."
                + frame_modifier + background_traits_instruction
            )
            phases=[]
            for phase_index,group in enumerate(phase_groups,1):
                phase_folder=package/f"parte_{phase_index:02d}"
                phase_folder.mkdir(parents=True,exist_ok=True)
                mapping=[]
                phase_files=[]
                for filename,path,label,note in group:
                    image=self._load_reference(path)
                    image.save(phase_folder/filename,format="WEBP",lossless=True,method=6)
                    mapping.append((filename,label,note))
                    phase_files.append(filename)
                if phase_index==1:
                    intro=("PARTE 1 — COMPOSICIÓN INICIAL. La IMAGEN 1 (fondo_escena.webp) es la única fotografía BASE "
                           "del escenario. Compón en ella las personas y componentes indicados por las referencias "
                           "adjuntas. Aplica las modificaciones del fondo que indique el usuario, pero conserva todo "
                           "lo que no haya pedido cambiar. Establece el encuadre, el escenario y la composición inicial. "
                           "Respeta con precisión la distribución del lienzo.")
                    image_map=["IMAGEN 1 = fondo_escena.webp — FONDO / AMBIENTACIÓN. Esta es la fotografía BASE del escenario."]
                else:
                    intro=("PARTE DE CONTINUACIÓN — UTILIZA COMO IMAGEN 1 Y ÚNICA BASE la última imagen generada "
                           "en la parte anterior de esta misma conversación. No vuelvas a adjuntar ni a utilizar "
                           "fondo_escena.webp como base. No regeneres, sustituyas, reconstruyas ni reinterpretes el "
                           "escenario. Conserva intactos el fondo, sus modificaciones, encuadre, perspectiva, "
                           "arquitectura, objetos y detalles. Añade únicamente las personas y componentes de las "
                           "referencias nuevas adjuntas, preservando todos los aciertos anteriores.")
                    image_map=["IMAGEN 1 = resultado completo generado en la parte anterior. Es la BASE obligatoria y no debe sustituirse."]
                image_map.extend(
                    f"IMAGEN {i + 2} = {name} — {label}."
                    + (f" INSTRUCCIÓN ESPECÍFICA: {note}" if note else "")
                    for i,(name,label,note) in enumerate(mapping)
                )
                reference_list="\n".join(image_map)
                trait_names={
                    "makeup":"maquillaje y tratamientos cosméticos faciales",
                    "clothing":"ropa completa, parte superior e inferior",
                    "footwear":"calzado",
                    "nails":"uñas de ambas manos y ambos pies",
                    "accessories":"accesorios personales y tatuajes: joyas, pendientes, collares, pulseras, relojes, anillos, piercings, gafas, bolsos, cadenas y otros complementos personales"
                }
                active_people=[]
                individual_memory=[]
                for person_index,person in enumerate(self.people,1):
                    if not (person.get("identity") or person.get("identity_alt")): continue
                    has_identity=bool(person.get("identity") or person.get("identity_alt"))
                    traits=person.get("traits",_default_person_traits())
                    supplied=[trait_names[key] for key,_label in PERSON_TRAIT_LABELS if has_identity and traits.get(key,True)]
                    preserved=[trait_names[key] for key,_label in PERSON_TRAIT_LABELS if (not has_identity) or not traits.get(key,True)]
                    active_people.append(person_index)
                    if has_identity:
                        individual_memory.append(
                            f"PERSONA NUEVA {person_index} — FIGURA ORIGINAL {person_index}: "
                            f"la persona nueva aporta: {', '.join(supplied) if supplied else 'ninguno de los cinco rasgos configurables'}. "
                            f"Debes memorizar de la figura original y conservar: {', '.join(preserved) if preserved else 'ninguno de los cinco rasgos configurables'}. "
                            "Esta decisión solo corresponde a esta persona y no se comparte con las demás."
                        )
                    else:
                        individual_memory.append(
                            f"PERSONA {person_index} — SIN FOTO DE IDENTIDAD: solo hay referencias de pose u otras referencias disponibles. "
                            "No inventes ni deduzcas una identidad, rostro, piel, cabello ni rasgos personales a partir de la foto de POSE. "
                            "Conserva la apariencia original de la figura correspondiente y no atribuyas rasgos a una foto de identidad inexistente. "
                            "La foto de POSE solo determina la postura y las extremidades."
                        )
                individual_memory_text="\n".join(individual_memory) if individual_memory else "No hay personas nuevas seleccionadas."
                role_rules=(
                    "\n\nIDENTIDAD INDIVIDUAL: cada fotografía de IDENTIDAD determina exclusivamente quién es esa persona. "
                    "Conserva su rostro, rasgos faciales, piel, gafas y características reconocibles. Correspondencia fija: "
                    "PERSONA 1 usa persona_1_identidad; PERSONA 2 usa persona_2_identidad; PERSONA 3 usa persona_3_identidad; "
                    "PERSONA 4 usa persona_4_identidad y persona_4_foto_alternativa. Las dos fotografías de cada persona son referencias complementarias de la misma identidad. Procura que entre ambas se aprecie la mayor parte posible del cuerpo, mostrando zonas y perspectivas complementarias; utiliza ambas para reconstruir anatomía, proporciones y apariencia sin inventar detalles que no estén respaldados por las referencias. Nunca mezcles rasgos entre personas. Si no existe ninguna foto de identidad, conserva la apariencia original.\n\n"
                    "PROCEDENCIA INDIVIDUAL DE LOS CUATRO RASGOS: cada casilla visible pertenece exclusivamente a la persona de su ficha y solo aparece cuando existe foto de IDENTIDAD. Si no hay foto de IDENTIDAD, no hay rasgos nuevos que aportar y debes conservar los rasgos originales. Casilla marcada = ese rasgo lo aporta la persona nueva y NO debes "
                    "memorizarlo ni copiarlo de la figura original. Casilla desmarcada = analiza y memoriza ese rasgo de la figura "
                    "original correspondiente para conservarlo en la sustitución. Aplica la decisión de cada ficha por separado.\n"
                    + individual_memory_text
                    + "\n\nCABELLO Y PEINADO: cuando exista foto de IDENTIDAD, esa es la única referencia válida para determinar el cabello nuevo. Si no existe, conserva el cabello de la figura original. No transfieras cabello ni accesorios capilares entre personas.\n\n"
                    "UBICACIÓN, POSTURA Y EXTREMIDADES: la figura original determina la ubicación, escala, orientación espacial, postura, acción y espacio ocupado. No existe una referencia independiente de pose: conserva la postura y acción originales. Utiliza las dos fotografías de identidad de forma complementaria para reconstruir fielmente la anatomía y las proporciones de la persona nueva, sin desplazarla de su ubicación.\n\n"
                    "MAQUILLAJE, CALZADO, UÑAS Y ACCESORIOS: si no existe foto de IDENTIDAD para una persona, conserva sus rasgos originales y no inventes aportaciones nuevas. Cuando exista foto de IDENTIDAD, obedece las casillas visibles de esa persona. Si una casilla está marcada, reproduce "
                    "el rasgo visible en SU fotografía de IDENTIDAD y no lo copies de la figura original ni de otra persona. Si está "
                    "desmarcada, reproduce el rasgo memorizado de SU figura original. ROPA incluye parte superior e inferior, capas, "
                    "corte, longitud, ajuste, colores, tejidos, estampados, costuras y cierres. CALZADO incluye zapatos, botas, "
                    "zapatillas y sandalias. UÑAS incluye ambas manos y ambos pies, respetando longitud, forma, diseño y acabado. "
                    "ACCESORIOS incluye joyas y complementos personales: pendientes, collares, pulseras, relojes, anillos, piercings, tatuajes, gafas, bolsos, cadenas y otros accesorios. "
                    "MAQUILLAJE incluye cosméticos, pintura facial, cremas, mascarillas, geles, lociones y tratamientos visibles. "
                    "Cada accesorio y tatuaje debe permanecer asociado exclusivamente a la persona a la que pertenece: no los transfieras, mezcles, dupliques ni intercambies entre personas. " 
                    "Si un detalle no se distingue con claridad, no lo inventes.\n\n"
                    "INTEGRACIÓN FÍSICA: mantén apoyos y contactos naturales: manos sobre superficies, pies en suelo o reposapiés, "
                    "espalda contra respaldos y peso distribuido de forma creíble. Evita atravesar muebles u objetos; respeta oclusiones, "
                    "perspectiva, escala, iluminación y sombras de contacto. Ajusta solo lo imprescindible.\n\n"
                    "FIDELIDAD A LA ACCIÓN: identifica qué objeto o herramienta utiliza cada persona, para qué sirve y con qué persona, "
                    "objeto o zona del cuerpo interactúa. Mantén su orientación, punto de contacto y relación funcional. No cambies "
                    "el propósito de la acción ni transfieras objetos entre personas.\n\n"
                    "EDICIÓN INCREMENTAL: si se trabaja sobre una imagen anterior, conserva intactos todos los elementos correctos "
                    "y aplica solo los cambios solicitados. No rehagas innecesariamente la composición ni reviertas correcciones.\n\n"
                    "Cada persona y cada componente son independientes. Nunca mezcles identidades, rasgos ni referencias."
                    "\n\nREALISMO BIOLÓGICO GENERAL Y PERMANENTE: aplica a cada persona visible, incluso cuando solo aparezca una, todas las reglas anatómicas, cutáneas y fotográficas detalladas en el Texto 1 adjunto. No depende de casillas, recuadros, espejos ni funciones especiales. Revisa individualmente piel, articulaciones, pliegues de flexión y tensión de extensión, manos, dedos, uñas, pies, músculos, equilibrio, cuello, hombros, rostro, ojos, orejas, labios, cabello, contacto entre piel y ropa, iluminación, asimetrías e integración fotográfica. Cada detalle debe responder a la anatomía, postura, referencias, resolución e iluminación reales; no añadas imperfecciones decorativas ni inventes rasgos ocultos. En la comprobación final, examina cada zona corporal visible por separado, corrige solo defectos confirmados y conserva los aciertos."
                )
                hand_foot_zone_lines=[
                    f"- MANO/PIE {index}: X {zone['x']*100:.2f}–{(zone['x']+zone['w'])*100:.2f}%; "
                    f"Y {zone['y']*100:.2f}–{(zone['y']+zone['h'])*100:.2f}% de la fotografía BASE."
                    for index,zone in enumerate(self.hand_foot_zones,1)
                ]
                interaction_zone_lines=[
                    f"- INTERACCIÓN {index}: X {zone['x']*100:.2f}–{(zone['x']+zone['w'])*100:.2f}%; "
                    f"Y {zone['y']*100:.2f}–{(zone['y']+zone['h'])*100:.2f}% de la fotografía BASE."
                    for index,zone in enumerate(self.interaction_zones,1)
                ]
                zone_protocol_rules=""
                if self.hand_foot_zones or self.interactions_enabled:
                    zone_protocol_rules="\n\nPROTOCOLO ESPECIAL DE ZONAS ANATÓMICAS E INTERACCIONES — PRIORIDAD Y ALCANCE:\n"
                    if self.hand_foot_zones:
                        zone_protocol_rules += (
                            "ZONAS DE MANOS Y PIES DESCALZOS MARCADAS POR EL USUARIO:\n"
                            + "\n".join(hand_foot_zone_lines) + "\n"
                            + "Cada recuadro delimita una zona de atención que contiene una mano o un pie descalzo; no es una máscara de edición ni una instrucción para modificar todo su interior. Analiza la extremidad completa visible dentro de cada recuadro y relaciónala con la persona correcta usando la fotografía base, la identidad y las referencias individuales. Revisa dedos visibles, pulgar, articulaciones, nudillos, orientación, perspectiva, proporciones y continuidad con muñeca o tobillo y resto del cuerpo. En cada dedo visible, comprueba que la uña correspondiente está unida a ese dedo y que cutícula, lámina ungueal, borde libre y piel forman una transición natural. Conserva el color, diseño, forma, longitud y acabado de uñas según las casillas y referencias de esa persona; nunca intercambies uñas o colores entre personas, dedos, manos o pies. No inventes dedos ni uñas ocultos; respeta guantes, calzado, oclusiones y límites del encuadre.\n"
                        )
                    if self.interactions_enabled:
                        zone_protocol_rules += (
                            "ZONAS DE INTERACCIÓN FÍSICA MARCADAS POR EL USUARIO:\n"
                            + "\n".join(interaction_zone_lines) + "\n"
                            + "La casilla está activada. Cada recuadro señala una interacción completa entre personas, no una extremidad aislada. Identifica todas las personas implicadas y asigna cada brazo, mano, pierna, pie y dedo a su propietario anatómico. Analiza abrazos, manos que se sujetan o apoyan, brazos entrelazados, piernas cruzadas, contactos y superposiciones; determina qué parte pasa delante y cuál detrás, los puntos de contacto, la continuidad desde el hombro o la cadera y las oclusiones. Mantén la pose y la acción previstas; no intercambies, dupliques, fusiones ni desconectes extremidades. No cambies elementos fuera de los recuadros salvo los ajustes mínimos imprescindibles para mantener continuidad anatómica.\n"
                        )
                    zone_protocol_rules += (
                        "ORDEN DE TRABAJO: primero analiza las zonas anatómicas de manos y pies marcadas y establece la correspondencia de dedos y uñas; después analiza las interacciones marcadas y resuelve la propiedad de cada extremidad, los contactos y las relaciones delante/detrás. Solo después ejecuta el procedimiento de espejos, si está activado. Si hay espejos marcados, conserva íntegra la secuencia especializada ya establecida: memoriza y coteja los reflejos originales, actualiza después los reflejos de las personas nuevas dentro de los espejos señalados y, a continuación, incorpora las personas reales; vuelve a cotejarlo todo al final. Si no hay espejos marcados, no inventes ni actualices reflejos. En continuaciones, aplica estas mismas reglas sobre la imagen acumulada, conservando los aciertos anteriores y sin rehacer zonas correctas."
                    )
                global_sequence_rules=(
                    "\\n\\nPROTOCOLO GLOBAL UNIFICADO OBLIGATORIO DE 11 PASOS — RESPETA ESTE ORDEN EN TODAS LAS GENERACIONES Y CONTINUACIONES:\\n"
                    "1. ANALIZAR LOS ESPEJOS MARCADOS: localiza únicamente los espejos seleccionados, examina sus superficies y memoriza sus reflejos originales y la correspondencia con las personas reales. Si no hay espejos marcados, omite la tarea de modificación de espejos.\\n"
                    "2. ANALIZAR LAS INTERACCIONES MARCADAS: examina cada zona seleccionada donde se juntan, sujetan o cruzan extremidades humanas. Identifica personas implicadas, propietario de cada extremidad, puntos de contacto, continuidad anatómica y qué elemento queda delante o detrás. Si no hay zonas marcadas, omite esta tarea.\\n"
                    "3. ANALIZAR LA FOTOGRAFÍA COMPLETA: estudia escenario, personas, objetos, distribución, perspectiva, iluminación, sombras, apoyos y oclusiones. De cada persona original registra ubicación, escala, orientación, postura, acción y espacio ocupado, sin transferir su identidad ni apariencia personal a la sustituta.\\n"
                    "4. COMPROBAR LOS REFLEJOS ORIGINALES: coteja cada reflejo de los espejos marcados con la persona real, su postura, lateralidad, accesorios y relación espacial. No modifiques superficies no seleccionadas.\\n"
                    "5. COMPROBAR LAS INTERACCIONES ORIGINALES: sigue cada extremidad desde su hombro o cadera hasta la mano o el pie; confirma propiedad, articulaciones, agarres, apoyos, contactos, oclusiones y orden delante/detrás. No confundas ni intercambies extremidades entre personas.\\n"
                    "6. PREPARAR LAS SUSTITUCIONES: combina las dos fotografías de identidad de cada persona como referencias complementarias. Procura reconstruir la mayor parte posible del cuerpo con la información visible entre ambas, respetando anatomía y proporciones y sin inventar detalles ausentes. Si no hay identidad, conserva la apariencia original. Determina también de dónde procede la ropa según la casilla individual: foto seleccionada o figura original.\\n"
                    "7. ANALIZAR TODAS LAS REFERENCIAS Y DECISIONES: estudia por separado cada foto de identidad, los rasgos marcados, las instrucciones individuales, los componentes y las zonas señaladas. Mantén la postura y la acción de la figura original; no existe una foto de pose independiente.\\n"
                    "8. ACTUALIZAR LOS REFLEJOS: reconstruye primero las personas nuevas dentro de los espejos marcados, respetando identidad, postura, lateralidad, ropa, perspectiva, oclusiones y correspondencia con la escena real. No alteres reflejos fuera de las zonas autorizadas.\\n"
                    "9. RECONSTRUIR LAS INTERACCIONES: adapta los contactos y cruces de extremidades a las nuevas identidades, manteniendo los mismos puntos de contacto, propietarios anatómicos, agarres, apoyos y orden delante/detrás.\\n"
                    "10. INCORPORAR E INTEGRAR LAS PERSONAS: sustituye las figuras originales en sus ubicaciones, escalas y orientaciones, integrando anatomía, ropa, perspectiva, iluminación, sombras, apoyos, contactos y oclusiones.\\n"
                    "11. COMPROBACIÓN FINAL CONJUNTA: revisa minuciosamente identidades, cuerpo, piel, postura, ropa, accesorios, objetos, espejos, reflejos e interacciones. Sigue visualmente cada extremidad y cada reflejo hasta confirmar que todo encaja. Corrige solo defectos reales y conserva los aciertos.\\n"
                    "En continuaciones, aplica el mismo protocolo a la imagen acumulada y a las nuevas referencias; conserva todos los elementos correctos y las instrucciones previas vigentes.\\n"
                )
                if phase_index==1:
                    sequence_rules=(
                        "\n\nSECUENCIA OBLIGATORIA — UNA ÚNICA COMPOSICIÓN FINAL, NO UN COLLAGE.\n"
                        PASO 1 — REVISAR CASILLAS ANTES DEL FONDO: revisa por separado solo las casillas visibles de cada persona que tenga foto de IDENTIDAD. Si no hay foto de identidad, no supongas casillas ni rasgos nuevos. 
                        "Determina primero, para cada persona activa, qué aporta su propia fotografía de IDENTIDAD y qué rasgos deben conservarse de su figura original. No compartas decisiones ni elementos entre fichas.\n"
                        "PASO 2 — ANALIZAR Y MEMORIZAR EL FONDO COMPLETO: identifica las figuras originales y establece la "
                        "correspondencia Persona 1 → original 1, Persona 2 → original 2, Persona 3 → original 3 y Persona 4 → original 4, "
                        "sin intercambiar personas. Para CADA figura memoriza siempre ubicación exacta, escala, orientación espacial y espacio ocupado, además de acciones, apoyos y relación con muebles, objetos, herramientas y otras personas. Registra la postura original únicamente como alternativa cuando no exista una fotografía de POSE; si existe, la fotografía de POSE determina la postura y las extremidades. Memoriza además ÚNICAMENTE las categorías desmarcadas de "
                        "la ficha de la persona que la sustituirá. No memorices las categorías marcadas: las aporta la persona nueva. "
                        "Mantén cada análisis separado, sin transferir rasgos entre figuras.\n"
                        "DECISIONES INDIVIDUALES:\n"+individual_memory_text+"\n"
                        "No continúes hasta terminar el análisis y la memorización de todas las personas activas.\n"
                        "PASO 3 — LIMPIAR EL ESCENARIO: elimina únicamente las figuras que van a sustituirse. Reconstruye lo que "
                        "quedaba oculto sin borrar, mover ni alterar mobiliario, herramientas, objetos, decoración, arquitectura, "
                        "iluminación, sombras, distribución, perspectiva o encuadre.\n"
                        "PASO 4 — INSERTAR LAS PERSONAS NUEVAS: solo después de completar toda la memorización, incorpora cada "
                        "persona usando su fotografía de IDENTIDAD cuando exista; si no existe, conserva la apariencia original y no inventes una identidad nueva. Mantén la misma ubicación, escala y orientación espacial de su figura original. Si existe foto de POSE, utiliza esa referencia para determinar postura, gestos y colocación de extremidades; si no existe, utiliza la postura original. Aplica cada rasgo "
                        "según su casilla: marcada = identidad nueva; desmarcada = rasgo memorizado de la figura original. Mantén joyas, complementos y tatuajes vinculados a su persona correspondiente, sin transferencias entre figuras. No desplaces a la persona ni mezcles identidades o rasgos.\n"
                        "PASO 5 — REVISAR LA COMPOSICIÓN: comprueba que las personas editadas encajan con el Fondo original, "
                        "respetando la distribución de personas, mobiliario, objetos, apoyos, sombras, iluminación y oclusiones. "
                        "No reinventes la escena ni cambies poses o ubicaciones.\n"
                        "Aplica el estilo elegido a toda la imagen sin alterar identidades, decisiones individuales, ubicación, pose, "
                        "acciones ni distribución. Devuelve únicamente la composición final."
                    )
                    if self.contains_mirrors:
                        zone_lines=[
                            f"- ESPEJO {index}: X {zone['x']*100:.2f}–{(zone['x']+zone['w'])*100:.2f}% del ancho; "
                            f"Y {zone['y']*100:.2f}–{(zone['y']+zone['h'])*100:.2f}% del alto de la fotografía BASE."
                            for index,zone in enumerate(self.mirror_zones,1)
                        ]
                        sequence_rules=(
                            "\n\nSECUENCIA OBLIGATORIA PARA LOS ESPEJOS — RESPETA ESTRICTAMENTE ESTE ORDEN:\n"
                            "PASO 1 — MEMORIZAR LOS REFLEJOS ORIGINALES: examina únicamente las zonas de espejo marcadas manualmente. "
                            "Memoriza qué personas y partes de sus cuerpos aparecen reflejadas en cada espejo, así como su ubicación "
                            "dentro del espejo, orientación, postura, lateralidad, perspectiva y partes visibles. No generes ni modifiques "
                            "todavía ningún reflejo ni ninguna persona.\n"
                            "PASO 2 — MEMORIZAR EL RESTO DE LA FOTOGRAFÍA COMPLETA: una vez memorizados los reflejos, analiza y memoriza "
                            "toda la fotografía original y todos sus elementos, incluidas las personas reales que corresponden a esos "
                            "reflejos, su identidad, ubicación, escala, orientación, pose, anatomía, ropa, accesorios, acciones y relación "
                            "con el entorno. Registra la postura original solo como alternativa cuando no exista foto de POSE; si existe, la foto de POSE determina la postura y las extremidades. Memoriza también el resto del escenario, mobiliario, objetos, arquitectura, encuadre, cámara, "
                            "perspectiva, iluminación, sombras y oclusiones. Revisa las casillas individuales de cada persona y determina "
                            "qué rasgos aporta su fotografía de identidad y cuáles deben conservarse de la figura original. "
                            + individual_memory_text + "\n"
                            + "PASO 3 — COMPROBAR LOS REFLEJOS ORIGINALES: con la fotografía completa ya memorizada, coteja cada reflejo "
                            "con la persona real correspondiente. Comprueba que el reflejo está situado en la zona correcta del espejo "
                            "y que su anatomía, orientación, lateralidad, postura, proporciones y partes visibles corresponden con la "
                            "persona real y con la perspectiva del espejo. Resuelve mentalmente cualquier discrepancia antes de editar.\n"
                            "PASO 4 — PREPARAR LA SUSTITUCIÓN: elimina únicamente las figuras originales que van a sustituirse y sus "
                            "reflejos antiguos DENTRO DE LOS ESPEJOS MARCADOS. No elimines ni reconstruyas reflejos situados fuera "
                            "de esas zonas. Conserva intactos el resto de la fotografía, los espejos, sus límites y marcos, el escenario "
                            "y todos los elementos que no se hayan pedido cambiar.\n"
                            "PASO 5 — INSERTAR PRIMERO LAS PERSONAS REFLEJADAS: antes de insertar a las personas reales, crea en cada "
                            "espejo marcado los reflejos correspondientes a las nuevas personas que van a incorporarse. Adapta cada reflejo "
                            "a la nueva escena y a la geometría, perspectiva, orientación y punto de vista de su espejo. Utiliza la identidad "
                            "y los rasgos de la persona nueva que corresponda; no conserves siluetas, rostros ni partes de los reflejos "
                            "originales.\n"
                            "PASO 6 — INSERTAR DESPUÉS LAS PERSONAS REALES: una vez colocados los nuevos reflejos, incorpora las personas "
                            "reales en la escena, respetando la ubicación, escala y orientación espacial de sus figuras originales. Cuando exista foto de POSE, utiliza esa referencia para la postura y las extremidades; sin ella, utiliza la postura original. Aplica las casillas únicamente a las personas con foto de IDENTIDAD; si no hay identidad, conserva la apariencia original. Usa las referencias de pose disponibles y no desplaces a las personas de su ubicación correspondiente.\n"
                            "PASO 7 — COMPROBAR DE NUEVO LOS REFLEJOS: coteja cada reflejo nuevo con la persona real recién insertada. "
                            "Comprueba que ambos corresponden en identidad, anatomía, postura, orientación, lateralidad, ropa, accesorios, "
                            "partes visibles y ubicación; verifica además que el reflejo encaja dentro de su espejo y respeta su perspectiva, "
                            "iluminación y oclusiones en la nueva escena. Corrige cualquier discordancia sin alterar los elementos que ya "
                            "estén bien.\n"
                            "PASO 8 — CONTINUAR CON LA GENERACIÓN HABITUAL DE COMPOSITOR: después de completar y verificar los reflejos "
                            "y las personas reales, continúa con el resto de las instrucciones habituales: distribución de la cuadrícula, "
                            "estilo elegido, integración física y fotográfica, conservación del fondo y comprobaciones finales."
                        )
                    if zone_protocol_rules:
                        sequence_rules=zone_protocol_rules+"\n\n"+sequence_rules
                    role_rules=global_sequence_rules+sequence_rules+role_rules
                else:
                    role_rules=(
                        "\n\nCONTINUACIÓN: utiliza la última imagen generada como base acumulada. No repitas la limpieza ni elimines "
                        "personas o elementos ya incorporados. Conserva el Fondo y todos los aciertos anteriores. Incorpora únicamente "
                        "las referencias nuevas, aplicando las mismas decisiones individuales y correspondencias."
                    )+global_sequence_rules+zone_protocol_rules+role_rules
                grid_rules=("\n\n"+grid_text+"\nEl origen de coordenadas está en la esquina superior izquierda. "
                    "Respeta exactamente el rectángulo de celdas, centro, anchura, altura, giro y posición indicados "
                    "para cada pieza. No desplaces las piezas para hacerlas caber: pueden sobresalir del lienzo y el "
                    "recorte final lo determina el borde de la imagen. La cuadrícula es una guía y no debe aparecer.")
                action_line=("ACCIÓN: genera o edita directamente la imagen solicitada. En la parte 1, la IMAGEN 1 "
                    "es fondo_escena.webp y constituye la base. En cada parte posterior, la IMAGEN 1 es exclusivamente "
                    "el resultado generado en la parte inmediatamente anterior; las imágenes adjuntas numeradas desde "
                    "la IMAGEN 2 son solo referencias nuevas. Respeta estrictamente esta numeración y no intercambies "
                    "archivos. No respondas con una descripción ni con otro prompt: devuelve la imagen. Mantén el "
                    "encuadre y las proporciones del lienzo.")
                if self.contains_mirrors:
                    zone_lines=[
                        f"- ESPEJO {index}: X {zone['x']*100:.2f}–{(zone['x']+zone['w'])*100:.2f}% del ancho; "
                        f"Y {zone['y']*100:.2f}–{(zone['y']+zone['h'])*100:.2f}% del alto de la fotografía BASE."
                        for index,zone in enumerate(self.mirror_zones,1)
                    ]
                    reflection_rules=(
                        "\n\nZONAS DE ESPEJO MARCADAS MANUALMENTE:\n"+ "\n".join(zone_lines)+
                        "\nEstas coordenadas señalan las únicas zonas que deben tratarse como espejos en este procedimiento. "
                        "No extiendas esta tarea a ventanas, cristales, metal, agua ni a otras superficies. El Texto 1 sigue obligando "
                        "a inspeccionar humanamente los reflejos y su coherencia en cada comprobación pertinente, pero esa inspección "
                        "NO autoriza a modificarlos. Solo puedes crear, eliminar, reconstruir o actualizar reflejos dentro de los "
                        "espejos marcados. En cualquier otra superficie reflectante, conserva exactamente el contenido de la "
                        "fotografía original, aunque incluya reflejos de figuras que se sustituyan; no los edites ni los reconstruyas. "
                        "En las partes de continuación, si se incorporan personas nuevas, actualiza primero sus reflejos en "
                        "los espejos marcados y después incorpora las personas reales; vuelve a cotejarlos al terminar. "
                        "Conserva los espejos, marcos y el resto de la fotografía."
                    )
                else:
                    reflection_rules=(
                        "\n\nSIN ESPEJOS MARCADOS: no actives el procedimiento especial de reconstrucción de reflejos. "
                        "No modifiques, elimines, sustituyas ni reconstruyas reflejos en ventanas, cristales, metal, agua "
                        "ni ninguna otra superficie. Conserva exactamente los reflejos y el contenido de todas las "
                        "superficies reflectantes de la fotografía base. La inspección visual no concede permiso para editarlas."
                    )
                phase_review_rules=(
                    "\n\nREVISIÓN FINAL OBLIGATORIA ANTES DE PRESENTAR LA IMAGEN: al terminar la generación, "
                    "comprueba el resultado completo frente a TODOS los criterios del Texto 1 adjunto. "
                    "Conserva todo lo correcto y coherente. Corrige únicamente defectos o incumplimientos reales, "
                    "sin estropear los aciertos, alterar las instrucciones específicas ni inventar detalles. "
                    "Corrige sobre esta misma imagen y solo después presenta el resultado de esta parte."
                )
                previous_image_review=(
                    "\n\nREVISIÓN INICIAL OBLIGATORIA DE LA IMAGEN ANTERIOR: antes de aplicar las nuevas instrucciones, "
                    "examina la imagen generada en la parte inmediatamente anterior y compárala con todos los criterios "
                    "del Texto 1 adjunto. Conserva todo lo correcto y coherente; corrige únicamente defectos reales, "
                    "sin estropear los aciertos ni rehacer innecesariamente la composición. Esta imagen revisada sigue "
                    "siendo la base para los cambios de esta parte. Después aplica las nuevas instrucciones."
                    if phase_index>1 else ""
                )
                user_instruction_rules=(
                    "\n\nINTERPRETACIÓN OBLIGATORIA DE LAS INSTRUCCIONES ADICIONALES: lee íntegramente el texto del usuario antes de generar. Desglosa cada frase en órdenes concretas y comprueba una por una su objetivo: persona, componente, prenda, accesorio, parte del cuerpo, zona, acción o imagen de referencia a la que se refiere. Asocia cada orden con la referencia correcta y con la persona o elemento exacto. Ejecuta todas las órdenes compatibles, sin omitirlas, reducirlas a una interpretación genérica ni extenderlas a otras personas o elementos. Las instrucciones explícitas y específicas del usuario prevalecen sobre reglas genéricas, valores predeterminados y deducciones de la IA. No inventes detalles cuando falte información; conserva sin cambios lo que no esté claramente indicado. Antes de entregar, verifica cada orden por separado y confirma que se aplicó al objetivo correcto. En continuaciones, conserva las instrucciones previas que sigan vigentes y aplica las nuevas sin revertir correcciones anteriores.\n"
                    if instructions else ""
                )
                prompt=(action_line+"\n\n"+previous_image_review+intro+"\n\nREFERENCIAS DE ESTA PARTE:\n"+reference_list+role_rules+grid_rules+reflection_rules+
                        "\n\nESTILO VISUAL: "+("FOTOREALISTA: conserva apariencia fotográfica natural y realista, con materiales, piel, cabello, ropa e iluminación físicamente creíbles. Evita cualquier acabado de ilustración, animación, videojuego o plástico." if style=="Fotorealista" else style_instruction)+" "+
                        ("\nINSTRUCCIONES ADICIONALES DEL USUARIO:\n"+instructions+user_instruction_rules if instructions else "")+
                        "\n\nINTEGRACIÓN FOTOGRÁFICA: adapta escala aparente, perspectiva, dirección y temperatura "
                        "de luz, exposición, contraste, sombras de contacto y sombras proyectadas. Ajusta bordes y oclusiones "
                        "para evitar el aspecto de recorte pegado. No modifiques el fondo para facilitar la integración. "
                        "No inventes personas ni componentes no solicitados."+quality_rules+phase_review_rules)
                header_name="00_INSTRUCCIONES_GENERALES.txt"
                text1_name="01_TEXTO_1_INTEGRIDAD_VISUAL.txt"
                message_name=("02_INSTRUCCIONES_PRINCIPALES_PARTE_01.txt" if phase_index==1 else f"{phase_index+1:02d}_INSTRUCCIONES_COMPLEMENTARIAS_PARTE_{phase_index:02d}.txt")
                (phase_folder/header_name).write_text(GENERAL_IMAGE_INSTRUCTIONS,encoding="utf-8")
                (phase_folder/text1_name).write_text(TEXT1_VISUAL_INTEGRITY,encoding="utf-8")
                (phase_folder/message_name).write_text(prompt,encoding="utf-8")
                phase_files.extend([header_name,text1_name,message_name])
                if len(phase_files)>10:
                    raise RuntimeError(f"La parte {phase_index} supera el límite de 10 archivos ({len(phase_files)}).")
                phases.append((phase_folder,prompt,phase_files))
            self.status.configure(text=f"{len(phases)} partes preparadas en: {package}")
            self._last_generation_package=str(package)
            self._last_generation_phases=[(str(folder),prompt,list(files)) for folder,prompt,files in phases]
            self._generation_phase_count=len(phases)
            self._final_photo_wait_active=False
            self._show_generation_window(package,phases)
        except Exception as exc:
            messagebox.showerror("No se pudo preparar la composición",str(exc),parent=self)

    @staticmethod
    def _load_reference(path):
        image=Image.open(path)
        image=ImageOps.exif_transpose(image)
        if getattr(image,"is_animated",False):
            try: image.seek(0)
            except Exception: pass
        image.load()
        return image.convert("RGBA")

    def _show_generation_window(self,package,phases):
        """Interfaz de copia por partes adaptada de Cambiador."""
        win=tk.Toplevel(self)
        self._generation_window=win
        height=min(680,230+len(phases)*42)
        win.title("Copiar generación — Compositor")
        win.geometry(f"500x{height}"); win.minsize(440,min(320,height))
        win.resizable(True,True); win.transient(self)
        ttk.Label(win,text=f"Generación preparada en {len(phases)} parte(s)",
                  font=("Segoe UI",13,"bold")).pack(padx=18,pady=(16,5))
        ttk.Label(win,text="Cada parte incluye la cabecera general, Texto 1 completo, instrucciones específicas y hasta 7 imágenes (máximo 10 archivos). Pulsa las partes en orden y continúa siempre en la misma conversación. Desde la parte 2, la IA debe revisar el resultado anterior y trabajar sobre él.",
            wraplength=455,justify="center").pack(padx=18,pady=(0,12))
        list_frame=ttk.Frame(win); list_frame.pack(fill="both",expand=True,padx=24,pady=4)
        list_frame.rowconfigure(0,weight=1); list_frame.columnconfigure(0,weight=1)
        list_canvas=tk.Canvas(list_frame,highlightthickness=0,height=min(360,len(phases)*38))
        list_scroll=ttk.Scrollbar(list_frame,orient="vertical",command=list_canvas.yview)
        list_canvas.configure(yscrollcommand=list_scroll.set)
        list_canvas.grid(row=0,column=0,sticky="nsew"); list_scroll.grid(row=0,column=1,sticky="ns")
        buttons_frame=ttk.Frame(list_canvas)
        buttons_window=list_canvas.create_window((0,0),window=buttons_frame,anchor="nw")
        def update_region(_event=None): list_canvas.configure(scrollregion=list_canvas.bbox("all"))
        def fit_width(event): list_canvas.itemconfigure(buttons_window,width=event.width)
        buttons_frame.bind("<Configure>",update_region); list_canvas.bind("<Configure>",fit_width)
        list_canvas.bind("<MouseWheel>",lambda event:list_canvas.yview_scroll(int(-event.delta/120),"units"))
        for index,(folder,prompt,files) in enumerate(phases):
            ttk.Button(buttons_frame,text=f"Copiar parte {index+1}",
                command=lambda i=index:self._copy_phase_to_clipboard(phases[i][0],phases[i][1],i+1,phases[i][2])
            ).pack(fill="x",pady=3)
        ttk.Button(win,text="Abrir carpeta",command=lambda:os.startfile(package)).pack(padx=24,pady=(8,2))
        ttk.Button(win,text="Cerrar",command=win.destroy).pack(padx=24,pady=(6,14))
        win.bind("<Escape>",lambda _event:win.destroy())
        self._center_window(win,self)
        win.grab_set(); win.focus_set()

    @staticmethod
    def _center_window(win,parent):
        win.update_idletasks(); parent.update_idletasks()
        x=parent.winfo_rootx()+(parent.winfo_width()-win.winfo_width())//2
        y=parent.winfo_rooty()+(parent.winfo_height()-win.winfo_height())//2
        win.geometry(f"+{max(0,x)}+{max(0,y)}")

    def _copy_phase_to_clipboard(self,folder,prompt,step_number=1,filenames=None):
        """Copia fotografías y mensaje.txt como un único portapapeles, igual que Cambiador."""
        try:
            self.clipboard_clear(); self.clipboard_append(prompt); self.update()
            if os.name=="nt":
                import ctypes
                from ctypes import wintypes
                def attachment_order(path):
                    name=path.name.lower()
                    if name.startswith("fondo_"): return (0,0,0)
                    if name.startswith("persona_"):
                        parts=name.split("_")
                        try: person_number=int(parts[1])
                        except (ValueError,IndexError): person_number=999
                        return (1,person_number,0 if "identidad" in name else 1)
                    if name.startswith("componente_"):
                        try: number=int(name.split("_")[1].split(".")[0])
                        except (ValueError,IndexError): number=999
                        return (2,number,0)
                    return (3,name,0)
                selected_names=list(filenames or [])
                # Adjuntar todos los archivos de la parte, incluidos los tres documentos de texto.
                files=[str(folder/name) for name in selected_names if (folder/name).is_file() and ((folder/name).suffix.lower() in (".webp",".png") or (folder/name).suffix.lower()==".txt")]
                if not files: raise OSError("No se encontraron archivos para copiar en esta parte.")
                file_data=("\0".join(files)+"\0\0").encode("utf-16le")
                class DROPFILES(ctypes.Structure):
                    _fields_=[("pFiles",wintypes.DWORD),("pt_x",wintypes.LONG),("pt_y",wintypes.LONG),
                              ("fNC",wintypes.BOOL),("fWide",wintypes.BOOL)]
                drop=DROPFILES(ctypes.sizeof(DROPFILES),0,0,False,True)
                user32,kernel32=ctypes.windll.user32,ctypes.windll.kernel32
                kernel32.GlobalAlloc.restype=wintypes.HGLOBAL
                kernel32.GlobalAlloc.argtypes=[wintypes.UINT,ctypes.c_size_t]
                kernel32.GlobalLock.restype=ctypes.c_void_p
                kernel32.GlobalLock.argtypes=[wintypes.HGLOBAL]
                kernel32.GlobalUnlock.argtypes=[wintypes.HGLOBAL]
                kernel32.GlobalFree.restype=wintypes.HGLOBAL
                kernel32.GlobalFree.argtypes=[wintypes.HGLOBAL]
                user32.SetClipboardData.restype=wintypes.HANDLE
                user32.SetClipboardData.argtypes=[wintypes.UINT,wintypes.HANDLE]
                hdrop=kernel32.GlobalAlloc(0x0002,ctypes.sizeof(drop)+len(file_data)); htext=0
                if not hdrop: raise OSError("No se pudo reservar memoria para copiar las imágenes.")
                try:
                    ptr=kernel32.GlobalLock(hdrop)
                    if not ptr: raise OSError("No se pudo acceder a las imágenes del portapapeles.")
                    ctypes.memmove(ptr,ctypes.byref(drop),ctypes.sizeof(drop))
                    ctypes.memmove(ptr+ctypes.sizeof(drop),file_data,len(file_data))
                    kernel32.GlobalUnlock(hdrop)
                    text_data=(prompt+"\0").encode("utf-16le")
                    htext=kernel32.GlobalAlloc(0x0002,len(text_data))
                    if not htext: raise OSError("No se pudo reservar memoria para copiar el mensaje.")
                    tptr=kernel32.GlobalLock(htext)
                    if not tptr: raise OSError("No se pudo acceder al mensaje del portapapeles.")
                    ctypes.memmove(tptr,text_data,len(text_data)); kernel32.GlobalUnlock(htext)
                    if not user32.OpenClipboard(None): raise OSError("Windows no permitió abrir el portapapeles.")
                    try:
                        user32.EmptyClipboard()
                        if not user32.SetClipboardData(15,hdrop): raise OSError("No se pudieron copiar las imágenes.")
                        hdrop=0
                        if not user32.SetClipboardData(13,htext): raise OSError("No se pudo copiar el mensaje.")
                        htext=0
                    finally: user32.CloseClipboard()
                finally:
                    if hdrop: kernel32.GlobalFree(hdrop)
                    if htext: kernel32.GlobalFree(htext)
            self.status.configure(text=f"Parte {step_number} copiada al portapapeles: {folder}")
            if step_number == getattr(self,"_generation_phase_count",0) and self._generation_phase_count > 0 and not getattr(self,"_final_photo_wait_active",False):
                self.after(500,self._start_final_photo_wait)
        except Exception as exc:
            messagebox.showerror("No se pudo copiar la parte",
                f"Los archivos siguen guardados en esta carpeta:\n{folder}\n\nDetalle: {exc}",parent=self)

    def _cleanup_generation_package(self):
        raw=getattr(self,"_last_generation_package",None)
        if not raw: return
        path=Path(raw)
        try:
            if path.exists() and path.is_dir() and path.parent.resolve()==self.compositions_dir.resolve():
                import shutil
                shutil.rmtree(path)
        except Exception as exc:
            self.status.configure(text=f"No se pudo limpiar la carpeta temporal: {exc}")
        self._last_generation_package=None
        self._last_generation_phases=[]
        self._generation_phase_count=0

    @staticmethod
    def open_url(url):
        import webbrowser
        webbrowser.open(url)


class CompositionWindow(tk.Frame):
    """Editor visual de escena con zoom/pan anclado al lienzo y piezas fotográficas."""
    def __init__(self, app):
        super().__init__(app)
        self.app=app
        self.app.title("Compositor — Editor de composición")
        self.columnconfigure(0,weight=1); self.rowconfigure(1,weight=1)
        self.rows=tk.IntVar(value=app._grid_dimensions()[1]); self.cols=tk.IntVar(value=app._grid_dimensions()[0])
        self.grid_preset=tk.StringVar(value=f"{self.cols.get()} × {self.rows.get()}")
        self.pieces=self._pieces()
        self.placed=[]
        self.occupied={}
        self.zoom=1.0; self.pan_x=0.0; self.pan_y=0.0
        self.fit=1.0; self.base_left=0; self.base_top=0
        self.drag=None; self.selected_id=None; self._photos={}; self._thumbs=[]
        self.background_image=None; self.background_photo=None
        self.history=[]; self.redo_stack=[]
        controls=ttk.Frame(self,padding=7); controls.grid(row=0,column=0,sticky="ew")
        ttk.Button(controls,text="↶ Deshacer",command=self.undo).pack(side="left",padx=2)
        ttk.Button(controls,text="↷ Rehacer",command=self.redo).pack(side="left",padx=2)
        ttk.Button(controls,text="−",width=3,command=lambda:self.zoom_at(-1)).pack(side="left",padx=(12,2))
        ttk.Button(controls,text="+",width=3,command=lambda:self.zoom_at(1)).pack(side="left",padx=2)
        ttk.Button(controls,text="Ajustar vista",command=self.fit_view).pack(side="left",padx=3)
        ttk.Button(controls,text="Eliminar de la foto",command=self.remove_selected).pack(side="left",padx=8)
        ttk.Label(controls,text=f"Cuadrícula: {self.cols.get()} × {self.rows.get()} celdas",font=("Segoe UI",9,"bold")).pack(side="left",padx=(16,4))
        ttk.Label(controls,text="Ruleta: zoom · Arrastra el lienzo: mover · Arrastra una pieza: colocar/mover",foreground="#536273").pack(side="right",padx=10)
        body=ttk.Frame(self); body.grid(row=1,column=0,sticky="nsew")
        body.columnconfigure(0,weight=1); body.rowconfigure(0,weight=1)
        self.canvas=tk.Canvas(body,bg="#20242a",highlightthickness=0,cursor="fleur")
        self.canvas.grid(row=0,column=0,sticky="nsew")
        panel=ttk.Frame(body,padding=7,width=245); panel.grid(row=0,column=1,sticky="ns"); panel.grid_propagate(False)
        ttk.Label(panel,text="PIEZAS DISPONIBLES",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(0,4))
        ttk.Label(panel,text="Arrastra la persona (su identidad o pose) o el componente al escenario",wraplength=220,foreground="#64748b").pack(anchor="w",pady=(0,8))
        self.piece_canvas=tk.Canvas(panel,highlightthickness=0,width=225)
        scroll=ttk.Scrollbar(panel,orient="vertical",command=self.piece_canvas.yview)
        self.piece_canvas.configure(yscrollcommand=scroll.set)
        self.piece_canvas.pack(side="left",fill="both",expand=True); scroll.pack(side="right",fill="y")
        self.piece_inner=ttk.Frame(self.piece_canvas)
        self.piece_window=self.piece_canvas.create_window((0,0),window=self.piece_inner,anchor="nw")
        self.piece_inner.bind("<Configure>",lambda e:self.piece_canvas.configure(scrollregion=self.piece_canvas.bbox("all")))
        self.piece_canvas.bind("<Configure>",lambda e:self.piece_canvas.itemconfigure(self.piece_window,width=e.width))
        footer=ttk.Frame(self,padding=8); footer.grid(row=2,column=0,sticky="ew")
        ttk.Button(footer,text="Guardar composición",command=self.save).pack(side="right")
        ttk.Button(footer,text="Cancelar",command=self.cancel).pack(side="right",padx=6)
        self.canvas.bind("<Configure>",lambda e:self.redraw())
        self.canvas.bind("<MouseWheel>",self.on_wheel)
        self.canvas.bind("<Button-4>",lambda e:self.zoom_at(1,e.x,e.y))
        self.canvas.bind("<Button-5>",lambda e:self.zoom_at(-1,e.x,e.y))
        self.canvas.bind("<ButtonPress-1>",self.on_press)
        self.canvas.bind("<B1-Motion>",self.on_motion)
        self.canvas.bind("<ButtonRelease-1>",self.on_release)
        self.canvas.bind("<Double-Button-1>",self.rotate)
        self._build_piece_cards()
        if self.app.saved_layout:
            saved=self.app.saved_layout
            self.rows.set(saved.get("rows",18)); self.cols.set(saved.get("cols",32))
            piece_map={p["id"]:p for p in self.pieces}
            self.placed=[]
            for saved_piece in saved.get("pieces",[]):
                current_piece=piece_map.get(saved_piece.get("id"))
                if current_piece:
                    restored=dict(saved_piece)
                    restored["label"]=current_piece["label"]
                    self.placed.append(restored)
            self.zoom=saved.get("zoom",1.0); self.pan_x=saved.get("pan_x",0.0); self.pan_y=saved.get("pan_y",0.0)
        self.grid_preset.set(self._preset_for(self.rows.get(),self.cols.get()))
        self.last_grid=(self.rows.get(),self.cols.get())
        self.after(180,self.load_background)

    @staticmethod
    def _preset_for(rows,cols):
        presets={"HD":(12,21),"FHD":(18,32),"QHD":(24,43),"4K":(36,64)}
        for name,value in presets.items():
            if value==(rows,cols): return name
        return "Personalizada"

    def apply_grid_preset(self):
        presets={"HD":(12,21),"FHD":(18,32),"QHD":(24,43),"4K":(36,64)}
        selected=self.grid_preset.get()
        if selected in presets:
            self.rows.set(presets[selected][0]); self.cols.set(presets[selected][1])
            self._change_grid(*presets[selected])

    def mark_grid_custom(self):
        try:
            self._change_grid(self.rows.get(),self.cols.get())
        except (tk.TclError,ValueError):
            return

    def _change_grid(self,rows,cols):
        # Las piezas pueden sobresalir del lienzo; el área visible final sigue siendo el fondo.
        self.last_grid=(rows,cols)
        self.grid_preset.set(self._preset_for(rows,cols))
        self.redraw()

    def _pieces(self):
        result=[]
        for i,p in enumerate(self.app.people):
            if p.get("identity") or p.get("identity_alt"):
                source=p.get("identity") or p.get("identity_alt")
                result.append({"id":f"person_{i+1}","label":f"PERSONA {i+1}","kind":"person","path":source,
                    "identity":p.get("identity"),"identity_alt":p.get("identity_alt")})
        for i,path in enumerate(self.app.components):
            piece_id=self.app.component_ids[i] if i<len(self.app.component_ids) else f"component_{i+1}"
            name=self.app.component_names.get(piece_id,f"COMPONENTE {i+1}")
            result.append({"id":piece_id,"label":name,"kind":"component","path":path})
        return result

    def _open_image(self,path):
        im=Image.open(path)
        im=ImageOps.exif_transpose(im)
        if getattr(im,"is_animated",False):
            try: im.seek(0)
            except Exception: pass
        return im.convert("RGBA").copy()

    def _build_piece_cards(self):
        for p in self.pieces:
            card=ttk.Frame(self.piece_inner,padding=5,relief="solid")
            card.pack(fill="x",pady=4)
            if p["kind"]=="person":
                refs=ttk.Frame(card); refs.pack(fill="x")
                entries=[]
                if p.get("identity"):
                    entries.append((p["identity"],"FOTO 1",True))
                if p.get("identity_alt"):
                    entries.append((p["identity_alt"],"FOTO 2",True))
                for path,caption,draggable in entries:
                    tile=ttk.Frame(refs); tile.pack(side="left",expand=True,fill="x",padx=2)
                    try:
                        im=self._open_image(path)
                        im.thumbnail((96,82),Image.Resampling.LANCZOS)
                        photo=ImageTk.PhotoImage(im); self._thumbs.append(photo)
                        pic=ttk.Label(tile,image=photo); pic.pack(anchor="center")
                    except Exception:
                        ttk.Label(tile,text="No disponible",width=12,anchor="center").pack(pady=25)
                    cap=ttk.Label(tile,text=caption,font=("Segoe UI",8,"bold"),foreground="#0b7890" if draggable else "#64748b")
                    cap.pack(anchor="center")
                    if draggable:
                        for widget in (tile,*tile.winfo_children()):
                            widget.bind("<ButtonPress-1>",lambda e,piece=p:self.begin_piece_drag(e,piece))
                            widget.bind("<B1-Motion>",self.drag_piece_motion)
                            widget.bind("<ButtonRelease-1>",self.end_piece_drag)
            else:
                try:
                    im=self._open_image(p["path"]); im.thumbnail((190,112),Image.Resampling.LANCZOS)
                    photo=ImageTk.PhotoImage(im); self._thumbs.append(photo)
                    pic=ttk.Label(card,image=photo); pic.pack(anchor="center")
                except Exception:
                    ttk.Label(card,text=f"No se puede mostrar\n{Path(p['path']).name}",wraplength=185).pack()
                for widget in card.winfo_children():
                    widget.bind("<ButtonPress-1>",lambda e,piece=p:self.begin_piece_drag(e,piece))
                    widget.bind("<B1-Motion>",self.drag_piece_motion)
                    widget.bind("<ButtonRelease-1>",self.end_piece_drag)
            ttk.Label(card,text=p["label"],font=("Segoe UI",9,"bold")).pack(anchor="w",pady=(4,0))
            if p["kind"]=="component":
                ttk.Label(card,text="Arrastra al lienzo",foreground="#0b7890").pack(anchor="w")

    def load_background(self):
        try:
            self.background_image=self._open_image(self.app.background)
        except Exception as exc:
            messagebox.showerror("Fondo",f"No se pudo abrir la imagen de fondo:\n{exc}",parent=self)
            return
        self.redraw()

    def _view_geometry(self):
        if self.background_image is None: return (1,1,0,0)
        cw=max(1,self.canvas.winfo_width()); ch=max(1,self.canvas.winfo_height())
        fit=min((cw-30)/self.background_image.width,(ch-30)/self.background_image.height)
        self.fit=max(0.001,fit)
        scale=self.fit*self.zoom
        cap=min(1.0,2600/max(self.background_image.width*scale,self.background_image.height*scale))
        scale*=cap
        w=self.background_image.width*scale; h=self.background_image.height*scale
        left=(cw-w)/2+self.pan_x; top=(ch-h)/2+self.pan_y
        self.base_left,self.base_top=left,top
        return scale,w,h,left,top

    def redraw(self):
        if not self.winfo_exists(): return
        self.canvas.delete("all")
        if self.background_image is None: return
        scale,w,h,left,top=self._view_geometry()
        display=self.background_image.resize((max(1,int(w)),max(1,int(h))),Image.Resampling.LANCZOS)
        self.background_photo=ImageTk.PhotoImage(display)
        self.canvas.create_image(left,top,image=self.background_photo,anchor="nw",tags=("background",))
        cellw=w/max(1,self.cols.get()); cellh=h/max(1,self.rows.get())
        step_x=max(1,int(5/max(cellw,0.001))); step_y=max(1,int(5/max(cellh,0.001)))
        for c in range(0,self.cols.get()+1,step_x):
            x=left+c*cellw; self.canvas.create_line(x,top,x,top+h,fill="#ffffff",stipple="gray50",width=1,tags=("grid",))
        if self.cols.get()%step_x: self.canvas.create_line(left+w,top,left+w,top+h,fill="#ffffff",stipple="gray50",width=1,tags=("grid",))
        for rr in range(0,self.rows.get()+1,step_y):
            y=top+rr*cellh; self.canvas.create_line(left,y,left+w,y,fill="#ffffff",stipple="gray50",width=1,tags=("grid",))
        if self.rows.get()%step_y: self.canvas.create_line(left,top+h,left+w,top+h,fill="#ffffff",stipple="gray50",width=1,tags=("grid",))
        self._photos={}
        for item in self.placed:
            ww=max(1.0,item["w"]*cellw); hh=max(1.0,item["h"]*cellh)
            cx=left+(item["x"]+item["w"]/2)*cellw
            cy=top+(item["y"]+item["h"]/2)*cellh
            angle=math.radians(item.get("rotation",0))
            ca,sa=math.cos(angle),math.sin(angle)
            # La imagen se escala primero al tamaño lógico y después se gira.
            # Así el marco y los tiradores siguen exactamente sus cuatro esquinas.
            corners=[]
            for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)):
                lx=sx*ww/2; ly=sy*hh/2
                corners.append((cx+ca*lx-sa*ly,cy+sa*lx+ca*ly))
            piece=next((p for p in self.pieces if p["id"]==item["id"]),None)
            if piece:
                try:
                    im=self._open_image(piece["path"])
                    im=im.resize((max(1,int(round(ww))),max(1,int(round(hh)))),Image.Resampling.LANCZOS)
                    if item.get("rotation"): im=im.rotate(-item["rotation"],expand=True,resample=Image.Resampling.BICUBIC)
                    photo=ImageTk.PhotoImage(im); self._photos[item["id"]]=photo
                    self.canvas.create_image(cx,cy,image=photo,tags=("placed",item["id"]))
                except Exception: pass
            border="#ff3b30" if self.selected_id==item["id"] else "#e05252"
            flat=[coord for point in corners for coord in point]
            self.canvas.create_polygon(*flat,outline=border,fill="",width=1,tags=("placed",item["id"]))
            for corner_name,(hx,hy) in zip(("nw","ne","se","sw"),corners):
                self.canvas.create_rectangle(hx-5,hy-5,hx+5,hy+5,fill="#ff8a65",outline="#ffffff",
                    width=1,tags=("resize",f"resize_{corner_name}",item["id"]))
            min_y=min(point[1] for point in corners)
            min_x=min(point[0] for point in corners)
            label_y=min_y-22
            self.canvas.create_rectangle(min_x,label_y,min_x+max(ww,80),min_y,fill="#102b40",outline="",tags=("placed",item["id"]))
            self.canvas.create_text(min_x+5,label_y+11,text=item["label"],anchor="w",fill="white",font=("Segoe UI",9,"bold"),tags=("placed",item["id"]))
        self.occupied={item["id"]:item for item in self.placed}

    def on_wheel(self,event):
        self.zoom_at(1 if event.delta>0 else -1,event.x,event.y)
        return "break"

    def zoom_at(self,direction,x=None,y=None):
        if self.background_image is None: return
        x=self.canvas.winfo_width()/2 if x is None else x
        y=self.canvas.winfo_height()/2 if y is None else y
        old_scale,w,h,left,top=self._view_geometry()
        world_x=(x-left)/old_scale; world_y=(y-top)/old_scale
        new_zoom=max(0.25,min(6.0,self.zoom*(1.2 if direction>0 else 1/1.2)))
        self.zoom=new_zoom
        new_scale, nw, nh, _, _=self._view_geometry()
        self.pan_x=x-world_x*new_scale-(self.canvas.winfo_width()-nw)/2
        self.pan_y=y-world_y*new_scale-(self.canvas.winfo_height()-nh)/2
        self.redraw()

    def fit_view(self):
        self.zoom=1.0; self.pan_x=0; self.pan_y=0; self.redraw()

    def begin_piece_drag(self,event,piece):
        # Un clic en la miniatura coge la pieza; el cursor la lleva hasta el lienzo.
        self._clear_drag_preview()
        self.drag={"mode":"new","piece":piece,"preview_id":None}
        self.bind_all("<B1-Motion>",self.drag_piece_motion,add="+")
        self.bind_all("<ButtonRelease-1>",self.end_piece_drag,add="+")
        self.canvas.configure(cursor="hand2")
        return "break"

    def _clear_drag_preview(self):
        preview_id=getattr(self,"_drag_preview_id",None)
        if preview_id is not None:
            try: self.canvas.delete(preview_id)
            except tk.TclError: pass
        self._drag_preview_id=None
        self._drag_preview_photo=None

    def drag_piece_motion(self,event):
        if not self.drag or self.drag.get("mode")!="new": return
        x=event.x_root-self.canvas.winfo_rootx()
        y=event.y_root-self.canvas.winfo_rooty()
        # Mientras el puntero esté fuera del escenario, mantenemos la pieza cogida
        # pero no mostramos la previsualización.
        if not (0 <= x <= self.canvas.winfo_width() and 0 <= y <= self.canvas.winfo_height()):
            self._clear_drag_preview()
            return
        scale,w,h,left,top=self._view_geometry()
        cellw=w/self.cols.get(); cellh=h/self.rows.get()
        pw=max(2,self.cols.get()//8)
        try:
            src=Image.open(self.drag["piece"]["path"])
            aspect=max(0.08,src.width/max(1,src.height)); src.close()
        except Exception:
            aspect=1.0
        ph=max(1,round(pw*cellw/(max(0.001,cellh)*aspect)))
        preview_w=max(1,int(pw*cellw)); preview_h=max(1,int(ph*cellh))
        try:
            im=self._open_image(self.drag["piece"]["path"])
            im.thumbnail((preview_w,preview_h),Image.Resampling.LANCZOS)
            # Semitransparente para ver el fondo mientras se decide dónde soltar.
            alpha=im.getchannel("A").point(lambda a:int(a*0.58))
            im.putalpha(alpha)
            self._drag_preview_photo=ImageTk.PhotoImage(im)
            if self._drag_preview_id is None:
                self._drag_preview_id=self.canvas.create_image(x,y,image=self._drag_preview_photo,
                    anchor="center",tags=("drag_preview",))
            else:
                self.canvas.coords(self._drag_preview_id,x,y)
                self.canvas.itemconfigure(self._drag_preview_id,image=self._drag_preview_photo)
            self.canvas.tag_raise(self._drag_preview_id)
        except Exception:
            self._clear_drag_preview()
        self.canvas.configure(cursor="hand2")

    def end_piece_drag(self,event):
        if not self.drag or self.drag.get("mode")!="new": return
        piece=self.drag["piece"]
        x=event.x_root-self.canvas.winfo_rootx()
        y=event.y_root-self.canvas.winfo_rooty()
        inside=(0 <= x <= self.canvas.winfo_width() and 0 <= y <= self.canvas.winfo_height())
        self.drag=None
        try:
            self.unbind_all("<B1-Motion>")
            self.unbind_all("<ButtonRelease-1>")
        except Exception: pass
        self._clear_drag_preview()
        if inside:
            self._place_piece_at(piece,x,y)
        self.canvas.configure(cursor="fleur")
        return "break"

    def _place_piece_at(self,piece,x,y):
        if any(it["id"]==piece["id"] for it in self.placed): return
        scale,w,h,left,top=self._view_geometry()
        # Se permite iniciar una pieza dentro o fuera del rectángulo del fondo.
        cellw=w/self.cols.get(); cellh=h/self.rows.get()
        pw=max(2,self.cols.get()//8)
        try:
            source=Image.open(piece["path"]); aspect=max(0.08,source.width/max(1,source.height)); source.close()
        except Exception:
            aspect=1.0
        ph=max(1,round(pw*cellw/(max(0.001,cellh)*aspect)))
        gx=round((x-left)/cellw-pw/2)
        gy=round((y-top)/cellh-ph/2)
        item={"id":piece["id"],"label":piece["label"],"x":gx,"y":gy,"w":pw,"h":ph,"rotation":0}
        if self._free(item): self._snapshot(); self.placed.append(item); self.redraw()
        else: messagebox.showwarning("Celda ocupada","Ese espacio ya está ocupado. Prueba en otra zona.",parent=self)

    @staticmethod
    def _piece_polygon(item):
        cx=item["x"]+item["w"]/2; cy=item["y"]+item["h"]/2
        angle=math.radians(item.get("rotation",0)); ca,sa=math.cos(angle),math.sin(angle)
        return [(cx+ca*sx*item["w"]/2-sa*sy*item["h"]/2,
                 cy+sa*sx*item["w"]/2+ca*sy*item["h"]/2)
                for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]

    @staticmethod
    def _polygons_overlap(first,second):
        # SAT: la zona ocupada coincide con el rectángulo real, incluso girado.
        for polygon in (first,second):
            for index in range(len(polygon)):
                x1,y1=polygon[index]; x2,y2=polygon[(index+1)%len(polygon)]
                axis=(-(y2-y1),x2-x1); length=math.hypot(*axis)
                if length<1e-9: continue
                axis=(axis[0]/length,axis[1]/length)
                a=[x*axis[0]+y*axis[1] for x,y in first]
                b=[x*axis[0]+y*axis[1] for x,y in second]
                if max(a)<=min(b)+1e-7 or max(b)<=min(a)+1e-7:return False
        return True

    def _free(self,item,ignore=None):
        # Sin límites del lienzo ni márgenes añadidos: solo colisión real.
        polygon=self._piece_polygon(item)
        for other in self.placed:
            if other["id"]==ignore: continue
            if self._polygons_overlap(polygon,self._piece_polygon(other)): return False
        return True

    def on_press(self,event):
        tags=self.canvas.gettags("current")
        resize_id=next((t for t in tags if t.startswith(("person_","component_"))),None) if "resize" in tags else None
        if resize_id:
            item=next((z for z in self.placed if z["id"]==resize_id),None)
            corner=next((t.split("_",1)[1] for t in tags if t.startswith("resize_")), "se")
            if item:
                self.selected_id=resize_id
                self._snapshot()
                scale,w,h,left,top=self._view_geometry()
                cw=w/self.cols.get(); ch=h/self.rows.get()
                cx=left+(item["x"]+item["w"]/2)*cw
                cy=top+(item["y"]+item["h"]/2)*ch
                theta=math.radians(item.get("rotation",0))
                ca,sa=math.cos(theta),math.sin(theta)
                sx=-1 if "w" in corner else 1
                sy=-1 if "n" in corner else 1
                self.drag={"mode":"resize","item":item,"corner":corner,"sx":event.x,"sy":event.y,
                           "cx":cx,"cy":cy,"cw":cw,"ch":ch,"ca":ca,"sa":sa,"sx_sign":sx,"sy_sign":sy,
                           "ow":item["w"],"oh":item["h"]}
            return
        pid=next((t for t in tags if t.startswith(("person_","component_"))),None)
        if pid:
            item=next((z for z in self.placed if z["id"]==pid),None)
            if item:
                self.selected_id=pid
                self._snapshot()
                self.drag={"mode":"move","item":item,"sx":event.x,"sy":event.y,"ox":item["x"],"oy":item["y"]}
        else:
            self.selected_id=None
            self.drag={"mode":"pan","sx":event.x,"sy":event.y,"px":self.pan_x,"py":self.pan_y}

    def on_motion(self,event):
        if not self.drag or self.drag.get("mode")=="new": return
        if self.drag["mode"]=="pan":
            self.pan_x=self.drag["px"]+event.x-self.drag["sx"]
            self.pan_y=self.drag["py"]+event.y-self.drag["sy"]
            self.redraw(); return
        if self.drag["mode"]=="resize":
            item=self.drag["item"]
            scale,w,h,left,top=self._view_geometry()
            cw=w/self.cols.get(); ch=h/self.rows.get()
            # Convertir el puntero al sistema local de la pieza (deshaciendo su giro).
            dx=event.x-self.drag["cx"]; dy=event.y-self.drag["cy"]
            lx=self.drag["ca"]*dx+self.drag["sa"]*dy
            ly=-self.drag["sa"]*dx+self.drag["ca"]*dy
            sx=self.drag["sx_sign"]; sy=self.drag["sy_sign"]
            old_pixel_w=self.drag["ow"]*cw; old_pixel_h=self.drag["oh"]*ch
            fixed_x=-sx*old_pixel_w/2; fixed_y=-sy*old_pixel_h/2
            # Ancho y alto independientes: la esquina opuesta permanece fija.
            new_pixel_w=max(2.0,abs(lx-fixed_x))
            new_pixel_h=max(2.0,abs(ly-fixed_y))
            local_cx=fixed_x+sx*new_pixel_w/2
            local_cy=fixed_y+sy*new_pixel_h/2
            ca,sa=self.drag["ca"],self.drag["sa"]
            new_cx=self.drag["cx"]+ca*local_cx-sa*local_cy
            new_cy=self.drag["cy"]+sa*local_cx+ca*local_cy
            nw=new_pixel_w/cw; nh=new_pixel_h/ch
            nx=(new_cx-left)/cw-nw/2; ny=(new_cy-top)/ch-nh/2
            trial={**item,"x":nx,"y":ny,"w":nw,"h":nh}
            if self._free(trial,ignore=item["id"]):
                item["x"],item["y"],item["w"],item["h"]=nx,ny,nw,nh
                self.redraw()
            return
        item=self.drag["item"]
        scale,w,h,left,top=self._view_geometry()
        cw=w/self.cols.get(); ch=h/self.rows.get()
        # Movimiento continuo: la cuadrícula orienta, pero no obliga a saltar
        # de celda en celda. La posición se calcula desde el punto inicial
        # para que el elemento siga al puntero sin acumular errores.
        nx=self.drag["ox"]+(event.x-self.drag["sx"])/cw
        ny=self.drag["oy"]+(event.y-self.drag["sy"])/ch
        trial={**item,"x":nx,"y":ny}
        if self._free(trial,ignore=item["id"]):
            item["x"],item["y"]=nx,ny
            self.redraw()

    def remove_selected(self):
        if not self.selected_id:
            messagebox.showinfo("Eliminar de la foto","Selecciona primero una pieza del lienzo.",parent=self)
            return
        item=next((p for p in self.placed if p["id"]==self.selected_id),None)
        if item is None:
            self.selected_id=None
            return
        self._snapshot()
        self.placed=[p for p in self.placed if p["id"]!=self.selected_id]
        self.selected_id=None
        self.redraw()

    def on_release(self,event):
        self.drag=None

    def rotate(self,event):
        tags=self.canvas.gettags("current")
        pid=next((t for t in tags if t.startswith(("person_","component_"))),None)
        item=next((z for z in self.placed if z["id"]==pid),None)
        if item:
            self._snapshot()
            old=item["rotation"]
            # Cada doble clic gira 45 grados; la caja de colocación conserva su tamaño.
            item["rotation"]=(item.get("rotation",0)+45)%360
            if self._free(item,ignore=item["id"]): self.redraw()
            else: item["rotation"]=old; self.redraw()

    def _snapshot(self):
        self.history.append(json.dumps(self.placed))
        if len(self.history)>40: self.history.pop(0)
        self.redo_stack.clear()
    def undo(self):
        if self.history:
            self.redo_stack.append(json.dumps(self.placed))
            self.placed=json.loads(self.history.pop()); self.redraw()
    def redo(self):
        if self.redo_stack:
            self.history.append(json.dumps(self.placed))
            self.placed=json.loads(self.redo_stack.pop()); self.redraw()

    def cancel(self):
        self.destroy()
        self.app.title("Compositor")
        self.app._build()

    def save(self):
        layout={"rows":self.rows.get(),"cols":self.cols.get(),"pieces":self.placed,"zoom":self.zoom,"pan_x":self.pan_x,"pan_y":self.pan_y}
        self.app.saved_layout=layout
        # Al entrar al editor se destruye la pantalla principal. Restaurarla
        # antes de persistir evita leer widgets antiguos ya destruidos.
        count=len(self.placed)
        # Captura el área real del lienzo antes de cerrar el editor: incluye el fondo,
        # las piezas colocadas, sus giros y la cuadrícula tal como se ve en pantalla.
        try:
            from PIL import ImageGrab
            self.update_idletasks()
            # Capturar el modo Componer completo: lienzo con cuadrícula,
            # panel de miniaturas/recortes y controles visibles.
            x,y=self.winfo_rootx(),self.winfo_rooty()
            w,h=self.winfo_width(),self.winfo_height()
            if w>1 and h>1:
                captured=ImageGrab.grab(bbox=(x,y,x+w,y+h)).convert("RGB")
                capture_path=self.app.resources_dir/"ultima_composicion_editor.webp"
                captured.save(capture_path,"WEBP",quality=95,method=6)
                self.app._last_composition_capture=str(capture_path)
        except Exception:
            self.app._last_composition_capture=None
        self.destroy()
        self.app.title("Compositor")
        self.app._build()
        self.app._persist_state()
        self.app.status.configure(text=f"Composición guardada: {count} piezas colocadas. Puedes volver a editarla.")
