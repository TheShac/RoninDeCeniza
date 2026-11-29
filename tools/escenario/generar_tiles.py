"""Genera las piezas del escenario del tema "aldea" (estilo tinta, Japón feudal) en assets/images/tiles/aldea/.

    python tools/escenario/generar_tiles.py              genera las piezas
    python tools/escenario/generar_tiles.py --preview    además guarda docs/img/plataformas_aldea.png (mapa de práctica con ellas)

Se dibuja a 4x y se reduce (suavizado). Necesita Pillow (requirements-dev.txt). Las semillas son fijas: siempre
salen las mismas imágenes.
"""
import ast
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / "src"))
from graficos import tiles  # noqa: E402  (funciones puras, no importa pygame al cargarse)

T, K = 32, 4
OUT = BASE / "assets" / "images" / "tiles" / "aldea"

INK = (22, 20, 24, 255)
EARTH, EARTH_DARK, EARTH_TOP, EARTH_LIGHT = (56, 42, 35, 255), (40, 30, 27, 255), (122, 94, 64, 255), (170, 138, 94, 255)
STONE = [(96, 90, 88, 255), (84, 80, 82, 255), (108, 98, 90, 255), (76, 72, 74, 255)]
STONE_LIGHT, MORTAR = (150, 142, 130, 255), (34, 30, 31, 255)
SLATE, SLATE_LIGHT, SLATE_DARK = (66, 72, 84, 255), (116, 126, 140, 255), (40, 43, 52, 255)
WOOD, WOOD_LIGHT, WOOD_DARK = (118, 78, 48, 255), (164, 116, 74, 255), (72, 46, 32, 255)
ROPE, ROPE_DARK = (190, 164, 112, 255), (120, 98, 62, 255)
GRASS, ASH, EMBER = (158, 124, 68, 255), (150, 140, 134, 255), (214, 108, 48, 255)
ICE, ICE_LIGHT, ICE_DARK = (166, 198, 218, 255), (236, 246, 252, 255), (108, 146, 176, 255)
MUD, MUD_DARK, MUD_WATER, REED = (96, 72, 48, 255), (60, 43, 30, 255), (150, 136, 112, 255), (116, 124, 62, 255)


def S4(*values):
    return [v * K for v in values]


def lienzo(fill=(0, 0, 0, 0), w=T, h=T):
    img = Image.new("RGBA", (w * K, h * K), fill)
    return img, ImageDraw.Draw(img)


def rect(d, x0, y0, x1, y1, fill):
    d.rectangle([x0 * K, y0 * K, x1 * K - 1, y1 * K - 1], fill=fill)


def line(d, pts, fill, width=1.0):
    d.line([(x * K, y * K) for x, y in pts], fill=fill, width=max(1, round(width * K)))


def poly(d, pts, fill, outline=None, width=1.0):
    scaled = [(x * K, y * K) for x, y in pts]
    d.polygon(scaled, fill=fill)
    if outline:
        d.line(scaled + [scaled[0]], fill=outline, width=round(width * K), joint="curve")


def oval(d, x0, y0, x1, y1, fill, outline=None, width=1.0):
    d.ellipse(S4(x0, y0, x1, y1), fill=fill, outline=outline, width=round(width * K) if outline else 0)


def piedra(d, rng, x0, y0, x1, y1):
    """Piedra irregular con brillo arriba (muros ishigaki)."""
    j = lambda: rng.uniform(0, 2.2)
    pts = [(x0 + j() + 1, y0 + j() * 0.6), (x1 - j() - 1, y0 + j() * 0.6), (x1 - j() * 0.5, y0 + 3 + j()),
           (x1 - j() * 0.6, y1 - 2 - j() * 0.5), (x1 - 2 - j(), y1 - j() * 0.4), (x0 + 2 + j(), y1 - j() * 0.4),
           (x0 + j() * 0.5, y1 - 3 - j() * 0.5), (x0 + j() * 0.5, y0 + 2 + j())]
    poly(d, pts, rng.choice(STONE), INK, 0.8)
    line(d, [(x0 + 3, y0 + 2.2), ((x0 + x1) / 2 + j(), y0 + 1.8)], STONE_LIGHT, 0.8)


