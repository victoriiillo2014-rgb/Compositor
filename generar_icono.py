"""Genera el icono de Compositor, siguiendo la familia visual Cambiador/Catalogador."""
from math import cos, sin, pi
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

def crear_icono(destino="icono.ico"):
    scale, n = 4, 256
    im = Image.new("RGB", (n*scale, n*scale))
    px = im.load()
    for y in range(n*scale):
        t = y/(n*scale-1)
        for x in range(n*scale):
            u = x/(n*scale-1)
            glow = max(0.0, 1-(((u-.78)**2+(t-.18)**2)**.5)*1.35)
            px[x,y] = (int(7+10*t+12*glow), int(15+13*t+18*glow), int(48+28*t+38*glow))

    d = ImageDraw.Draw(im, "RGBA")
    p = lambda pts: [(int(x*scale), int(y*scale)) for x,y in pts]
    # Marco luminoso de la familia.
    d.rounded_rectangle((7*scale,7*scale,249*scale,249*scale), radius=48*scale,
                        outline=(42,215,255,190), width=3*scale)

    # Lienzo central: una escena en construcción sobre una retícula sutil.
    d.rounded_rectangle((43*scale,48*scale,211*scale,207*scale), radius=15*scale,
                        fill=(12,35,76,255), outline=(91,224,255,255), width=5*scale)
    # Cuadrícula de composición.
    for x in (85,127,169):
        d.line(p([(x,57),(x,198)]), fill=(88,190,218,105), width=2*scale)
    for y in (96,144):
        d.line(p([(51,y),(203,y)]), fill=(88,190,218,105), width=2*scale)

    # Escenario/fondo: horizonte y montañas.
    d.polygon(p([(52,151),(86,112),(111,137),(145,96),(201,151),(201,198),(52,198)]),
              fill=(25,126,164,235))
    d.polygon(p([(52,166),(93,132),(123,160),(157,122),(201,164),(201,198),(52,198)]),
              fill=(25,190,190,245))
    d.line(p([(53,169),(94,135),(123,163),(157,125),(201,167)]),
           fill=(190,250,255,220), width=3*scale)

    # Piezas superpuestas: persona y objeto, como elementos colocados en la escena.
    d.ellipse((91*scale,79*scale,119*scale,107*scale),
              fill=(255,190,174,255), outline=(255,232,224,255), width=2*scale)
    d.rounded_rectangle((87*scale,104*scale,124*scale,169*scale), radius=13*scale,
                        fill=(43,211,255,255), outline=(205,250,255,255), width=3*scale)
    d.line(p([(105,113),(96,139),(101,164)]), fill=(225,255,255,220), width=3*scale)
    d.line(p([(105,113),(116,139),(111,164)]), fill=(225,255,255,220), width=3*scale)

    # Pequeño componente independiente en primer plano.
    d.rounded_rectangle((145*scale,151*scale,190*scale,181*scale), radius=7*scale,
                        fill=(255,164,119,255), outline=(255,230,210,255), width=3*scale)
    d.ellipse((151*scale,174*scale,163*scale,186*scale), fill=(8,24,55,255))
    d.ellipse((173*scale,174*scale,185*scale,186*scale), fill=(8,24,55,255))

    # Destello coral característico, arriba a la derecha.
    cx, cy = 207*scale, 42*scale
    star=[]
    for i in range(8):
        a=-pi/2+i*pi/4
        r=(19 if i%2==0 else 5)*scale
        star.append((cx+cos(a)*r, cy+sin(a)*r))
    d.polygon(star, fill=(255,177,150,255))
    d.ellipse((201*scale,36*scale,213*scale,48*scale), fill=(255,225,205,255))

    im = im.resize((256,256), Image.Resampling.LANCZOS)
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    im.save(destino, format="ICO", sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])

    # GIF animado propio de Compositor: el mismo icono con un aro luminoso
    # que recorre el marco durante la precarga y las operaciones lentas.
    base = im.convert("RGBA")
    frames = []
    for frame_index in range(16):
        glow = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        start = frame_index * 22
        gd.arc((9, 9, 247, 247), start=start, end=start + 112,
               fill=(52, 220, 255, 235), width=8)
        glow = glow.filter(ImageFilter.GaussianBlur(7))
        frame = base.copy()
        frame.alpha_composite(glow)
        frames.append(frame)
    gif_path = Path("compositor") / "precarga.gif"
    gif_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(gif_path, format="GIF", save_all=True,
                   append_images=frames[1:], duration=75, loop=0,
                   disposal=2, optimize=True)

if __name__ == "__main__":
    crear_icono()
