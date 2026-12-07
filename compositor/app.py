"""Interfaz inicial de Compositor: referencias, piezas y editor de cuadrícula."""
from __future__ import annotations
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageTk

APP_VERSION = "0.a - Vic"

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Compositor")
        try:
            self.iconbitmap(str(Path(__file__).resolve().parent.parent / "icono.ico"))
        except Exception:
            pass
        self.geometry("1480x940")
        self.minsize(1100, 720)
        self.people = [{"identity": None, "pose": None} for _ in range(4)]
        self.background = None
        self.components = []
        self.saved_layout = None
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1); self.rowconfigure(2, weight=1)
        bar=ttk.Frame(self,padding=10); bar.grid(row=0,column=0,sticky="ew")
        ttk.Button(bar,text="📋 Generar",command=self.generate).pack(side="left",padx=4)
        ttk.Button(bar,text="🌐 Abrir Gemini",command=lambda:self.open_url("https://gemini.google.com/")).pack(side="left",padx=4)
        ttk.Button(bar,text="🤖 Abrir ChatGPT",command=lambda:self.open_url("https://chatgpt.com/")).pack(side="left",padx=4)
        ttk.Label(bar,text="COMPOSITOR",font=("Segoe UI",16,"bold")).pack(side="right",padx=12)
        refs=ttk.LabelFrame(self,text="Referencias de la escena",padding=10); refs.grid(row=1,column=0,sticky="ew",padx=10,pady=5)
        for c in range(4): refs.columnconfigure(c,weight=1)
        self._file_button(refs,"Fondo / ambientación",0,0,lambda:self.choose_background())
        for i in range(4):
            box=ttk.LabelFrame(refs,text=f"Persona {i+1}",padding=6); box.grid(row=0,column=i+1,sticky="nsew",padx=4)
            ttk.Button(box,text="Foto de identidad",command=lambda n=i:self.choose_person(n,"identity")).pack(fill="x",pady=2)
            ttk.Button(box,text="Foto de pose",command=lambda n=i:self.choose_person(n,"pose")).pack(fill="x",pady=2)
            setattr(self,f"person_label_{i}",ttk.Label(box,text="Sin referencias",foreground="#777")); getattr(self,f"person_label_{i}").pack()
        comp=ttk.LabelFrame(self,text="Componentes (objetos, vehículos, animales, mobiliario…)",padding=8)
        comp.grid(row=2,column=0,sticky="nsew",padx=10,pady=5); comp.columnconfigure(0,weight=1); comp.rowconfigure(1,weight=1)
        self.component_list=tk.Listbox(comp,height=4,selectmode="extended"); self.component_list.grid(row=0,column=0,sticky="ew")
        actions=ttk.Frame(comp); actions.grid(row=0,column=1,padx=6)
        ttk.Button(actions,text="Añadir",command=self.add_components).pack(fill="x",pady=2)
        ttk.Button(actions,text="Quitar seleccionado",command=self.remove_components).pack(fill="x",pady=2)
        lower=ttk.Frame(self,padding=(10,4)); lower.grid(row=3,column=0,sticky="ew")
        ttk.Label(lower,text="Instrucciones adicionales:").pack(anchor="w")
        self.instructions=tk.Text(lower,height=3,wrap="word"); self.instructions.pack(fill="x")
        row=ttk.Frame(lower); row.pack(fill="x",pady=5)
        ttk.Label(row,text="Estilo artístico:").pack(side="left")
        self.style=ttk.Combobox(row,state="readonly",values=["Automático","Fotográfico","Cinematográfico","Ilustración","Anime","Pintura","3D"]); self.style.current(0); self.style.pack(side="left",padx=6)
        self.compose_button=ttk.Button(row,text="Composición",command=self.open_composition); self.compose_button.pack(side="right")
        statusbar=ttk.Frame(self,relief="sunken")
        statusbar.grid(row=4,column=0,sticky="ew")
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

    def _file_button(self,parent,label,row,col,command):
        ttk.Button(parent,text=label,command=command).grid(row=row,column=col,sticky="ew",padx=4,pady=4)

    def choose_person(self,index,kind):
        path=filedialog.askopenfilename(title="Seleccionar fotografía",filetypes=[("Imágenes","*.png *.jpg *.jpeg *.webp *.bmp")])
        if path:
            self.people[index][kind]=path
            ident=Path(self.people[index]["identity"]).name if self.people[index]["identity"] else "sin identidad"
            pose=Path(self.people[index]["pose"]).name if self.people[index]["pose"] else "sin pose"
            getattr(self,f"person_label_{index}").configure(text=f"Identidad: {ident}\nPose: {pose}")
            self._refresh_pieces()

    def choose_background(self):
        path=filedialog.askopenfilename(title="Seleccionar fondo de referencia",filetypes=[("Imágenes","*.png *.jpg *.jpeg *.webp *.bmp")])
        if path: self.background=path; self.status.configure(text=f"Fondo: {Path(path).name}")

    def add_components(self):
        paths=filedialog.askopenfilenames(title="Añadir componentes",filetypes=[("Imágenes","*.png *.jpg *.jpeg *.webp *.bmp")])
        for path in paths: self.components.append(path); self.component_list.insert("end",Path(path).name)
        self._refresh_pieces()

    def remove_components(self):
        for index in reversed(self.component_list.curselection()):
            self.component_list.delete(index); del self.components[index]
        self._refresh_pieces()

    def _refresh_pieces(self): pass

    def open_composition(self):
        if not self.background:
            messagebox.showinfo("Composición","Primero selecciona una referencia de fondo.")
            return
        CompositionWindow(self)

    def generate(self):
        messagebox.showinfo("Generación","La interfaz y el editor de composición están en construcción. La generación se conectará después al motor reutilizado de Cambiador.")

    @staticmethod
    def open_url(url):
        import webbrowser
        webbrowser.open(url)