def tierra(seed, surface):
    rng = random.Random(seed)
    img, d = lienzo(EARTH)
    for _ in range(14):                                   # vetas oscuras
        x, y = rng.uniform(1, 27), rng.uniform(2, 30)
        line(d, [(x, y), (x + rng.uniform(2, 5), y + rng.uniform(-0.8, 0.8))], EARTH_DARK, 1.2)
    for _ in range(3 if surface else 4):                  # piedras enterradas
        x, y, w = rng.uniform(2, 23), rng.uniform(13 if surface else 3, 25), rng.uniform(3, 7)
        oval(d, x, y, x + w, y + w * 0.65, rng.choice(STONE), INK, 0.7)
    if surface:
        wave = [(x, 8 + rng.uniform(-1.4, 1.6)) for x in range(4, 32, 4)]
        poly(d, [(0, 0), (32, 0), (32, 9)] + wave[::-1] + [(0, 9)], EARTH_TOP)
        line(d, [(0, 9)] + wave + [(32, 9)], INK, 0.9)
        rect(d, 0, 0, 32, 2, INK)                         # borde superior: marca dónde se pisa
        rect(d, 0, 2, 32, 3.4, EARTH_LIGHT)
        for _ in range(2):                                # pasto seco
            x = rng.uniform(4, 28)
            for dx in (-2.6, 0, 2.4):
                line(d, [(x, 7.5), (x + dx, 2.2 + rng.uniform(0, 1.5))], GRASS, 0.8)
        for _ in range(5):                                # ceniza
            x, y = rng.uniform(1, 30), rng.uniform(4, 7)
            oval(d, x, y, x + 1.4, y + 1, ASH)
    elif seed % 4 == 0:
        oval(d, 21, 8, 23, 10, EMBER)                     # una brasa de vez en cuando
    return img


def muro(seed, cap):
    rng = random.Random(seed)
    img, d = lienzo(MORTAR)
    if cap:
        split = rng.uniform(13, 19)
        piedra(d, rng, 0, 10, split, 21)
        piedra(d, rng, split, 10, 32, 21)
        split = rng.uniform(9, 23)
        piedra(d, rng, 0, 21, split, 32)
        piedra(d, rng, split, 21, 32, 32)
        rect(d, 0, 0, 32, 10, INK)                        # losa de coronación
        rect(d, 0, 2, 32, 8, (140, 130, 116, 255))
        rect(d, 0, 2, 32, 3.6, (188, 178, 158, 255))
        x = rng.uniform(8, 24)
        line(d, [(x, 3), (x - 1.5, 8)], INK, 0.8)
    else:
        split = rng.uniform(12, 20)
        piedra(d, rng, 0, 0, split, 16)
        piedra(d, rng, split, 0, 32, 16)
        split = rng.uniform(8, 24)
        piedra(d, rng, 0, 16, split, 32)
        piedra(d, rng, split, 16, 32, 32)
    return img


def tejado(seed, left=False, right=False):
    """Alero de tejas (kawara) sobre una viga de madera. La cumbrera plana coincide con el borde de la caja."""
    rng = random.Random(seed)
    img, d = lienzo()
    rect(d, 0, 0, 32, 23, SLATE_DARK)
    for i in range(4):                                    # canales de tejas
        x = i * 8
        rect(d, x + 1, 6, x + 7, 21, SLATE)
        rect(d, x + 2, 6, x + 3.6, 21, SLATE_LIGHT)
        for y in (11, 16):
            line(d, [(x + 1, y), (x + 4, y + 1.2), (x + 7, y)], SLATE_DARK, 0.9)
        oval(d, x + 0.6, 17.5, x + 7.4, 24.3, SLATE, INK, 0.9)       # remate redondo
        oval(d, x + 2.8, 19.7, x + 5.2, 22.1, SLATE_DARK)
    rect(d, 0, 0, 32, 6.5, INK)                           # cumbrera
    rect(d, 0, 1.6, 32, 4.6, SLATE_LIGHT)
    for x in (7.5, 23.5):
        line(d, [(x, 1.6), (x, 4.6)], SLATE_DARK, 0.9)
    rect(d, 0, 24, 32, 31, INK)                           # viga
    rect(d, 0, 25, 32, 29.6, WOOD)
    line(d, [(0, 26.2), (32, 26.2)], WOOD_LIGHT, 0.8)
    for _ in range(3):
        x = rng.uniform(1, 24)
        line(d, [(x, 28), (x + rng.uniform(3, 7), 28)], WOOD_DARK, 0.7)
    for side, on in ((0, left), (1, right)):
        if not on:
            continue
        e = (lambda x: x) if side == 0 else (lambda x: 32 - x)
        d.polygon([(e(x) * K, y * K) for x, y in ((0, 11), (3, 20), (6, 32), (0, 32))], fill=(0, 0, 0, 0))
        poly(d, [(e(0), 0), (e(7), 0), (e(5.5), 8), (e(1.6), 13), (e(0), 10)], SLATE_DARK, INK, 1.1)   # alero curvo
        line(d, [(e(1.6), 2.4), (e(3.2), 6), (e(1.8), 9.5)], SLATE_LIGHT, 1.1)
        oval(d, min(e(4.2), e(9)), 25, max(e(4.2), e(9)), 29.8, (150, 44, 40, 255), INK, 0.8)           # remate rojo
    return img


