"""Construye en Blender el proyecto completo: notaría (planta baja), restaurante Umbral
(azotea) y el mapping de la fachada. Medidas tomadas de la planta arquitectónica y la
planta estructural (ejes A–K y 1–15). Uso:

    blender -b --factory-startup -P construir_proyecto.py -- salida.blend

Ejes en metros: X = ancho (eje A = 0, eje K = 12.70), Y = fondo (fachada = 0, hacia
atrás positivo), Z = altura (banqueta exterior = 0, piso interior NPT +0.40).
"""
import bpy, bmesh, math, sys
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else "/tmp/tortolero.blend"

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
FPS, FRAMES = 24, 864
S.render.fps = FPS
S.frame_start, S.frame_end = 1, FRAMES

# ---------------------------------------------------------------- dimensiones
W = 12.70            # ancho del edificio (A–K: 3.14+1.70+2.18+4.60+1.08)
D = 20.00            # fondo del edificio (ejes 1–15)
LOT_W = 20.87        # frente del terreno
SETBACK = 7.50       # estacionamiento frontal (eje 1' a eje 1)
NPT = 0.40           # nivel de piso interior
TECHO = 3.20         # lecho bajo de losa
LOSA = 3.45          # lecho alto de losa (piso del restaurante)
XC, XE, XF, XJ = 3.14, 4.84, 7.02, 11.62
PORCH = (5.00, 8.40, 1.80)   # pórtico: x0, x1, fondo
H_IZQ, H_TORRE, H_DER = 3.70, 4.35, 3.90
REST_TECHO = LOSA + 3.15

# ---------------------------------------------------------------- colecciones
def coll(name):
    c = bpy.data.collections.new(name)
    S.collection.children.link(c)
    return c

C_SITE, C_NOT, C_INT, C_REST, C_MAP, C_LUZ, C_CAM = (coll(n) for n in (
    "Entorno", "Notaria", "Notaria_interior", "Restaurante", "Mapping", "Luces", "Camaras"))

# ---------------------------------------------------------------- materiales
def mat(name, color, rough=0.6, metal=0.0, emis=None, estr=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1)
        b.inputs["Emission Strength"].default_value = estr
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    return m

M = {
    "aplanado": mat("Aplanado blanco", (0.80, 0.79, 0.76), 0.85),
    "torre": mat("Torre gris", (0.30, 0.31, 0.33), 0.8),
    "muro_int": mat("Muro interior", (0.88, 0.88, 0.86), 0.9),
    "piso": mat("Porcelanato", (0.70, 0.68, 0.64), 0.35),
    "losa": mat("Losa", (0.85, 0.85, 0.84), 0.9),
    "vidrio": mat("Vidrio", (0.55, 0.70, 0.80), 0.05, alpha=0.18),
    "cancel": mat("Cancel negro", (0.03, 0.03, 0.035), 0.4, 0.8),
    "madera": mat("Madera nogal", (0.24, 0.14, 0.08), 0.5),
    "madera_clara": mat("Madera clara", (0.55, 0.40, 0.26), 0.55),
    "negro": mat("Tapiz negro", (0.02, 0.02, 0.02), 0.7),
    "blanco": mat("Blanco mate", (0.92, 0.92, 0.92), 0.4),
    "acero": mat("Acero negro", (0.04, 0.04, 0.045), 0.35, 0.9),
    "deck": mat("Deck madera", (0.30, 0.19, 0.11), 0.65),
    "concreto": mat("Concreto piso", (0.42, 0.42, 0.41), 0.9),
    "asfalto": mat("Asfalto", (0.05, 0.05, 0.055), 0.9),
    "banqueta": mat("Banqueta", (0.50, 0.50, 0.48), 0.9),
    "tierra": mat("Tierra", (0.16, 0.12, 0.09), 1.0),
    "farmacia": mat("Farmacia muro", (0.62, 0.45, 0.33), 0.9),
    "letrero": mat("Letrero rojo", (0.6, 0.02, 0.02), 0.5, emis=(1, 0.05, 0.05), estr=4),
    "hoja": mat("Hoja palma", (0.05, 0.16, 0.06), 0.7),
    "tronco": mat("Tronco", (0.22, 0.18, 0.14), 0.9),
    "planta": mat("Planta", (0.06, 0.22, 0.08), 0.7),
    "maceta": mat("Maceta", (0.12, 0.12, 0.12), 0.8),
    "foco": mat("Foco calido", (1, 0.9, 0.7), 0.5, emis=(1, 0.86, 0.62), estr=25),
    "lampara": mat("Lampara", (1, 1, 1), 0.5, emis=(1, 0.93, 0.82), estr=8),
    "barra_luz": mat("Barra retroiluminada", (1, 1, 1), 0.5, emis=(0.55, 0.85, 1.0), estr=3),
    "auto1": mat("Auto gris", (0.25, 0.26, 0.28), 0.25, 0.6),
    "auto2": mat("Auto blanco", (0.8, 0.8, 0.8), 0.25, 0.4),
    "marmol": mat("Marmol", (0.9, 0.89, 0.86), 0.25),
    "linea": mat("Linea estacionamiento", (0.9, 0.9, 0.9), 0.8),
}


def add_driver_time(node_input, expr):
    fc = node_input.driver_add("default_value")
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = expr


