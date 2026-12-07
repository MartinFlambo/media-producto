"""Biblioteca de planos de cámara para cualquier producto.

En el script del producto (o en un envoltorio), ejecutado con render.py:

    import planos
    planos.montar(sc, objetos, [
        ("presentacion", 2.0),
        ("macro", 1.5, {"punto": (0.0, 0.5, 0.65)}),
        ("giro", 3.0, {"grados": 360}),
        ("cierre", 2.0, {"hueco": "derecha"}),
    ])

`objetos` son las piezas del producto: de su caja salen las distancias, así que vale para cualquier tamaño.
El frente del producto mira hacia -Y. `punto` es relativo a la caja: (x de -0.5 a 0.5, y de 0 delante a 1
detrás, z de 0 abajo a 1 arriba). Entre un plano y otro hay corte, salvo que el plano diga "entrada": "negro", "blanco" (fundido a través
de ese color) o "barrido" (latigazo con desenfoque horizontal). Las transiciones las pinta post.py.

"deja": "arriba" en un plano con texto: en cuadrado y vertical aparta el producto para que no se pisen.

Opciones comunes: acimut (grados; 0 = de frente, + hacia la derecha), altura (grados sobre la horizontal),
distancia (multiplicador del encuadre que encaja el producto), lente (mm), diafragma (número f real, como en
una cámara: f/2 desenfoca mucho, f/11 poco; se convierte con la escala del producto que fija entornos.py).
"""
import math

import bpy
from mathutils import Vector

import formato


def _suave(t):
    return t * t * (3 - 2 * t)


def _mezcla(a, b, t):
    return a + (b - a) * t


class Sujeto:
    def __init__(self, escena, objetos):
        escena.view_layers[0].update()
        pts = [o.matrix_world @ Vector(c) for o in objetos
               if o.type in {"MESH", "CURVE", "FONT"} for c in o.bound_box]
        self.mini = Vector([min(p[i] for p in pts) for i in range(3)])
        self.maxi = Vector([max(p[i] for p in pts) for i in range(3)])
        self.centro = (self.mini + self.maxi) / 2
        self.ancho, self.fondo, self.alto = self.maxi - self.mini
        r = escena.render
        lado = max(r.resolution_x, r.resolution_y)
        self.sensor_x = 36.0 * r.resolution_x / lado
        self.sensor_y = 36.0 * r.resolution_y / lado
        self.estrecho = formato.estrecho(escena)
        self.vertical = r.resolution_y > r.resolution_x * 1.5

    k_lente = 1.0

    def lente(self, opciones, por_defecto):
        """objetivo del plano; en una habitación se acorta para que la cámara quepa dentro (como en interiores)"""
        return opciones.get("lente", por_defecto * self.k_lente)

    def punto(self, rel):
        x, y, z = rel
        return Vector((self.centro.x + x * self.ancho, self.mini.y + y * self.fondo, self.mini.z + z * self.alto))

    def encaje(self, lente, margen=1.25):
        """distancia a la que el producto entero cabe en el encuadre"""
        ancho = math.hypot(self.ancho, self.fondo * 0.5)
        return max(ancho * lente / self.sensor_x, self.alto * lente / self.sensor_y) * margen


def _orbita(mira, distancia, acimut, altura):
    a, h = math.radians(acimut), math.radians(altura)
    return mira + Vector((math.sin(a) * math.cos(h), -math.cos(a) * math.cos(h), math.sin(h))) * distancia


# Cada plano recibe el sujeto, el avance t (0 a 1) y sus opciones, y devuelve
# (posición, punto al que mira, lente, diafragma, distancia de foco o None, desplazamiento x, y)

def presentacion(s, t, o):
    """acercamiento lento, ligeramente desde un lado"""
    e = _suave(t); lente = s.lente(o, 85)
    d = s.encaje(lente) * o.get("distancia", 1.0) * _mezcla(1.35, 1.0, e)
    acimut = o.get("acimut", 0) + _mezcla(28, 10, e)
    pos = _orbita(s.centro, d, acimut, o.get("altura", 8))
    return pos, s.centro, lente, o.get("diafragma", 8), None, 0, 0


def heroe(s, t, o):
    """contrapicado que sube: engrandece el producto"""
    e = _suave(t); lente = s.lente(o, 70)
    mira = s.centro + Vector((0, 0, _mezcla(-0.12, 0.05, e) * s.alto))
    d = s.encaje(lente) * o.get("distancia", 1.05)
    pos = _orbita(mira, d, o.get("acimut", -18) + 10 * e, _mezcla(-4, 6, e))
    return pos, mira, lente, o.get("diafragma", 11), None, 0, 0


