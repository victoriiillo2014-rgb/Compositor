"""Actualizador transaccional de Compositor (prototipo para pruebas)."""
from __future__ import annotations
import hashlib, json, os, queue, shutil, subprocess, sys, tempfile, threading, time, urllib.request, zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

REPO = "victoriiillo2014-rgb/Compositor"
MANIFEST_URL = f"https://github.com/{REPO}/releases/download/latest/manifest.json"
UPDATER_VERSION = "0.2.0"
CONFIG_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Compositor" / "Actualizador"
CONFIG_FILE = CONFIG_DIR / "config.json"
STATE_FILE = CONFIG_DIR / "pending.json"
RECOVERY_NAME = "Actualizador_Recuperacion"
MARKER = "actualziacon exitosa.txt"
APP_EXE_NAME = "Compositor.exe"
MODULE_PREFIX = "compositor/"

def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def https_request(url):
    if not isinstance(url, str) or not url.lower().startswith("https://"):
        raise ValueError("Solo se permiten direcciones HTTPS.")
    req = urllib.request.Request(url, headers={"User-Agent":"Compositor-Updater/0.2", "Cache-Control":"no-cache, no-store"})
    return urllib.request.urlopen(req, timeout=60)

def download_file(url, destination, expected_sha=None, expected_size=None, progress=None):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with https_request(url) as response, destination.open("wb") as out:
        if not response.geturl().lower().startswith("https://"):
            raise ValueError("La descarga redirigió fuera de HTTPS.")
        total = int(response.headers.get("Content-Length") or expected_size or 0)
        received = 0
        while True:
            block = response.read(256 * 1024)
            if not block: break
            out.write(block); received += len(block)
            if progress: progress(received, total)
    if expected_size is not None and destination.stat().st_size != expected_size:
        raise ValueError("El tamaño descargado no coincide con el manifiesto.")
    if expected_sha and sha256(destination).lower() != expected_sha.lower():
        raise ValueError("El SHA-256 descargado no coincide con el manifiesto.")
    return destination

def manifest():
    with https_request(MANIFEST_URL) as response:
        data = response.read()
        if not response.geturl().lower().startswith("https://"): raise ValueError("Manifiesto no HTTPS.")
    return json.loads(data.decode("utf-8-sig"))

def locate(exe):
    exe = Path(exe).expanduser().resolve()
    if not exe.is_file() or exe.name.casefold() != APP_EXE_NAME.casefold():
        raise FileNotFoundError("Selecciona Compositor.exe.")
    root = exe.parent
    modules = next((p.resolve() for p in (root/"_internal"/"compositor", root/"compositor") if p.is_dir()), None)
    if modules is None: raise FileNotFoundError("No encuentro la carpeta de módulos compositor.")
    return exe, modules, root

def target_path(raw, modules, root):
    if not isinstance(raw, str) or not raw or "\\ " in raw or "\\\\" in raw or "\x00" in raw:
        raise ValueError(f"Ruta de archivo no válida: {raw!r}")
    if raw in (APP_EXE_NAME, MARKER):
        return root / raw
    p = PurePosixPath(raw)
    if p.is_absolute() or ".." in p.parts or ":" in raw or not raw.startswith(MODULE_PREFIX) or len(p.parts)<2:
        raise ValueError(f"El manifiesto intenta acceder a una ruta no permitida: {raw}")
    result = modules.joinpath(*p.parts[1:]).resolve()
    if not result.is_relative_to(modules.resolve()): raise ValueError("Ruta fuera de módulos.")
    # Solo se permite actualizar el código de aplicación, nunca datos/modelos/configuración.
    if any(part.casefold() in {"modelos","models","datos","data","config","configuracion","fotos","outputs","salidas"} for part in p.parts):
        raise ValueError(f"Ruta de datos personales excluida: {raw}")
    return result

def version_key(v):
    try: return tuple(int(x) for x in str(v).split("."))
    except Exception: return (0,)

