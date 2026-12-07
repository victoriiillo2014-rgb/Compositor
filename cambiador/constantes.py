import os
from pathlib import Path

CONFIG_FILE = Path(os.environ.get("CAMBIADOR_CONFIG_FILE", str(Path.home() / ".cambiador_chroma_106a.json")) )

SLOTS = [
    ("base", "1. Foto base (mono o normal)"),
    ("peinado", "2. Peinado"),
    ("unas_manos", "3. Uñas de manos"),
    ("unas_pies", "4. Uñas de pies"),
    ("ropa", "5. Ropa general"),
    ("parte_arriba", "6. Parte de arriba"),
    ("parte_abajo", "7. Parte de abajo"),
    ("fondo", "8. Fondo"),
    ("pose", "9. Pose"),
    ("calzado", "10. Calzado"),
    ("maquillaje", "11. Maquillaje"),
    ("tatuajes", "12. Tatuajes"),
]

NAMES = {
    "base": "mono.jpg — foto BASE original",
    "ropa": "ropa.jpg — referencia de vestuario general",
    "parte_arriba": "parte_arriba.jpg — referencia de prenda de arriba",
    "parte_abajo": "parte_abajo.jpg — referencia de prenda de abajo",
    "peinado": "peinado.jpg — referencia de peinado",
    "unas_manos": "uñas_manos.jpg — referencia de uñas de manos",
    "unas_pies": "uñas_pies.jpg — referencia de uñas de pies",
    "fondo": "fondo.jpg — referencia de fondo",
    "pose": "pose.jpg — referencia de pose corporal",
    "calzado": "calzado.jpg — referencia de calzado",
    "maquillaje": "maquillaje.jpg — referencia de maquillaje",
}

FILE_NAMES = {
    "base": "mono.jpg",
    "ropa": "ropa.jpg",
    "parte_arriba": "parte_arriba.jpg",
    "parte_abajo": "parte_abajo.jpg",
    "peinado": "peinado.jpg",
    "unas_manos": "uñas_manos.jpg",
    "unas_pies": "uñas_pies.jpg",
    "fondo": "fondo.jpg",
    "pose": "pose.jpg",
    "calzado": "calzado.jpg",
    "maquillaje": "maquillaje.jpg",
}

CHEST_OPTIONS = ["Sin cambios", "Pequeño", "Mediano", "Grande"]
BODY_ADJUSTMENT_DEFAULTS = {
    "pecho": "Sin cambios",
    "figura": "Sin cambios",
    "altura": "Sin cambios",
    "complexion": "Sin cambios",
    "intensidad": "",
}
FIGURE_OPTIONS = [
    "Sin cambios", "Cintura más marcada", "Caderas más anchas", "Reloj de arena",
]
CHECK_OPTIONS = [
    ("sin_bulto", "Silueta lisa en la entrepierna (sin bulto)"),
    ("maquillaje_natural", "Maquillaje natural femenino"),
    ("sin_vello", "Sin vello en brazos y piernas"),
    ("hombros", "Hombros más estrechos"),
    ("sin_vello_facial", "Afeitado"),
    ("piel_suave", "Piel suave y uniforme"),
    ("importar_sonrisa", "Importar sonrisa"),
    ("importar_mirada", "Importar mirada"),
    ("importar_inclinacion_actitud", "Importar inclinación y actitud"),
    ("importar_cejas", "Importar expresión de cejas"),
    ("importar_apertura_ojos", "Importar apertura de ojos"),
    ("importar_mejillas", "Importar expresión de mejillas"),
]

# Se conservan los valores iniciales de las seis casillas originales.
# Las nuevas importaciones de expresión empiezan desactivadas.
CHECK_DEFAULTS = {
    "sin_bulto": True,
    "maquillaje_natural": True,
    "sin_vello": True,
    "hombros": False,
    "sin_vello_facial": True,
    "piel_suave": True,
    "importar_sonrisa": False,
    "importar_mirada": False,
    "importar_inclinacion_actitud": False,
    "importar_cejas": False,
    "importar_apertura_ojos": False,
    "importar_mejillas": False,
}

AUTO = "Automático"
HEIGHT_OPTIONS = ["Sin cambios", "Más alto/a", "Más bajo/a"]
BUILD_OPTIONS = ["Sin cambios", "Más delgado/a", "Más corpulento/a", "Más musculoso/a"]
INTENSITY_OPTIONS = ["Sutil", "Moderada", "Marcada"]
HAIR_COLORS = [AUTO, "Negro", "Castaño oscuro", "Castaño claro", "Rubio", "Rubio platino",
               "Pelirrojo", "Gris/plateado", "Fantasía", "Personalizado"]
HAIR_FANTASY_COLORS = [
    "Seleccionar tono", "Rosa pastel", "Rosa chicle", "Rosa neón", "Fucsia", "Magenta",
    "Lila", "Lavanda", "Violeta", "Morado", "Azul pastel", "Azul cielo", "Azul eléctrico",
    "Azul turquesa", "Turquesa", "Verde menta", "Verde pastel", "Verde neón",
    "Verde esmeralda", "Amarillo", "Naranja", "Coral", "Rojo intenso", "Blanco",
    "Gris plata", "Plateado", "Dorado", "Arcoíris", "Combinación de varios tonos",
]

