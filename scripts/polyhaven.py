"""Descarga recursos libres (CC0) de Poly Haven a recursos/polyhaven/ del proyecto.

python3 <skill>/scripts/polyhaven.py [raíz del proyecto] [grupo ...]

Grupos: los entornos de entornos.py (estudio_blanco, estudio_oscuro, marmol, madera, galeria, salon) o "todo".
Sin grupo, descarga todos los entornos. Lo ya descargado no se vuelve a bajar.
"""
import json, os, sys, urllib.request

GRUPOS = {
    "estudio_blanco": {"hdri": ["studio_small_09"]},
    "estudio_oscuro": {},
    "marmol": {"hdri": ["modern_bathroom"],
               "modelos": ["ceramic_vase_02", "potted_plant_04"]},
    "madera": {"hdri": ["photo_studio_loft_hall"], "texturas": ["wood_table_001"],
               "modelos": ["book_encyclopedia_set_01", "potted_plant_04", "lemon"]},
    "galeria": {"hdri": ["kloofendal_48d_partly_cloudy_puresky"], "texturas": ["smooth_concrete_floor", "white_plaster_02"],
                "modelos": ["potted_plant_02", "ceramic_vase_02"]},
    "salon": {"hdri": ["kloofendal_48d_partly_cloudy_puresky"], "texturas": ["herringbone_parquet", "white_plaster_02"],
              "modelos": ["potted_plant_02", "wooden_display_shelves_01"]},
    "taller": {"hdri": ["autoshop_01"], "texturas": ["concrete_floor_worn_001", "metal_plate", "rubber_tiles"]},
}

args = [a for a in sys.argv[1:]]
raiz = args.pop(0) if args and os.path.isdir(args[0]) else "."
grupos = list(GRUPOS) if not args or "todo" in args else args
D = os.path.join(os.path.abspath(raiz), "recursos", "polyhaven")


def abre(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "render-tool/1.0"}), timeout=180)


def baja(url, ruta):
    assert url.startswith("https://dl.polyhaven.org/"), url
    if os.path.exists(ruta):
        return
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta + ".parcial", "wb") as f:
        f.write(abre(url).read())
    os.replace(ruta + ".parcial", ruta)


def info(nombre):
    return json.load(abre("https://api.polyhaven.com/files/" + nombre))


for g in grupos:
    r = GRUPOS[g]
    for h in r.get("hdri", []):
        baja(info(h)["hdri"]["2k"]["hdr"]["url"], os.path.join(D, h + "_2k.hdr"))
    for t in r.get("texturas", []):
        f = info(t)
        for clave, corto in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
            baja(f[clave]["2k"]["jpg"]["url"], os.path.join(D, f"{t}_{corto}.jpg"))
    for m in r.get("modelos", []):
        x = info(m)["gltf"]["1k"]["gltf"]
        base = os.path.join(D, "modelos", m)
        baja(x["url"], os.path.join(base, m + ".gltf"))
        for rel, v in x.get("include", {}).items():
            baja(v["url"], os.path.join(base, rel))
    print("listo", g)
