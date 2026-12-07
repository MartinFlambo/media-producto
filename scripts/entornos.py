"""Entornos de producto: el decorado, la luz y los apoyos alrededor de un producto ya modelado.

En el script del producto, después de modelarlo y antes de montar la cámara:

    import entornos
    e = entornos.montar(sc, piezas, "marmol", metros_por_unidad=0.01)
    ...planos.montar(sc, piezas, guion)
    texto.Rotulos(sc, tinta=e["tinta"]) if e else ...

`piezas` son los objetos del producto; todo lo demás que se vea o ilumine se borra y se sustituye por el
entorno. `metros_por_unidad` es la escala real del producto (1 unidad = 1 cm → 0.01): de ella salen el
tamaño de la mesa, de los objetos de atrezo y de las luces, para que todo esté en proporción.
Con render.py --entorno NOMBRE se cambia el entorno sin tocar el script.

Entornos: estudio_blanco, estudio_oscuro, marmol y madera (de mesa, hasta 20 cm), galeria (peana o suelo) y
salon (suelo, para productos grandes). Necesitan los recursos de Poly Haven
(scripts/polyhaven.py). El producto apoya en la superficie a la altura de su punto más bajo.

Funciones útiles por separado: apoyar(objeto, soportes) deja un objeto descansando sobre otros (contacto
real, calculado con rayos); importar(nombre) trae un modelo de Poly Haven a escala.
"""
import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ENTORNOS = ("estudio_blanco", "estudio_oscuro", "marmol", "madera", "galeria", "salon")
elegido = None          # lo fija render.py con --entorno
RENDERIZABLES = {"MESH", "CURVE", "FONT", "SURFACE", "META", "VOLUME", "CURVES", "POINTCLOUD", "GREASEPENCIL",
                 "LIGHT", "LIGHT_PROBE"}


def _recursos():
    raiz = os.environ.get("MEDIA_RAIZ", os.getcwd())
    return os.path.join(raiz, "recursos", "polyhaven")


def _lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


# ------------------------------------------------------------------ contexto
class Ctx:
    def __init__(self, escena, piezas, mpu):
        self.sc, self.mpu = escena, mpu
        escena.view_layers[0].update()
        self.piezas = [o for o in piezas if o.type in RENDERIZABLES - {"LIGHT", "LIGHT_PROBE"}]
        pts = _vertices(self.piezas)
        self.mini, self.maxi = Vector(pts.min(0)), Vector(pts.max(0))
        self.centro = (self.mini + self.maxi) / 2
        dim = self.maxi - self.mini
        self.S = max(dim)                                  # tamaño del producto, en unidades
        self.r = 0.5 * math.hypot(dim.x, dim.y)            # radio de su huella
        self.suelo = self.mini.z
        self.atrezo = []          # vacíos raíz del atrezo (cada grupo se mueve entero)
        self.soportes = {}        # raíz → superficies sobre las que se apoya
        self.col = bpy.data.collections.new("Entorno")
        escena.collection.children.link(self.col)

    def m(self, metros):
        """metros reales → unidades de la escena"""
        return metros / self.mpu

    def enlazar(self, o):
        self.col.objects.link(o)
        return o


def _vertices(objetos):
    dg = bpy.context.evaluated_depsgraph_get()
    todos = []
    for o in objetos:
        if o.type not in {"MESH", "CURVE", "FONT", "SURFACE", "META"}:
            continue
        ev = o.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            continue
        if me and len(me.vertices):
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            M = np.array(ev.matrix_world)
            todos.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        ev.to_mesh_clear()
    return np.concatenate(todos) if todos else np.zeros((1, 3))


def _arbol(objetos):
    """BVH en coordenadas de mundo con las caras de esos objetos"""
    dg = bpy.context.evaluated_depsgraph_get()
    V, F = [], []
    for o in objetos:
        if o.type not in {"MESH", "CURVE", "FONT", "SURFACE"}:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        base = len(V)
        V += [ev.matrix_world @ v.co for v in me.vertices]
        F += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, F) if F else None


def _mallas(raiz):
    return [o for o in [raiz] + list(raiz.children_recursive) if o.type in {"MESH", "CURVE", "FONT"}]


# ------------------------------------------------------------------ apoyar y colocar
def apoyar(raiz, soportes, sc=None):
    """baja (o sube) el objeto hasta que su parte inferior toca la superficie más alta que tiene debajo.
    Contacto calculado con rayos desde sus puntos más bajos: no flota ni se hunde."""
    (sc or bpy.context.scene).view_layers[0].update()
    arbol = _arbol(soportes)
    pts = _vertices(_mallas(raiz))
    if arbol is None or len(pts) < 2:
        return 0.0
    alto = pts[:, 2].max() - pts[:, 2].min()
    banda = pts[pts[:, 2] <= pts[:, 2].min() + max(alto * 0.04, 1e-4)]
    if len(banda) > 400:
        banda = banda[np.random.default_rng(0).choice(len(banda), 400, replace=False)]
    techo = pts[:, 2].max() + alto * 4 + 1
    huecos = []
    for x, y, z in banda:
        hit = arbol.ray_cast(Vector((x, y, techo)), Vector((0, 0, -1)))
        if hit[0] is not None:
            huecos.append(z - hit[0].z)
    if not huecos:
        return 0.0
    d = min(huecos)
    raiz.location.z -= d
    return d


def meter(raiz, contenedor, sc=None):
    """coloca el objeto dentro de otro (centrado) y lo deja apoyado en su fondo"""
    (sc or bpy.context.scene).view_layers[0].update()
    c = _vertices(_mallas(contenedor))
    p = _vertices(_mallas(raiz))
    raiz.location.x += (c[:, 0].min() + c[:, 0].max()) / 2 - (p[:, 0].min() + p[:, 0].max()) / 2
    raiz.location.y += (c[:, 1].min() + c[:, 1].max()) / 2 - (p[:, 1].min() + p[:, 1].max()) / 2
    raiz.location.z += c[:, 2].max() - p[:, 2].min()
    return apoyar(raiz, _mallas(contenedor), sc)


