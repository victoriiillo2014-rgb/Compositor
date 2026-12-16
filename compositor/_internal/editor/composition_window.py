"""Editor visual de composición y colocación de piezas."""
from __future__ import annotations
import json
import math
import os
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from PIL import Image, ImageGrab, ImageOps, ImageTk

class CompositionWindow(tk.Frame):
    """Editor visual de escena con zoom/pan anclado al lienzo y piezas fotográficas."""
    def __init__(self, app):
        super().__init__(app)
        self.app=app
        self.app.title(f"Compositor {self.app.app_version}")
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
        ttk.Label(panel,text="Arrastra la persona (sus fotos de identidad) o el componente al escenario",wraplength=220,foreground="#64748b").pack(anchor="w",pady=(0,8))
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
        self.app.title(f"Compositor {self.app.app_version}")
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
        self.app.title(f"Compositor {self.app.app_version}")
        self.app._build()
        self.app._persist_state()
        self.app.status.configure(text=f"Composición guardada: {count} piezas colocadas. Puedes volver a editarla.")