def mat_mapping_fachada():
    """Proyección sobre la fachada: líneas que suben, barrido de luz y contorno de cada
    volumen. Transparente donde no hay luz, así la fachada real se ve debajo."""
    m = bpy.data.materials.new("Mapping fachada")
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    tc = N.new("ShaderNodeTexCoord")
    t = N.new("ShaderNodeValue"); t.label = "tiempo (s)"
    add_driver_time(t.outputs[0], "frame/24")
    obj = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], obj.inputs[0])
    gen = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], gen.inputs[0])

    def math(op, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]

    # 1. líneas horizontales que suben (en Z del mundo)
    z = math("SUBTRACT", obj.outputs["Z"], math("MULTIPLY", t.outputs[0], 0.6))
    lines = math("POWER", math("ABSOLUTE", math("SINE", math("MULTIPLY", z, 9.0))), 40.0)
    lines_gate = math("MULTIPLY", math("ADD", math("SINE", math("MULTIPLY", t.outputs[0], 0.7)), 0.2), 1.0, clamp=True)
    lines = math("MULTIPLY", lines, lines_gate)
    # 2. barrido vertical que cruza la fachada de izquierda a derecha
    pos = math("SUBTRACT", math("MULTIPLY", math("FRACT", math("MULTIPLY", t.outputs[0], 0.16)), 17.0), 2.0)
    bar = math("SUBTRACT", 1.0, math("MULTIPLY", math("ABSOLUTE", math("SUBTRACT", obj.outputs["X"], pos)), 1.6), clamp=True)
    bar = math("POWER", bar, 3.0)
    # 3. contorno de cada pieza (coordenadas generadas 0..1)
    ex = math("MINIMUM", gen.outputs["X"], math("SUBTRACT", 1.0, gen.outputs["X"]))
    ez = math("MINIMUM", gen.outputs["Z"], math("SUBTRACT", 1.0, gen.outputs["Z"]))
    edge = math("LESS_THAN", math("MINIMUM", ex, ez), 0.025)
    edge_gate = math("MULTIPLY", math("ADD", math("SINE", math("MULTIPLY", t.outputs[0], 1.3)), 0.35), 1.0, clamp=True)
    edge = math("MULTIPLY", edge, edge_gate)
    fac = math("MINIMUM", math("MAXIMUM", math("MAXIMUM", math("MULTIPLY", lines, 0.55), bar), edge), 1.0)

    em = N.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.55, 0.88, 1.0, 1)
    em.inputs["Strength"].default_value = 7.0
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader")
    L.new(fac, mix.inputs[0]); L.new(tr.outputs[0], mix.inputs[1]); L.new(em.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    return m


def mat_muro_umbral():
    """Muro de proyección del restaurante: un portal de luz que respira y se mueve."""
    m = bpy.data.materials.new("Mapping muro Umbral")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    tc = N.new("ShaderNodeTexCoord")
    t = N.new("ShaderNodeValue"); add_driver_time(t.outputs[0], "frame/24*0.12")
    noise = N.new("ShaderNodeTexNoise"); noise.noise_dimensions = "4D"
    noise.inputs["Scale"].default_value = 0.35
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Distortion"].default_value = 1.2
    L.new(tc.outputs["Object"], noise.inputs["Vector"]); L.new(t.outputs[0], noise.inputs["W"])
    ramp = N.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    stops = [(0.30, (0.0, 0.005, 0.03)), (0.45, (0.01, 0.06, 0.35)), (0.55, (0.05, 0.55, 0.85)),
             (0.63, (0.45, 0.20, 1.0)), (0.72, (0.95, 0.95, 1.0))]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = cr.elements.new(p); e.color = (*c, 1)
    L.new(noise.outputs["Fac"], ramp.inputs[0])
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 3.5
    L.new(ramp.outputs[0], em.inputs["Color"]); L.new(em.outputs[0], out.inputs["Surface"])
    return m


M["map"] = mat_mapping_fachada()
M["umbral"] = mat_muro_umbral()
M["texto"] = mat("Texto proyectado", (1, 1, 1), 0.5, emis=(0.9, 0.97, 1.0), estr=6)
add_driver_time(M["texto"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"],
                "4+3*sin(frame/24*1.1)")

# ---------------------------------------------------------------- geometría
def box(name, x0, y0, z0, x1, y1, z1, m, col):
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    me = bpy.data.meshes.new(name)
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f); me.update()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    col.objects.link(o)
    return o


def wall(x0, y0, x1, y1, z0, z1, t, m, col, ops=(), name="Muro"):
    """Muro alineado a ejes con huecos ops=[(desde, hasta, z_inf, z_sup)]."""
    horiz = abs(y1 - y0) < 1e-6
    a0, a1 = (min(x0, x1), max(x0, x1)) if horiz else (min(y0, y1), max(y0, y1))
    c = y0 if horiz else x0
    out = []

    def mk(s, e, za, zb):
        if e - s < 1e-4 or zb - za < 1e-4:
            return
        if horiz:
            out.append(box(name, s, c - t / 2, za, e, c + t / 2, zb, m, col))
        else:
            out.append(box(name, c - t / 2, s, za, c + t / 2, e, zb, m, col))

    cur = a0
    for s, e, za, zb in sorted(ops):
        mk(cur, s, z0, z1); mk(s, e, z0, za); mk(s, e, zb, z1); cur = e
    mk(cur, a1, z0, z1)
    return out


def cyl(name, x, y, z0, z1, r, m, col, verts=24):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=z1 - z0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, (z0 + z1) / 2))
    bm.to_mesh(me); bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    return o