def hielo(seed):
    rng = random.Random(seed)
    img, d = lienzo(ICE)
    for _ in range(3):
        x, y = rng.uniform(2, 24), rng.uniform(10, 28)
        pts = [(x, y), (x + rng.uniform(2, 6), y + rng.uniform(-4, 4)), (x + rng.uniform(5, 9), y + rng.uniform(-3, 6))]
        line(d, pts, ICE_DARK, 0.8)
    rect(d, 0, 24, 32, 32, (140, 176, 202, 255))
    line(d, [(4, 15), (12, 9)], ICE_LIGHT, 1.6)
    line(d, [(10, 18), (14, 15)], ICE_LIGHT, 1.0)
    rect(d, 0, 0, 32, 2, INK)
    rect(d, 0, 2, 32, 5, ICE_LIGHT)
    return img


def lodo(seed):
    rng = random.Random(seed)
    img, d = lienzo(MUD)
    rect(d, 0, 18, 32, 32, MUD_DARK)
    for _ in range(7):
        x, y, w = rng.uniform(0, 24), rng.uniform(8, 27), rng.uniform(4, 8)
        oval(d, x, y, x + w, y + 2.4, MUD_DARK if y < 18 else MUD)
    rect(d, 0, 0, 32, 2, INK)
    rect(d, 0, 2, 32, 5, MUD_WATER)                       # lámina de agua del arrozal
    for _ in range(2):
        x = rng.uniform(1, 22)
        line(d, [(x, 7.5), (x + rng.uniform(4, 9), 7.5)], MUD_WATER, 0.9)
    x = rng.uniform(6, 26)                                # tallos cortados
    for dx in (-2, 0.4, 2.6):
        line(d, [(x, 11), (x + dx, 3)], REED, 0.9)
    return img


def borde(side):
    img, d = lienzo()
    x = 0 if side == "izq" else 30
    rect(d, x, 0, x + 2, 32, INK)
    return img


def tabla(left, right):
    """Plataforma móvil: tablón colgante atado con cuerdas (32 x 16 px)."""
    img, d = lienzo(h=16)
    rect(d, 0, 0, 32, 15, INK)
    x0, x1 = (1.4 if left else 0), (30.6 if right else 32)
    rect(d, x0, 1.4, x1, 13.4, WOOD)
    rect(d, x0, 1.4, x1, 4, WOOD_LIGHT)
    line(d, [(x0, 8.6), (x1, 8.6)], WOOD_DARK, 0.9)
    line(d, [(5, 11), (15, 11)], WOOD_DARK, 0.7)
    if not right:
        line(d, [(31.4, 1), (31.4, 14)], INK, 0.9)
    for x, on in ((3.5, left), (23, right)):
        if on:
            rect(d, x, 0, x + 5.5, 15, INK)
            rect(d, x + 0.8, 1, x + 4.7, 14, ROPE)
            for y in (3.5, 7, 10.5):
                line(d, [(x + 0.8, y + 1.6), (x + 4.7, y)], ROPE_DARK, 0.9)
    return img


def piezas():
    return {
        "tierra_sup": [tierra(10 + i, True) for i in range(4)],
        "tierra": [tierra(20 + i, False) for i in range(4)],
        "muro_sup": [muro(30 + i, True) for i in range(3)],
        "muro": [muro(40 + i, False) for i in range(3)],
        "tejado": [tejado(50 + i) for i in range(2)],
        "tejado_izq": [tejado(60, left=True)],
        "tejado_der": [tejado(61, right=True)],
        "tejado_solo": [tejado(62, left=True, right=True)],
        "hielo": [hielo(70 + i) for i in range(3)],
        "lodo": [lodo(80 + i) for i in range(3)],
        "borde_izq": [borde("izq")],
        "borde_der": [borde("der")],
    }


