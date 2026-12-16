"""Diálogo de recorte de fotografías con zoom y selección."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk

class HairCropDialog:
    """Recorte con zoom y selección rectangular, siguiendo el comportamiento de Cambiador."""
    def __init__(self,parent,image,slot_label="referencia",allow_full_image=False):
        self.image=image.copy(); self.result=None; self.scale=min(850/image.width,570/image.height,1.0)
        self.start=None; self.rect=None; self.photo=None; self._pan_origin=None
        self.closed_by_window=False
        self.win=tk.Toplevel(parent); self.win.title(f"Seleccionar zona de {slot_label}")
        self.win.protocol("WM_DELETE_WINDOW",self._close_from_titlebar)
        self.win.geometry("1000x760"); self.win.minsize(600,450); self.win.transient(parent)
        try: self.win.state("zoomed")
        except tk.TclError: pass
        self.win.grab_set()
        ttk.Label(self.win,text="Rueda: zoom · Botón derecho o rueda pulsada: desplazar · Botón izquierdo: marcar el recorte.").pack(pady=(10,5))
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
        self.canvas.bind("<ButtonPress-1>",self.begin)
        self.canvas.bind("<B1-Motion>",self.drag)
        self.canvas.bind("<ButtonRelease-1>",self.finish)
        self.canvas.bind("<MouseWheel>",self._wheel_zoom)
        self.canvas.bind("<Button-4>",lambda event:self.zoom_at(1.2,event))
        self.canvas.bind("<Button-5>",lambda event:self.zoom_at(1/1.2,event))
        self.canvas.bind("<ButtonPress-2>",self._pan_begin)
        self.canvas.bind("<B2-Motion>",self._pan_drag)
        self.canvas.bind("<ButtonRelease-2>",self._pan_end)
        self.canvas.bind("<ButtonPress-3>",self._pan_begin)
        self.canvas.bind("<B3-Motion>",self._pan_drag)
        self.canvas.bind("<ButtonRelease-3>",self._pan_end)
        self.draw()
        self.win.bind("<Escape>",lambda _e:self._close_from_titlebar())
        parent.wait_window(self.win)
    def _close_from_titlebar(self):
        self.closed_by_window=True
        self.win.destroy()

    def draw(self):
        w=max(1,int(self.image.width*self.scale)); h=max(1,int(self.image.height*self.scale))
        self.photo=ImageTk.PhotoImage(self.image.resize((w,h),Image.Resampling.LANCZOS))
        self.canvas.delete("all"); self.canvas.create_image(0,0,anchor="nw",image=self.photo,tags="photo")
        self.canvas.configure(scrollregion=(0,0,w,h)); self.rect=None
    def fit(self):
        self.scale=min(850/self.image.width,570/self.image.height,1.0); self.draw()
    def zoom(self,factor):
        self.scale=max(.1,min(5.0,self.scale*factor)); self.draw()

    def _wheel_zoom(self,event):
        self.zoom_at(1.2 if event.delta>0 else 1/1.2,event)
        return "break"

    def zoom_at(self,factor,event):
        old_w=max(1,int(self.image.width*self.scale))
        old_h=max(1,int(self.image.height*self.scale))
        image_x=self.canvas.canvasx(event.x)/old_w
        image_y=self.canvas.canvasy(event.y)/old_h
        self.scale=max(.1,min(5.0,self.scale*factor))
        self.draw()
        new_w=max(1,int(self.image.width*self.scale))
        new_h=max(1,int(self.image.height*self.scale))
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