def sphere(name, x, y, z, r, m, col):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, z))
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); col.objects.link(o)
    return o


def text(body, loc, rot, size, m, col, extrude=0.01):
    cu = bpy.data.curves.new("Texto", "FONT")
    cu.body = body; cu.size = size; cu.extrude = extrude
    cu.align_x = "CENTER"; cu.align_y = "CENTER"
    o = bpy.data.objects.new("Texto " + body, cu)
    o.location = loc; o.rotation_euler = rot
    cu.materials.append(m); col.objects.link(o)
    return o


def area_light(name, loc, size, power, color=(1, 0.9, 0.78), col=C_LUZ, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, "AREA"); ld.size = size; ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); o.location = loc; o.rotation_euler = rot; col.objects.link(o)
    return o


def point_light(name, loc, power, color=(1, 0.85, 0.62), radius=0.05, col=C_LUZ):
    ld = bpy.data.lights.new(name, "POINT"); ld.energy = power; ld.color = color
    ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); o.location = loc; col.objects.link(o)
    return o


def spot(name, loc, power, angle, color=(1, 0.9, 0.75), col=C_LUZ, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, "SPOT"); ld.energy = power; ld.color = color
    ld.spot_size = angle; ld.spot_blend = 0.6
    o = bpy.data.objects.new(name, ld); o.location = loc; o.rotation_euler = rot; col.objects.link(o)
    return o

# ================================================================= ENTORNO
box("Calle", -30, -40, -0.02, 45, -10.5, 0.0, M["asfalto"], C_SITE)
box("Banqueta", -30, -10.5, 0, 45, -SETBACK - 0.1, 0.15, M["banqueta"], C_SITE)
box("Camellon", -30, -26, 0, 45, -24, 0.2, M["tierra"], C_SITE)
box("Piso terreno", -0.3, -SETBACK - 0.1, -0.01, LOT_W - 0.3, 50, 0.02, M["concreto"], C_SITE)
box("Terreno vecino", LOT_W - 0.3, -SETBACK - 0.1, -0.02, 45, 50, 0.0, M["tierra"], C_SITE)
for i in range(4):   # cajones de estacionamiento frontales
    x = 0.4 + i * 2.6
    box("Linea cajon", x, -SETBACK + 0.4, 0.02, x + 0.1, -0.8, 0.025, M["linea"], C_SITE)
# farmacia vecina (colindancia izquierda), más alta y adelantada
box("Farmacia", -12.5, -3.2, 0, -0.30, 28, 7.4, M["farmacia"], C_SITE)
box("Farmacia letrero", -5.0, -3.35, 5.6, -0.6, -3.2, 6.6, M["letrero"], C_SITE)


def palm(x, y, h, rot=0.0):
    cyl("Palma tronco", x, y, 0, h, 0.16, M["tronco"], C_SITE, 10)
    for i in range(9):
        a = rot + i * 2 * math.pi / 9
        o = box("Palma hoja", 0, -0.18, -0.03, 2.4, 0.18, 0.03, M["hoja"], C_SITE)
        o.location = (x, y, h); o.rotation_euler = (0, math.radians(28 + (i % 3) * 8), a)


for i, x in enumerate(range(-24, 44, 7)):
    palm(x + 0.5, -25.0, 7.5 + (i % 3) * 1.2, i)
palm(18.5, -6.0, 6.0, 0.4)
palm(18.8, 4.0, 7.0, 1.1)
for x in (-8, 14, 34):   # postes de alumbrado
    cyl("Poste", x, -10.2, 0, 7.5, 0.07, M["acero"], C_SITE, 8)
    box("Luminaria", x - 0.3, -10.2, 7.45, x + 0.3, -9.4, 7.6, M["lampara"], C_SITE)
    spot("Alumbrado", (x, -9.8, 7.4), 600, math.radians(110), (1, 0.85, 0.65))
# autos en el estacionamiento frontal
for x, m in ((1.7, M["auto1"]), (9.5, M["auto2"])):
    box("Auto", x - 0.9, -6.4, 0.25, x + 0.9, -1.9, 1.0, m, C_SITE)
    box("Auto cabina", x - 0.8, -5.2, 1.0, x + 0.8, -2.9, 1.45, M["vidrio"], C_SITE)

# ================================================================= NOTARÍA
box("Losa piso", 0, 0, 0, W, D, NPT, M["concreto"], C_NOT)
box("Piso porcelanato", 0.2, 0.2, NPT, W - 0.2, D - 0.2, NPT + 0.01, M["piso"], C_NOT)
losa = box("Losa azotea", 0, 0, TECHO, W, D, LOSA, M["losa"], C_NOT)
for k, z in enumerate((0.0, 0.14, 0.27)):   # escalones del acceso
    box("Escalon acceso", PORCH[0] + 0.2, -0.9 + k * 0.3, z, PORCH[1] - 0.2, 0.2, z + 0.14, M["concreto"], C_NOT)