def macro(s, t, o):
    """detalle muy cerca con deslizamiento lateral y poco foco"""
    e = _suave(t); lente = s.lente(o, 120)
    mira = s.punto(o.get("punto", (0.0, 0.0, 0.6)))
    d = s.encaje(lente) * o.get("distancia", 0.34)
    pos = _orbita(mira, d, o.get("acimut", 20) + _mezcla(-9, 9, e), o.get("altura", 10))
    return pos, mira, lente, o.get("diafragma", 5.6), None, 0, 0


def giro(s, t, o):
    """órbita completa (o parcial) a velocidad constante con arranque y frenada suaves"""
    e = _mezcla(t, _suave(t), 0.5); lente = s.lente(o, 85)
    d = s.encaje(lente) * o.get("distancia", 1.1)
    pos = _orbita(s.centro, d, o.get("acimut", 0) + o.get("grados", 360) * e, o.get("altura", 10))
    return pos, s.centro, lente, o.get("diafragma", 11), None, 0, 0


def cenital(s, t, o):
    """vista casi desde arriba que gira despacio"""
    e = _suave(t); lente = s.lente(o, 85)
    d = s.encaje(lente) * o.get("distancia", 1.15) * _mezcla(1.12, 1.0, e)
    pos = _orbita(s.centro, d, o.get("acimut", -20) + 30 * e, o.get("altura", 68))
    return pos, s.centro, lente, o.get("diafragma", 11), None, 0, 0


def foco(s, t, o):
    """cámara casi quieta; el foco pasa de un punto a otro"""
    e = _suave(min(1.0, max(0.0, (t - 0.25) / 0.5))); lente = s.lente(o, 105)
    a, b = s.punto(o.get("desde", (-0.3, 0.0, 0.15))), s.punto(o.get("hasta", (0.15, 0.3, 0.85)))
    mira = (a + b) / 2
    d = s.encaje(lente) * o.get("distancia", 0.6)
    pos = _orbita(mira, d, o.get("acimut", 35) + 3 * t, o.get("altura", 12))
    return pos, mira, lente, o.get("diafragma", 2.8), _mezcla((pos - a).length, (pos - b).length, e), 0, 0


def cierre(s, t, o):
    """se aleja y deja el producto a un lado para el texto (hueco: derecha, izquierda, arriba o abajo)"""
    e = _suave(min(1.0, t / 0.7)); lente = s.lente(o, 85)
    d = s.encaje(lente) * o.get("distancia", 1.3) * _mezcla(0.9, 1.0, e)
    hueco = o.get("hueco", "derecha")
    if s.estrecho and hueco in ("derecha", "izquierda"):
        # sin sitio a los lados: texto arriba y abajo, y el producto más pequeño en medio
        alto_max = 0.30 if s.vertical else 0.43
        d = max(d, s.alto * lente / (s.sensor_y * alto_max))
        pos = _orbita(s.centro, d, o.get("acimut", 0) + _mezcla(-8, 2, e), o.get("altura", 8))
        return pos, s.centro, lente, o.get("diafragma", 11), None, 0, (-0.09 if s.vertical else 0.04) * e
    pos = _orbita(s.centro, d, o.get("acimut", 0) + _mezcla(-8, 2, e), o.get("altura", 8))
    dx = {"derecha": 0.17, "izquierda": -0.17}.get(hueco, 0.0) * e
    dy = {"abajo": -0.14, "arriba": 0.14}.get(hueco, 0.0) * e
    return pos, s.centro, lente, o.get("diafragma", 11), None, dx, dy


def gancho(s, t, o):
    """arranque rápido: nace en un detalle y salta hacia atrás frenando; para el primer segundo"""
    e = 1 - (1 - t) ** 2.5; lente = s.lente(o, 70)
    mira = s.punto(o.get("punto", (0.0, 0.0, 0.6))).lerp(s.centro, e)
    d = s.encaje(lente) * _mezcla(0.28, o.get("distancia", 1.05), e)
    pos = _orbita(mira, d, o.get("acimut", 0) + _mezcla(-55, 0, e), _mezcla(22, 8, e))
    return pos, mira, lente, o.get("diafragma", 8), None, 0, 0


def travelling(s, t, o):
    """la cámara pasa por delante del producto de un lado a otro"""
    e = _mezcla(t, _suave(t), 0.4); lente = s.lente(o, 85)
    d = s.encaje(lente) * o.get("distancia", 0.95)
    lado = o.get("sentido", 1) * _mezcla(-1, 1, e)
    mira = s.centro + Vector((lado * 0.16 * max(s.ancho, s.alto), 0, 0))
    pos = _orbita(s.centro, d, o.get("acimut", 0), o.get("altura", 6)) + Vector((lado * 0.5 * max(s.ancho, s.alto), 0, 0))
    return pos, mira, lente, o.get("diafragma", 8), None, 0, 0


