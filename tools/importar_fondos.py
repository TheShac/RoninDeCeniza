"""Importa los fondos generados con Gemini (assets/fuentes/gemini/*.png) y deja las capas listas para el juego
(assets/images/fondos/aldea_<capa>.png).

Qué hace con cada imagen (todas llegan en 2752x1536, RGB, con fondo magenta #FF00FF salvo el cielo):
  1. Quita el magenta con borde suave:  "magentez" m = min(R, B) - G  ->  alfa = 1 - clamp((m - LO) / (HI - LO)),
     y elimina el reflejo magenta de los bordes restando m a R y B (despill).
  2. Recorta por arriba lo vacío y deja la base pegada al borde inferior del lienzo.
  3. Escala (factor propio de cada capa) para que el tamaño en pantalla sea coherente con el Ronin (58 px de alto).
  4. Atmósfera: mezcla un poco del color del aire (más cuanto más cerca de la cámara está la capa, porque es la que
     más puede competir con los personajes) para bajar el contraste.
  5. Repetición: pega la imagen y su ESPEJO (ping-pong), así el borde derecho enlaza exactamente con el izquierdo
     y no hace falta que Gemini genere una imagen repetible; el período es el doble del ancho.

Uso (requiere Pillow):  python tools/importar_fondos.py [--preview]
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
FUENTES = RAIZ / "assets" / "fuentes" / "gemini"
SALIDA = RAIZ / "assets" / "images" / "fondos"
W, H = 960, 544
AIRE = (226, 206, 186)               # color de la bruma de atardecer
LO, HI = 70, 170                     # umbrales de la "magentez" para el alfa
SUBIR_CIELO = 80                     # px que se sube el cielo para que el sol asome sobre las montañas
FILA_HORIZONTE = 0.70                # el cielo generado oscurece hacia abajo: desde aquí se extiende el color del horizonte

# nombre de la capa: (archivo fuente, escala, y de la base en pantalla, bruma 0..1, repetible, recorte horizontal)
# El recorte (fracciones del ancho) se usa para que la unión del espejo caiga en un hueco entre árboles.
CAPAS = {
    "cielo":          ("cielo.png",            None,  H - SUBIR_CIELO, 0.00, False, None),
    "montanas_lejos": ("montanas_lejanas.png", 0.461, H,  0.00, True, None),
    "montanas_cerca": ("montana_cerca.png",    0.380, H,  0.08, True, None),
    "aldea":          ("aldea.png",            0.274, 494, 0.26, True, None),
    "arboles":        ("arboles.png",          0.270, 490, 0.30, True, (0.238, 0.864)),
}


def quitar_magenta(im):
    r, g, b = im.convert("RGB").split()
    m = ImageChops.subtract(ImageChops.darker(r, b), g)                    # min(R, B) - G, recortado a 0
    alfa = m.point(lambda v: 255 - max(0, min(255, round((v - LO) * 255 / (HI - LO)))))
    r, b = ImageChops.subtract(r, m), ImageChops.subtract(b, m)             # despill
    return Image.merge("RGBA", (r, g, b, alfa))


def recortar_arriba(im, fraccion=0.001):
    """Quita las filas vacías de arriba (alfa casi todo transparente)."""
    fila = im.getchannel("A").point(lambda v: 255 if v > 128 else 0).resize((1, im.height), Image.BOX)
    for y in range(im.height):
        if fila.getpixel((0, y)) >= 255 * fraccion:
            return im.crop((0, max(0, y - 4), im.width, im.height))
    return im


def bruma(im, cantidad):
    if cantidad <= 0:
        return im
    r, g, b, a = im.split()
    rgb = Image.merge("RGB", (r, g, b))
    rgb = Image.blend(rgb, Image.new("RGB", im.size, AIRE), cantidad)
    return Image.merge("RGBA", (*rgb.split(), a))


def espejo(im):
    out = Image.new("RGBA", (im.width * 2, im.height))
    out.paste(im, (0, 0))
    out.paste(ImageOps.mirror(im), (im.width, 0))
    return out


def procesar(nombre):
    archivo, escala, base, nube, repetible, recorte = CAPAS[nombre]
    im = Image.open(FUENTES / archivo)
    if nombre == "cielo":                                                  # 16:9 -> 960x544: se recortan un poco los lados
        s = H / im.height
        im = im.convert("RGB").resize((round(im.width * s), H), Image.LANCZOS)
        x0 = (im.width - W) // 2
        im = im.crop((x0, 0, x0 + W, H))
        y0 = round(H * FILA_HORIZONTE)                                       # sin banda oscura inferior: se estira el horizonte
        franja = im.crop((0, y0, W, y0 + 1)).resize((W, H - y0), Image.NEAREST)
        mascara = Image.linear_gradient("L").resize((W, H - y0)).point(lambda v: min(255, v * 4))   # fundido suave de 25 % de alto
        im.paste(franja, (0, y0), mascara)
        return im.convert("RGBA"), base
    if recorte:
        im = im.crop((round(im.width * recorte[0]), 0, round(im.width * recorte[1]), im.height))
    im = recortar_arriba(quitar_magenta(im))
    im = im.resize((round(im.width * escala), round(im.height * escala)), Image.LANCZOS)
    im = bruma(im, nube)
    return (espejo(im) if repetible else im), base


def vista_previa(capas, camaras=(0, 1400)):
    """Compone el juego en dos posiciones de cámara, con un suelo y un Ronin de 24x58 px como referencia de escala."""
    factores = {"cielo": 0.0, "montanas_lejos": 0.18, "montanas_cerca": 0.34, "aldea": 0.58, "arboles": 0.82}
    hoja = Image.new("RGB", (W, H * len(camaras)))
    for i, cam in enumerate(camaras):
        lienzo = Image.new("RGBA", (W, H), (238, 232, 218, 255))
        for nombre, (im, base) in capas.items():
            x0 = (-cam * factores[nombre]) % im.width
            x = x0 - im.width if x0 > 0 else x0
            while x < W:
                lienzo.alpha_composite(im, (round(x), base - im.height)) if x > -im.width else None
                x += im.width if CAPAS[nombre][4] else 10 ** 9
        d = ImageDraw.Draw(lienzo)
        d.rectangle((0, 480, W, H), fill=(26, 24, 24, 255))                 # suelo del juego (y = 480)
        d.rectangle((300, 480 - 58, 324, 480), fill=(26, 24, 24, 255))      # Ronin de referencia
        hoja.paste(lienzo.convert("RGB"), (0, i * H))
    destino = RAIZ / "docs" / "img" / "fondo_aldea.png"
    hoja.save(destino)
    print("vista previa:", destino)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    capas = {}
    for nombre in CAPAS:
        im, base = procesar(nombre)
        im.save(SALIDA / f"aldea_{nombre}.png")
        capas[nombre] = (im, base)
        print(f"{nombre:15s} {im.width}x{im.height}  base y={base}")
    if "--preview" in sys.argv:
        vista_previa(capas)


if __name__ == "__main__":
    main()
