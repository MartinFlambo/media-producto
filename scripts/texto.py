"""Rótulos en 2D sobre el vídeo, dentro de las zonas seguras de cada red.

    import texto
    r = texto.Rotulos(sc, red="reels")            # reels, feed, web, tienda (o None: según la forma del vídeo)
    r.titulo("NOMBRE", "Lema del producto", desde=319, hasta=390, zona="derecha")
    r.lista(["Primera ventaja", "Segunda"], desde=80, hasta=140, zona="izquierda")
    r.rotulo("Detalle", (0, -0.6, 8.7), desde=140, hasta=190, lado="derecha")
    r.accion("Ver más", desde=340, hasta=390, zona="abajo")
    r.comprobar()                                  # avisa si algo se sale de la zona segura

El texto se dibuja en una escena aparte (sin luces, sin desenfoque ni perspectiva) que render.py superpone.
Las medidas van en píxeles del vídeo final. `tinta` es el color del texto: claro u oscuro según el fondo.
Llamar después de montar la cámara (planos.montar), porque `rotulo` sigue el punto 3D fotograma a fotograma.
"""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

import formato

# márgenes (arriba, abajo, izquierda, derecha) en fracción del vídeo.
# reels: el 35 % inferior lo pide Meta; el resto de márgenes es criterio propio (ver references/montajes.md)
ZONAS = {
    "reels": (0.14, 0.35, 0.06, 0.06),
    "feed": (0.08, 0.10, 0.07, 0.07),
    "web": (0.08, 0.08, 0.06, 0.06),
    "tienda": (0.08, 0.08, 0.06, 0.06),
}


def _lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