def reducir(img):
    return img.resize((img.width // K, img.height // K), Image.LANCZOS)


def generar():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, variants in piezas().items():
        assert len(variants) == tiles.PIEZAS[name], name
        strip = Image.new("RGBA", (T * len(variants), T), (0, 0, 0, 0))
        for i, img in enumerate(variants):
            strip.paste(reducir(img), (i * T, 0))
        strip.save(OUT / f"{name}.png")
    moving = {"tabla_izq": (True, False), "tabla_centro": (False, False), "tabla_der": (False, True),
              "tabla_solo": (True, True)}
    for name, ends in moving.items():
        reducir(tabla(*ends)).save(OUT / f"{name}.png")
    print(f"Piezas guardadas en {OUT}")


# ---------------------------------------------------------------------- vista previa
def capas_de_fondo():
    """Lee la tabla FONDOS de src/graficos/parallax.py sin importar pygame."""
    tree = ast.parse((BASE / "src" / "graficos" / "parallax.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "FONDOS":
            return ast.literal_eval(node.value)["aldea"]
    return []


def preview(first_cols=(0, 36, 84, 120, 200), view=(30, 17)):
    """Dibuja varias vistas de 960 x 544 de practica (las columnas indicadas son el borde izquierdo de cada una)."""
    lines = (BASE / "levels" / "practica.txt").read_text(encoding="utf-8").splitlines()
    rows = [l for l in lines if l.strip() and not l.startswith(";")]
    cells = {(c, r): ch for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in "#~="}
    kinds = tiles.classify(cells, len(rows))
    sheet = {n: Image.open(OUT / f"{n}.png").convert("RGBA") for n in list(tiles.PIEZAS) + list(tiles.PIEZAS_MOVILES)}
    fondos = BASE / "assets" / "images" / "fondos"
    W, H = view[0] * T, view[1] * T
    result = Image.new("RGBA", (W, H * len(first_cols) + 8 * (len(first_cols) - 1)), (255, 255, 255, 255))
    for n, col0 in enumerate(first_cols):
        cam = col0 * T
        frame = Image.new("RGBA", (W, H), (238, 232, 218, 255))
        for name, k, bottom, loop in capas_de_fondo():
            layer = Image.open(fondos / f"aldea_{name}.png").convert("RGBA")
            x = -cam * k
            if loop:
                x = x % layer.width - layer.width
            while x < W:
                frame.paste(layer, (round(x), bottom - layer.height), layer)
                if not loop:
                    break
                x += layer.width
        floor = tiles.ground_row(cells, len(rows)) * T
        frame.paste((30, 22, 22, 255), (0, floor, W, H))
        for (c, r), (piece, variant, left, right) in kinds.items():
            x, y = c * T - cam, r * T
            if -T < x < W:
                tile = sheet[piece].crop((variant * T, 0, (variant + 1) * T, T))
                frame.paste(tile, (x, y), tile)
                for side, on in (("borde_izq", left), ("borde_der", right)):
                    if on:
                        frame.paste(sheet[side], (x, y), sheet[side])
        for l in lines:
            if l.startswith(";plataforma="):
                parts = l.split("=", 1)[1].split(",")
                col, row, width = float(parts[1]), float(parts[2]), int(float(parts[3]))
                if parts[0] == "circular":
                    px, py = (col + 0.5 + float(parts[4]) - width / 2) * T, (row + 0.5) * T - 8
                else:
                    px, py = col * T, row * T
                for i in range(width):
                    name = "tabla_solo" if width == 1 else "tabla_izq" if i == 0 else \
                        "tabla_der" if i == width - 1 else "tabla_centro"
                    x = round(px - cam) + i * T
                    if -T < x < W:
                        frame.paste(sheet[name], (x, round(py)), sheet[name])
        result.paste(frame, (0, n * (H + 8)))
    out = BASE / "docs" / "img" / "plataformas_aldea.png"
    result.convert("RGB").save(out)
    print(f"Vista previa: {out}")


if __name__ == "__main__":
    generar()
    if "--preview" in sys.argv:
        preview()
