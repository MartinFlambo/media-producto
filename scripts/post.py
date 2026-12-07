"""Acabado de cámara sobre un fotograma ya renderizado: aberración cromática, viñeteado y grano.

Cada producto lo activa con propiedades de la escena: post_grano, post_vineta, post_aberracion
(se pueden animar). Sin ellas no hace nada.
"""
import bpy
import numpy as np


def _escalar(canal, k):
    """amplía o reduce un canal desde el centro, con interpolación bilineal"""
    h, w = canal.shape
    y = np.clip((np.arange(h) - (h - 1) / 2) / k + (h - 1) / 2, 0, h - 1.001)
    x = np.clip((np.arange(w) - (w - 1) / 2) / k + (w - 1) / 2, 0, w - 1.001)
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = (y - y0)[:, None], (x - x0)[None, :]
    a = canal[y0][:, x0]; b = canal[y0][:, x0 + 1]; c = canal[y0 + 1][:, x0]; d = canal[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def aplicar(ruta, escena, fotograma):
    grano = escena.get("post_grano", 0.0)
    vineta = escena.get("post_vineta", 0.0)
    aberracion = escena.get("post_aberracion", 0.0)
    if not (grano or vineta or aberracion):
        return
    img = bpy.data.images.load(ruta, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    rgb = px[..., :3]
    if aberracion:
        rgb[..., 0] = _escalar(rgb[..., 0].copy(), 1 + aberracion)
        rgb[..., 2] = _escalar(rgb[..., 2].copy(), 1 - aberracion)
    if vineta:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((x / (w - 1) - 0.5) ** 2 + (y / (h - 1) - 0.5) ** 2) * 2.0
        rgb *= (1 - vineta * np.clip(r2, 0, 1) ** 1.3)[..., None]
    if grano:
        rng = np.random.default_rng(fotograma)
        ruido = rng.standard_normal((h, w)).astype(np.float32)
        ruido = (ruido + np.roll(ruido, 1, 0) + np.roll(ruido, 1, 1)) / 1.73      # grano algo grueso
        luz = rgb.mean(axis=2)
        rgb += (ruido * grano * (1 - luz * 0.8))[..., None]                       # menos grano en las luces
    np.clip(rgb, 0, 1, out=rgb)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = ruta
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
