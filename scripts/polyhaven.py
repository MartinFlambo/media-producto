"""Descarga los recursos libres (CC0) de Poly Haven que usan los productos, en recursos/polyhaven/.

python3 <skill>/scripts/polyhaven.py [raíz del proyecto]
"""
import json, os, sys, urllib.request

D = os.path.join(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "."), "recursos", "polyhaven")
HDRIS = ["autoshop_01"]
TEXTURAS = ["concrete_floor_worn_001", "metal_plate", "rubber_tiles"]


def abre(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "render-tool/1.0"}), timeout=120)


def baja(url, nombre):
    assert url.startswith("https://dl.polyhaven.org/"), url
    ruta = os.path.join(D, nombre)
    if not os.path.exists(ruta):
        with open(ruta + ".parcial", "wb") as f:
            f.write(abre(url).read())
        os.replace(ruta + ".parcial", ruta)
    print(nombre)


os.makedirs(D, exist_ok=True)
for h in HDRIS:
    baja(json.load(abre("https://api.polyhaven.com/files/" + h))["hdri"]["2k"]["hdr"]["url"], h + "_2k.hdr")
for t in TEXTURAS:
    info = json.load(abre("https://api.polyhaven.com/files/" + t))
    for clave, corto in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
        baja(info[clave]["2k"]["jpg"]["url"], f"{t}_{corto}.jpg")