# fachada (cara exterior en y = 0)
wall(0, 0.1, XC, 0.1, 0, H_IZQ, 0.2, M["aplanado"], C_NOT, [(0.55, 2.75, 1.0, 2.4)], "Fachada ala izquierda")
box("Torre", XC, -0.25, 0, PORCH[0], 3.3, 0.0001, M["torre"], C_NOT)
wall(XC, -0.05, PORCH[0], -0.05, 0, H_TORRE, 0.4, M["torre"], C_NOT, [(3.30, 3.85, 2.0, 2.5)], "Fachada torre")
wall(PORCH[0] + 0.1, -0.25, PORCH[0] + 0.1, PORCH[2], 0, H_TORRE, 0.2, M["torre"], C_NOT, (), "Torre costado")
wall(PORCH[1] - 0.1, 0, PORCH[1] - 0.1, PORCH[2], 0, H_DER, 0.2, M["aplanado"], C_NOT, (), "Bloque derecho costado")
wall(PORCH[1], 0.1, W, 0.1, 0, H_DER, 0.2, M["aplanado"], C_NOT, [(8.9, 11.4, 1.0, 2.45)], "Fachada bloque derecho")
box("Trabe portico", PORCH[0], 0, 3.0, PORCH[1], 0.3, LOSA, M["aplanado"], C_NOT)
for x in (5.60, 7.57):
    box("Columna portico", x - 0.15, 0, 0, x + 0.15, 0.3, 3.0, M["aplanado"], C_NOT)
# cancel de vidrio del acceso
wall(PORCH[0] + 0.2, PORCH[2], PORCH[1] - 0.2, PORCH[2], NPT, 3.0, 0.03, M["vidrio"], C_NOT, (), "Cancel acceso")
for x in (5.2, 6.0, 7.4, 8.2):
    box("Perfil cancel", x - 0.03, PORCH[2] - 0.03, NPT, x + 0.03, PORCH[2] + 0.03, 3.0, M["cancel"], C_NOT)
box("Perfil cancel sup", 5.2, PORCH[2] - 0.03, 2.6, 8.2, PORCH[2] + 0.03, 2.66, M["cancel"], C_NOT)
# volúmenes de la fachada que sobresalen sobre la azotea
box("Remate ala izquierda", 0, 0, LOSA, XC, 0.25, H_IZQ, M["aplanado"], C_NOT)
box("Remate torre", XC, -0.25, LOSA, PORCH[0], 1.2, H_TORRE, M["torre"], C_NOT)
box("Remate bloque derecho", PORCH[1], 0, LOSA, W, 0.25, H_DER, M["aplanado"], C_NOT)
# vidrios de ventanas de fachada
box("Vidrio ventana izq", 0.55, 0.08, 1.0, 2.75, 0.12, 2.4, M["vidrio"], C_NOT)
box("Vidrio ventana torre", 3.30, -0.1, 2.0, 3.85, -0.05, 2.5, M["vidrio"], C_NOT)
box("Vidrio ventana der", 8.9, 0.08, 1.0, 11.4, 0.12, 2.45, M["vidrio"], C_NOT)
# muros laterales y posterior
wall(0.1, 0.2, 0.1, D, 0, LOSA, 0.2, M["aplanado"], C_NOT, (), "Muro colindancia")
slits = [(y, y + 0.7, 2.4, 2.85) for y in (5.2, 8.8, 12.4)]
wall(W - 0.1, 0.2, W - 0.1, D, 0, LOSA, 0.2, M["aplanado"], C_NOT, slits, "Muro lateral derecho")
wall(0, D - 0.1, W, D - 0.1, 0, LOSA, 0.2, M["aplanado"], C_NOT, [(3.4, 4.4, NPT, 2.5)], "Muro posterior")

# ---------------------------------------------------------------- interior
T = 0.12
Z0, Z1 = NPT, TECHO
rooms_left = [(0.2, 3.3, "Oficina A"), (3.3, 6.0, "Privado 1"), (6.0, 8.2, "Caja"),
              (8.2, 10.6, "Privado 2"), (10.6, 13.0, "Privado 3"), (13.0, 15.4, "Privado 4"),
              (15.4, D - 0.2, "Cocineta")]
doors = [(a + 0.35, a + 1.25, Z0, 2.5) for a, b, n in rooms_left]
wall(XC, 0.2, XC, D - 0.2, Z0, Z1, T, M["muro_int"], C_INT, doors, "Muro privados")
for a, b, n in rooms_left[1:]:
    wall(0.2, a, XC, a, Z0, Z1, T, M["muro_int"], C_INT, (), "Division " + n)
