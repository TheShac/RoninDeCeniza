"""Genera las piezas del tema "nieve" (nivel 2) en assets/images/tiles/nieve/.

    python tools/escenario/generar_tiles_nieve.py

Reutiliza las formas del tema aldea (tools/escenario/generar_tiles.py) con piedra fría y les agrega nieve. Las tres superficies
se distinguen a simple vista: nieve firme (blanca, borde marcado), hielo (azul brillante) y nieve blanda ('=', que
frena como el lodo: montículos redondos con pisadas).

Necesita Pillow. Las semillas son fijas: siempre salen las mismas imágenes.
"""
import random
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))             # carpeta tools/
from escenario import generar_tiles as gt
from escenario.generar_tiles import T, line, lienzo, oval, poly, rect

OUT = gt.BASE / "assets" / "images" / "tiles" / "nieve"

INK = (24, 30, 46, 255)
ROCK, ROCK_DARK = (66, 76, 98, 255), (50, 58, 78, 255)
SNOW, SNOW_SHADE, SNOW_DEEP = (240, 245, 252, 255), (182, 198, 222, 255), (140, 160, 192, 255)
COLD_STONE = [(106, 116, 136, 255), (90, 100, 122, 255), (118, 126, 144, 255), (82, 90, 110, 255)]
ICE, ICE_LIGHT, ICE_DARK, ICE_DEEP = (96, 178, 220, 255), (214, 246, 255, 255), (52, 124, 178, 255), (70, 146, 196, 255)


def capa_de_nieve(d, rng, alto, borde=True):
    """Nieve que cubre la parte de arriba de la casilla, con el borde inferior ondulado."""
    onda = [(x, alto + rng.uniform(-1.8, 2.4)) for x in range(4, 32, 4)]
    forma = [(0, 0), (32, 0), (32, alto)] + onda[::-1] + [(0, alto)]
    poly(d, forma, SNOW)
    line(d, [(0, alto)] + onda + [(32, alto)], SNOW_DEEP, 1.1)
    line(d, [(0, alto - 2)] + [(x, y - 2) for x, y in onda] + [(32, alto - 2)], SNOW_SHADE, 1.4)
    if borde:
        rect(d, 0, 0, 32, 2, INK)                     # borde superior: marca dónde se pisa
        rect(d, 0, 2, 32, 4, SNOW)


def roca(seed, surface):
    rng = random.Random(seed)
    img, d = lienzo(ROCK)
    for _ in range(12):
        x, y = rng.uniform(1, 26), rng.uniform(2, 30)
        line(d, [(x, y), (x + rng.uniform(2, 6), y + rng.uniform(-1.2, 1.2))], ROCK_DARK, 1.3)
    for _ in range(3):
        x, y, w = rng.uniform(2, 22), rng.uniform(14 if surface else 3, 24), rng.uniform(4, 8)
        oval(d, x, y, x + w, y + w * 0.65, rng.choice(COLD_STONE), INK, 0.7)
    if surface:
        capa_de_nieve(d, rng, 10)
    elif seed % 3 == 0:
        line(d, [(22, 7), (25, 10), (22.5, 13)], SNOW_DEEP, 0.9)      # una veta de escarcha
    return img


def muro(seed, cap):
    original, mortero = gt.STONE, gt.MORTAR
    gt.STONE, gt.MORTAR = COLD_STONE, INK
    luz, gt.STONE_LIGHT = gt.STONE_LIGHT, (170, 182, 202, 255)
    try:
        img = gt.muro(seed, cap)
    finally:
        gt.STONE, gt.MORTAR, gt.STONE_LIGHT = original, mortero, luz
    if cap:
        from PIL import ImageDraw
        capa_de_nieve(ImageDraw.Draw(img), random.Random(seed + 1), 9)
    return img


def tejado(seed, left=False, right=False):
    from PIL import ImageDraw
    img = gt.tejado(seed, left, right)
    d = ImageDraw.Draw(img)
    rng = random.Random(seed + 2)
    x0, x1 = (3 if left else 0), (29 if right else 32)
    onda = [(x, 6.5 + rng.uniform(-1, 2.2)) for x in range(x0 + 4, x1, 4)]
    poly(d, [(x0, 1.6), (x1, 1.6), (x1, 6)] + onda[::-1] + [(x0, 6)], SNOW)
    line(d, [(x0, 6)] + onda + [(x1, 6)], SNOW_DEEP, 0.9)
    rect(d, x0, 0, x1, 1.6, INK)
    return img