def revelado(s, t, o):
    """sale del desenfoque mientras se acerca; combinar con "entrada": "negro" para salir de la sombra"""
    e = _suave(t); lente = s.lente(o, 85)
    d = s.encaje(lente) * o.get("distancia", 1.0) * _mezcla(1.18, 1.0, e)
    pos = _orbita(s.centro, d, o.get("acimut", -12) + 12 * e, o.get("altura", 8))
    nitido = _suave(min(1.0, t / 0.75))
    return pos, s.centro, lente, o.get("diafragma", 2), (pos - s.centro).length * _mezcla(0.45, 1.0, nitido), 0, 0


def recorrido(s, t, o):
    """macro que viaja de un detalle a otro sin cortar (puntos = lista de puntos relativos)"""
    puntos = [s.punto(p) for p in o.get("puntos", [(-0.3, 0.0, 0.7), (0.3, 0.0, 0.5), (0.0, 0.0, 0.2)])]
    n = len(puntos) - 1
    i = min(n - 1, int(t * n))
    mira = puntos[i].lerp(puntos[i + 1], _suave(t * n - i))
    lente = s.lente(o, 105)
    pos = _orbita(mira, s.encaje(lente) * o.get("distancia", 0.42), o.get("acimut", 18) - 12 * t, o.get("altura", 14))
    return pos, mira, lente, o.get("diafragma", 5.6), None, 0, 0


PLANOS = {f.__name__: f for f in (presentacion, heroe, macro, giro, cenital, foco, cierre,
                                  gancho, travelling, revelado, recorrido)}
ENTRADAS = ("corte", "negro", "blanco", "barrido")


def _transiciones(escena, tramos, guion, fps):
    """anima post_fundido (-1 negro, +1 blanco) y post_barrido (0 a 1) alrededor de cada corte"""
    total = tramos[-1][2]
    fundido, barrido = [0.0] * (total + 1), [0.0] * (total + 1)
    for (nombre, ini, fin), paso in zip(tramos, guion):
        entrada = (paso[2] if len(paso) > 2 else {}).get("entrada", "corte")
        if entrada not in ENTRADAS:
            raise ValueError("entrada desconocida: " + entrada)
        if entrada == "corte":
            continue
        n = max(2, round(fps * (0.13 if entrada == "barrido" else 0.27)))
        for k in range(-n, n + 1):
            f = ini + k
            if not 1 <= f <= total:
                continue
            v = _suave(1 - abs(k) / (n + 0.0))
            if entrada == "barrido":
                barrido[f] = v
            else:
                fundido[f] = v if entrada == "blanco" else -v
    if not any(fundido) and not any(barrido):
        return
    for f in range(1, total + 1):
        escena["post_fundido"], escena["post_barrido"] = fundido[f], barrido[f]
        escena.keyframe_insert('["post_fundido"]', frame=f)
        escena.keyframe_insert('["post_barrido"]', frame=f)


def _visibilidad(escena):
    class _Nada:
        activo = False
    if not escena.get("entorno"):
        return _Nada()
    import entornos
    return entornos.Visibilidad(escena)


def _reorientar(pos, mira, elevar, girar):
    """gira la posición alrededor del punto al que mira: más alta (elevar) o hacia un lado (girar)"""
    if not elevar and not girar:
        return pos
    v = pos - mira
    r = v.length
    az = math.atan2(v.x, -v.y) + math.radians(girar)
    el = min(math.radians(80), math.asin(max(-1.0, min(1.0, v.z / r))) + math.radians(elevar))
    return mira + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * r


# alternativas que se prueban, en orden, si el atrezo tapa el producto: subir la cámara, desviarla, acortar el giro
_AJUSTES = [(0, 0, 1.0), (10, 0, 1.0), (20, 0, 1.0), (0, 25, 1.0), (0, -25, 1.0), (12, 30, 1.0), (12, -30, 1.0),
            (30, 0, 1.0), (0, 50, 1.0), (0, -50, 1.0), (20, 50, 1.0), (20, -50, 1.0),
            (0, 0, 0.75), (12, 25, 0.75), (12, -25, 0.75), (0, 0, 0.5), (12, 40, 0.5), (12, -40, 0.5), (0, 90, 0.5),
            (0, -90, 0.5), (0, 180, 0.5), (0, 0, 0.3), (0, 180, 0.3)]