# asistente, oficina del notario, sala de juntas, baños, archivo
wall(XE, 8.5, 7.2, 8.5, Z0, Z1, T, M["muro_int"], C_INT, [(5.4, 6.4, Z0, 2.5)], "Asistente frente")
wall(XE, 8.5, XE, 10.3, Z0, Z1, T, M["muro_int"], C_INT, (), "Asistente lateral")
wall(7.2, 7.0, 7.2, 10.3, Z0, Z1, T, M["muro_int"], C_INT, (), "Notario poniente")
wall(7.2, 7.0, 10.6, 7.0, Z0, Z1, T, M["muro_int"], C_INT, [(7.6, 8.6, Z0, 2.5)], "Notario frente")
wall(10.6, 7.0, 10.6, 14.6, Z0, Z1, T, M["muro_int"], C_INT, (), "Notario oriente")
wall(XE, 10.3, 10.6, 10.3, Z0, Z1, T, M["muro_int"], C_INT, (), "Juntas sur")
wall(XE, 14.6, 10.6, 14.6, Z0, Z1, T, M["muro_int"], C_INT, [(5.2, 6.1, Z0, 2.5)], "Juntas norte")
wall(XE, 10.3, XE, 14.6, Z0, Z1, T, M["vidrio"], C_INT, (), "Juntas cancel")
box("Juntas puerta marco", XE - 0.05, 12.0, Z0, XE + 0.05, 12.06, Z1, M["cancel"], C_INT)
wall(7.2, 14.6, 7.2, D - 0.2, Z0, Z1, T, M["muro_int"], C_INT, [(15.0, 15.9, Z0, 2.5)], "Banos")
wall(8.4, PORCH[2], 8.4, 4.5, Z0, Z1, T, M["muro_int"], C_INT, [(2.1, 4.2, Z0, 2.6)], "Espera poniente")
wall(8.4, 4.5, W - 0.2, 4.5, Z0, Z1, T, M["muro_int"], C_INT, [(8.6, 9.6, Z0, 2.5)], "Espera norte")
wall(9.6, 4.5, 9.6, 7.0, Z0, Z1, T, M["muro_int"], C_INT, [(5.2, 6.1, Z0, 2.5)], "Banos frente")
wall(9.6, 7.0, W - 0.2, 7.0, Z0, Z1, T, M["muro_int"], C_INT, (), "Banos fondo")


def desk(x, y, rot=0.0, w=1.5, d=0.7):
    o = box("Escritorio", -w / 2, -d / 2, 0.72, w / 2, d / 2, 0.76, M["madera"], C_INT)
    o.location = (x, y, Z0); o.rotation_euler = (0, 0, rot)
    for sx in (-1, 1):
        lg = box("Escritorio pata", sx * w / 2 - 0.03, -d / 2, 0, sx * w / 2 + 0.03, d / 2, 0.72, M["acero"], C_INT)
        lg.parent = o
    for k, dy in enumerate((d / 2 + 0.45, -(d / 2 + 0.55))):
        ch = box("Silla", -0.25, -0.25, 0.0, 0.25, 0.25, 0.46, M["negro"], C_INT)
        bk = box("Respaldo", -0.25, 0.2 if k == 0 else -0.25, 0.46, 0.25, 0.25 if k == 0 else -0.2, 0.95, M["negro"], C_INT)
        bk.parent = ch
        ch.parent = o; ch.location = (0, dy, 0)
    return o


for a, b, n in rooms_left[:6]:
    if n != "Caja":
        desk(1.6, (a + b) / 2, math.pi / 2 if b - a < 2.6 else 0, 1.4, 0.65)
box("Caja mostrador", 0.4, 6.6, Z0, 2.4, 7.1, Z0 + 1.05, M["madera"], C_INT)
box("Cocineta barra", 0.25, 17.5, Z0, 2.9, 18.1, Z0 + 0.9, M["marmol"], C_INT)
box("Recepcion mostrador", 5.4, 6.0, Z0, 7.0, 6.55, Z0 + 1.05, M["madera"], C_INT)
box("Recepcion cubierta", 5.3, 5.9, Z0 + 1.05, 7.1, 6.6, Z0 + 1.09, M["marmol"], C_INT)
box("Recepcion muro logo", 5.2, 7.9, Z0, 7.1, 8.0, Z1, M["madera"], C_INT)
text("NOTARÍA", (6.15, 7.88, Z0 + 1.9), (math.radians(90), 0, math.pi), 0.28, M["lampara"], C_INT)
desk(6.0, 9.4, 0, 1.4, 0.6)
desk(8.9, 8.8, 0, 1.8, 0.8)
box("Librero notario", 7.4, 9.9, Z0, 10.4, 10.2, Z0 + 2.2, M["madera"], C_INT)
# sala de juntas: mesa y 10 sillas
mesa = box("Mesa juntas", 5.6, 11.8, Z0 + 0.72, 9.8, 13.1, Z0 + 0.77, M["madera"], C_INT)
for i in range(5):
    x = 6.1 + i * 0.85
    for y in (11.4, 13.5):
        box("Silla juntas", x - 0.24, y - 0.24, Z0, x + 0.24, y + 0.24, Z0 + 0.48, M["negro"], C_INT)
        yb = y + (0.2 if y > 12 else -0.24)
        box("Respaldo juntas", x - 0.24, yb, Z0 + 0.48, x + 0.24, yb + 0.04, Z0 + 1.0, M["negro"], C_INT)
box("Pantalla juntas", 10.45, 11.6, Z0 + 1.0, 10.52, 13.3, Z0 + 2.0, M["negro"], C_INT)
# sala de espera
for x in (9.0, 11.6):
    box("Sillon", x - 0.45, 1.0, Z0, x + 0.45, 3.4, Z0 + 0.45, M["negro"], C_INT)
    box("Sillon respaldo", x - 0.45 if x < 10 else x + 0.25, 1.0, Z0 + 0.45,
        x - 0.25 if x < 10 else x + 0.45, 3.4, Z0 + 0.9, M["negro"], C_INT)
cyl("Mesa centro", 10.3, 2.2, Z0, Z0 + 0.4, 0.45, M["marmol"], C_INT)
for x, y in ((5.4, 2.4), (8.0, 2.4), (4.2, 15.0), (10.2, 6.6)):
    cyl("Maceta", x, y, Z0, Z0 + 0.5, 0.25, M["maceta"], C_INT)
    sphere("Planta", x, y, Z0 + 0.95, 0.5, M["planta"], C_INT)
