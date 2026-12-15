"""Selector reutilizable de zonas para espejos, manos/pies e interacciones."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk

class MirrorSelectionDialog:
    """Permite marcar varias zonas de espejo sobre la fotografía completa."""
    def __init__(self,parent,image,initial_zones=None,zone_label="Espejo",window_title=None,help_text=None,allow_empty=False):
        self.zone_label=zone_label
        self.allow_empty=allow_empty
        self.image=image.convert("RGB").copy()
        self.zones=[dict(zone) for zone in (initial_zones or [])]
        self.result=None
        self.scale=min(900/self.image.width,570/self.image.height,1.0)
        self.start=None; self.rect=None; self.photo=None; self._pan_origin=None; self._mark_mode=False
        self.win=tk.Toplevel(parent); self.win.title(window_title or "Marcar zonas de espejo")
        self.win.geometry("1080x790"); self.win.minsize(650,480); self.win.transient(parent)
        try: self.win.state("zoomed")
        except tk.TclError: pass
        mark_action = ("Marcar espejos" if zone_label.lower()=="espejo" else
                       "Marcar manos y pies" if "mano" in zone_label.lower() else
                       "Marcar interacciones")
        self.mark_action=mark_action
        selection_help = (
            (help_text or "Puedes señalar varias zonas en la misma fotografía.") + "\n"
            + "Modo inicial: arrastra con el botón izquierdo para mover la fotografía. "
            + "Pulsa «" + mark_action + "» para dibujar una zona. Después de cada zona volverás automáticamente al modo movimiento. "
            + "Rueda del ratón: acercar/alejar."
        )
        if zone_label.lower()=="espejo":
            selection_help += "\nIMPORTANTE: Elige solo los espejos, no las partes reales que reflejan."
        selection_help += "\nTambién puedes desplazar con el botón derecho o la rueda pulsada."
        ttk.Label(self.win,text=selection_help,wraplength=900,justify="center").pack(pady=(10,5))
        tools=ttk.Frame(self.win); tools.pack(fill="x",padx=10)
        ttk.Button(tools,text="−",width=4,command=lambda:self.zoom(0.8)).pack(side="left")
        ttk.Button(tools,text="+",width=4,command=lambda:self.zoom(1.25)).pack(side="left",padx=4)
        ttk.Button(tools,text="Ajustar",command=self.fit).pack(side="left",padx=4)
        self.mark_button=ttk.Button(tools,text=self.mark_action,command=self.toggle_mark_mode)
        self.mark_button.pack(side="left",padx=(12,3))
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
        self.canvas.bind("<MouseWheel>",self._wheel_zoom)
        self.canvas.bind("<Button-4>",lambda _e:self.zoom_at(1.2,_e))
        self.canvas.bind("<Button-5>",lambda _e:self.zoom_at(1/1.2,_e))
        self.canvas.bind("<ButtonPress-2>",self._pan_begin)
        self.canvas.bind("<B2-Motion>",self._pan_drag)
        self.canvas.bind("<ButtonRelease-2>",self._pan_end)
        self.canvas.bind("<ButtonPress-3>",self._pan_begin)
        self.canvas.bind("<B3-Motion>",self._pan_drag)
        self.canvas.bind("<ButtonRelease-3>",self._pan_end)
        self.draw()
        self.win.bind("<Escape>",lambda _e:self.win.destroy())
        parent.wait_window(self.win)
    def _count_text(self):
        return f"{len(self.zones)} zona(s) marcada(s)"
    def toggle_mark_mode(self):
        self._mark_mode=not self._mark_mode
        self.mark_button.configure(text=("Cancelar marcado" if self._mark_mode else self.mark_action))
        self.canvas.configure(cursor=("crosshair" if self._mark_mode else ""))
        return "break"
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
        self.canvas.xview_moveto(0); self.canvas.yview_moveto(0)
    def zoom(self,factor):
        self.scale=max(.1,min(5.0,self.scale*factor)); self.draw()
    def _wheel_zoom(self,event):
        self.zoom_at(1.2 if event.delta>0 else 1/1.2,event)
        return "break"
    def zoom_at(self,factor,event):
        old_w=max(1,int(self.image.width*self.scale)); old_h=max(1,int(self.image.height*self.scale))
        image_x=self.canvas.canvasx(event.x)/old_w; image_y=self.canvas.canvasy(event.y)/old_h
        self.scale=max(.1,min(5.0,self.scale*factor)); self.draw()
        new_w=max(1,int(self.image.width*self.scale)); new_h=max(1,int(self.image.height*self.scale))
        self.canvas.xview_moveto(max(0,min(1,(image_x*new_w-event.x)/new_w)))
        self.canvas.yview_moveto(max(0,min(1,(image_y*new_h-event.y)/new_h)))
    def _pan_begin(self,event):
        self.canvas.scan_mark(event.x,event.y)
        self._pan_origin=True
        self.canvas.configure(cursor="fleur")
        return "break"
    def _pan_drag(self,event):
        if not self._pan_origin:return "break"
        self.canvas.scan_dragto(event.x,event.y,gain=1)
        return "break"
    def _pan_end(self,_event):
        self._pan_origin=None
        self.canvas.configure(cursor="")
        return "break"
    def begin(self,event):
        if not self._mark_mode:
            return self._pan_begin(event)
        x,y=self.canvas.canvasx(event.x),self.canvas.canvasy(event.y)
        self.start=(x,y)
        if self.rect: self.canvas.delete(self.rect)
        self.rect=self.canvas.create_rectangle(x,y,x,y,outline="#ffff00",width=3,dash=(5,3))
        return "break"
    def drag(self,event):
        if self._pan_origin:
            return self._pan_drag(event)
        if self._mark_mode and self.start and self.rect:
            x,y=self.canvas.canvasx(event.x),self.canvas.canvasy(event.y)
            self.canvas.coords(self.rect,self.start[0],self.start[1],x,y)
        return "break"
    def finish(self,event):
        if self._pan_origin:
            return self._pan_end(event)
        if not self._mark_mode or not self.start or not self.rect:return "break"
        x1,y1,x2,y2=self.canvas.coords(self.rect)
        left,right=sorted((x1,x2)); top,bottom=sorted((y1,y2))
        width=max(1,int(self.image.width*self.scale)); height=max(1,int(self.image.height*self.scale))
        left=max(0,min(width,left)); right=max(0,min(width,right))
        top=max(0,min(height,top)); bottom=max(0,min(height,bottom))
        if right-left>=10 and bottom-top>=10:
            self.zones.append({"x":left/width,"y":top/height,"w":(right-left)/width,"h":(bottom-top)/height})
        self.start=None
        self._mark_mode=False
        self.mark_button.configure(text=self.mark_action)
        self.canvas.configure(cursor="")
        self.draw()
        return "break"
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