def validate_files(m, modules, root):
    if m.get("repository") != REPO: raise ValueError("El manifiesto pertenece a otro repositorio.")
    items=m.get("files")
    if not isinstance(items,list) or not items: raise ValueError("Manifiesto sin archivos.")
    result={}
    for item in items:
        if not isinstance(item,dict): raise ValueError("Entrada de manifiesto incorrecta.")
        name=item.get("path"); digest=item.get("sha256"); size=item.get("size")
        target_path(name,modules,root)
        if name in result: raise ValueError("Archivo duplicado en manifiesto.")
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdefABCDEF" for c in digest): raise ValueError(f"SHA inválido: {name}")
        if not isinstance(size,int) or size<0: raise ValueError(f"Tamaño inválido: {name}")
        result[name]=(digest,size)
    if MARKER not in result: raise ValueError(f"Falta el marcador obligatorio {MARKER}.")
    return result

def extract_checked(archive, staging, expected):
    staging.mkdir(parents=True,exist_ok=True)
    found=set()
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir(): continue
            name=PurePosixPath(info.filename).as_posix()
            if name in found: raise ValueError("ZIP con archivos duplicados.")
            found.add(name)
            if ((info.external_attr>>16)&0o170000)==0o120000: raise ValueError("ZIP con enlace simbólico no permitido.")
            target_path(name, staging/"compositor", staging)
            out=staging.joinpath(*PurePosixPath(name).parts)
            out.parent.mkdir(parents=True,exist_ok=True)
            with z.open(info) as src, out.open("wb") as dst: shutil.copyfileobj(src,dst)
    if found != set(expected): raise ValueError("El contenido del ZIP no coincide con el manifiesto.")
    for name,(digest,size) in expected.items():
        p=staging.joinpath(*PurePosixPath(name).parts)
        if not p.is_file() or p.stat().st_size!=size or sha256(p).lower()!=digest.lower():
            raise ValueError(f"Archivo staged no verificado: {name}")

