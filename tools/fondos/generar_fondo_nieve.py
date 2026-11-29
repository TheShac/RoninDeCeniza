"""Fondo PROVISIONAL del nivel 2 (montaña nevada), dibujado con Pillow: assets/images/fondos/nieve_<capa>.png y
cumbre_faro.png.

    python tools/fondos/generar_fondo_nieve.py

Cuando exista la imagen de Gemini de una capa (assets/fuentes/gemini/nieve_<capa>.png) esa capa NO se vuelve a
dibujar: la genera tools/gemini/importar_fondos.py. Las capas en bucle son periódicas (ver tools/fondos/generar_fondos.py).
"""
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))             # carpeta tools/
from fondos.generar_fondos import SS, down, ridge
from gemini.importar_fondos import FUENTES, NIEVE, SALIDA, guardar

W, H = 960, 544
INK = (52, 62, 88, 255)
SNOW, SNOW_SHADE = (222, 230, 242, 255), (176, 190, 214, 255)
WOOD, WOOD_DARK, VERMILION = (92, 92, 116, 255), (70, 72, 96, 255), (128, 78, 82, 255)
ROOF, STONE = (78, 90, 118, 255), (122, 134, 160, 255)


def lienzo(w, h):
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def poly(d, pts, fill, outline=None):
    pts = [(x * SS, y * SS) for x, y in pts]
    d.polygon(pts, fill=fill)
    if outline:
        d.line(pts + [pts[0]], fill=outline, width=SS, joint="curve")


def rect(d, x0, y0, x1, y1, fill):
    d.rectangle((x0 * SS, y0 * SS, x1 * SS - 1, y1 * SS - 1), fill=fill)


def oval(d, x0, y0, x1, y1, fill):
    d.ellipse((x0 * SS, y0 * SS, x1 * SS, y1 * SS), fill=fill)


def niebla(img, desde, color):
    w, h = img.size
    fog = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(fog).rectangle((-40, h * desde, w + 40, h + 40), fill=color)
    img.alpha_composite(fog.filter(ImageFilter.GaussianBlur(22)))
    return img


def cielo():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    top, mid, low = (92, 108, 148), (150, 166, 198), (204, 214, 230)
    for y in range(H):
        t = y / (H - 1)
        a, b, u = (top, mid, t / 0.55) if t < 0.55 else (mid, low, (t - 0.55) / 0.45)
        d.line((0, y, W, y), fill=tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3)) + (255,))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((600 - 110, 130 - 110, 600 + 110, 130 + 110), fill=(226, 232, 246, 80))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30)))
    moon, md = lienzo(W, H)
    oval(md, 600 - 46, 130 - 46, 600 + 46, 130 + 46, (238, 240, 244, 240))
    for x, y, r in ((584, 118, 11), (612, 142, 8), (604, 104, 5)):
        oval(md, x - r, y - r, x + r, y + r, (210, 216, 232, 200))
    img.alpha_composite(down(moon))
    rnd = random.Random(21)
    clouds, cd = lienzo(W, H)
    for _ in range(16):
        x, y = rnd.uniform(-50, W), rnd.uniform(60, 330)
        oval(cd, x, y, x + rnd.uniform(160, 380), y + rnd.uniform(10, 24), (190, 202, 224, rnd.randint(40, 80)))
    img.alpha_composite(down(clouds).filter(ImageFilter.GaussianBlur(6)))
    flakes, fd = lienzo(W, H)
    for _ in range(240):
        x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.6, 1.7)
        oval(fd, x - r, y - r, x + r, y + r, (244, 247, 252, rnd.randint(90, 180)))
    img.alpha_composite(down(flakes))
    return img


