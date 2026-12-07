"""Render reanudable de un producto: un PNG por fotograma y, al final, el MP4.

Uso:
  blender -b --factory-startup -P <skill>/scripts/render.py -- productos/perfume/perfume.py Perfume [opciones]

Las salidas van a salidas/ en la raíz del proyecto (la carpeta que contiene productos/).

Opciones:
  --boceto      modelo gris sin texturas ni luces, mitad de resolución (segundos)
  --fotograma N solo esa imagen, sin montar vídeo
  --entorno E   estudio_blanco, estudio_oscuro, marmol o madera (scripts que usan entornos.py)
  --formato F   horizontal, vertical, retrato (4:5) o cuadrado (scripts que usan planos.py)
  --previa      mitad de resolución y pocas muestras
  --hasta N     para tras el fotograma N (no monta el vídeo)
  --cpu         no usar la tarjeta gráfica

Si se interrumpe, al repetir la orden sigue por el fotograma que falte.
Si cambia el script del producto, empieza una carpeta nueva.
"""
import argparse, hashlib, os, runpy, sys, time
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post
import formato
import entornos

p = argparse.ArgumentParser(prog="render.py")
p.add_argument("script")
p.add_argument("escena")
p.add_argument("--previa", action="store_true")
p.add_argument("--boceto", action="store_true")
p.add_argument("--fotograma", type=int)
p.add_argument("--hasta", type=int)
p.add_argument("--cpu", action="store_true")
p.add_argument("--formato", choices=list(formato.FORMATOS))
p.add_argument("--entorno", choices=list(entornos.ENTORNOS))
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])

ruta = os.path.abspath(a.script)
# raíz del proyecto: la carpeta que contiene productos/; si no, la del propio script
_dir = os.path.dirname(ruta)
RAIZ = os.path.dirname(os.path.dirname(_dir)) if os.path.basename(os.path.dirname(_dir)) == "productos" else _dir
nombre = os.path.splitext(os.path.basename(ruta))[0]
# la versión cambia si cambia cualquier script del producto o la biblioteca de planos
huella = hashlib.sha1()
fuentes = [ruta] + sorted(os.path.join(_dir, n) for n in os.listdir(_dir) if n.endswith(".py"))
fuentes += [os.path.join(os.path.dirname(os.path.abspath(__file__)), n) for n in ("planos.py", "texto.py", "post.py", "formato.py", "entornos.py")]
for fuente in fuentes:
    with open(fuente, "rb") as f:
        huella.update(f.read())
version = huella.hexdigest()[:8]
if a.entorno:
    version += "-" + a.entorno
    entornos.elegido = a.entorno
if a.formato:
    version += "-" + a.formato
    formato.elegido = a.formato
if a.boceto:
    version += "-boceto"
elif a.previa:
    version += "-previa"
carpeta = os.path.join(RAIZ, "salidas", nombre, version)
os.makedirs(carpeta, exist_ok=True)

os.environ["MEDIA_RAIZ"] = RAIZ
runpy.run_path(ruta)
sc = bpy.data.scenes[a.escena]
if a.formato and not formato.aplicado:
    sys.exit("--formato solo funciona con scripts que montan la cámara con planos.py")


def usar_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for tipo in ("HIP", "OPTIX", "CUDA", "ONEAPI"):
        try:
            prefs.compute_device_type = tipo
        except TypeError:
            continue
        prefs.refresh_devices()
        gpus = [d for d in prefs.devices if d.type == tipo]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == tipo
            return f"{tipo}: {gpus[0].name}"
    return None


if a.boceto:
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_percentage = 50
    s = sc.display.shading
    s.light, s.color_type = "STUDIO", "OBJECT"
    s.show_cavity, s.show_shadows = False, False
    sc.view_settings.view_transform = "Standard"
    for o in sc.collection.all_objects:  # gris el modelo, blanco los textos
        v = o.get("tono", 0.9 if o.type == "FONT" else 0.35)  # el script puede marcar materiales
        o.color = (v, v, v, 1)
        # fuera las tarjetas de luz que la cámara no ve
        if o.type == "MESH" and not o.visible_camera:
            o.hide_render = True
    print("DISPOSITIVO boceto")
elif sc.render.engine == "CYCLES":
    gpu = None if a.cpu else usar_gpu()
    sc.cycles.device = "GPU" if gpu else "CPU"
    print("DISPOSITIVO", gpu or "CPU")
else:
    print("DISPOSITIVO", sc.render.engine)

if a.previa and not a.boceto:
    sc.render.resolution_percentage = 50
    if sc.render.engine == "CYCLES":
        sc.cycles.samples = 16

im = sc.render.image_settings
im.media_type = "IMAGE"
im.file_format = "PNG"
im.color_mode = "RGB"

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(carpeta, f"{nombre}.blend"))

fotogramas = range(sc.frame_start, sc.frame_end + 1)
png = lambda n: os.path.join(carpeta, f"{n:05d}.png")
pendientes = [n for n in fotogramas if not os.path.exists(png(n)) and (a.hasta is None or n <= a.hasta)
              and (a.fotograma is None or n == a.fotograma)]
print(f"CARPETA {carpeta}")
print(f"PENDIENTES {len(pendientes)} de {len(fotogramas)}")

rot = bpy.data.scenes.get(sc.get("rotulos", ""))
inicio = time.time()
for i, n in enumerate(pendientes, 1):
    sc.frame_set(n)
    # se escribe con otro nombre para que un corte no deje un PNG a medias dado por bueno
    parcial = os.path.join(carpeta, "parcial.png")
    sc.render.filepath = parcial
    bpy.ops.render.render(write_still=True, scene=sc.name)
    post.aplicar(parcial, sc, n, solo_montaje=a.boceto)
    if rot:
        rot.frame_set(n)
        rot.render.resolution_percentage = sc.render.resolution_percentage
        rot.render.filepath = os.path.join(carpeta, "rotulos.png")
        bpy.ops.render.render(write_still=True, scene=rot.name)
        post.superponer(parcial, rot.render.filepath)
    os.replace(parcial, png(n))
    media = (time.time() - inicio) / i
    quedan = media * (len(pendientes) - i) / 60
    print(f"AVANCE {n}/{sc.frame_end} · {media:.1f} s/fotograma · quedan {quedan:.0f} min", flush=True)

if a.fotograma is None and all(os.path.exists(png(n)) for n in fotogramas):
    v = bpy.data.scenes.new("Montaje")
    r = v.render
    r.resolution_x = sc.render.resolution_x * sc.render.resolution_percentage // 100
    r.resolution_y = sc.render.resolution_y * sc.render.resolution_percentage // 100
    r.fps, r.fps_base = sc.render.fps, sc.render.fps_base
    v.frame_start, v.frame_end = sc.frame_start, sc.frame_end
    v.view_settings.view_transform = "Standard"  # los PNG ya llevan el color final
    tira = v.sequence_editor_create().strips.new_image(
        "fotogramas", png(sc.frame_start), channel=1, frame_start=sc.frame_start)
    for n in fotogramas[1:]:
        tira.elements.append(os.path.basename(png(n)))
    r.image_settings.media_type = "VIDEO"
    r.image_settings.file_format = "FFMPEG"
    r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
    r.filepath = os.path.join(RAIZ, "salidas", f"{nombre}_{version}.mp4")
    bpy.ops.render.render(animation=True, scene=v.name)
    print("VIDEO", r.filepath)
print("TERMINADO")