# luces interiores (plafones)
for name, x, y, sz, pw in (
        ("Oficina A", 1.6, 1.8, 1.2, 90), ("Privado 1", 1.6, 4.6, 1.0, 70), ("Caja", 1.6, 7.1, 1.0, 60),
        ("Privado 2", 1.6, 9.4, 1.0, 70), ("Privado 3", 1.6, 11.8, 1.0, 70), ("Privado 4", 1.6, 14.2, 1.0, 70),
        ("Cocineta", 1.6, 17.6, 1.0, 70), ("Pasillo 1", 4.0, 4.5, 0.6, 50), ("Pasillo 2", 4.0, 9.5, 0.6, 50),
        ("Pasillo 3", 4.0, 14.5, 0.6, 50), ("Recepcion", 6.4, 4.5, 2.0, 180), ("Asistente", 6.0, 9.4, 1.0, 70),
        ("Notario", 8.9, 8.6, 1.4, 120), ("Juntas", 7.7, 12.4, 2.2, 200), ("Espera", 10.5, 2.5, 1.6, 120),
        ("Banos", 6.0, 17.0, 1.0, 50), ("Archivo", 8.9, 17.0, 1.4, 60)):
    area_light("Luz " + name, (x, y, TECHO - 0.02), sz, pw)
    box("Plafon " + name, x - sz / 2, y - 0.08, TECHO - 0.02, x + sz / 2, y + 0.08, TECHO, M["lampara"], C_INT)
spot("Luz portico", (6.7, 0.9, 2.95), 120, math.radians(100), (1, 0.88, 0.7), rot=(0, 0, 0))

# ================================================================= RESTAURANTE UMBRAL
Z = LOSA
deck = box("Deck restaurante", 0.25, 0.3, Z, W - 0.15, D, Z + 0.06, M["deck"], C_REST)
Z = LOSA + 0.06
# muro propio de colindancia: también es la pantalla de proyección
box("Muro proyeccion", 0, 1.4, LOSA, 0.25, D, REST_TECHO, M["aplanado"], C_REST)
box("Pantalla Umbral", 0.25, 2.0, Z + 0.15, 0.27, 16.4, REST_TECHO - 0.2, M["umbral"], C_REST)
# estructura: columnas de acero sobre los ejes y cubierta en la parte posterior
cols_x = (4.2, 8.5, W - 0.3)
cols_y = (0.6, 4.0, 7.2, 11.6, 16.0, D - 0.3)
for x in cols_x:
    for y in cols_y:
        box("Columna acero", x - 0.08, y - 0.08, Z, x + 0.08, y + 0.08, REST_TECHO, M["acero"], C_REST)
for y in cols_y:
    box("Viga acero", 0.25, y - 0.07, REST_TECHO - 0.25, W - 0.2, y + 0.07, REST_TECHO, M["acero"], C_REST)
box("Cubierta", 0.25, 7.0, REST_TECHO, W - 0.1, D, REST_TECHO + 0.12, M["acero"], C_REST)
box("Plafon madera", 0.25, 7.0, REST_TECHO - 0.27, W - 0.1, D, REST_TECHO - 0.25, M["madera_clara"], C_REST)
xs = 0.4
while xs < W - 0.3:   # pérgola frontal de duelas
    box("Duela pergola", xs, 0.5, REST_TECHO - 0.12, xs + 0.07, 7.0, REST_TECHO, M["madera_clara"], C_REST)
    xs += 0.45
# barandal de vidrio continuo a 1.10 m sobre el piso del restaurante
top = LOSA + 1.10
for x0, x1, zb in ((0.25, XC, H_IZQ), (XC, PORCH[0], H_TORRE), (PORCH[0], PORCH[1], LOSA), (PORCH[1], W, H_DER)):
    box("Barandal vidrio", x0, 0.08, zb, x1, 0.12, top, M["vidrio"], C_REST)
    box("Pasamanos", x0, 0.06, top, x1, 0.14, top + 0.04, M["acero"], C_REST)
box("Barandal lateral", W - 0.12, 0.1, LOSA, W - 0.08, 14.9, top, M["vidrio"], C_REST)
box("Barandal lateral 2", W - 0.12, 16.2, LOSA, W - 0.08, D, top, M["vidrio"], C_REST)
box("Pasamanos lateral", W - 0.14, 0.1, top, W - 0.06, 14.9, top + 0.04, M["acero"], C_REST)
# cocina, baños y barra
box("Cocina", 0.25, 16.6, Z, 5.4, D - 0.1, REST_TECHO - 0.27, M["blanco"], C_REST)
box("Cocina pase", 1.0, 16.55, Z + 1.0, 4.6, 16.6, Z + 1.9, M["lampara"], C_REST)
box("Banos restaurante", 5.4, 17.6, Z, 8.4, D - 0.1, REST_TECHO - 0.27, M["blanco"], C_REST)
box("Barra", 6.2, 14.2, Z, 10.8, 14.9, Z + 1.05, M["madera"], C_REST)
box("Barra cubierta", 6.1, 14.1, Z + 1.05, 10.9, 15.0, Z + 1.1, M["marmol"], C_REST)
box("Barra frente luz", 6.2, 14.17, Z + 0.1, 10.8, 14.2, Z + 0.25, M["barra_luz"], C_REST)
box("Contrabarra", 6.2, 16.2, Z, 10.8, 16.6, Z + 2.2, M["madera"], C_REST)
box("Contrabarra repisa luz", 6.3, 16.15, Z + 1.3, 10.7, 16.2, Z + 1.34, M["barra_luz"], C_REST)
for i in range(6):
    x = 6.6 + i * 0.75
    cyl("Banco barra", x, 13.75, Z, Z + 0.75, 0.18, M["acero"], C_REST, 12)