class CompositionWindow(tk.Toplevel):
    """Editor de colocación: cada celda pertenece como máximo a una pieza."""
    def __init__(self, app):
        super().__init__(app)
        self.app=app; self.title("Composición de escena"); self.geometry("1350x850")
        self.rows=tk.IntVar(value=18); self.cols=tk.IntVar(value=32)
        self.pieces=self._pieces(); self.placed=[]; self.occupied={}
        self.drag=None; self._photo=None
        self.columnconfigure(0,weight=1); self.rowconfigure(1,weight=1)
        controls=ttk.Frame(self,padding=8); controls.grid(row=0,column=0,sticky="ew")
        ttk.Label(controls,text="Cuadrícula:").pack(side="left")
        ttk.Label(controls,text="Filas").pack(side="left",padx=(8,2))
        ttk.Spinbox(controls,from_=6,to=80,textvariable=self.rows,width=5,command=self.redraw).pack(side="left")
        ttk.Label(controls,text="Columnas").pack(side="left",padx=(8,2))
        ttk.Spinbox(controls,from_=8,to=120,textvariable=self.cols,width=5,command=self.redraw).pack(side="left")
        ttk.Label(controls,text="La cuadrícula es una guía espacial; no define la resolución final.").pack(side="left",padx=18)
        body=ttk.Frame(self); body.grid(row=1,column=0,sticky="nsew"); body.columnconfigure(0,weight=1); body.rowconfigure(0,weight=1)
        self.canvas=tk.Canvas(body,bg="#20242a",highlightthickness=0); self.canvas.grid(row=0,column=0,sticky="nsew")
        panel=ttk.LabelFrame(body,text="Piezas disponibles",padding=8); panel.grid(row=0,column=1,sticky="ns",padx=8)
        self.piece_list=tk.Listbox(panel,width=32,height=28); self.piece_list.pack(fill="both",expand=True)
        for p in self.pieces: self.piece_list.insert("end",p["label"])
        ttk.Button(panel,text="Colocar pieza",command=self.place_selected).pack(fill="x",pady=4)
        ttk.Button(panel,text="Retirar pieza",command=self.remove_selected).pack(fill="x",pady=2)
        footer=ttk.Frame(self,padding=8); footer.grid(row=2,column=0,sticky="ew")
        ttk.Button(footer,text="Guardar",command=self.save).pack(side="right")
        ttk.Button(footer,text="Cancelar",command=self.destroy).pack(side="right",padx=6)
        self.canvas.bind("<Button-1>",self.on_click); self.canvas.bind("<B1-Motion>",self.on_drag); self.canvas.bind("<ButtonRelease-1>",self.on_release); self.canvas.bind("<Double-Button-1>",self.rotate)
        self.canvas.bind("<Configure>",lambda e:self.redraw())
        self.after(150,self.draw_background)

    def _pieces(self):
        result=[]
        for i,p in enumerate(self.app.people):
            if p["identity"] or p["pose"]: result.append({"id":f"person_{i+1}","label":f"Persona {i+1}","kind":"person","source":p.copy()})
        for i,path in enumerate(self.app.components): result.append({"id":f"component_{i+1}","label":f"Componente {i+1}: {Path(path).name}","kind":"component","source":path})
        return result

    def draw_background(self):
        try:
            im=Image.open(self.app.background).convert("RGB")
            self._photo=ImageTk.PhotoImage(im)
            self.canvas.create_image(0,0,image=self._photo,anchor="nw",tags=("background",))
        except Exception: pass
        self.redraw()

    def redraw(self):
        if not self.winfo_exists(): return
        w=max(1,self.canvas.winfo_width()); h=max(1,self.canvas.winfo_height())
        self.canvas.delete("grid")
        cw=w/max(1,self.cols.get()); ch=h/max(1,self.rows.get())
        for c in range(self.cols.get()+1): self.canvas.create_line(c*cw,0,c*cw,h,fill="#9aa5b1",width=1,tags="grid")
        for r in range(self.rows.get()+1): self.canvas.create_line(0,r*ch,w,r*ch,fill="#9aa5b1",width=1,tags="grid")
        self.canvas.tag_raise("grid")
        for item in self.placed:
            x,y=item["x"],item["y"]; ww,hh=item["w"],item["h"]
            self.canvas.create_rectangle(x*cw,y*ch,(x+ww)*cw,(y+hh)*ch,fill="#426b91",outline="white",width=2,tags=("piece",item["id"]))
            self.canvas.create_text((x+ww/2)*cw,(y+hh/2)*ch,text=item["label"],fill="white",width=max(30,ww*cw-8),tags=("piece",item["id"]))
        self.occupied={}
        for item in self.placed:
            for y in range(item["y"],item["y"]+item["h"]):
                for x in range(item["x"],item["x"]+item["w"]): self.occupied[(x,y)]=item["id"]

    def place_selected(self):
        sel=self.piece_list.curselection()
        if not sel: return
        piece=self.pieces[sel[0]]
        if any(x["id"]==piece["id"] for x in self.placed): return
        item={"id":piece["id"],"label":piece["label"],"x":0,"y":0,"w":max(2,self.cols.get()//8),"h":max(2,self.rows.get()//5),"rotation":0}
        if self._free(item): self.placed.append(item); self.redraw()
        else: messagebox.showwarning("Celda ocupada","No hay espacio libre para colocar esta pieza.")

    def _free(self,item,ignore=None):
        return item["x"]>=0 and item["y"]>=0 and item["x"]+item["w"]<=self.cols.get() and item["y"]+item["h"]<=self.rows.get() and all(self.occupied.get((x,y)) in (None,ignore) for y in range(item["y"],item["y"]+item["h"]) for x in range(item["x"],item["x"]+item["w"]))

    def on_click(self,event):
        found=self.canvas.find_withtag("current")
        tags=self.canvas.gettags("current")
        pid=next((t for t in tags if t.startswith(("person_","component_"))),None)
        if pid:
            item=next((x for x in self.placed if x["id"]==pid),None)
            if item: self.drag=(item,event.x,event.y,item["x"],item["y"])

    def on_drag(self,event):
        if not self.drag: return
        item,sx,sy,ox,oy=self.drag
        cw=self.canvas.winfo_width()/self.cols.get(); ch=self.canvas.winfo_height()/self.rows.get()
        nx=max(0,min(self.cols.get()-item["w"],ox+round((event.x-sx)/cw)))
        ny=max(0,min(self.rows.get()-item["h"],oy+round((event.y-sy)/ch)))
        trial={**item,"x":nx,"y":ny}
        if self._free(trial,ignore=item["id"]):
            item["x"],item["y"]=nx,ny; self.redraw()

    def on_release(self,event): self.drag=None

    def rotate(self,event):
        tags=self.canvas.gettags("current"); pid=next((t for t in tags if t.startswith(("person_","component_"))),None)
        item=next((x for x in self.placed if x["id"]==pid),None)
        if item:
            item["w"],item["h"]=item["h"],item["w"]
            item["rotation"]=(item["rotation"]+90)%360
            if self._free(item,ignore=item["id"]): self.redraw()
            else: item["w"],item["h"]=item["h"],item["w"]; item["rotation"]=(item["rotation"]-90)%360

    def remove_selected(self):
        sel=self.piece_list.curselection()
        if not sel: return
        pid=self.pieces[sel[0]]["id"]; self.placed=[x for x in self.placed if x["id"]!=pid]; self.redraw()

    def save(self):
        layout={"rows":self.rows.get(),"cols":self.cols.get(),"pieces":self.placed}
        self.app.saved_layout=layout
        self.app.compose_button.configure(text="Editar composición",command=self.app.open_composition)
        self.app.status.configure(text=f"Composición guardada: {len(self.placed)} piezas colocadas.")
        self.destroy()