def write_json_atomic(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    os.replace(tmp,path)

def make_backup(root, modules, expected, recovery, progress=None):
    recovery.mkdir(parents=True,exist_ok=False)
    records=[]
    for i,name in enumerate(sorted(expected),1):
        if progress: progress("Creando copia de seguridad",i,len(expected))
        target=target_path(name,modules,root)
        existed=target.is_file()
        rel=PurePosixPath(name)
        saved=recovery/"files"
        if existed:
            saved=saved.joinpath(*rel.parts)
            saved.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(target,saved)
            digest=sha256(saved)
        else: digest=None
        records.append({"path":name,"existed":existed,"backup_sha256":digest})
    write_json_atomic(recovery/"backup.json",{"created":datetime.now(timezone.utc).isoformat(),"records":records})
    return records

def restore_backup(root, modules, recovery, report):
    meta=json.loads((recovery/"backup.json").read_text(encoding="utf-8"))
    records=meta.get("records",[])
    for i,rec in enumerate(records,1):
        name=rec["path"]; target=target_path(name,modules,root)
        report("Restaurando archivos",i,len(records),name)
        saved=recovery/"files"
        saved=saved.joinpath(*PurePosixPath(name).parts)
        if rec["existed"]:
            if not saved.is_file() or sha256(saved).lower()!=str(rec["backup_sha256"]).lower():
                raise RuntimeError(f"La copia de {name} no supera la verificación.")
            target.parent.mkdir(parents=True,exist_ok=True)
            temp=target.with_name(target.name+".restore_tmp")
            shutil.copy2(saved,temp); os.replace(temp,target)
        else:
            target.unlink(missing_ok=True)
    shutil.rmtree(recovery)
    return "Versión anterior restaurada correctamente."

def app_update(exe, report, progress):
    app,modules,root=locate(exe)
    recovery_base=CONFIG_DIR/RECOVERY_NAME
    recovery=recovery_base/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+str(os.getpid()))
    lock=root/".compositor_update.lock"
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY); os.close(fd)
    except FileExistsError: raise RuntimeError("Ya hay otra actualización en curso.")
    try:
        report("Conectando al repositorio",1,7,"")
        m=manifest()
        report("Comprobando si hay nueva versión",2,7,str(m.get("version","")))
        files=validate_files(m,modules,root)
        version=m.get("version")
        try: installed_version=json.loads((root/"version.json").read_text(encoding="utf-8")).get("version")
        except Exception: installed_version=None
        if installed_version==version:
            intact=True
            for name,(expected_sha,expected_size) in files.items():
                target=target_path(name,modules,root)
                if not target.is_file() or target.stat().st_size!=expected_size or sha256(target).lower()!=expected_sha.lower():
                    intact=False; break
            if intact: return "ALREADY:"+str(version)
        package=m.get("package",{})
        url=package.get("url"); digest=package.get("sha256"); size=package.get("size")
        if not isinstance(url,str) or not url.startswith("https://") or not isinstance(size,int) or size<=0:
            raise ValueError("Paquete de actualización no válido.")
        with tempfile.TemporaryDirectory(prefix="compositor-v2-") as tmp:
            work=Path(tmp); archive=work/"update.zip"
            report("Descargando actualización",3,7,"")
            download_file(url,archive,digest,size,lambda n,t:progress("Descargando",n,t))
            report("Detectando archivos que deben reemplazarse",4,7,f"{len(files)} archivos")
            staging=work/"staging"
            extract_checked(archive,staging,files)
            report("Creando copia de seguridad",5,7,"")
            records=make_backup(root,modules,files,recovery,progress)
            write_json_atomic(STATE_FILE,{"kind":"app","root":str(root),"recovery":str(recovery),"version":m.get("version")})
            try:
                for i,name in enumerate(sorted(files),1):
                    report("Instalando nuevos archivos",6,7,f"{i}/{len(files)} · {name}")
                    target=target_path(name,modules,root)
                    src=staging.joinpath(*PurePosixPath(name).parts)
                    target.parent.mkdir(parents=True,exist_ok=True)
                    temp=target.with_name(target.name+".update_tmp")
                    shutil.copy2(src,temp); os.replace(temp,target)
                report("Verificando instalación",7,7,"")
                for i,(name,(expected_sha,expected_size)) in enumerate(files.items(),1):
                    target=target_path(name,modules,root)
                    if not target.is_file() or target.stat().st_size!=expected_size or sha256(target).lower()!=expected_sha.lower():
                        raise RuntimeError(f"Verificación fallida: {name}")
                    progress("Verificando archivos",i,len(files))
            except Exception:
                report("La instalación falló; la copia se conserva para recuperación",6,7,"")
                raise
            write_json_atomic(root/"version.json",{"version":m.get("version"),"updated_at":datetime.now().astimezone().isoformat(timespec="seconds")})
            shutil.rmtree(recovery,ignore_errors=True)
            STATE_FILE.unlink(missing_ok=True)
            return "OK"
    finally:
        lock.unlink(missing_ok=True)