def table(x, y, seats):
    cyl("Mesa", x, y, Z + 0.72, Z + 0.76, 0.45, M["marmol"], C_REST, 24)
    cyl("Mesa pie", x, y, Z, Z + 0.72, 0.05, M["acero"], C_REST, 8)
    for i in range(seats):
        a = i * 2 * math.pi / seats
        cx, cy = x + math.cos(a) * 0.75, y + math.sin(a) * 0.75
        ch = box("Silla rest", -0.22, -0.22, 0, 0.22, 0.22, 0.46, M["madera_clara"], C_REST)
        bk = box("Respaldo rest", 0.18, -0.22, 0.46, 0.22, 0.22, 0.9, M["madera_clara"], C_REST)
        bk.parent = ch
        ch.location = (cx, cy, Z); ch.rotation_euler = (0, 0, a)


for x, y, s in ((2.0, 2.2, 4), (6.6, 2.2, 4), (10.6, 2.2, 4), (2.0, 5.2, 4), (6.6, 5.4, 2), (10.6, 5.2, 4),
                (2.0, 8.6, 4), (5.6, 8.8, 4), (9.4, 8.8, 4), (2.0, 11.8, 4), (5.6, 12.0, 2), (9.4, 11.6, 4)):
    table(x, y, s)
    if y > 7:  # lámpara colgante sobre las mesas techadas
        cyl("Colgante cable", x, y, Z + 1.9, REST_TECHO - 0.27, 0.006, M["acero"], C_REST, 6)
        cyl("Colgante", x, y, Z + 1.75, Z + 1.9, 0.16, M["lampara"], C_REST, 16)
        point_light("Luz colgante", (x, y, Z + 1.65), 45)
for x, y in ((0.7, 0.7), (W - 0.6, 0.7), (W - 0.6, 7.0), (0.8, 14.8), (W - 0.6, 13.5)):
    cyl("Maceta rest", x, y, Z, Z + 0.6, 0.3, M["maceta"], C_REST)
    sphere("Planta rest", x, y, Z + 1.2, 0.6, M["planta"], C_REST)

# focos colgados en zigzag bajo la pérgola (una sola malla)
bm = bmesh.new()
lights_pts = []
for k in range(7):
    ya, yb = 0.9 + k * 0.9, 0.9 + (k + 1) * 0.9
    p0, p1 = Vector((0.4, ya, REST_TECHO - 0.3)), Vector((W - 0.4, yb, REST_TECHO - 0.3))
    for i in range(1, 22):
        s = i / 22
        p = p0.lerp(p1, s); p.z -= math.sin(math.pi * s) * 0.45
        r = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.045)
        bmesh.ops.translate(bm, verts=r["verts"], vec=p)
        if i % 7 == 0:
            lights_pts.append(p.copy())
me = bpy.data.meshes.new("Focos")
bm.to_mesh(me); bm.free(); me.materials.append(M["foco"])
o = bpy.data.objects.new("Focos colgados", me); C_REST.objects.link(o)
for p in lights_pts:
    point_light("Luz focos", (p.x, p.y, p.z - 0.1), 35, (1, 0.82, 0.58), 0.2)
area_light("Luz barra", (8.5, 15.2, REST_TECHO - 0.3), 3.0, 160, (1, 0.9, 0.78))
area_light("Luz cocina", (2.8, 18.3, REST_TECHO - 0.3), 2.0, 120, (1, 0.97, 0.92))

# escalera exterior por el costado derecho (sube de frente hacia atrás)
n = 19; rise = LOSA / n; run = 0.29; y_ini = 15.0 - n * run; xs0, xs1 = W + 0.05, W + 1.25
for i in range(n):
    y = y_ini + i * run
    box("Escalon", xs0, y, 0, xs1, y + run, (i + 1) * rise, M["concreto"], C_REST)
box("Descanso escalera", xs0, 15.0, 0, xs1, 16.2, LOSA, M["concreto"], C_REST)
box("Barandal escalera", xs1, y_ini, 0, xs1 + 0.04, 16.2, LOSA + 0.95, M["vidrio"], C_REST)

# ================================================================= MAPPING (fachada de la notaría)
e = -0.012
wall(0, e, XC, e, 0.02, H_IZQ, 0.004, M["map"], C_MAP, [(0.55, 2.75, 1.0, 2.4)], "Map ala izquierda")
wall(XC, -0.262, PORCH[0], -0.262, 0.02, H_TORRE, 0.004, M["map"], C_MAP, [(3.30, 3.85, 2.0, 2.5)], "Map torre")
wall(PORCH[0] + 0.212, -0.25, PORCH[0] + 0.212, PORCH[2], 0.02, H_TORRE, 0.004, M["map"], C_MAP, (), "Map torre costado")
box("Map trabe", PORCH[0], e - 0.002, 3.0, PORCH[1], e, LOSA, M["map"], C_MAP)
for x in (5.60, 7.57):
    box("Map columna", x - 0.15, e - 0.002, 0.02, x + 0.15, e, 3.0, M["map"], C_MAP)