def cordillera(w, h, base, amps, seed, color, nieve, linea_nieve, mist, pinos=0):
    ys = ridge(w, base, amps, seed)
    img, d = lienzo(w, h)
    forma = [(x, y) for x, y in enumerate(ys)] + [(w, h), (0, h)]
    poly(d, forma, color)
    rnd = random.Random(seed + 1)
    cumbre = Image.new("L", img.size, 0)                    # nieve: parte de la montaña sobre la línea de nieve
    cdraw = ImageDraw.Draw(cumbre)
    borde = [(x, linea_nieve + 16 * ((x // 23) % 2) + rnd.uniform(-5, 5)) for x in range(0, w, 23)]
    borde = [(0, borde[0][1])] + borde[1:] + [(w, borde[0][1])]
    cdraw.polygon([(0, 0)] + [(x * SS, y * SS) for x, y in borde] + [(w * SS, 0)], fill=255)
    cima = Image.new("L", img.size, 0)
    ImageDraw.Draw(cima).polygon([(x * SS, y * SS) for x, y in forma], fill=255)
    from PIL import ImageChops
    img.paste(Image.new("RGBA", img.size, nieve), (0, 0), ImageChops.multiply(cumbre, cima))
    d = ImageDraw.Draw(img)
    for _ in range(pinos):                                  # pinos pequeños en las laderas
        x = rnd.uniform(14, w - 14)
        y = ys[int(x)] + rnd.uniform(24, max(30, h - ys[int(x)] - 10))
        s = rnd.uniform(9, 17)
        for k in range(3):
            poly(d, [(x - s * (0.55 - 0.1 * k), y - s * 0.4 * k), (x, y - s * (0.75 + 0.4 * k)),
                     (x + s * (0.55 - 0.1 * k), y - s * 0.4 * k)], (72, 88, 118, 255))
    return niebla(down(img), 0.7, (204, 214, 230, mist))


def tejado(d, cx, y, ancho, alto):
    """Tejado curvo con nieve encima; `y` es la altura del alero."""
    a = ancho / 2
    poly(d, [(cx - a - 8, y - 5), (cx - a * 0.55, y - alto * 0.62), (cx - a * 0.3, y - alto),
             (cx + a * 0.3, y - alto), (cx + a * 0.55, y - alto * 0.62), (cx + a + 8, y - 5), (cx + a - 4, y + 3),
             (cx - a + 4, y + 3)], ROOF, INK)
    poly(d, [(cx - a - 5, y - 6), (cx - a * 0.55, y - alto * 0.64), (cx - a * 0.3, y - alto - 3),
             (cx + a * 0.3, y - alto - 3), (cx + a * 0.55, y - alto * 0.64), (cx + a + 5, y - 6),
             (cx + a * 0.5, y - alto * 0.45), (cx + a * 0.2, y - alto * 0.62), (cx - a * 0.1, y - alto * 0.45),
             (cx - a * 0.5, y - alto * 0.5)], SNOW)


def pabellon(d, cx, suelo, ancho, alto, luz=False):
    rect(d, cx - ancho / 2, suelo - alto, cx + ancho / 2, suelo, WOOD)
    for k in range(int(ancho // 22) + 1):
        x = cx - ancho / 2 + k * (ancho - 3) / max(1, int(ancho // 22))
        rect(d, x, suelo - alto, x + 3, suelo, WOOD_DARK)
    if luz:
        rect(d, cx - 8, suelo - alto * 0.62, cx + 8, suelo - 8, (214, 186, 140, 255))
    rect(d, cx - ancho / 2 - 6, suelo - 7, cx + ancho / 2 + 6, suelo, STONE)
    tejado(d, cx, suelo - alto, ancho + 26, alto * 0.72)


def farol(d, x, suelo):
    rect(d, x - 3, suelo - 22, x + 3, suelo, STONE)
    rect(d, x - 8, suelo - 33, x + 8, suelo - 22, STONE)
    poly(d, [(x - 12, suelo - 33), (x, suelo - 44), (x + 12, suelo - 33)], ROOF)
    poly(d, [(x - 10, suelo - 35), (x, suelo - 45), (x + 10, suelo - 35), (x, suelo - 39)], SNOW)


def monasterio(w=1600, h=190):
    img, d = lienzo(w, h)
    suelo = h - 14
    pabellon(d, 170, suelo, 150, 56, True)
    for k, (ancho, base) in enumerate(((92, 0), (76, 34), (60, 66), (46, 96))):      # pagoda
        pabellon(d, 520, suelo - base, ancho - 22, 24)
    rect(d, 518, suelo - 160, 522, suelo - 128, INK)
    pabellon(d, 905, suelo, 190, 50)
    pabellon(d, 1330, suelo, 120, 66, True)
    for x in (330, 390, 650, 1090, 1160, 1500):
        farol(d, x, suelo)
    for x0, x1 in ((250, 300), (700, 780), (1030, 1060), (1420, 1470)):             # muros bajos
        rect(d, x0, suelo - 24, x1, suelo, STONE)
        rect(d, x0 - 3, suelo - 28, x1 + 3, suelo - 22, SNOW)
    poly(d, [(0, suelo - 2)] + [(x, suelo - 4 - 3 * ((x // 80) % 2)) for x in range(80, w, 80)]
         + [(w, suelo - 2), (w, h), (0, h)], SNOW_SHADE)
    return down(img)


def pino(d, rnd, x, suelo, alto):
    rect(d, x - 4, suelo - alto * 0.3, x + 4, suelo, (58, 68, 96, 255))
    n = 6
    for k in range(n):
        y = suelo - alto * 0.18 - alto * 0.82 * k / n
        a = alto * 0.26 * (1 - k / (n + 0.6)) * rnd.uniform(0.85, 1.15)
        punta = y - alto * 0.24
        poly(d, [(x - a, y), (x - a * 0.35, y - alto * 0.09), (x, punta), (x + a * 0.35, y - alto * 0.09), (x + a, y),
                 (x, y - alto * 0.04)], (74, 90, 122, 255))
        poly(d, [(x - a * 0.78, y - alto * 0.025), (x - a * 0.3, y - alto * 0.1), (x, punta), (x + a * 0.3, y - alto * 0.1),
                 (x + a * 0.78, y - alto * 0.025), (x + a * 0.3, y - alto * 0.075), (x, y - alto * 0.055),
                 (x - a * 0.35, y - alto * 0.08)], SNOW_SHADE)


def pinos(w=1800, h=230):
    img, d = lienzo(w, h)
    rnd = random.Random(33)
    for x, alto in ((130, 200), (470, 140), (800, 215), (1180, 155), (1560, 190)):
        pino(d, rnd, x, h - 4, alto)
        pino(d, rnd, x + alto * 0.32, h - 2, alto * 0.55)
    return down(img)


def faro(w=480, h=350):
    """El faro sagrado (apagado): torre de dos pisos con brasero en lo alto."""
    img, d = lienzo(w, h)
    cx, suelo = w / 2, h
    for k in range(4):                                       # escalinata
        rect(d, cx - 190 + 22 * k, suelo - 14 * (k + 1), cx + 190 - 22 * k, suelo - 14 * k, STONE)
        rect(d, cx - 190 + 22 * k, suelo - 14 * (k + 1), cx + 190 - 22 * k, suelo - 14 * (k + 1) + 3, SNOW_SHADE)
    base = suelo - 56
    pabellon(d, cx, base, 170, 76)
    for x in (cx - 62, cx - 24, cx + 20, cx + 58):
        rect(d, x, base - 76, x + 5, base - 7, VERMILION)
    segundo = base - 76 - 34
    pabellon(d, cx, segundo, 100, 52)
    alto = segundo - 52 - 38                                 # cumbrera del segundo tejado
    rect(d, cx - 14, alto - 14, cx + 14, alto + 2, STONE)
    poly(d, [(cx - 40, alto - 36), (cx + 40, alto - 36), (cx + 26, alto - 14), (cx - 26, alto - 14)], WOOD_DARK, INK)
    rect(d, cx - 42, alto - 40, cx + 42, alto - 35, STONE)
    for x in (cx - 150, cx + 150):
        farol(d, x, suelo - 28)
    return down(img)


def capas():
    return {
        "cielo": cielo(),
        "montanas_lejos": cordillera(1280, 300, 130, [34, 26, 18, 7], 4,
                                     (146, 162, 196, 255), (206, 216, 234, 255), 128, 190),
        "montanas_cerca": cordillera(1280, 230, 100, [24, 30, 10, 8, 4], 9,
                                     (112, 130, 168, 255), (186, 198, 222, 255), 88, 140, pinos=46),
        "monasterio": monasterio(),
        "pinos": pinos(),
        "faro": faro(),
    }


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    for nombre, im in capas().items():
        archivo, destino = NIEVE[nombre][0], NIEVE[nombre][1]
        if (FUENTES / archivo).exists():
            print(f"{nombre}: ya hay imagen de Gemini ({archivo}); no se dibuja la provisional")
            continue
        guardar(im, SALIDA / destino)
        print(f"{destino:28s} {im.width}x{im.height}")


if __name__ == "__main__":
    main()