def _huella(raiz):
    p = _vertices(_mallas(raiz))
    lo, hi = p.min(0), p.max(0)
    return Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)), 0.5 * math.hypot(hi[0] - lo[0], hi[1] - lo[1]), hi[2] - lo[2]


def alrededor(ctx, raiz, angulo, holgura_m, soportes, ocupados, giro=0.0, holgura_s=0.0):
    """pone el objeto junto al producto, en esa dirección (0° derecha, 90° detrás, 180° izquierda),
    sin tocarlo ni tocar lo ya colocado, y lo apoya. La separación es holgura_m metros más holgura_s
    tamaños de producto: así el atrezo queda más lejos cuanto mayor es el producto y no compite con él"""
    raiz.rotation_euler.z += math.radians(giro)
    ctx.sc.view_layers[0].update()
    c0, r, _ = _huella(raiz)
    a = math.radians(angulo)
    direccion = Vector((math.cos(a), math.sin(a)))
    hueco = ctx.m(holgura_m) + holgura_s * ctx.S
    dist = ctx.r + r + hueco
    for _ in range(40):
        destino = ctx.centro.xy + direccion * dist
        libre = all((destino - c).length >= r + rr + hueco * 0.3 for c, rr in ocupados)
        if libre:
            break
        dist += r * 0.25
    raiz.location.x += destino.x - c0.x
    raiz.location.y += destino.y - c0.y
    apoyar(raiz, soportes, ctx.sc)
    ocupados.append((destino.copy(), r))
    ctx.atrezo.append(raiz)
    ctx.soportes[raiz] = soportes
    return raiz


# ------------------------------------------------------------------ recursos
def importar(ctx, nombre, piezas=None):
    """modelo glTF de Poly Haven (en metros) escalado a la escena; devuelve un vacío raíz"""
    ruta = os.path.join(_recursos(), "modelos", nombre, nombre + ".gltf")
    if not os.path.exists(ruta):
        raise FileNotFoundError(ruta + " — ejecutar scripts/polyhaven.py")
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=ruta)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    raiz = bpy.data.objects.new("Atrezo_" + nombre, None)
    ctx.enlazar(raiz)
    for o in nuevos:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        if piezas is not None and o.type == "MESH" and not any(p in o.name for p in piezas):
            bpy.data.objects.remove(o)
            continue
        ctx.enlazar(o)
        if o.parent is None:
            o.parent = raiz
    raiz.scale = (1 / ctx.mpu,) * 3
    return raiz