class Rotulos:
    def __init__(self, escena, red=None, tinta="FFFFFF", acento="E8A24A", fuente=None):
        self.escena = escena
        formato.aplicar(escena)
        red = formato.red(red)
        r = escena.render
        self.W, self.H = r.resolution_x, r.resolution_y
        self.red = red or ("reels" if self.H > self.W * 1.5 else "web")
        a, b, i, d = ZONAS[self.red]
        self.x0, self.x1 = -self.W / 2 + i * self.W, self.W / 2 - d * self.W
        self.y0, self.y1 = -self.H / 2 + b * self.H, self.H / 2 - a * self.H
        self.u = min(self.W, self.H)              # unidad de tamaño: el lado corto
        self.estrecho = formato.estrecho(escena)
        self.tinta, self.acento = tinta, acento
        self.fuente = bpy.data.fonts.load(fuente) if fuente else None
        self.cajas = []                           # (nombre, x0, y0, x1, y1) para comprobar

        nombre = escena.name + " rotulos"
        vieja = bpy.data.scenes.get(nombre)
        if vieja:
            bpy.data.scenes.remove(vieja)
        s = self.s = bpy.data.scenes.new(nombre)
        s.render.resolution_x, s.render.resolution_y = self.W, self.H
        s.render.engine = "BLENDER_EEVEE"
        s.render.film_transparent = True
        s.view_settings.view_transform = "Standard"
        s.eevee.taa_render_samples = 8
        im = s.render.image_settings
        im.file_format, im.color_mode = "PNG", "RGBA"
        cam = bpy.data.cameras.new("cam_rotulos")
        cam.type = "ORTHO"
        cam.ortho_scale = max(self.W, self.H)
        co = bpy.data.objects.new("cam_rotulos", cam)
        co.location = (0, 0, 1000)
        s.collection.objects.link(co)
        s.camera = co
        escena["rotulos"] = nombre

    # ---------- piezas ----------
    def _material(self, color, opacidad, desde, hasta, entra=8, sale=6):
        m = bpy.data.materials.new("rot")
        nt = m.node_tree
        nt.nodes.clear()
        em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
        mz, out = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeOutputMaterial")
        em.inputs["Color"].default_value = _lin(color)
        nt.links.new(tr.outputs[0], mz.inputs[1])
        nt.links.new(em.outputs[0], mz.inputs[2])
        nt.links.new(mz.outputs[0], out.inputs[0])
        m.surface_render_method = "BLENDED"
        for f, v in ((desde, 0.0), (desde + entra, opacidad), (hasta - sale, opacidad), (hasta, 0.0)):
            mz.inputs[0].default_value = v
            mz.inputs[0].keyframe_insert("default_value", frame=f)
        return m

    def _objeto(self, nombre, datos, desde, hasta, x, y, z, sube):
        o = bpy.data.objects.new(nombre, datos)
        self.s.collection.objects.link(o)
        for f, v in ((1, True), (desde, False), (hasta + 1, True)):
            o.hide_render = v
            o.keyframe_insert("hide_render", frame=max(1, f))
        for f, dy in ((desde, -sube), (desde + 12, 0.0)):
            o.location = (x, y + dy, z)
            o.keyframe_insert("location", frame=f)
        return o

    def _texto(self, cuerpo, tam, x, y, desde, hasta, alinear="CENTER", color=None, grueso=0.0,
               espacio=1.0, ancho_max=None, z=2, sube=None):
        c = bpy.data.curves.new("txt", "FONT")
        c.body, c.size, c.align_x, c.align_y = cuerpo, tam, alinear, "CENTER"
        c.space_character, c.offset = espacio, tam * grueso
        if self.fuente:
            c.font = self.fuente
        o = self._objeto("txt", c, desde, hasta, x, y, z, tam * 0.5 if sube is None else sube)
        self.s.view_layers[0].update()
        ancho_max = ancho_max or (self.x1 - self.x0)
        if o.dimensions.x > ancho_max:            # encoger hasta que quepa
            k = ancho_max / o.dimensions.x
            c.size, c.offset = tam * k, c.offset * k
            self.s.view_layers[0].update()
        c.materials.append(self._material(color or self.tinta, 1.0, desde, hasta))
        return o

    def _rect(self, x, y, w, h, color, desde, hasta, opacidad=1.0, z=1, redondo=0.5, sube=0.0):
        r = min(h, w) * redondo
        pts = []
        import math
        for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                           (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
            for i in range(9):
                a = math.radians(a0 + 90 * i / 8)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a), 0))
        me = bpy.data.meshes.new("rect")
        me.from_pydata(pts, [], [list(range(len(pts)))])
        me.materials.append(self._material(color, opacidad, desde, hasta))
        return self._objeto("rect", me, desde, hasta, x, y, z, sube)

    def _ancla(self, zona, ancho, alto):
        """centro de un bloque de ese tamaño colocado en la zona, siempre dentro de la zona segura"""
        cx, cy = (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2
        x = {"izquierda": self.x0 + ancho / 2, "derecha": self.x1 - ancho / 2}.get(zona, cx)
        y = {"arriba": self.y1 - alto / 2, "abajo": self.y0 + alto / 2}.get(zona, cy)
        return x, y

    def _ancho_zona(self, zona):
        total = self.x1 - self.x0
        return total * (0.42 if zona in ("izquierda", "derecha") else 1.0)

    # ---------- composiciones ----------
    def titulo(self, texto, subtitulo=None, desde=1, hasta=60, zona="abajo"):
        if self.estrecho and zona in ("izquierda", "derecha"):
            zona = "arriba"
        u, ancho = self.u, self._ancho_zona(zona)
        alto = u * (0.19 if subtitulo else 0.10)
        x, y = self._ancla(zona, ancho, alto)
        arriba = y + alto / 2
        t = self._texto(texto, u * 0.085, x, arriba - u * 0.045, desde, hasta, grueso=0.018, ancho_max=ancho)
        self.cajas.append(("título", x - t.dimensions.x / 2, y - alto / 2, x + t.dimensions.x / 2, arriba))
        if subtitulo:
            linea = self._rect(x, arriba - u * 0.11, min(ancho, t.dimensions.x) * 0.55, u * 0.006, self.acento,
                               desde + 8, hasta)
            for f, v in ((desde + 8, 0.001), (desde + 24, 1.0)):
                linea.scale = (v, 1, 1)
                linea.keyframe_insert("scale", frame=f)
            self._texto(subtitulo, u * 0.036, x, arriba - u * 0.155, desde + 14, hasta, ancho_max=ancho, espacio=1.1)

    def lista(self, elementos, desde=1, hasta=90, zona="izquierda", cada=12):
        if self.estrecho and zona in ("izquierda", "derecha"):
            zona = "arriba"
        u, ancho = self.u, self._ancho_zona(zona)
        if zona in ("arriba", "abajo"):
            ancho = u * 0.55
        paso = u * 0.085
        alto = paso * len(elementos)
        x, y = self._ancla(zona, ancho, alto)
        for i, e in enumerate(elementos):
            ini = desde + i * cada
            yy = y + alto / 2 - paso * (i + 0.5)
            self._rect(x - ancho / 2 + u * 0.012, yy, u * 0.024, u * 0.024, self.acento, ini, hasta)
            self._texto(e, u * 0.042, x - ancho / 2 + u * 0.045, yy, ini, hasta, alinear="LEFT",
                        ancho_max=ancho - u * 0.05)
        self.cajas.append(("lista", x - ancho / 2, y - alto / 2, x + ancho / 2, y + alto / 2))

    def accion(self, texto, desde=1, hasta=60, zona="abajo", tinta_boton="141414"):
        """llamada a la acción en forma de botón"""
        u = self.u
        tam = u * 0.042
        x, y = self._ancla(zona, self._ancho_zona(zona), u * 0.095)
        t = self._texto(texto, tam, x, y, desde, hasta, color=tinta_boton, grueso=0.014, z=3,
                        ancho_max=self._ancho_zona(zona) - u * 0.08)
        w, h = t.dimensions.x + u * 0.08, u * 0.095
        self._rect(x, y, w, h, self.acento, desde, hasta, sube=tam * 0.5)
        self.cajas.append(("acción", x - w / 2, y - h / 2, x + w / 2, y + h / 2))

    def rotulo(self, texto, punto, desde=1, hasta=60, lado="derecha"):
        """etiqueta unida con una línea a un punto del producto (coordenadas 3D de la escena)"""
        u = self.u
        tam = u * 0.038
        s = -1 if lado == "izquierda" else 1
        puntos = []
        actual = self.escena.frame_current
        for f in range(desde, hasta + 1):
            self.escena.frame_set(f)
            self.escena.view_layers[0].update()
            p = world_to_camera_view(self.escena, self.escena.camera, Vector(punto))
            puntos.append(((p.x - 0.5) * self.W, (p.y - 0.5) * self.H))
        self.escena.frame_set(actual)
        xs, ys = [p[0] for p in puntos], [p[1] for p in puntos]
        # la etiqueta se queda quieta; la línea sigue al punto
        largo = u * 0.18
        ex = sum(xs) / len(xs) + s * largo
        ey = sum(ys) / len(ys) + u * 0.09
        ey = min(max(ey, self.y0 + tam), self.y1 - tam)
        t = self._texto(texto, tam, ex, ey, desde + 6, hasta, alinear="LEFT" if s > 0 else "RIGHT",
                        ancho_max=u * 0.45, sube=0.0)
        w = t.dimensions.x
        if s > 0 and ex + w > self.x1:
            ex = self.x1 - w
        if s < 0 and ex - w < self.x0:
            ex = self.x0 + w
        # se rehacen las claves de posición con la x ya corregida
        for f in (desde + 6, desde + 18):
            t.location = (ex, ey, 2)
            t.keyframe_insert("location", frame=f)
        self.cajas.append(("rótulo", min(ex, ex + s * w), ey - tam, max(ex, ex + s * w), ey + tam))
        codo = (ex - s * u * 0.015, ey)
        linea = self._rect(0, 0, 1, u * 0.004, self.tinta, desde, hasta, redondo=0.0)
        aro = self._rect(0, 0, u * 0.022, u * 0.022, self.acento, desde, hasta)
        import math
        for i, (px, py) in enumerate(puntos):
            f = desde + i
            dx, dy = codo[0] - px, codo[1] - py
            crece = min(1.0, (i + 1) / 10)
            linea.location = (px + dx * crece / 2, py + dy * crece / 2, 1)
            linea.rotation_euler = (0, 0, math.atan2(dy, dx))
            linea.scale = (max(0.001, math.hypot(dx, dy) * crece), 1, 1)
            aro.location = (px, py, 1.5)
            linea.keyframe_insert("location", frame=f)
            linea.keyframe_insert("rotation_euler", frame=f)
            linea.keyframe_insert("scale", frame=f)
            aro.keyframe_insert("location", frame=f)

    def comprobar(self):
        fuera = [n for n, x0, y0, x1, y1 in self.cajas
                 if x0 < self.x0 - 2 or x1 > self.x1 + 2 or y0 < self.y0 - 2 or y1 > self.y1 + 2]
        print("ROTULOS", self.red, len(self.cajas), "bloques;", "fuera de zona: %s" % fuera if fuera else "todos dentro")
        return not fuera