MAKEUP_CATEGORIES = ("Facial completo", "Rostro", "Ojos", "Labios")
MAKEUP_FILE_NAMES = {
    "Facial completo": "maquillaje_facial_completo.jpg",
    "Rostro": "maquillaje_rostro.jpg",
    "Ojos": "maquillaje_ojos.jpg",
    "Labios": "maquillaje_labios.jpg",
}
BANGS_OPTIONS = [AUTO, "Sin flequillo", "Flequillo recto", "Flequillo cortina", "Flequillo lateral",
                 "Flequillo corto", "Flequillo desfilado"]
HAIRSTYLE_OPTIONS = [AUTO, "Suelto", "Coleta alta", "Coleta baja", "Moño alto", "Moño bajo", "Trenza",
                     "Semirrecogido", "Con ondas", "Liso", "Rizado"]
HAIR_LENGTH_OPTIONS = [AUTO, "Muy corto", "Corto", "Media melena", "Por los hombros", "Largo", "Muy largo"]
SKIN_OPTIONS = ["Automático", "Más claro", "Más oscuro", "Personalizado"]
NAIL_LENGTH_OPTIONS = [AUTO, "Muy cortas", "Cortas", "Medias", "Largas", "Muy largas"]
NAIL_SHAPE_OPTIONS = [AUTO, "Cuadradas", "Cuadradas redondeadas", "Redondas", "Ovaladas", "Almendra",
                      "Estilete", "Bailarina (coffin)"]
NAIL_FINISH_OPTIONS = [AUTO, "Brillo", "Mate", "Efecto gel", "Glitter", "Cromado / espejo", "Francesa",
                       "Perlado", "Degradado"]
# El tipo se pregunta al cargar la foto del hueco «Ropa», no en un selector permanente.
CLOTHING_TYPES = ["Vestido", "Conjunto de dos prendas", "Traje de baño", "Conjunto deportivo", "Mono", "Body", "Otros"]
UPPER_CLOTHING_TYPES = ["Camiseta", "Top", "Polo", "Blusa", "Camisa", "Body", "Chaleco", "Jersey",
                        "Sudadera", "Chaqueta", "Abrigo", "Otra"]
LOWER_CLOTHING_TYPES = ["Shorts", "Pantalón corto", "Falda", "Pantalón", "Leggings", "Mallas", "Otra"]
GARMENT_LENGTH_OPTIONS = [AUTO, "Corto", "Por encima de la rodilla", "Midi", "Largo"]
SLEEVE_OPTIONS = [AUTO, "Sin mangas", "Tirantes", "Mangas cortas", "Tres cuartos", "Mangas largas"]
OUTPUT_FORMATS = ["JPEG, calidad máxima", "PNG (sin pérdida)"]
PROMPT_STYLES = ["Breve (recomendado)", "Detallado"]

# Traducciones para el mensaje breve (en inglés, como la versión que mejor funcionó).
CLOTHING_EN = {"Otros": "an appropriate outfit", "Vestido": "a dress", "Conjunto de dos prendas": "a coordinated two-piece outfit",
               "Traje de baño": "a swimsuit (bikini or one-piece, exactly as shown)", "Conjunto deportivo": "a coordinated sportswear set",
               "Mono": "a one-piece jumpsuit", "Body": "a one-piece athletic bodysuit when appropriate to the visible garment"}
GARMENT_LENGTH_EN = {"Corto": "short", "Por encima de la rodilla": "above the knee", "Midi": "midi", "Largo": "long"}
SLEEVE_EN = {"Sin mangas": "sleeveless", "Tirantes": "thin straps", "Mangas cortas": "short sleeves",
             "Tres cuartos": "three-quarter sleeves", "Mangas largas": "long sleeves"}
HAIR_COLOR_EN = {"Negro": "black", "Castaño oscuro": "dark brown", "Castaño claro": "light brown",
                 "Rubio": "blonde", "Rubio platino": "platinum blonde", "Pelirrojo": "red",
                 "Gris/plateado": "gray / silver", "Fantasía": "a fantasy color"}
BANGS_EN = {"Sin flequillo": "no bangs", "Flequillo recto": "straight bangs", "Flequillo cortina": "curtain bangs",
            "Flequillo lateral": "side-swept bangs", "Flequillo corto": "short bangs",
            "Flequillo desfilado": "layered bangs"}
HAIRSTYLE_EN = {"Suelto": "worn down", "Coleta alta": "high ponytail", "Coleta baja": "low ponytail",
                "Moño alto": "high bun", "Moño bajo": "low bun", "Trenza": "braid", "Semirrecogido": "half-up",
                "Con ondas": "waves", "Liso": "straight", "Rizado": "curly"}
HAIR_LENGTH_EN = {"Muy corto": "very short", "Corto": "short", "Media melena": "medium length",
                  "Por los hombros": "shoulder-length", "Largo": "long", "Muy largo": "very long"}
NAIL_LENGTH_EN = {"Muy cortas": "very short", "Cortas": "short", "Medias": "medium", "Largas": "long",
                  "Muy largas": "very long"}
NAIL_SHAPE_EN = {"Cuadradas": "square", "Cuadradas redondeadas": "squoval", "Redondas": "round", "Ovaladas": "oval",
                 "Almendra": "almond", "Estilete": "stiletto", "Bailarina (coffin)": "coffin"}
NAIL_FINISH_EN = {"Brillo": "glossy", "Mate": "matte", "Efecto gel": "gel", "Glitter": "glitter",
                  "Cromado / espejo": "chrome / mirror", "Francesa": "French", "Perlado": "pearlescent",
                  "Degradado": "ombré"}
FORMATS = {
    "JPEG": (".jpg", "JPEG"),
    "PNG": (".png", "PNG"),
    "WEBP": (".webp", "WEBP"),
}