def updater_update(report, progress):
    if not getattr(sys,"frozen",False): return "El modo de actualización del actualizador se probará en el ejecutable portable."
    m=manifest(); info=m.get("updater",{})
    newver=info.get("version")
    if not isinstance(newver,str) or version_key(newver)<=version_key(UPDATER_VERSION):
        return f"El actualizador ya está en la versión {UPDATER_VERSION}."
    url=info.get("url"); digest=info.get("sha256"); size=info.get("size")
    if not isinstance(url,str) or not url.startswith("https://") or not isinstance(size,int): raise ValueError("Paquete del actualizador no válido.")
    current=Path(sys.executable).resolve().parent
    work=Path(tempfile.mkdtemp(prefix="compositor-updater-new-"))
    try:
        archive=work/"updater.zip"
        report("Descargando actualización del actualizador",3,7,"")
        download_file(url,archive,digest,size,lambda n,t:progress("Descargando",n,t))
        extracted=work/"extract"; extracted.mkdir()
        with zipfile.ZipFile(archive) as z:
            for info2 in z.infolist():
                p=PurePosixPath(info2.filename)
                if p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0]!="Actualizador":
                    raise ValueError("El ZIP contiene rutas no permitidas.")
                if ((info2.external_attr>>16)&0o170000)==0o120000: raise ValueError("ZIP con enlace no permitido.")
            z.extractall(extracted)
        newdir=extracted/"Actualizador"
        if not (newdir/"Actualizador.exe").is_file() or not (newdir/"_internal").is_dir():
            raise ValueError("Paquete portable incompleto.")
        backup=current.with_name(current.name+".recovery")
        if backup.exists(): raise RuntimeError("Existe una recuperación pendiente del actualizador; restaura antes de continuar.")
        helper=current.parent/"reemplazar_actualizador.cmd"
        state={"kind":"updater","current":str(current),"new":str(newdir),"backup":str(backup),"version":newver,"archive_work":str(work)}
        write_json_atomic(STATE_FILE,state)
        # Helper CMD visible. El principal recibe orden de cierre mediante evento de archivo y se cierra por sí mismo.
        close_signal=CONFIG_DIR/"close_updater.signal"
        close_signal.unlink(missing_ok=True)
        cmd='@echo off\r\nsetlocal\r\nchcp 65001 >nul\r\necho Actualizador auxiliar: esperando cierre limpio...\r\n'
        cmd+=f'echo close>"{close_signal}"\r\n'
        pid=os.getpid()
        cmd+=f'for /l %%i in (1,1,120) do (tasklist /FI "PID eq {pid}" /NH | find "{pid}" >nul || goto waitdone\r\n timeout /t 1 /nobreak >nul)\r\n'
        cmd+=':waitdone\r\n'
        cmd+=f'if exist "{backup}" (echo ERROR: existe copia previa & pause & exit /b 2)\r\n'
        cmd+=f'move "{current}" "{backup}" || (echo ERROR: no se pudo crear copia & pause & exit /b 3)\r\n'
        cmd+=f'move "{newdir}" "{current}" || (echo ERROR: no se pudo instalar; restaurando & move "{backup}" "{current}" & pause & exit /b 4)\r\n'
        cmd+=f'start "" "{current / "Actualizador.exe"}" --resume-updater\r\n'
        cmd+=f'if not exist "{current / "Actualizador.exe"}" (echo ERROR: no se encuentra el nuevo ejecutable & pause & exit /b 5)\r\n'
        cmd+='timeout /t 3 /nobreak >nul\r\n'
        cmd+='tasklist /FI "IMAGENAME eq Actualizador.exe" /NH | find /I "Actualizador.exe" >nul || (echo ERROR: el nuevo actualizador no se mantuvo abierto; restaurando la copia & move "'+str(current)+'" "'+str(current)+'.failed" & move "'+str(backup)+'" "'+str(current)+'" & start "" "'+str(current / "Actualizador.exe")+'" & pause & exit /b 6)\r\n'
        cmd+='echo Reemplazo terminado; el nuevo actualizador reanudara la verificacion.\r\n'
        cmd+='exit /b 0\r\n'
        helper.write_text(cmd,encoding="utf-8")
        subprocess.Popen(["cmd.exe","/c",str(helper)],creationflags=getattr(subprocess,"CREATE_NEW_CONSOLE",0),close_fds=True)
        return "HANDOFF"
    except Exception:
        shutil.rmtree(work,ignore_errors=True)
        raise

