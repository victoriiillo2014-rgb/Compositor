"""Interfaz inicial de Compositor: referencias, piezas y editor de cuadrícula."""
from __future__ import annotations
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from PIL import Image, ImageOps, ImageTk

APP_VERSION = "0.a - Vic"
IMAGE_TYPES = (("Imágenes y archivos web", "*.jpg *.jpeg *.png *.webp *.bmp *.gif *.tif *.tiff *.html *.htm"), ("Todos los archivos", "*.*"))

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
        path=filedialog.askopenfilename(title="Seleccionar fotografía",filetypes=IMAGE_TYPES)
        if path:
            self.people[index][kind]=path
            ident=Path(self.people[index]["identity"]).name if self.people[index]["identity"] else "sin identidad"
            pose=Path(self.people[index]["pose"]).name if self.people[index]["pose"] else "sin pose"
            getattr(self,f"person_label_{index}").configure(text=f"Identidad: {ident}\nPose: {pose}")
            self._refresh_pieces()

    def choose_background(self):
        path=filedialog.askopenfilename(title="Seleccionar fondo de referencia",filetypes=IMAGE_TYPES)
        if path: self.background=path; self.status.configure(text=f"Fondo: {Path(path).name}")

    def add_components(self):
        paths=filedialog.askopenfilenames(title="Añadir componentes",filetypes=IMAGE_TYPES)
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
    """Editor visual de escena con zoom/pan anclado al lienzo y piezas fotográficas."""
    def __init__(self, app):
        super().__init__(app)
        self.app=app
        self.title("Composición de escena")
        self.geometry("1500x900")
        self.minsize(1050,680)
        self.rows=tk.IntVar(value=18); self.cols=tk.IntVar(value=32)
        self.pieces=self._pieces()
        self.placed=[]
        self.occupied={}
        self.zoom=1.0; self.pan_x=0.0; self.pan_y=0.0
        self.fit=1.0; self.base_left=0; self.base_top=0
        self.drag=None; self._photos={}; self._thumbs=[]
        self.background_image=None; self.background_photo=None
        self.history=[]; self.redo_stack=[]
        self.columnconfigure(0,weight=1); self.rowconfigure(1,weight=1)
        controls=ttk.Frame(self,padding=7); controls.grid(row=0,column=0,sticky="ew")
        ttk.Button(controls,text="↶ Deshacer",command=self.undo).pack(side="left",padx=2)
        ttk.Button(controls,text="↷ Rehacer",command=self.redo).pack(side="left",padx=2)
        ttk.Button(controls,text="−",width=3,command=lambda:self.zoom_at(-1)).pack(side="left",padx=(12,2))
        ttk.Button(controls,text="+",width=3,command=lambda:self.zoom_at(1)).pack(side="left",padx=2)
        ttk.Button(controls,text="Ajustar vista",command=self.fit_view).pack(side="left",padx=3)
        ttk.Label(controls,text="Cuadrícula").pack(side="left",padx=(16,4))
        ttk.Label(controls,text="Filas").pack(side="left")
        ttk.Spinbox(controls,from_=6,to=80,textvariable=self.rows,width=4,command=self.redraw).pack(side="left",padx=3)
        ttk.Label(controls,text="Columnas").pack(side="left")
        ttk.Spinbox(controls,from_=8,to=120,textvariable=self.cols,width=4,command=self.redraw).pack(side="left",padx=3)
        ttk.Label(controls,text="Ruleta: zoom · Arrastra el lienzo: mover · Arrastra una pieza: colocar/mover",foreground="#536273").pack(side="right",padx=10)
        body=ttk.Frame(self); body.grid(row=1,column=0,sticky="nsew")
        body.columnconfigure(0,weight=1); body.rowconfigure(0,weight=1)
        self.canvas=tk.Canvas(body,bg="#20242a",highlightthickness=0,cursor="fleur")
        self.canvas.grid(row=0,column=0,sticky="nsew")
        panel=ttk.Frame(body,padding=7,width=245); panel.grid(row=0,column=1,sticky="ns"); panel.grid_propagate(False)
        ttk.Label(panel,text="PIEZAS DISPONIBLES",font=("Segoe UI",10,"bold")).pack(anchor="w",pady=(0,4))
        ttk.Label(panel,text="Arrastra la pose o el componente al escenario",wraplength=220,foreground="#64748b").pack(anchor="w",pady=(0,8))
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
        ttk.Button(footer,text="Cancelar",command=self.destroy).pack(side="right",padx=6)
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
            self.placed=[dict(x) for x in saved.get("pieces",[]) if any(p["id"]==x.get("id") for p in self.pieces)]
            self.zoom=saved.get("zoom",1.0); self.pan_x=saved.get("pan_x",0.0); self.pan_y=saved.get("pan_y",0.0)
        self.after(180,self.load_background)

    def _pieces(self):
        result=[]
        for i,p in enumerate(self.app.people):
            if p.get("pose"):
                result.append({"id":f"person_{i+1}","label":f"PERSONA {i+1}","kind":"person","path":p["pose"],"identity":p.get("identity")})
        for i,path in enumerate(self.app.components):
            result.append({"id":f"component_{i+1}","label":f"COMPONENTE {i+1}","kind":"component","path":path})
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
                for path,caption,draggable in ((p.get("identity"),"IDENTIDAD",False),(p["path"],"POSE · ARRASTRA",True)):
                    tile=ttk.Frame(refs); tile.pack(side="left",expand=True,fill="x",padx=2)
                    try:
                        im=self._open_image(path) if path else None
                        if im:
                            im.thumbnail((96,82),Image.Resampling.LANCZOS)
                            photo=ImageTk.PhotoImage(im); self._thumbs.append(photo)
                            pic=ttk.Label(tile,image=photo); pic.pack(anchor="center")
                        else:
                            ttk.Label(tile,text="Sin foto",width=12,anchor="center").pack(pady=25)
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
                    ttk.Label(card,text=f"No se puede mostrar\\n{Path(p['path']).name}",wraplength=185).pack()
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
        w=self.background_image.width*scale; h=self.background_image.height*scale
        left=(cw-w)/2+self.pan_x; top=(ch-h)/2+self.pan_y
        self.base_left,self.base_top=left,top
        return scale,w,h,left,top

    def redraw(self):
        if not self.winfo_exists(): return
        self.canvas.delete("all")
        if self.background_image is None: return
        scale,w,h,left,top=self._view_geometry()
        cap=min(1.0,2600/max(w,h))
        actual=scale*cap
        display=self.background_image.resize((max(1,int(self.background_image.width*actual)),max(1,int(self.background_image.height*actual))),Image.Resampling.LANCZOS)
        self.background_photo=ImageTk.PhotoImage(display)
        self.canvas.create_image(left,top,image=self.background_photo,anchor="nw",tags=("background",))
        cellw=w/max(1,self.cols.get()); cellh=h/max(1,self.rows.get())
        for c in range(self.cols.get()+1):
            x=left+c*cellw
            self.canvas.create_line(x,top,x,top+h,fill="#ffffff",stipple="gray50",width=1,tags=("grid",))
        for r in range(self.rows.get()+1):
            y=top+r*cellh
            self.canvas.create_line(left,y,left+w,y,fill="#ffffff",stipple="gray50",width=1,tags=("grid",))
        self._photos={}
        for item in self.placed:
            x=left+item["x"]*cellw; y=top+item["y"]*cellh
            ww=max(1,int(item["w"]*cellw)); hh=max(1,int(item["h"]*cellh))
            piece=next((p for p in self.pieces if p["id"]==item["id"]),None)
            if piece:
                try:
                    im=self._open_image(piece["path"])
                    if item.get("rotation"): im=im.rotate(-item["rotation"],expand=True)
                    im.thumbnail((ww,hh),Image.Resampling.LANCZOS)
                    photo=ImageTk.PhotoImage(im); self._photos[item["id"]]=photo
                    self.canvas.create_image(x+ww/2,y+hh/2,image=photo,tags=("placed",item["id"]))
                except Exception: pass
            self.canvas.create_rectangle(x,y,x+ww,y+hh,outline="#ff8a65",width=2,tags=("placed",item["id"]))
            self.canvas.create_rectangle(x+ww-9,y+hh-9,x+ww+2,y+hh+2,fill="#ff8a65",outline="#ffffff",width=1,tags=("resize",item["id"]))
            self.canvas.create_rectangle(x,y-22,x+max(ww,80),y,fill="#102b40",outline="",tags=("placed",item["id"]))
            self.canvas.create_text(x+5,y-11,text=item["label"],anchor="w",fill="white",font=("Segoe UI",9,"bold"),tags=("placed",item["id"]))
        self.occupied={}
        for item in self.placed:
            for yy in range(item["y"],item["y"]+item["h"]):
                for xx in range(item["x"],item["x"]+item["w"]): self.occupied[(xx,yy)]=item["id"]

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
        self.drag={"mode":"new","piece":piece,"start":(event.x_root,event.y_root)}
    def drag_piece_motion(self,event):
        if self.drag and self.drag.get("mode")=="new":
            self.canvas.configure(cursor="hand2")
    def end_piece_drag(self,event):
        if not self.drag or self.drag.get("mode")!="new": return
        piece=self.drag["piece"]; self.drag=None
        x=self.canvas.winfo_pointerx()-self.canvas.winfo_rootx()
        y=self.canvas.winfo_pointery()-self.canvas.winfo_rooty()
        self._place_piece_at(piece,x,y)
        self.canvas.configure(cursor="fleur")

    def _place_piece_at(self,piece,x,y):
        if any(it["id"]==piece["id"] for it in self.placed): return
        scale,w,h,left,top=self._view_geometry()
        if not (left<=x<=left+w and top<=y<=top+h): return
        cellw=w/self.cols.get(); cellh=h/self.rows.get()
        pw=max(2,self.cols.get()//8); ph=max(2,self.rows.get()//5)
        gx=max(0,min(self.cols.get()-pw,round((x-left)/cellw-pw/2)))
        gy=max(0,min(self.rows.get()-ph,round((y-top)/cellh-ph/2)))
        item={"id":piece["id"],"label":piece["label"],"x":gx,"y":gy,"w":pw,"h":ph,"rotation":0}
        if self._free(item): self._snapshot(); self.placed.append(item); self.redraw()
        else: messagebox.showwarning("Celda ocupada","Ese espacio ya está ocupado. Prueba en otra zona.",parent=self)

    def _free(self,item,ignore=None):
        return item["x"]>=0 and item["y"]>=0 and item["x"]+item["w"]<=self.cols.get() and item["y"]+item["h"]<=self.rows.get() and all(self.occupied.get((x,y)) in (None,ignore) for y in range(item["y"],item["y"]+item["h"]) for x in range(item["x"],item["x"]+item["w"]))

    def on_press(self,event):
        tags=self.canvas.gettags("current")
        resize_id=next((t for t in tags if t.startswith(("person_","component_"))),None) if "resize" in tags else None
        if resize_id:
            item=next((z for z in self.placed if z["id"]==resize_id),None)
            if item:
                self._snapshot()
                self.drag={"mode":"resize","item":item,"sx":event.x,"sy":event.y,"ow":item["w"],"oh":item["h"]}
            return
        pid=next((t for t in tags if t.startswith(("person_","component_"))),None)
        if pid:
            item=next((z for z in self.placed if z["id"]==pid),None)
            if item:
                self._snapshot()
                self.drag={"mode":"move","item":item,"sx":event.x,"sy":event.y,"ox":item["x"],"oy":item["y"]}
        else:
            self.drag={"mode":"pan","sx":event.x,"sy":event.y,"px":self.pan_x,"py":self.pan_y}

    def on_motion(self,event):
        if not self.drag: return
        if self.drag["mode"]=="pan":
            self.pan_x=self.drag["px"]+event.x-self.drag["sx"]
            self.pan_y=self.drag["py"]+event.y-self.drag["sy"]
            self.redraw(); return
        if self.drag["mode"]=="resize":
            item=self.drag["item"]
            scale,w,h,left,top=self._view_geometry()
            cw=w/self.cols.get(); ch=h/self.rows.get()
            nw=max(1,min(self.cols.get()-item["x"],self.drag["ow"]+round((event.x-self.drag["sx"])/cw)))
            nh=max(1,min(self.rows.get()-item["y"],self.drag["oh"]+round((event.y-self.drag["sy"])/ch)))
            trial={**item,"w":nw,"h":nh}
            if self._free(trial,ignore=item["id"]):
                item["w"],item["h"]=nw,nh
                self.redraw()
            return
        item=self.drag["item"]
        scale,w,h,left,top=self._view_geometry()
        cw=w/self.cols.get(); ch=h/self.rows.get()
        nx=max(0,min(self.cols.get()-item["w"],self.drag["ox"]+round((event.x-self.drag["sx"])/cw)))
        ny=max(0,min(self.rows.get()-item["h"],self.drag["oy"]+round((event.y-self.drag["sy"])/ch)))
        trial={**item,"x":nx,"y":ny}
        if self._free(trial,ignore=item["id"]):
            item["x"],item["y"]=nx,ny
            self.redraw()

    def on_release(self,event):
        self.drag=None

    def rotate(self,event):
        tags=self.canvas.gettags("current")
        pid=next((t for t in tags if t.startswith(("person_","component_"))),None)
        item=next((z for z in self.placed if z["id"]==pid),None)
        if item:
            self._snapshot()
            old=(item["w"],item["h"],item["rotation"])
            item["w"],item["h"]=item["h"],item["w"]; item["rotation"]=(item["rotation"]+90)%360
            if self._free(item,ignore=item["id"]): self.redraw()
            else: item["w"],item["h"],item["rotation"]=old; self.redraw()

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

    def save(self):
        layout={"rows":self.rows.get(),"cols":self.cols.get(),"pieces":self.placed,"zoom":self.zoom,"pan_x":self.pan_x,"pan_y":self.pan_y}
        self.app.saved_layout=layout
        self.app.compose_button.configure(text="Editar composición",command=self.app.open_composition)
        self.app.status.configure(text=f"Composición guardada: {len(self.placed)} piezas colocadas.")
        self.destroy()
