"""Dibuja una versión provisional de los objetos que el Ronin puede recoger (assets/images/objetos/).

El juego usa las imágenes de Gemini (tools/gemini/importar_objetos.py). Si existe esa fuente, este script no escribe
nada, para no reemplazarlas (con --forzar lo hace igual).

    python tools/escenario/generar_objetos.py                      genera los PNG
    python tools/escenario/generar_objetos.py --preview            además guarda docs/img/objetos.png

Cada dibujo de aquí mide 40 x 40 px y apoya en el borde inferior. Se dibuja a SS veces el tamaño y se reduce para suavizar
los bordes. Para cambiar el diseño del té basta con elegir otra función en TE."""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[2]
SALIDA = BASE / "assets" / "images" / "objetos"
FUENTE_GEMINI = BASE / "assets" / "fuentes" / "gemini" / "objetos.png"

SIZE = 40
SS = 8

INK = (24, 20, 22, 255)
PAPER = (240, 234, 220, 255)
PAPER_DARK = (206, 194, 170, 255)
RED = (190, 44, 36, 255)
RED_DARK = (130, 28, 28, 255)
BLUE = (52, 86, 140, 255)
BLUE_DARK = (34, 54, 94, 255)
CLAY = (196, 112, 76, 255)
CLAY_DARK = (140, 74, 54, 255)
TEA = (136, 170, 62, 255)
TEA_LIGHT = (184, 204, 104, 255)
STEEL = (166, 170, 184, 255)
CLOTH = (58, 60, 92, 255)
CLOTH_LIGHT = (88, 92, 130, 255)
WOOD = (140, 100, 62, 255)
STEAM = (250, 248, 240, 235)