def _elegir_ajuste(s, plano, n, opciones, vis):
    """el atrezo se queda donde está: se busca el recorrido de cámara más parecido al pedido que no lo atraviese"""
    if not vis.activo:
        return opciones, None
    mejor = None
    for elevar, girar, recorte in _AJUSTES:
        o = dict(opciones)
        if recorte != 1.0:
            if "grados" not in o and plano is not giro:
                continue
            o["grados"] = o.get("grados", 360) * recorte
        tapado = 0
        for i in range(0, n, 3):
            pos, mira, *_ = plano(s, i / (n - 1), o)
            tapado = max(tapado, vis.tapado(_reorientar(pos, mira, elevar, girar)))
            if tapado > 0.02:
                break
        if mejor is None or tapado < mejor[0]:
            mejor = (tapado, o, (elevar, girar, recorte))
        if tapado <= 0.02:
            break
    tapado, o, ajuste = mejor
    o["_elevar"], o["_girar"] = ajuste[0], ajuste[1]
    return o, (ajuste, tapado)


def montar(escena, objetos, guion):
    """crea la cámara, hornea una clave por fotograma y devuelve [(plano, primer, último fotograma)]"""
    formato.aplicar(escena)
    s = Sujeto(escena, objetos)
    if escena.get("radio_libre"):
        # la cámara más lejana (cierre, giro) no puede salir de la habitación: objetivo más corto
        s.k_lente = max(0.35, min(1.0, escena["radio_libre"] / (s.encaje(85) * 1.55)))
    vis = _visibilidad(escena)
    datos = bpy.data.cameras.new("cam_planos")
    camara = bpy.data.objects.new("Camara_planos", datos)
    escena.collection.objects.link(camara)
    escena.camera = camara
    datos.dof.use_dof = True
    fps = escena.render.fps
    f, tramos, anterior = 1, [], None
    for paso in guion:
        nombre, segundos, opciones = paso[0], paso[1], (paso[2] if len(paso) > 2 else {})
        plano = PLANOS[nombre]
        n = max(2, round(segundos * fps))
        opciones, info = _elegir_ajuste(s, plano, n, opciones, vis)
        if info and info[0] != (0, 0, 1.0):
            (el, gi, rec), tap = info
            print("PLANO %s ajustado para no pasar por detrás del atrezo: %s%s%s%s" % (
                nombre, "cámara %+d° más alta " % el if el else "", "desviada %+d° " % gi if gi else "",
                "giro al %d %% " % (rec * 100) if rec != 1.0 else "",
                "(aún tapa un %d %%)" % (tap * 100) if tap > 0.02 else ""))
        for i in range(n):
            pos, mira, lente, diafragma, dist, dx, dy = plano(s, i / (n - 1), opciones)
            pos = _reorientar(pos, mira, opciones.get("_elevar", 0), opciones.get("_girar", 0))
            suelo = escena.get("suelo")
            if suelo is not None and pos.z < suelo + 0.12 * s.alto:
                # con mesa o suelo la cámara no puede pasar por debajo: se sube y sigue mirando al mismo punto
                pos.z = suelo + 0.12 * s.alto
            if s.estrecho and opciones.get("deja") == "arriba":
                # en cuadrado y vertical el texto va encima: producto más pequeño y más abajo
                alto_max = 0.30 if s.vertical else 0.46
                minima = s.alto * lente / (s.sensor_y * alto_max)
                actual = (pos - mira).length
                if actual < minima:
                    pos = mira + (pos - mira) * (minima / actual)
                    dist = None
                dy += 0.0 if s.vertical else 0.13
            camara.location = pos
            giro_ = (mira - pos).to_track_quat("-Z", "Y")
            camara.rotation_euler = giro_.to_euler("XYZ", anterior) if anterior else giro_.to_euler("XYZ")
            anterior = camara.rotation_euler.copy()
            datos.lens, datos.shift_x, datos.shift_y = lente, dx, dy
            # diafragma en números f reales: Blender trata cada unidad como un metro, así que se convierte con la
            # escala del producto. Así un objeto grande no sale con el desenfoque de una maqueta (efecto miniatura).
            datos.dof.aperture_fstop = diafragma * escena.get("metros_por_unidad", 0.0233) * escena.get("escala_diafragma", 1.0)
            datos.dof.focus_distance = dist if dist else (mira - pos).length
            camara.keyframe_insert("location", frame=f + i)
            camara.keyframe_insert("rotation_euler", frame=f + i)
            for ruta in ("lens", "shift_x", "shift_y", "dof.aperture_fstop", "dof.focus_distance"):
                datos.keyframe_insert(ruta, frame=f + i)
        tramos.append((nombre, f, f + n - 1))
        f += n
    _transiciones(escena, tramos, guion, fps)
    escena.frame_start, escena.frame_end = 1, f - 1
    escena.frame_set(1)
    return tramos
