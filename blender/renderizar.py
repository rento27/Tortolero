"""Renderiza las vistas fijas o el recorrido del proyecto. Uso:

    blender -b tortolero_proyecto.blend -P renderizar.py -- vistas  CARPETA [ancho alto muestras]
    blender -b tortolero_proyecto.blend -P renderizar.py -- recorrido CARPETA [ancho alto muestras inicio fin paso]
"""
import bpy, sys, os

a = sys.argv[sys.argv.index("--") + 1:]
modo, carpeta = a[0], a[1]
W = int(a[2]) if len(a) > 2 else 1280
H = int(a[3]) if len(a) > 3 else 720
SPP = int(a[4]) if len(a) > 4 else 24
S = bpy.context.scene
S.render.resolution_x, S.render.resolution_y = W, H
S.eevee.taa_render_samples = SPP
os.makedirs(carpeta, exist_ok=True)

VISTAS = {  # cámara: (cuadro, archivo)
    "Cam Fachada": (40, "01_fachada_mapping.png"),
    "Cam Aerea": (160, "02_vista_aerea.png"),
    "Cam Recepcion": (1, "03_recepcion.png"),
    "Cam Juntas": (1, "04_sala_de_juntas.png"),
    "Cam Restaurante": (300, "05_restaurante_umbral.png"),
    "Cam Terraza": (300, "06_terraza_hacia_la_avenida.png"),
}

if modo == "vistas":
    solo = a[5].split(",") if len(a) > 5 else None
    for cam, (f, nombre) in VISTAS.items():
        if solo and nombre[:2] not in solo:
            continue
        S.camera = bpy.data.objects[cam]
        S.frame_set(f)
        S.render.filepath = os.path.join(carpeta, nombre)
        bpy.ops.render.render(write_still=True)
else:
    S.camera = bpy.data.objects["Recorrido"]
    S.frame_start = int(a[5]) if len(a) > 5 else S.frame_start
    S.frame_end = int(a[6]) if len(a) > 6 else S.frame_end
    S.frame_step = int(a[7]) if len(a) > 7 else 1
    S.render.image_settings.file_format = "JPEG"
    S.render.image_settings.quality = 92
    S.render.filepath = os.path.join(carpeta, "f_")
    bpy.ops.render.render(animation=True)
