"""Apariencia de los bloques según el tema del nivel (;tema=aldea). Solo cambia el dibujo: las colisiones siguen
siendo las mismas cajas de 32 x 32 px.

El mapa no necesita letras nuevas: la pieza de cada bloque '#' se deduce de sus vecinos ("autotiling").
  - Apilado sin huecos hasta la última fila y a la altura del suelo o más abajo  -> tierra (tierra_sup si arriba hay aire)
  - Apilado hasta la última fila y por encima del suelo (pilares, bordes)        -> muro de piedra (muro_sup)
  - Flotante, con aire arriba y abajo (una casilla de grosor)                    -> tejado de tejas con viga
  - Flotante y más grueso                                                        -> muro de piedra
  - '~' -> hielo    '=' -> lodo

La clasificación son funciones puras (no usan pygame): también las usa tools/escenario/generar_tiles.py para la vista previa.
"""
from collections import Counter

from nucleo import settings as S

TILES_DIR = S.SPRITES_DIR / "tiles"

# pieza -> cantidad de variantes (cada archivo es una tira horizontal de variantes)
PIEZAS = {"tierra_sup": 4, "tierra": 4, "muro_sup": 3, "muro": 3, "tejado": 2, "tejado_izq": 1, "tejado_der": 1,
          "tejado_solo": 1, "hielo": 3, "lodo": 3, "borde_izq": 1, "borde_der": 1}
PIEZAS_MOVILES = ("tabla_izq", "tabla_centro", "tabla_der", "tabla_solo")     # plataforma móvil (32 x 16 px)


def ground_row(cells, rows):
    """Fila de la superficie del suelo: la altura más repetida de las columnas que llegan hasta la última fila."""
    tops = []
    for c, r in cells:
        if r == rows - 1:
            top = r
            while (c, top - 1) in cells:
                top -= 1
            tops.append(top)
    return Counter(tops).most_common(1)[0][0] if tops else rows


def classify(cells, rows):
    """`cells`: {(col, fila): '#', '~' o '='}. Devuelve {(col, fila): (pieza, variante, borde_izq, borde_der)}."""
    floor = ground_row(cells, rows)
    grounded = set()
    for c, r in cells:
        if r == rows - 1:
            while (c, r) in cells:
                grounded.add((c, r))
                r -= 1
    out = {}
    for (c, r), ch in cells.items():
        above, below = (c, r - 1) in cells, (c, r + 1) in cells
        left, right = (c - 1, r) in cells, (c + 1, r) in cells
        edges = True
        if ch == "~":
            piece = "hielo"
        elif ch == "=":
            piece = "lodo"
        elif (c, r) in grounded:
            base = "tierra" if r >= floor else "muro"
            piece = base if above else base + "_sup"
        elif not above and not below:
            piece = "tejado" if left and right else "tejado_izq" if right else "tejado_der" if left else "tejado_solo"
            edges = False                      # los aleros ya traen su propio contorno
        else:
            piece = "muro" if above else "muro_sup"
        mix = (c * 374761393 + r * 668265263) & 0xFFFFFFFF          # mezcla fija: evita que el patrón se repita
        variant = (((mix ^ (mix >> 13)) * 1274126177 & 0xFFFFFFFF) >> 16) % PIEZAS[piece]
        out[(c, r)] = (piece, variant, edges and not left and c > 0, edges and not right)
    return out


def load_tileset(theme):
    """Carga las imágenes del tema. Devuelve None si falta alguna (el nivel se dibuja con bloques lisos)."""
    import pygame

    def image(name):
        loaded = pygame.image.load(str(TILES_DIR / theme / f"{name}.png"))
        try:
            return loaded.convert_alpha()
        except pygame.error:                   # sin ventana abierta (pruebas)
            return loaded

    try:
        tileset = {}
        for name, count in PIEZAS.items():
            strip = image(name)
            tileset[name] = [strip.subsurface((i * S.TILE, 0, S.TILE, S.TILE)) for i in range(count)]
        for name in PIEZAS_MOVILES:
            tileset[name] = image(name)
        return tileset
    except (FileNotFoundError, pygame.error, ValueError) as error:
        print(f"Aviso: no se pudieron cargar las piezas del tema {theme!r} ({error}).")
        return None