def hielo(seed):
    rng = random.Random(seed)
    img, d = lienzo(ICE)
    rect(d, 0, 20, 32, 32, ICE_DEEP)
    for _ in range(2):                                      # grietas
        x, y = rng.uniform(3, 20), rng.uniform(14, 26)
        line(d, [(x, y), (x + rng.uniform(3, 6), y + rng.uniform(-4, 4)), (x + rng.uniform(7, 11), y + rng.uniform(-2, 6))],
             ICE_DARK, 0.9)
    x = rng.uniform(2, 14)                                  # brillos diagonales
    line(d, [(x, 20), (x + 11, 7)], ICE_LIGHT, 2.4)
    line(d, [(x + 8, 22), (x + 14, 15)], ICE_LIGHT, 1.0)
    rect(d, 0, 0, 32, 2, INK)
    rect(d, 0, 2, 32, 5.5, ICE_LIGHT)
    return img


def nieve_blanda(seed):
    rng = random.Random(seed)
    img, d = lienzo(ROCK)
    rect(d, 0, 12, 32, 26, SNOW_SHADE)
    for x in (-4, 9, 22):                                   # montículos sin borde duro
        w = rng.uniform(13, 17)
        y = rng.uniform(0.5, 4)
        oval(d, x, y, x + w, y + 15, SNOW, SNOW_DEEP, 0.9)
    rect(d, 0, 9, 32, 17, SNOW)
    for _ in range(3):                                      # pisadas hundidas
        x, y = rng.uniform(2, 24), rng.uniform(11, 21)
        oval(d, x, y, x + 6, y + 3.2, SNOW_DEEP)
        oval(d, x + 0.6, y + 1.2, x + 5.4, y + 3.8, SNOW_SHADE)
    line(d, [(0, 26), (10, 24.5), (21, 27), (32, 25)], SNOW_DEEP, 1.4)
    return img


def borde(side):
    img, d = lienzo()
    x = 0 if side == "izq" else 30
    rect(d, x, 0, x + 2, 32, INK)
    return img


def tabla(left, right):
    """Plataforma móvil: el tablón atado de la aldea con nieve encima."""
    from PIL import ImageDraw
    img = gt.tabla(left, right)
    d = ImageDraw.Draw(img)
    rng = random.Random(90 + 2 * left + right)
    x0, x1 = (1.4 if left else 0), (30.6 if right else 32)
    onda = [(x, 5 + rng.uniform(-0.8, 1.6)) for x in range(6, 28, 5)]
    poly(d, [(x0, 1.4), (x1, 1.4), (x1, 4.5)] + onda[::-1] + [(x0, 4.5)], SNOW)
    line(d, [(x0, 4.5)] + onda + [(x1, 4.5)], SNOW_DEEP, 0.8)
    return img


def piezas():
    return {
        "tierra_sup": [roca(110 + i, True) for i in range(4)],
        "tierra": [roca(120 + i, False) for i in range(4)],
        "muro_sup": [muro(130 + i, True) for i in range(3)],
        "muro": [muro(140 + i, False) for i in range(3)],
        "tejado": [tejado(150 + i) for i in range(2)],
        "tejado_izq": [tejado(160, left=True)],
        "tejado_der": [tejado(161, right=True)],
        "tejado_solo": [tejado(162, left=True, right=True)],
        "hielo": [hielo(170 + i) for i in range(3)],
        "lodo": [nieve_blanda(180 + i) for i in range(3)],
        "borde_izq": [borde("izq")],
        "borde_der": [borde("der")],
    }


def generar():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, variants in piezas().items():
        assert len(variants) == gt.tiles.PIEZAS[name], name
        strip = Image.new("RGBA", (T * len(variants), T), (0, 0, 0, 0))
        for i, img in enumerate(variants):
            strip.paste(gt.reducir(img), (i * T, 0))
        strip.save(OUT / f"{name}.png")
    moving = {"tabla_izq": (True, False), "tabla_centro": (False, False), "tabla_der": (False, True),
              "tabla_solo": (True, True)}
    for name, ends in moving.items():
        gt.reducir(tabla(*ends)).save(OUT / f"{name}.png")
    print(f"Piezas guardadas en {OUT}")


if __name__ == "__main__":
    generar()
