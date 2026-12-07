"""Formato del vídeo. render.py lo fija con --formato; planos.py y texto.py lo aplican y reencuadran."""

FORMATOS = {
    "horizontal": (1920, 1080, "web"),
    "vertical": (1080, 1920, "reels"),
    "retrato": (1080, 1350, "feed"),     # 4:5
    "cuadrado": (1080, 1080, "feed"),
}

elegido = None      # None: el tamaño que ponga el script del producto
aplicado = False


def aplicar(escena):
    global aplicado
    if elegido:
        escena.render.resolution_x, escena.render.resolution_y, _ = FORMATOS[elegido]
        aplicado = True


def red(por_defecto):
    return FORMATOS[elegido][2] if elegido else por_defecto


def estrecho(escena):
    """cuadrado o vertical: no hay sitio a los lados del producto"""
    return escena.render.resolution_x <= escena.render.resolution_y