class Lienzo:
    def __init__(self, w=SIZE, h=SIZE):
        self.size = (w, h)
        self.img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def pts(self, points):
        return [(x * SS, y * SS) for x, y in points]

    def poly(self, points, fill, width=1.4):
        p = self.pts(points)
        self.d.polygon(p, fill=fill)
        if width:
            self.d.line(p + p[:2], fill=INK, width=round(width * SS), joint="curve")

    def oval(self, cx, cy, rx, ry, fill, width=1.4):
        box = [(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS]
        self.d.ellipse(box, fill=fill, outline=INK if width else None, width=round(width * SS))

    def line(self, points, fill, width):
        p = self.pts(points)
        self.d.line(p, fill=fill, width=round(width * SS), joint="curve")
        r = width * SS / 2
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def vapor(self, x, y, alto, fase=0.0):
        """Hilo de vapor ondulado con borde de tinta, para que se vea sobre fondos claros."""
        curva = [(x + 2.2 * math.sin(fase + k / 12 * 2.4 * math.pi), y - alto * k / 12) for k in range(13)]
        self.line(curva, INK, 2.8)
        self.line(curva, STEAM, 1.4)

    def final(self):
        return self.img.resize(self.size, Image.LANCZOS)


def _perfil(cx, y0, y1, medios):
    """Contorno de un recipiente: `medios` = anchos medios de arriba a abajo, repartidos entre y0 e y1."""
    n = len(medios) - 1
    izq = [(cx - m, y0 + (y1 - y0) * i / n) for i, m in enumerate(medios)]
    der = [(cx + m, y0 + (y1 - y0) * i / n) for i, m in enumerate(medios)]
    return izq + der[::-1]


def te_taza():
    """A: taza alta (yunomi) de cerámica clara con una franja añil."""
    c = Lienzo()
    c.vapor(16, 15, 12, 0.0)
    c.vapor(25, 15, 14, 2.6)
    c.poly(_perfil(20, 19, 37, [11.5, 11.5, 11, 10, 7.5]), PAPER)
    c.poly([(8.9, 25), (31.1, 25), (30.4, 31), (9.6, 31)], BLUE, 0.8)
    for x in (13, 20, 27):
        c.oval(x, 28, 1.5, 1.5, PAPER, 0)
    c.oval(20, 19, 11.5, 3.6, PAPER_DARK)
    c.oval(20, 19.3, 9, 2.3, TEA, 0)
    c.oval(17.5, 18.9, 3.2, 0.8, TEA_LIGHT, 0)
    return c.final()


def te_cuenco():
    """B: cuenco ancho (chawan) con té verde batido, sobre un platillo de madera."""
    c = Lienzo()
    c.vapor(15, 17, 13, 1.0)
    c.vapor(24, 17, 15, 3.4)
    c.oval(20, 35.5, 18, 3.5, WOOD)
    c.poly(_perfil(20, 21, 35, [15.5, 15, 13, 9, 6.5]), CLAY)
    c.poly([(8, 29), (32, 29), (29.5, 32.5), (10.5, 32.5)], CLAY_DARK, 0)
    c.oval(20, 21, 15.5, 4.6, PAPER_DARK)
    c.oval(20, 21.4, 12.6, 3.1, TEA, 0)
    c.oval(16, 20.8, 4.5, 1.1, TEA_LIGHT, 0)
    return c.final()


def te_tetera():
    """C: tetera (kyusu) de barro con una tacita."""
    c = Lienzo()
    c.vapor(33, 24, 12, 0.5)
    c.line([(6, 18), (1.8, 15.5)], INK, 6)                      # mango lateral
    c.line([(6, 18), (2.4, 15.9)], CLAY_DARK, 3.4)
    c.poly([(22, 22), (30, 17), (31.5, 20), (26, 28)], CLAY)     # pico
    c.poly(_perfil(15, 18, 36, [7, 11.5, 12.5, 11, 7]), CLAY)
    c.line([(6, 29), (24, 29)], CLAY_DARK, 2)
    c.oval(15, 18, 8, 2.4, CLAY_DARK)
    c.oval(15, 14.5, 2.6, 2.4, CLAY)
    c.poly(_perfil(32, 28, 38, [6.5, 6, 4]), PAPER)
    c.oval(32, 28, 6.5, 2.1, PAPER_DARK)
    c.oval(32, 28.2, 4.8, 1.3, TEA, 0)
    return c.final()


def _estrella(c, cx, cy, r, giro=0.0, fill=STEEL, width=1.0):
    puntas = []
    for k in range(8):
        a = giro + k * math.pi / 4
        rr = r if k % 2 == 0 else r * 0.38
        puntas.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    c.poly(puntas, fill, width)
    c.oval(cx, cy, r * 0.18, r * 0.18, INK, 0)


def estuche():
    """Bolsa de tela atada con cordón rojo, con shuriken asomando."""
    c = Lienzo()
    _estrella(c, 13, 13, 10, 0.3)
    _estrella(c, 27, 12, 10, -0.1)
    c.poly(_perfil(20, 18, 37, [9.5, 14, 15.5, 14.5, 11]), CLOTH)
    c.line([(9.5, 25), (11, 32)], CLOTH_LIGHT, 2.4)
    c.line([(10.5, 20), (29.5, 20)], INK, 4.6)
    c.line([(10.5, 20), (29.5, 20)], RED, 2.6)
    c.line([(27, 21), (31, 27)], RED, 1.8)
    _estrella(c, 20, 29, 6.2, math.pi / 8, PAPER, 0.8)
    return c.final()


def pergamino(cordon, cordon_oscuro, simbolo):
    """Rollo de pergamino de pie con un cordón del color de la técnica y un símbolo."""
    c = Lienzo()
    c.poly([(10, 8), (30, 8), (30, 33), (10, 33)], PAPER)
    c.line([(26.5, 10), (26.5, 31)], PAPER_DARK, 3)
    for y in (5.5, 35):
        c.poly([(7, y - 2.8), (33, y - 2.8), (33, y + 2.8), (7, y + 2.8)], WOOD)
        for x in (5.8, 34.2):
            c.oval(x, y, 2.6, 2.6, cordon_oscuro, 1.1)
    c.poly([(9.4, 16), (30.6, 16), (30.6, 27), (9.4, 27)], cordon, 1.0)
    if simbolo == "contragolpe":                              # dos hojas que chocan
        c.line([(15, 25), (25, 18)], INK, 3)
        c.line([(25, 25), (15, 18)], INK, 3)
        c.line([(15, 25), (25, 18)], PAPER, 1.4)
        c.line([(25, 25), (15, 18)], PAPER, 1.4)
    else:                                                     # flecha que cae
        c.line([(20, 17.5), (20, 24)], PAPER, 2.4)
        c.poly([(15.5, 21.5), (24.5, 21.5), (20, 26)], PAPER, 0.8)
    return c.final()


TE = te_taza                                                  # diseño elegido para el juego
VARIANTES_TE = (("A: taza", te_taza), ("B: cuenco", te_cuenco), ("C: tetera", te_tetera))


def objetos():
    return {"te": TE(), "estuche": estuche(),
            "pergamino_contragolpe": pergamino(RED, RED_DARK, "contragolpe"),
            "pergamino_descendente": pergamino(BLUE, BLUE_DARK, "descendente")}


def vista_previa(filas=None):
    """Los objetos [(título, imagen)] ampliados y a tamaño del juego, sobre los dos fondos.
    Sin `filas`: los dibujos provisionales, con las tres variantes del té."""
    if filas is None:
        filas = [(n, f()) for n, f in VARIANTES_TE]
        otros = objetos()
        filas += [("Estuche", otros["estuche"]), ("Contragolpe", otros["pergamino_contragolpe"]),
                  ("Descendente", otros["pergamino_descendente"])]
    por_fila = 4 if len(filas) == 4 else 3
    celda = 660 // por_fila
    alto = 190 * ((len(filas) + por_fila - 1) // por_fila) + 180
    hoja = Image.new("RGBA", (660, alto), (228, 220, 204, 255))
    d = ImageDraw.Draw(hoja)
    ronin = Image.open(BASE / "assets" / "images" / "ronin" / "idle.png").convert("RGBA").crop((0, 0, 96, 96))
    for i, (nombre, img) in enumerate(filas):
        x, y = (i % por_fila) * celda, (i // por_fila) * 190
        grande = img.resize((img.width * 4, img.height * 4), Image.LANCZOS)
        hoja.alpha_composite(grande, (x + (celda - grande.width) // 2, y + 10 + SIZE * 4 - grande.height))
        d.text((x + 20, y + 172), nombre, fill=INK, font=ImageFont.load_default(size=14))
    # a tamaño real, junto al Ronin, sobre las capas de la aldea y de la nieve
    for k, tema in enumerate(("aldea", "nieve")):
        ancho = 330
        escena = Image.new("RGBA", (ancho, 170), (236, 230, 214, 255) if tema == "aldea" else (40, 52, 84, 255))
        for capa in sorted((BASE / "assets" / "images" / "fondos").glob(f"{tema}_*.png")):
            if capa.stem.split("_", 1)[1] in ("cielo", "montanas_lejos", "montanas_cerca"):
                im = Image.open(capa).convert("RGBA")
                escena.alpha_composite(im.crop((0, max(0, im.height - 170), min(ancho, im.width), im.height)),
                                       (0, max(0, 170 - im.height)))
        suelo = ImageDraw.Draw(escena)
        suelo.rectangle([0, 138, ancho, 170], fill=(60, 44, 36, 255) if tema == "aldea" else (88, 98, 120, 255))
        escena.alpha_composite(ronin, (8, 138 - 90))
        for j, (_, img) in enumerate(filas):
            escena.alpha_composite(img, (92 + j * 39 + (SIZE - img.width) // 2, 138 - img.height - 4))
        hoja.alpha_composite(escena, (k * ancho, alto - 170))
    return hoja


def main():
    if FUENTE_GEMINI.exists() and "--forzar" not in sys.argv:
        print(f"Se usan las imágenes de Gemini ({FUENTE_GEMINI.name}): no se escribe nada. Con --forzar se reemplazan.")
        return
    SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre, img in objetos().items():
        img.save(SALIDA / f"{nombre}.png")
    print(f"Objetos guardados en {SALIDA}")
    if "--preview" in sys.argv:
        ruta = BASE / "docs" / "img" / "objetos.png"
        vista_previa().convert("RGB").save(ruta)
        print(f"Vista previa: {ruta}")


if __name__ == "__main__":
    main()