class Updater:
    def __init__(self,root):
        self.root=root; self.q=queue.Queue(); root.title("Actualizador de Compositor")
        root.geometry("690x500"); root.minsize(650,470); root.resizable(False,False)
        try: saved=json.loads(CONFIG_FILE.read_text(encoding="utf-8")); initial=saved.get("exe_path","")
        except Exception: initial=""
        self.exe=tk.StringVar(value=initial); self.mode=tk.StringVar(value="app")
        ttk.Label(root,text="Actualizador de Compositor",font=("Segoe UI",17,"bold")).pack(anchor="w",padx=24,pady=(20,5))
        ttk.Label(root,text="Elige qué componente actualizar. Los datos personales y Modelos quedan excluidos.").pack(anchor="w",padx=24,pady=(0,12))
        ttk.Separator(root).pack(fill="x",padx=24,pady=8)
        ttk.Radiobutton(root,text="Actualizar solo Compositor",variable=self.mode,value="app").pack(anchor="w",padx=28,pady=4)
        ttk.Radiobutton(root,text="Actualizar solo Actualizador",variable=self.mode,value="updater").pack(anchor="w",padx=28,pady=4)
        ttk.Label(root,text="Ubicación de Compositor.exe:").pack(anchor="w",padx=24,pady=(14,3))
        row=ttk.Frame(root); row.pack(fill="x",padx=24)
        ttk.Entry(row,textvariable=self.exe).pack(side="left",fill="x",expand=True)
        ttk.Button(row,text="Buscar…",command=self.browse).pack(side="left",padx=(8,0))
        self.stage=tk.StringVar(value="Preparado")
        ttk.Label(root,textvariable=self.stage,wraplength=620).pack(anchor="w",padx=24,pady=(18,4))
        self.overall=ttk.Progressbar(root,maximum=7,mode="determinate"); self.overall.pack(fill="x",padx=24)
        self.detail=tk.StringVar(value="")
        ttk.Label(root,textvariable=self.detail).pack(anchor="w",padx=24,pady=(8,2))
        self.files=ttk.Progressbar(root,maximum=100,mode="determinate"); self.files.pack(fill="x",padx=24)
        buttons=ttk.Frame(root); buttons.pack(fill="x",padx=24,pady=14)
        self.runbtn=ttk.Button(buttons,text="Iniciar",command=self.start); self.runbtn.pack(side="left")
        self.restorebtn=ttk.Button(buttons,text="Recuperar versión anterior",command=self.restore)
        if self.recovery_available(): self.restorebtn.pack(side="left",padx=8)
        ttk.Button(buttons,text="Cerrar",command=root.destroy).pack(side="right")
        root.after(100,self.poll)
        root.after(150,self.check_close_signal)
        if len(sys.argv)>1 and sys.argv[1]=="--resume-updater": self.resume_updater()

    def check_close_signal(self):
        signal=CONFIG_DIR/"close_updater.signal"
        if signal.exists():
            signal.unlink(missing_ok=True)
            self.root.destroy()
            return
        self.root.after(150,self.check_close_signal)
    def recovery_available(self):
        try:
            state=json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if state.get("kind")=="app": return Path(state.get("recovery","")) .joinpath("backup.json").is_file()
            if state.get("kind")=="updater": return Path(state.get("backup","" )).exists() or Path(state.get("current","" )).exists()
            return False
        except Exception: return False
    def browse(self):
        p=filedialog.askopenfilename(title="Selecciona Compositor.exe",filetypes=[("Compositor","Compositor.exe"),("Ejecutables","*.exe")])
        if p:
            self.exe.set(p)
            CONFIG_DIR.mkdir(parents=True,exist_ok=True); write_json_atomic(CONFIG_FILE,{"exe_path":p})
    def start(self):
        self.runbtn.config(state="disabled"); self.overall["value"]=0; self.files["value"]=0
        mode=self.mode.get()
        threading.Thread(target=self.worker,args=(mode,),daemon=True).start()
    def report(self,stage,current,total,detail):
        self.q.put(("stage",stage,current,total,detail))
    def progress(self,label,current,total):
        self.q.put(("progress",label,current,total))
    def worker(self,mode):
        try:
            if mode=="app":
                if not self.exe.get(): raise ValueError("Selecciona Compositor.exe.")
                result=app_update(self.exe.get(),self.report,self.progress)
                self.q.put(("done",result))
            else:
                result=updater_update(self.report,self.progress)
                self.q.put(("done",result))
        except Exception as e: self.q.put(("error",str(e)))
    def restore(self):
        try:
            state=json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if not messagebox.askyesno("Recuperar versión anterior","¿Restaurar los archivos de la versión anterior?"): return
            self.runbtn.config(state="disabled")
            if state.get("kind")=="updater":
                threading.Thread(target=self.restore_updater_worker,args=(state,),daemon=True).start()
                return
            app,modules,root=locate(Path(state["root"])/APP_EXE_NAME)
            recovery=Path(state["recovery"])
            threading.Thread(target=self.restore_worker,args=(root,modules,recovery),daemon=True).start()
        except Exception as e: messagebox.showerror("Recuperación",str(e))
    def restore_updater_worker(self,state):
        try:
            current=Path(state["current"]); backup=Path(state["backup"])
            if backup.exists():
                if current.exists(): shutil.rmtree(current)
                current.parent.mkdir(parents=True,exist_ok=True); os.replace(backup,current)
            elif not (current/"Actualizador.exe").is_file():
                raise RuntimeError("No se encuentra ni la copia anterior ni un actualizador válido.")
            shutil.rmtree(Path(state.get("archive_work","")),ignore_errors=True)
            STATE_FILE.unlink(missing_ok=True)
            self.q.put(("done","Versión anterior del actualizador restaurada correctamente."))
        except Exception as e: self.q.put(("error","No se pudo restaurar el actualizador. La copia se conserva.\\n"+str(e)))
    def restore_worker(self,root,modules,recovery):
        try:
            self.report("Restaurando versión anterior",1,1,"")
            result=restore_backup(root,modules,recovery,lambda label,i,total,name:self.progress(label,i,total))
            STATE_FILE.unlink(missing_ok=True)
            self.q.put(("done",result))
        except Exception as e: self.q.put(("error","No se pudo restaurar. La copia se conserva.\n"+str(e)))
    def poll(self):
        try:
            while True:
                item=self.q.get_nowait(); kind=item[0]
                if kind=="stage":
                    _,stage,current,total,detail=item; self.stage.set(stage); self.overall["maximum"]=max(1,total); self.overall["value"]=current; self.detail.set(detail)
                elif kind=="progress":
                    _,label,current,total=item; self.detail.set(f"{label}: {current:,} / {total:,}" if total else f"{label}: {current:,}")
                    self.files["maximum"]=max(1,total); self.files["value"]=current
                elif kind=="done":
                    self.runbtn.config(state="normal"); self.stage.set(item[1])
                    if item[1].startswith("ALREADY:"):
                        messagebox.showinfo("Actualizador",f"Compositor ya está actualizado ({item[1].split(':',1)[1]}). Los archivos están verificados.")
                    elif item[1]=="OK":
                        if messagebox.askyesno("Actualización exitosa","Actualización exitosa. ¿Deseas ejecutarlo ahora?"):
                            self.root.destroy()
                            p=Path(self.exe.get())
                            if p.is_file(): subprocess.Popen([str(p)],cwd=str(p.parent))
                    elif item[1]=="HANDOFF":
                        self.stage.set("Instalando nuevos archivos; el CMD auxiliar continuará el proceso.")
                        self.runbtn.config(state="disabled")
                    else: messagebox.showinfo("Actualizador",item[1])
                elif kind=="error":
                    self.runbtn.config(state="normal"); self.stage.set("La operación no terminó correctamente.")
                    if self.recovery_available() and not self.restorebtn.winfo_ismapped(): self.restorebtn.pack(side="left",padx=8)
                    messagebox.showerror("Actualizador",item[1])
        except queue.Empty: pass
        self.root.after(100,self.poll)
    def resume_updater(self):
        try:
            state=json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if state.get("kind")!="updater": return
            current=Path(state["current"]); backup=Path(state["backup"])
            exe=current/"Actualizador.exe"
            if not exe.is_file(): raise RuntimeError("No se encuentra el nuevo ejecutable.")
            # Se confirma que el nuevo proceso ya arrancó; la copia solo se elimina tras este punto.
            self.stage.set("Verificando actualización del actualizador…")
            if backup.exists(): shutil.rmtree(backup)
            shutil.rmtree(Path(state.get("archive_work","")),ignore_errors=True)
            STATE_FILE.unlink(missing_ok=True)
            self.stage.set("Actualizador actualizado correctamente.")
        except Exception as e:
            self.stage.set("No se pudo verificar el actualizador.")
            messagebox.showerror("Actualizador",str(e))

def main():
    CONFIG_DIR.mkdir(parents=True,exist_ok=True)
    if (CONFIG_DIR/"close_updater.signal").exists():
        (CONFIG_DIR/"close_updater.signal").unlink(missing_ok=True)
        # Orden de autocierre limpio solicitado por el auxiliar CMD.
        return
    root=tk.Tk(); Updater(root); root.mainloop()

if __name__=="__main__": main()
