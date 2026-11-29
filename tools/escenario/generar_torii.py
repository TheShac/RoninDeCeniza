"""Dibuja un torii procedural. Es la versión anterior: el juego usa el de Gemini (tools/gemini/importar_fondos.py).

    python tools/escenario/generar_torii.py        genera assets/fuentes/procedural/torii.png

Vista frontal, base apoyada en el borde inferior de la imagen. Se dibuja a SS veces el tamaño y se reduce
para suavizar los bordes. Colores: bermellón gastado, tinta y piedra, como el resto del escenario.
"""
from pathlib import Path

from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parents[2]
SALIDA = BASE / "assets" / "fuentes" / "procedural" / "torii.png"

W, H = 192, 176
SS = 4

INK = (24, 20, 22, 255)
RED = (158, 52, 38, 255)
RED_DARK = (112, 34, 28, 255)
RED_LIGHT = (188, 76, 52, 255)
BLACK = (38, 30, 32, 255)
STONE = (112, 106, 102, 255)
STONE_DARK = (78, 72, 72, 255)
ROPE = (192, 164, 112, 255)
PAPER = (236, 230, 214, 255)


def _scale(points):
    return [(x * SS, y * SS) for x, y in points]


def draw_torii():
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def shape(points, fill, outline=INK, width=2):
        pts = _scale(points)
        d.polygon(pts, fill=fill)
        d.line(pts + [pts[0]], fill=outline, width=width * SS, joint="curve")

    def line(points, fill, width):
        d.line(_scale(points), fill=fill, width=round(width * SS), joint="curve")

    # pilares (un poco más anchos abajo) con base de piedra
    for cx, lean in ((46, 1), (146, -1)):
        shape([(cx - 7 + 3 * lean, 29), (cx + 7 + 3 * lean, 29), (cx + 9, 164), (cx - 9, 164)], RED)
        line([(cx - 4 + 2 * lean, 42), (cx - 5, 160)], RED_LIGHT, 3)
        line([(cx + 5 + 2 * lean, 42), (cx + 6, 160)], RED_DARK, 3)
        shape([(cx - 14, 163), (cx + 14, 163), (cx + 17, 175), (cx - 17, 175)], STONE)
        line([(cx - 12, 170), (cx + 12, 170)], STONE_DARK, 2)

    # travesaño inferior (nuki) y tablilla central (gakuzuka)
    shape([(26, 60), (166, 60), (166, 72), (26, 72)], RED)
    line([(30, 69), (162, 69)], RED_DARK, 3)
    shape([(87, 33), (105, 33), (105, 60), (87, 60)], RED_DARK)
    shape([(90, 37), (102, 37), (102, 56), (90, 56)], BLACK, width=1)

    # travesaño superior (kasagi) curvo, con las puntas levantadas: curva y = base - k * t^2
    def curve(y, lift, x0, x1, n=24):
        out = []
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            t = (x - W / 2) / ((x1 - x0) / 2)
            out.append((x, y - lift * t * t))
        return out

    shape(curve(25, 11, 14, 178) + curve(37, 9, 19, 173)[::-1], RED)            # shimaki (bajo el remate)
    shape(curve(13, 13, 4, 188) + curve(26, 11, 11, 181)[::-1], BLACK)          # remate negro
    line(curve(16, 12, 12, 180), (82, 70, 72, 255), 2)

    # cuerda sagrada (shimenawa) y tiras de papel (shide)
    def sag(x):
        t = (x - 96) / 42
        return 76 + 9 * (1 - t * t)

    rope = [(x, sag(x)) for x in range(54, 139, 6)]
    line(rope, INK, 6)
    line(rope, ROPE, 3.5)
    for x in (70, 96, 122):
        y = sag(x) + 3
        shape([(x - 3, y), (x + 3, y), (x + 3, y + 7), (x + 7, y + 7), (x + 7, y + 15), (x + 1, y + 15),
               (x + 1, y + 21), (x - 3, y + 21), (x - 3, y + 13), (x + 1, y + 13), (x + 1, y + 9), (x - 3, y + 9)],
              PAPER, width=1)

    return img.resize((W, H), Image.LANCZOS)


def main():
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    draw_torii().save(SALIDA)
    print(f"{SALIDA.relative_to(BASE)} generado ({W}x{H})")


if __name__ == "__main__":
    main()