wall(PORCH[1] - 0.212, 0, PORCH[1] - 0.212, PORCH[2], 0.02, H_DER, 0.004, M["map"], C_MAP, (), "Map bloque costado")
wall(PORCH[1], e, W, e, 0.02, H_DER, 0.004, M["map"], C_MAP, [(8.9, 11.4, 1.0, 2.45)], "Map bloque derecho")
text("NOTARÍA PÚBLICA", (10.55, -0.03, 3.17), (math.radians(90), 0, 0), 0.36, M["texto"], C_MAP, 0.0)

# ================================================================= MUNDO, CÁMARAS Y RENDER
world = bpy.data.worlds.new("Noche")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.010, 0.016, 0.040, 1)
bg.inputs["Strength"].default_value = 1.0
S.world = world
sun = bpy.data.lights.new("Luna", "SUN"); sun.energy = 0.08; sun.color = (0.6, 0.7, 1.0)
so = bpy.data.objects.new("Luna", sun); so.rotation_euler = (math.radians(55), 0, math.radians(-30)); C_LUZ.objects.link(so)


def camera(name, lens, loc, target):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.05; cd.clip_end = 300
    cam = bpy.data.objects.new(name, cd); C_CAM.objects.link(cam)
    tgt = bpy.data.objects.new(name + " objetivo", None); C_CAM.objects.link(tgt)
    cam.location = loc; tgt.location = target
    c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    return cam, tgt


camera("Cam Fachada", 26, (6.4, -17.5, 1.55), (6.4, 0, 2.5))
camera("Cam Aerea", 28, (27, -21, 17), (6.4, 9, 2.0))
camera("Cam Recepcion", 16, (9.9, 2.4, 1.6), (4.6, 7.5, 1.3))
camera("Cam Juntas", 16, (10.2, 13.9, 2.3), (5.5, 11.2, 0.9))
camera("Cam Restaurante", 18, (11.6, 15.6, 5.25), (2.0, 5.0, 4.4))
camera("Cam Terraza", 20, (11.4, 3.4, 5.2), (3.0, -12.0, 4.0))

cam, tgt = camera("Recorrido", 22, (0, 0, 0), (0, 0, 0))
KEYS = [  # segundo, posición de la cámara, punto al que mira
    (0.0, (6.6, -22.0, 1.7), (6.5, 0, 2.4)),
    (4.0, (6.6, -12.0, 1.7), (6.5, 0, 2.4)),
    (7.0, (6.6, -3.5, 1.65), (6.6, 3.0, 1.9)),
    (9.0, (6.6, 1.2, 2.0), (6.6, 6.0, 1.7)),
    (11.0, (6.8, 3.8, 2.0), (5.0, 8.0, 1.6)),
    (13.0, (4.0, 6.0, 2.0), (4.0, 12.0, 1.6)),
    (15.5, (4.0, 11.4, 2.0), (8.5, 12.4, 1.1)),
    (17.5, (6.0, 11.6, 2.0), (9.8, 13.6, 1.0)),
    (18.8, (6.0, 11.6, 2.6), (8.0, 12.5, 1.2)),
    (19.6, (6.0, 11.8, 4.2), (5.0, 9.0, 4.2)),
    (21.5, (6.4, 12.6, 5.3), (2.5, 8.0, 4.7)),
    (24.5, (8.6, 11.0, 5.2), (1.0, 6.0, 4.8)),
    (27.5, (8.0, 5.0, 5.1), (4.0, -10.0, 4.5)),
    (31.0, (14.0, -12.0, 9.0), (6.4, 6.0, 3.5)),
    (36.0, (28.0, -20.0, 17.0), (6.4, 9.0, 3.0)),
]
for sec, p, q in KEYS:
    f = 1 + round(sec * FPS)
    cam.location = p; cam.keyframe_insert("location", frame=f)
    tgt.location = q; tgt.keyframe_insert("location", frame=f)
# la losa y el deck se ocultan mientras la cámara sube de la sala de juntas a la azotea
for o in (losa, deck):
    for f, hide in ((1, False), (1 + round(18.9 * FPS), True), (1 + round(19.7 * FPS), False)):
        o.hide_render = hide; o.keyframe_insert("hide_render", frame=f)
        o.hide_viewport = hide; o.keyframe_insert("hide_viewport", frame=f)
S.camera = cam

S.render.engine = "BLENDER_EEVEE_NEXT"
S.eevee.taa_render_samples = 24
S.eevee.use_shadows = True
S.render.resolution_x, S.render.resolution_y = 1280, 720
S.view_settings.view_transform = "AgX"
S.view_settings.look = "AgX - Medium High Contrast"
S.view_settings.exposure = 0.4
# brillo de los focos y la proyección (glare en el compositor)
S.use_nodes = True
ct = S.node_tree
rl = ct.nodes["Render Layers"]; comp = ct.nodes["Composite"]
gl = ct.nodes.new("CompositorNodeGlare"); gl.glare_type = "FOG_GLOW"; gl.quality = "MEDIUM"
gl.threshold = 1.2; gl.size = 7
ct.links.new(rl.outputs["Image"], gl.inputs["Image"]); ct.links.new(gl.outputs["Image"], comp.inputs["Image"])

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("GUARDADO", OUT, "objetos:", len(bpy.data.objects))
