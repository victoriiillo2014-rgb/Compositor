# Transformador de mono chroma

Aplicación de escritorio para preparar fotografías de referencia, construir instrucciones en español y, opcionalmente, generar imágenes mediante la API de Gemini.

## Requisitos

- Windows 10/11 de 64 bits.
- Python 3.10 o superior para ejecutar desde el código o construir el EXE.
- Conexión a Internet para la API de Gemini y para abrir Gemini/ChatGPT.

## Ejecutar desde Python

```bash
python -m pip install -r requirements.txt
python app.py
```

## Crear el ejecutable

Haz doble clic en `crear_exe.bat`. El ejecutable se generará en:

`dist/TransformadorChroma/TransformadorChroma.exe`

Se recomienda distribuir la carpeta completa `dist/TransformadorChroma`, no solo el EXE.

## Fotografías y vista ampliada

Las miniaturas de las categorías se han reducido para dejar más espacio a los campos. Pulsa **Ver** o haz clic en una miniatura cargada para abrirla en una ventana grande. En accesorios, haz doble clic en una entrada para ampliar su fotografía.

## Datos y carpetas

- La configuración y las claves API se guardan en el perfil local del usuario, en `.transformador_chroma.json`.
- Los resultados automáticos se guardan en `Pictures/TransformadorChroma`.
- Los paquetes de fotografías e instrucciones se crean en la carpeta `Modelos`, junto al programa o al ejecutable.

## Gemini y ChatGPT

Los botones actuales abren las páginas oficiales en el navegador predeterminado. Esta versión conserva la interfaz Tkinter existente; todavía no incorpora Chromium dentro del panel de vista previa. Para conseguir esa integración real habría que migrar la interfaz completa a Qt/WebEngine y probar por separado el inicio de sesión y las políticas de ambos servicios.

## Seguridad

No publiques claves API en GitHub. La aplicación las guarda localmente en el ordenador; no las escribas en el código ni en archivos que vayas a subir al repositorio.


El fondo puede recortarse antes de incorporarlo. En «Rasgos a respetar» puedes describir con una sola palabra los rasgos del escenario que la IA debe conservar. «Guardar como» crea un archivo .compositor independiente; las instrucciones adicionales heredadas sin cambios no se copian automáticamente.