def textura(nombre, metros_lado, mpu, rugosidad=(0.0, 1.0), brillo=1.0, saturacion=1.0, capa=0.0, relieve=1.0, tinte=None):
    """material PBR con las fotos de Poly Haven, proyectado a su tamaño real"""
    m = bpy.data.materials.new("ent_" + nombre)
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, mp = N("ShaderNodeTexCoord"), N("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (mpu / metros_lado,) * 3
    L(tc.outputs["Object"], mp.inputs[0])

    def img(sufijo, color):
        x = N("ShaderNodeTexImage")
        x.image = bpy.data.images.load(os.path.join(_recursos(), f"{nombre}_{sufijo}.jpg"), check_existing=True)
        if not color:
            x.image.colorspace_settings.name = "Non-Color"
        x.projection, x.projection_blend = "BOX", 0.15
        L(mp.outputs[0], x.inputs[0])
        return x

    hs = N("ShaderNodeHueSaturation")
    hs.inputs["Value"].default_value, hs.inputs["Saturation"].default_value = brillo, saturacion
    L(img("diff", True).outputs[0], hs.inputs["Color"])
    if tinte:       # pintura: color propio con la variación de la foto, sin su tono
        bw, mz = N("ShaderNodeRGBToBW"), N("ShaderNodeMix")
        mz.data_type, mz.blend_type = "RGBA", "MULTIPLY"
        mz.inputs["Factor"].default_value, mz.inputs["A"].default_value = 1.0, _lin(tinte)
        L(hs.outputs[0], bw.inputs[0])
        rng = N("ShaderNodeMapRange"); rng.inputs["To Min"].default_value, rng.inputs["To Max"].default_value = 0.85, 1.05
        L(bw.outputs[0], rng.inputs["Value"])
        cr = N("ShaderNodeCombineColor")
        for k in ("Red", "Green", "Blue"):
            L(rng.outputs[0], cr.inputs[k])
        L(cr.outputs[0], mz.inputs["B"])
        L(mz.outputs["Result"], b.inputs["Base Color"])
    else:
        L(hs.outputs[0], b.inputs["Base Color"])
    mr = N("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = rugosidad
    L(img("rough", False).outputs[0], mr.inputs["Value"])
    L(mr.outputs[0], b.inputs["Roughness"])
    nm = N("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = relieve
    L(img("nor", False).outputs[0], nm.inputs["Color"])
    L(nm.outputs[0], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = capa
    b.inputs["Coat Roughness"].default_value = 0.08
    return m


def marmol_pulido(mpu, base="EEE9E1", veta="8E8A86"):
    """mármol de encimera, sin juntas: fondo cálido con vetas finas y otras más difusas.
    (Poly Haven no tiene mármol en losa continua: sus texturas de mármol son baldosas.)"""
    m = bpy.data.materials.new("ent_marmol")
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, esc = N("ShaderNodeTexCoord"), N("ShaderNodeMapping")
    esc.inputs["Scale"].default_value = (mpu / 0.45, mpu / 0.45, mpu / 0.45)      # vetas a escala real
    esc.inputs["Rotation"].default_value = (0, 0, math.radians(32))
    L(tc.outputs["Object"], esc.inputs[0])

    def vetas(escala, distorsion, grosor, semilla):
        nz = N("ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = escala, 9
        nz.inputs["Distortion"].default_value, nz.inputs["Roughness"].default_value = distorsion, 0.55
        next(i for i in nz.inputs if i.identifier == "W").default_value = semilla
        L(esc.outputs[0], nz.inputs["Vector"])
        a = N("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[1].default_value = 0.5
        L(nz.outputs["Fac"], a.inputs[0])
        ab = N("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L(a.outputs[0], ab.inputs[0])
        r = N("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = 0.0, grosor
        r.inputs["To Min"].default_value, r.inputs["To Max"].default_value = 1.0, 0.0
        L(ab.outputs[0], r.inputs["Value"])
        return r.outputs[0]
    fina, difusa = vetas(1.6, 3.2, 0.012, 1.0), vetas(0.9, 2.4, 0.06, 7.0)
    k = N("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 0.35
    L(difusa, k.inputs[0])
    total = N("ShaderNodeMath"); total.operation = "MAXIMUM"; total.use_clamp = True
    L(fina, total.inputs[0]); L(k.outputs[0], total.inputs[1])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs["A"].default_value, mx.inputs["B"].default_value = _lin(base), _lin(veta)
    L(total.outputs[0], mx.inputs["Factor"])
    L(mx.outputs["Result"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.12
    b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = 0.5, 0.04
    b.inputs["Subsurface Weight"].default_value = 0.08
    return m


def material(nombre, color, rugoso=0.5, metal=0.0, emision=0.0):
    m = bpy.data.materials.new("ent_" + nombre)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = _lin(color) if isinstance(color, str) else color
    b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = rugoso, metal
    if emision:
        b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value
        b.inputs["Emission Strength"].default_value = emision
    return m


# ------------------------------------------------------------------ mundo y luces
def _direccion_mas_brillante(imagen):
    w, h = imagen.size
    a = np.empty(w * h * 4, np.float32)
    imagen.pixels.foreach_get(a)
    lum = a.reshape(h, w, 4)[..., :3].mean(2)
    k = 8
    s = lum[:h // k * k, :w // k * k].reshape(h // k, k, w // k, k).mean((1, 3))
    y, x = np.unravel_index(s.argmax(), s.shape)
    u, v = (x + 0.5) / s.shape[1], (y + 0.5) / s.shape[0]          # fila 0 = abajo
    phi, theta = (u - 0.5) * 2 * math.pi, (v - 0.5) * math.pi
    return Vector((-math.cos(phi) * math.cos(theta), math.sin(phi) * math.cos(theta), math.sin(theta)))


def mundo(ctx, hdri, fuerza=1.0, ventana_azimut=None, visible=False, fondo="111111"):
    """HDRI que ilumina y se refleja. Si ventana_azimut (grados, 0 = derecha, 90 = detrás) se gira para
    que su zona más brillante quede ahí; devuelve la dirección de esa luz para alinear el sol."""
    w = bpy.data.worlds.new("ent_mundo")
    ctx.sc.world = w
    nt = w.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    tc, mp, env = N("ShaderNodeTexCoord"), N("ShaderNodeMapping"), N("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(_recursos(), hdri + "_2k.hdr"), check_existing=True)
    L(tc.outputs["Generated"], mp.inputs[0])
    L(mp.outputs[0], env.inputs[0])
    luz = N("ShaderNodeBackground")
    luz.inputs["Strength"].default_value = fuerza
    L(env.outputs[0], luz.inputs["Color"])
    out = N("ShaderNodeOutputWorld")
    t = _direccion_mas_brillante(env.image)
    direccion = t
    if ventana_azimut is not None:
        rho = math.atan2(t.y, t.x) - math.radians(ventana_azimut)
        mp.inputs["Rotation"].default_value = (0, 0, rho)
        direccion = Matrix.Rotation(rho, 3, "Z").inverted() @ t
    if visible:
        L(luz.outputs[0], out.inputs[0])
    else:   # la cámara ve un fondo liso; reflejos e iluminación, del HDRI
        lp, mz, liso = N("ShaderNodeLightPath"), N("ShaderNodeMixShader"), N("ShaderNodeBackground")
        liso.inputs["Color"].default_value = _lin(fondo)
        L(lp.outputs["Is Camera Ray"], mz.inputs[0])
        L(luz.outputs[0], mz.inputs[1])
        L(liso.outputs[0], mz.inputs[2])
        L(mz.outputs[0], out.inputs[0])
    return direccion.normalized()


def caja_luz(ctx, nombre, azimut, elevacion, distancia, ancho, alto, irradiancia, color=(1, 1, 1),
             objetivo=None, reflejo=True, apertura=None):
    """softbox: luz de área rectangular; con reflejo=True su forma aparece en los brillos del producto.
    azimut 0° = de frente (lado de la cámara), 90° = derecha, 180° = detrás. Medidas en tamaños de producto."""
    S = ctx.S
    a, e = math.radians(azimut), math.radians(elevacion)
    objetivo = objetivo or ctx.centro
    pos = objetivo + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * distancia * S
    # un softbox nunca atraviesa el suelo: si su borde inferior quedaría por debajo, se sube
    inclinacion = abs(math.cos(math.atan2((objetivo - pos).z, (objetivo - pos).xy.length)))
    bajo = pos.z - 0.5 * alto * S * inclinacion
    if bajo < ctx.suelo + 0.05 * S:
        pos.z += ctx.suelo + 0.05 * S - bajo
    l = bpy.data.lights.new(nombre, "AREA")
    l.shape, l.size, l.size_y = "RECTANGLE", ancho * S, alto * S
    l.color = color
    d = (pos - objetivo).length
    l.energy = irradiancia * math.pi * d * d          # misma iluminación sea cual sea el tamaño del producto
    l.use_shadow_jitter, l.shadow_jitter_overblur = True, 10.0
    if apertura:                                     # rejilla (grid): la luz no se derrama sobre el fondo
        l.spread = math.radians(apertura)
    o = ctx.enlazar(bpy.data.objects.new(nombre, l))
    o.location = pos
    o.rotation_euler = (objetivo - pos).to_track_quat("-Z", "Y").to_euler()
    # Cycles y EEVEE ya muestran la forma de una luz de área en los reflejos: no hace falta un panel aparte.
    # Las luces que solo rellenan el decorado no deben aparecer en brillos del producto.
    if not reflejo:
        o.visible_glossy = False
        l.specular_factor = 0.0
    o.visible_transmission = False                   # a través del vidrio no se ve el foco, solo su efecto
    return o


def trasluz(ctx, irradiancia=0.55):
    """foco suave justo detrás del producto, invisible para la cámara: hace brillar líquidos y vidrios
    (como la cartulina iluminada que se pone detrás de un frasco). En un producto opaco solo recorta el borde."""
    S = ctx.S
    l = bpy.data.lights.new("trasluz", "AREA")
    l.shape, l.size, l.size_y = "RECTANGLE", S * 0.7, S * 0.9
    d = 1.4 * S
    l.energy = irradiancia * math.pi * d * d
    l.color = (1.0, 0.93, 0.82)
    o = ctx.enlazar(bpy.data.objects.new("trasluz", l))
    o.location = ctx.centro + Vector((0, d, -0.05 * S))
    o.rotation_euler = (ctx.centro - o.location).to_track_quat("-Z", "Y").to_euler()
    o.visible_glossy = False
    l.specular_factor = 0.0
    return o


def sol(ctx, direccion, irradiancia, angulo, color=(1, 1, 1)):
    l = bpy.data.lights.new("ent_sol", "SUN")
    l.energy, l.angle, l.color = irradiancia, math.radians(angulo), color
    l.use_shadow_jitter = True
    o = ctx.enlazar(bpy.data.objects.new("ent_sol", l))
    o.rotation_euler = (-direccion).to_track_quat("-Z", "Y").to_euler()
    return o


def persiana(ctx, direccion, distancia, lamas=13, hueco=0.55):
    """lamas fuera de cuadro entre el sol y el producto: solo proyectan sombra (rayas de persiana)"""
    S = ctx.S
    centro = ctx.centro + direccion * distancia * S
    giro = direccion.to_track_quat("Z", "Y")
    paso = 4.6 * S / lamas
    for i in range(lamas):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=(16 * S, paso * (1 - hueco), 0.01 * S), verts=bm.verts)
        me = bpy.data.meshes.new("lama")
        bm.to_mesh(me)
        bm.free()
        o = ctx.enlazar(bpy.data.objects.new("ent_lama", me))
        o.matrix_world = Matrix.Translation(centro) @ giro.to_matrix().to_4x4() @ Matrix.Translation((0, (i - lamas / 2) * paso, 0))
        for k in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
            setattr(o, k, False)


def sonda(ctx, plano=False):
    p = bpy.data.lightprobes.new("ent_sonda", "PLANE" if plano else "SPHERE")
    o = ctx.enlazar(bpy.data.objects.new("ent_sonda", p))
    if plano:
        o.location = (ctx.centro.x, ctx.centro.y, ctx.suelo + 0.001 * ctx.S)
        o.scale = (ctx.S * 8,) * 3
    else:
        o.location = ctx.centro
        p.influence_distance = ctx.S * 6
    return o


# ------------------------------------------------------------------ decorados
def ciclorama(ctx, mat, radio=11.0, curva=3.0, alto=11.0):
    """fondo infinito alrededor del producto (suelo + curva + pared), sin esquinas ni horizonte"""
    S = ctx.S
    perfil = [(0.0, 0.0), (radio - curva, 0.0)]
    for i in range(1, 17):
        a = math.pi / 2 * i / 16
        perfil.append((radio - curva + curva * math.sin(a), curva * (1 - math.cos(a))))
    perfil.append((radio, alto))
    V, F, n, seg = [], [], len(perfil), 160
    for k in range(seg):
        t = 2 * math.pi * k / seg
        V += [(ctx.centro.x + r * S * math.cos(t), ctx.centro.y + r * S * math.sin(t), ctx.suelo + z * S) for r, z in perfil]
    for k in range(seg):
        q = (k + 1) % seg
        F += [(k * n + i, k * n + i + 1, q * n + i + 1, q * n + i) for i in range(n - 1)]
    me = bpy.data.meshes.new("ciclorama")
    me.from_pydata(V, [], F)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=S * 1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.normal_flip()          # normales hacia dentro
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    return ctx.enlazar(bpy.data.objects.new("ent_ciclorama", me))


def mesa(ctx, mat, ancho_m, fondo_m, grosor_m=0.03):
    """tablero con canto biselado. Se alarga hacia la cámara y a los lados lo necesario para que ningún
    plano (tampoco en vertical) vea su borde delantero: si se viera, parecería flotar sobre el fondo."""
    S = ctx.S
    w = max(ctx.m(ancho_m), 30 * S)
    delante = 16 * S
    detras = max(ctx.m(fondo_m) * 0.6, 7 * S)
    g = ctx.m(grosor_m)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(w, delante + detras, g), verts=bm.verts)
    me = bpy.data.meshes.new("tablero")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = ctx.enlazar(bpy.data.objects.new("ent_tablero", me))
    o.location = (ctx.centro.x, ctx.centro.y + (detras - delante) / 2, ctx.suelo - g / 2)
    bv = o.modifiers.new("canto", "BEVEL")
    bv.width, bv.segments = g * 0.12, 4
    for p in me.polygons:
        p.use_smooth = True
    return o


# ------------------------------------------------------------------ los cuatro entornos
def estudio_blanco(ctx):
    """clave alta: ciclorama blanco, softbox cenital grande, principal a 45° y relleno"""
    blanco = material("ciclorama_blanco", "EDEBE7", rugoso=0.62)
    ciclorama(ctx, blanco)
    mundo(ctx, "studio_small_09", 0.35, visible=False, fondo="EDEBE7")
    caja_luz(ctx, "cenital", 8, 78, 3.3, 2.6, 2.6, 4.2)
    caja_luz(ctx, "principal", -55, 18, 3.0, 1.2, 2.6, 5.0, (1.0, 0.98, 0.95))
    caja_luz(ctx, "relleno", 60, 10, 3.6, 1.4, 2.6, 1.3)
    caja_luz(ctx, "recorte", 145, 15, 2.8, 0.4, 2.6, 3.0)
    # el fondo se ilumina aparte para que quede casi blanco sin quemar el producto
    # entre el producto y la pared, mirando a la pared: no deja sombra del producto ni se refleja en él
    caja_luz(ctx, "fondo", 0, 40, 5.0, 10.0, 6.0, 4.0, objetivo=ctx.centro + Vector((0, 10 * ctx.S, 2.0 * ctx.S)), reflejo=False)
    return {"tinta": "141414", "acento": "C2873A"}


def estudio_oscuro(ctx):
    """clave baja: fondo gris carbón, suelo de metacrilato negro y dos tiras de recorte detrás"""
    m = bpy.data.materials.new("ent_ciclorama_oscuro")
    nt = m.node_tree
    N, L = nt.nodes.new, nt.links.new
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, sep = N("ShaderNodeTexCoord"), N("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs[0])
    mr = N("ShaderNodeMapRange")              # 0 en el suelo, 1 en la pared
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = ctx.suelo + 0.05 * ctx.S, ctx.suelo + 1.2 * ctx.S
    L(sep.outputs["Z"], mr.inputs["Value"])
    for k, a, z in (("Base Color", _lin("050506"), _lin("1E1E21")),):
        mx = N("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.inputs["A"].default_value, mx.inputs["B"].default_value = a, z
        L(mr.outputs[0], mx.inputs["Factor"])
        L(mx.outputs["Result"], b.inputs[k])
    rg = N("ShaderNodeMapRange")
    rg.inputs["To Min"].default_value, rg.inputs["To Max"].default_value = 0.12, 0.55   # metacrilato: reflejo suave
    L(mr.outputs[0], rg.inputs["Value"])
    L(rg.outputs[0], b.inputs["Roughness"])
    ciclorama(ctx, m)
    # sin HDRI: en EEVEE, donde el reflejo del suelo no encuentra la pared, mostraría sus focos como una franja
    w = bpy.data.worlds.new("ent_mundo"); ctx.sc.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = _lin("0B0B0C"), 1.0
    caja_luz(ctx, "tira_izq", -118, 14, 2.4, 0.3, 2.6, 4.5, (1.0, 0.97, 0.92), apertura=40)
    caja_luz(ctx, "tira_der", 118, 14, 2.4, 0.3, 2.6, 4.5, (1.0, 0.97, 0.92), apertura=40)
    # principal suave desde arriba y delante: en productos opacos y oscuros, sin ella solo se verían los bordes
    caja_luz(ctx, "cenital", 0, 84, 3.2, 1.8, 1.4, 3.6)   # tan alta que su reflejo cae en las caras de arriba, no en la frontal
    caja_luz(ctx, "frente", -25, 12, 4.0, 2.4, 1.2, 1.1, reflejo=False)
    trasluz(ctx)
    caja_luz(ctx, "halo", 0, 10, 5.0, 9.0, 7.0, 1.4, objetivo=ctx.centro + Vector((0, 10.9 * ctx.S, 6.5 * ctx.S)), reflejo=False)   # degradado alto, sin franja de horizonte
    sonda(ctx, plano=True)
    return {"tinta": "FFFFFF", "acento": "D8A65A"}


MESA_MAXIMO = 0.20      # metros: por encima, un objeto sobre una mesa con atrezo de mesa parece de juguete
DE_MESA = ("marmol", "madera")


def _pila_de_libros(ctx, soportes, ocupados, angulo, holgura_m, piezas, giro=12):
    libros = []
    for i, pieza in enumerate(piezas):
        lb = importar(ctx, "book_encyclopedia_set_01", piezas=[pieza])
        lb.rotation_euler = (0, math.radians(-90), math.radians((9, -6, 4, -8, 6)[i % 5]))   # tumbado, lomo legible
        libros.append(lb)
    alrededor(ctx, libros[0], angulo, holgura_m, soportes, ocupados, giro=giro)
    for i, lb in enumerate(libros[1:], 1):
        ctx.sc.view_layers[0].update()
        c, _, _ = _huella(libros[0])
        c2, _, _ = _huella(lb)
        lb.location.x += c.x - c2.x + ctx.m(0.008) * (1 if i % 2 else -1)
        lb.location.y += c.y - c2.y + ctx.m(0.006)
        lb.location.z = libros[0].location.z + ctx.m(0.5)
        apoyar(lb, soportes + [o for l in libros[:i] for o in _mallas(l)], ctx.sc)
    _agrupar(libros[0], libros[1:])
    return libros


def _agrupar(base, hijos):
    """lo apilado viaja con lo de abajo si hay que moverlo"""
    bpy.context.scene.view_layers[0].update()
    for h in hijos:
        mw = h.matrix_world.copy()
        h.parent = base
        h.matrix_world = mw


def _encima(ctx, objeto, debajo):
    """centra un objeto sobre otros y lo deja apoyado en ellos"""
    ctx.sc.view_layers[0].update()
    c, _, _ = _huella(debajo[-1])
    c2, _, _ = _huella(objeto)
    objeto.location.x += c.x - c2.x
    objeto.location.y += c.y - c2.y
    objeto.location.z += ctx.m(1.5)
    apoyar(objeto, [o for d in debajo for o in _mallas(d)], ctx.sc)


def marmol(ctx):
    """encimera de mármol con luz de ventana y sombra de persiana; jarrón y planta desenfocados detrás"""
    tab = mesa(ctx, marmol_pulido(ctx.mpu), 1.6, 0.7)
    d = mundo(ctx, "modern_bathroom", 0.9, ventana_azimut=125, visible=True)
    sol_dir = Vector((d.x, d.y, 0)).normalized() * math.cos(math.radians(38)) + Vector((0, 0, math.sin(math.radians(38))))
    sol(ctx, sol_dir, 3.2, 1.2, (1.0, 0.96, 0.9))
    persiana(ctx, sol_dir, 4.0)
    caja_luz(ctx, "relleno", 35, 15, 4.0, 2.5, 2.0, 0.45, reflejo=False)
    ocupados = [(ctx.centro.xy.copy(), ctx.r)]
    alrededor(ctx, importar(ctx, "ceramic_vase_02"), 118, 0.32, [tab], ocupados, giro=20)
    alrededor(ctx, importar(ctx, "potted_plant_04"), 64, 0.44, [tab], ocupados, giro=-35)
    return {"tinta": "FFFFFF", "acento": "E8B46A"}


def madera(ctx):
    """mesa de madera con luz cálida de tarde; libros apilados con una planta encima y un limón"""
    tab = mesa(ctx, textura("wood_table_001", 1.5, ctx.mpu, rugosidad=(0.35, 0.75), relieve=0.8), 1.8, 0.9, grosor_m=0.04)
    d = mundo(ctx, "photo_studio_loft_hall", 0.75, ventana_azimut=150, visible=True)
    sol_dir = Vector((d.x, d.y, 0)).normalized() * math.cos(math.radians(24)) + Vector((0, 0, math.sin(math.radians(24))))
    sol(ctx, sol_dir, 3.0, 5.0, (1.0, 0.86, 0.68))
    caja_luz(ctx, "relleno", 40, 18, 4.0, 2.5, 2.0, 0.5, (0.92, 0.95, 1.0), reflejo=False)
    ocupados = [(ctx.centro.xy.copy(), ctx.r)]
    libros = _pila_de_libros(ctx, [tab], ocupados, 126, 0.26, ("book01", "book04", "book07"))
    planta = importar(ctx, "potted_plant_04")
    _encima(ctx, planta, libros)
    _agrupar(libros[0], [planta])
    limon = importar(ctx, "lemon")
    limon.rotation_euler = (math.radians(90), 0, 0)       # un limón descansa de lado, no de pie
    alrededor(ctx, limon, 24, 0.07, [tab], ocupados, giro=30)
    return {"tinta": "FFFFFF", "acento": "E8B46A"}


def _sin_reverso(m):
    """paredes y techo: desde fuera (si la cámara saliera) no se ven"""
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    orig = out.inputs["Surface"].links[0].from_socket
    geo, lp = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeLightPath")
    y = nt.nodes.new("ShaderNodeMath"); y.operation = "MULTIPLY"
    nt.links.new(geo.outputs["Backfacing"], y.inputs[0]); nt.links.new(lp.outputs["Is Camera Ray"], y.inputs[1])
    tr, mz = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(y.outputs[0], mz.inputs[0]); nt.links.new(orig, mz.inputs[1]); nt.links.new(tr.outputs[0], mz.inputs[2])
    nt.links.new(mz.outputs[0], out.inputs["Surface"])
    m.use_backface_culling = True
    return m


def _plano(ctx, nombre, esquinas, mat):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([ctx.m(1) * Vector(e) for e in esquinas], [], [list(range(len(esquinas)))])
    me.materials.append(mat)
    o = ctx.enlazar(bpy.data.objects.new(nombre, me))
    return o


def habitacion(ctx, ancho_m, fondo_m, alto_m, suelo_z, mat_suelo, mat_pared, ventana=(2.4, 0.45, 3.0)):
    """habitación real alrededor del producto (centrado), con un ventanal en la pared izquierda.
    ventana = (ancho, alto del alféizar, alto del dintel) en metros. Devuelve (suelo, centro de la ventana)."""
    W, F, H = ancho_m / 2, fondo_m / 2, alto_m
    cx, cy = ctx.centro.x * ctx.mpu, ctx.centro.y * ctx.mpu
    z0 = suelo_z * ctx.mpu
    P = lambda x, y, z: (cx + x, cy + y, z0 + z)
    suelo = _plano(ctx, "ent_suelo", [P(-W, -F, 0), P(W, -F, 0), P(W, F, 0), P(-W, F, 0)], mat_suelo)
    pared = _sin_reverso(mat_pared)
    _plano(ctx, "ent_techo", [P(-W, -F, H), P(-W, F, H), P(W, F, H), P(W, -F, H)], pared)
    _plano(ctx, "ent_pared_fondo", [P(-W, F, 0), P(W, F, 0), P(W, F, H), P(-W, F, H)], pared)
    _plano(ctx, "ent_pared_frente", [P(W, -F, 0), P(-W, -F, 0), P(-W, -F, H), P(W, -F, H)], pared)
    _plano(ctx, "ent_pared_der", [P(W, F, 0), P(W, -F, 0), P(W, -F, H), P(W, F, H)], pared)
    a, z1, z2 = ventana[0] / 2, ventana[1], ventana[2]
    for nombre, (ya, yb, za, zb) in (("abajo", (-F, F, 0, z1)), ("arriba", (-F, F, z2, H)),
                                     ("delante", (-F, -a, z1, z2)), ("detras", (a, F, z1, z2))):
        _plano(ctx, "ent_pared_izq_" + nombre, [P(-W, ya, za), P(-W, yb, za), P(-W, yb, zb), P(-W, ya, zb)], pared)
    marco = material("marco_ventana", "2A2A2C", rugoso=0.4, metal=0.6)
    def barra(nombre, centro, tam):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=tam, verts=bm.verts)
        me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free(); me.materials.append(marco)
        o = ctx.enlazar(bpy.data.objects.new(nombre, me)); o.location = Vector(P(*centro)) / ctx.mpu
        o.scale = (1 / ctx.mpu,) * 3
    for i, y in enumerate((-a / 3, a / 3)):                          # parteluces: dibujan la sombra de la ventana
        barra("ent_parteluz%d" % i, (-W, y, (z1 + z2) / 2), (0.06, 0.05, z2 - z1))
    barra("ent_travesano", (-W, 0, z1 + (z2 - z1) * 0.62), (0.06, 2 * a, 0.05))
    hueco = Vector(P(-W, 0, (z1 + z2) / 2)) / ctx.mpu
    ctx.pared_fondo = (cy + F) / ctx.mpu
    ctx.sc["radio_libre"] = (min(W, F) - 0.45) / ctx.mpu            # para que planos.py no saque la cámara
    return suelo, hueco


def peana(ctx, alto_m=0.9, color="F1EFEA"):
    """pedestal de exposición bajo el producto (alturas habituales 0,6-1 m; tablero 38-55 cm)"""
    lado = max(0.38, ctx.r * ctx.mpu * 2 * 1.25)
    m = material("peana", color, rugoso=0.55)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(ctx.m(lado), ctx.m(lado), ctx.m(alto_m)), verts=bm.verts)
    me = bpy.data.meshes.new("peana"); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = ctx.enlazar(bpy.data.objects.new("ent_peana", me))
    o.location = (ctx.centro.x, ctx.centro.y, ctx.suelo - ctx.m(alto_m) / 2)
    bv = o.modifiers.new("canto", "BEVEL"); bv.width, bv.segments = ctx.m(0.004), 3
    return o, ctx.suelo - ctx.m(alto_m)


def _luz_de_ventana(ctx, hueco, elevacion, irradiancia, color=(1.0, 0.95, 0.88)):
    """sol que entra por la ventana y cae cerca del producto, más un relleno de cielo desde la ventana"""
    hacia = hueco - ctx.centro
    hacia.z = 0
    hacia.normalize()
    d = hacia * math.cos(math.radians(elevacion)) + Vector((0, 0, math.sin(math.radians(elevacion))))
    sol(ctx, d, irradiancia, 1.5, color)
    l = bpy.data.lights.new("cielo_ventana", "AREA")
    l.shape, l.size, l.size_y = "RECTANGLE", ctx.m(2.2), ctx.m(2.4)
    dist = (hueco - ctx.centro).length
    l.energy, l.color = 2.4 * math.pi * dist * dist, (0.95, 0.97, 1.0)
    o = ctx.enlazar(bpy.data.objects.new("cielo_ventana", l))
    o.location = hueco + Vector((ctx.m(0.05), 0, 0))
    o.rotation_euler = (ctx.centro - o.location).to_track_quat("-Z", "Y").to_euler()
    o.visible_glossy = False


def contra_pared(ctx, raiz, x_m, soportes, giro=0.0, hueco_m=0.02):
    """los muebles van contra la pared del fondo, no en mitad de la sala"""
    raiz.rotation_euler.z += math.radians(giro)
    ctx.sc.view_layers[0].update()
    p = _vertices(_mallas(raiz))
    raiz.location.x += ctx.centro.x + ctx.m(x_m) - (p[:, 0].min() + p[:, 0].max()) / 2
    raiz.location.y += ctx.pared_fondo - ctx.m(hueco_m) - p[:, 1].max()
    apoyar(raiz, soportes, ctx.sc)
    ctx.atrezo.append(raiz)
    ctx.soportes[raiz] = soportes
    return raiz


def galeria(ctx):
    """sala de exposición: hormigón pulido, paredes blancas, ventanal con sol; el producto sobre una peana
    (o en el suelo si es grande), una planta grande y una segunda peana más baja con un jarrón"""
    grande = ctx.S * ctx.mpu > 0.6
    if grande:
        base, suelo_z = None, ctx.suelo
    else:
        base, suelo_z = peana(ctx, 0.9)
    suelo, hueco = habitacion(ctx, 7.0, 7.0, 3.6, suelo_z,
                              textura("smooth_concrete_floor", 2.0, ctx.mpu, rugosidad=(0.18, 0.5), relieve=0.5, tinte="BDB8B0"),
                              textura("white_plaster_02", 1.0, ctx.mpu, rugosidad=(0.7, 0.95), relieve=0.4, tinte="F1ECE4"))
    mundo(ctx, "kloofendal_48d_partly_cloudy_puresky", 1.0, visible=True)
    _luz_de_ventana(ctx, hueco, 22, 4.5)   # bajo para que el sol entre por el hueco y llegue al producto
    caja_luz(ctx, "rebote", 20, 70, 6.0, 6.0, 6.0, 1.1, (1.0, 0.95, 0.88), reflejo=False)
    ocupados = [(ctx.centro.xy.copy(), ctx.r + (ctx.m(0.3) if base else 0))]
    alrededor(ctx, importar(ctx, "potted_plant_02"), 140, 0.9, [suelo], ocupados, giro=30)
    if base:
        segunda = bpy.data.objects.new("Atrezo_peana_baja", None); ctx.enlazar(segunda)
        p2, _ = peana(ctx, 0.55)
        p2.parent = segunda
        segunda.location.z = suelo_z - (ctx.suelo - ctx.m(0.55))
        jarron = importar(ctx, "ceramic_vase_02")
        alrededor(ctx, segunda, 38, 0.75, [suelo], ocupados)
        _encima(ctx, jarron, [segunda])
        _agrupar(segunda, [jarron])
    return {"tinta": "141414", "acento": "C2873A"}


def salon(ctx):
    """salón con suelo de espiga y luz de ventana, para productos grandes que van en el suelo (muebles, bicis...)"""
    suelo, hueco = habitacion(ctx, 6.0, 5.4, 2.8, ctx.suelo,
                              textura("herringbone_parquet", 2.0, ctx.mpu, rugosidad=(0.3, 0.6), relieve=0.6),
                              textura("white_plaster_02", 1.0, ctx.mpu, rugosidad=(0.7, 0.95), relieve=0.4, tinte="E8E1D6"),
                              ventana=(2.2, 0.5, 2.4))
    mundo(ctx, "kloofendal_48d_partly_cloudy_puresky", 1.0, visible=True)
    _luz_de_ventana(ctx, hueco, 24, 4.0, (1.0, 0.92, 0.8))
    caja_luz(ctx, "rebote", 20, 70, 5.0, 5.0, 5.0, 0.5, (1.0, 0.96, 0.9), reflejo=False)
    ocupados = [(ctx.centro.xy.copy(), ctx.r)]
    alrededor(ctx, importar(ctx, "potted_plant_02"), 150, 0.5, [suelo], ocupados, giro=40)
    contra_pared(ctx, importar(ctx, "wooden_display_shelves_01"), 1.35, [suelo], giro=90)
    return {"tinta": "FFFFFF", "acento": "E8B46A"}


CONSTRUCTORES = {f.__name__: f for f in (estudio_blanco, estudio_oscuro, marmol, madera, galeria, salon)}


# ------------------------------------------------------------------ montaje
def limpiar(escena, piezas):
    """borra todo lo que se ve o ilumina y no es del producto (cámaras y vacíos se quedan)"""
    conservar = set(piezas)
    for p in piezas:
        o = p.parent
        while o:
            conservar.add(o)
            o = o.parent
    for o in list(escena.collection.all_objects):
        if o.type in RENDERIZABLES and o not in conservar:
            bpy.data.objects.remove(o, do_unlink=True)


def calidad(escena, ctx):
    """ajustes para sombras de contacto y reflejos creíbles (EEVEE); Cycles ya los calcula"""
    if escena.render.engine != "BLENDER_EEVEE":
        return
    e = escena.eevee
    e.use_raytracing, e.ray_tracing_method = True, "SCREEN"
    e.ray_tracing_options.resolution_scale = "1"
    e.use_fast_gi = True
    e.fast_gi_method = "GLOBAL_ILLUMINATION"
    e.fast_gi_distance = ctx.S * 0.6
    e.use_shadows = True
    e.shadow_ray_count, e.shadow_step_count = 3, 16
    e.shadow_resolution_scale = 1.0
    e.taa_render_samples = max(e.taa_render_samples, 96)


_ultimo = None


class Visibilidad:
    """mide si el atrezo se interpone entre una posición de cámara y el producto (el atrezo no se mueve:
    es la cámara la que debe elegir por dónde pasar)"""
    def __init__(self, escena):
        ctx = _ultimo
        self.activo = ctx is not None and bool(ctx.atrezo)
        if not self.activo:
            return
        self.escena = escena
        rng = np.random.default_rng(1)
        pts = _vertices(ctx.piezas)
        self.pts = [Vector(p) for p in pts[rng.choice(len(pts), min(60, len(pts)), replace=False)]]
        self.producto = set(ctx.piezas)
        self.atrezo = set(o for r in ctx.atrezo for o in [r] + list(r.children_recursive))
        self.margen = ctx.S * 0.01
        self.dg = bpy.context.evaluated_depsgraph_get()

    def tapado(self, pos):
        """fracción del producto que tapa el atrezo vista desde pos"""
        if not self.activo:
            return 0.0
        n = 0
        for p in self.pts:
            v = p - pos
            hit, _, _, _, obj, _ = self.escena.ray_cast(self.dg, pos, v.normalized(), distance=v.length - self.margen)
            if hit and obj in self.atrezo:
                n += 1
        return n / len(self.pts)


def montar(escena, piezas, nombre=None, metros_por_unidad=0.01):
    nombre = elegido or nombre
    if not nombre:
        return None
    if nombre not in CONSTRUCTORES:
        raise ValueError("entorno desconocido: %s (hay %s)" % (nombre, ", ".join(ENTORNOS)))
    limpiar(escena, piezas)
    ctx = Ctx(escena, piezas, metros_por_unidad)
    if nombre in DE_MESA and ctx.S * metros_por_unidad > MESA_MAXIMO:
        print("AVISO entorno %s es de mesa y el producto mide %.0f cm: se usa galeria"
              % (nombre, ctx.S * metros_por_unidad * 100))
        nombre = "galeria"
    info = CONSTRUCTORES[nombre](ctx)
    sonda(ctx)
    calidad(escena, ctx)
    escena.view_layers[0].update()
    info.update(nombre=nombre, suelo=ctx.suelo, tamano=ctx.S)
    escena["suelo"] = ctx.suelo          # planos.py no baja la cámara por debajo de la superficie
    escena["entorno"] = nombre           # planos.py evita que la cámara pase por detrás del atrezo
    global _ultimo
    _ultimo = ctx
    escena["metros_por_unidad"] = metros_por_unidad   # planos.py convierte el diafragma a escala real
    print("ENTORNO", nombre, "producto %.1f cm" % (ctx.S * metros_por_unidad * 100))
    return info
